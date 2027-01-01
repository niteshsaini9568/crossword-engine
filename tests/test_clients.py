"""Checks the real API clients against a local fake server. No keys or internet needed."""
import json, os, sys, tempfile, threading, unittest, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from engine import creator, llm, news, policy
from engine.common import ROOT, read_json
from engine.simulate import SimLLM, SimNews

REPLIES, SEEN = [], []


class Fake(BaseHTTPRequestHandler):
    def do_POST(self):
        SEEN.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        code, text = REPLIES.pop(0)
        self.send_response(code)
        if code == 429:
            self.send_header("Retry-After", "0")
        self.end_headers()
        body = {"choices": [{"message": {"content": text}}]} if code == 200 else {"error": text}
        self.wfile.write(json.dumps(body).encode())

    def do_GET(self):
        SEEN.append(self.path)
        item = lambda date, words: {"webPublicationDate": f"{date}T10:00:00Z", "webTitle": "Big win | Someone",
                                    "webUrl": "https://example.com/a", "fields": {"bodyText": "word " * words}}
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({"response": {"results": [item("2026-01-02", 200)] * 5 + [
            item("2026-01-03", 200), item("2026-01-02", 10)]}}).encode())

    def log_message(self, *a):
        pass


class TestClients(unittest.TestCase):
    def setUp(self):
        self.server = HTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"
        self.tmp = tempfile.TemporaryDirectory()
        REPLIES.clear(), SEEN.clear()
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        env = {"LLM_BASE_URL": self.base, "LLM_API_KEY": "k", "CREATOR_MODEL": "c", "PLAYER_MODEL": "p", "GUARDIAN_API_KEY": "k"}
        for p in (mock.patch.dict(os.environ, env), mock.patch.object(llm, "ROOT", Path(self.tmp.name)),
                  mock.patch.object(news, "ROOT", Path(self.tmp.name)),
                  mock.patch("urllib.request.urlopen", lambda r, timeout=0: opener.open(r, timeout=timeout)),
                  mock.patch("time.sleep")):
            p.start()
            self.addCleanup(p.stop)

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def test_llm_retries_and_caches(self):
        REPLIES.extend([(429, "slow down"), (400, "temperature is not supported"), (200, "sorry"), (200, '{"ok": true}')])
        client = llm.LLM()
        for _ in range(2):
            self.assertEqual(client.ask("creator", "t", "s", "u", 0.4), {"ok": True})
        self.assertEqual(len(SEEN), 4)  # the second ask came from the cache
        self.assertNotIn("temperature", SEEN[-1])

    def test_calls_to_one_model_are_spaced_out(self):
        REPLIES.extend([(200, '{"ok": true}')] * 3)
        with mock.patch.dict(os.environ, {"LLM_MAX_PER_MINUTE": "6"}):
            client = llm.LLM()
        with mock.patch("time.sleep") as sleep:
            client.ask("creator", "t", "s", "one")
            client.ask("player", "t", "s", "two")  # another model has its own limit
            sleep.assert_not_called()
            client.ask("creator", "t", "s", "three")
        self.assertTrue(8 < sleep.call_args[0][0] <= 10)

    def test_failed_puzzle_is_not_replayed_from_cache(self):
        class Scripted(llm.LLM):
            healthy, sim = False, SimLLM()

            def ask(self, role, task, system, user, temperature=0.0, check=None, meta=None):
                self.now = task, meta
                return super().ask(role, task, system, user, temperature, check, meta)

            def _post(self, *a):
                task, meta = self.now
                if task == self.bad and not self.healthy:
                    return json.dumps({"answers": [{}]} if task == "mine" else
                                      {"results": {i: {"ok": False, "problem": "vague"} for i in meta["ids"]}})
                return json.dumps(getattr(self.sim, "_" + task)(meta))

        cfg = {**read_json(ROOT / "config.json"), "layout_attempts": 200}
        for bad, day in (("check", "2026-01-02"), ("mine", "2026-01-03")):
            client = Scripted()
            client.bad = bad
            make = lambda: creator.create(client, policy.initial(), SimNews().day(day), day, bad, cfg)
            with self.assertRaises(RuntimeError):
                make()
            client.healthy = True
            self.assertEqual(len(make()[0]["words"]), 8)

    def test_news_keeps_only_that_day_and_full_articles(self):
        real = urllib.request.urlopen
        redirect = lambda url, timeout=0: real(url.replace("https://content.guardianapis.com", self.base), timeout=timeout)
        with mock.patch("urllib.request.urlopen", redirect):
            arts = news.Guardian({"articles_per_topic": 12, "words_per_article": 50}).day("2026-01-02")
        self.assertEqual(len(arts), 15)
        self.assertEqual(arts[0]["headline"], "Big win")
        self.assertEqual({a["published_date"] for a in arts}, {"2026-01-02"})


if __name__ == "__main__":
    unittest.main()
