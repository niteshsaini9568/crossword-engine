"""Minimal client for any OpenAI-compatible chat API, with a disk cache.

The cache makes an interrupted run cheap to restart: finished calls are replayed.
"""
import hashlib, json, os, re, time, urllib.error, urllib.request
from .common import ROOT, need, read_json, write_json


def parse_json(text):
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    starts = [i for i in (text.find("{"), text.find("[")) if i >= 0]
    if not starts:
        raise ValueError("no JSON in reply")
    return json.JSONDecoder().raw_decode(text[min(starts):])[0]


class LLM:
    simulated = False

    def __init__(self):
        self.url = need("LLM_BASE_URL").rstrip("/") + "/chat/completions"
        self.key = need("LLM_API_KEY")
        self.models = {"creator": need("CREATOR_MODEL"), "player": need("PLAYER_MODEL")}
        self.cache = ROOT / "cache" / "llm"
        self.no_temperature = set()
        self.gap = 60 / float(os.environ.get("LLM_MAX_PER_MINUTE") or 6000)  # seconds between calls to one model
        self.last = {}
        self.used = []  # (task, cache file) for the puzzle being made

    def ask(self, role, task, system, user, temperature=0.0, check=None, meta=None):
        """Return parsed JSON. `check` may raise ValueError to reject a reply.

        `task` and `meta` are used only by the simulator and are never sent.
        """
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        key = hashlib.sha256(json.dumps(
            [self.url, self.models[role], temperature, messages]).encode()).hexdigest()
        path = self.cache / f"{key}.json"
        self.used.append((task, path))
        if path.exists():
            return read_json(path)
        error = None
        for _ in range(3):
            extra = [] if error is None else [{"role": "user", "content":
                f"Your last reply was rejected: {error}. Reply again with only the JSON asked for."}]
            text = self._post(self.models[role], messages + extra, temperature)
            try:
                data = parse_json(text)
                if check:
                    check(data)
            except (ValueError, KeyError, TypeError, AttributeError) as e:
                error = f"{type(e).__name__}: {e}"
                continue
            write_json(path, data)
            return data
        raise RuntimeError(f"{task}: no usable reply after 3 tries ({error})")

    def forget(self, *tasks):
        """Drop this puzzle's cached replies for these tasks, so a rerun asks again instead of failing the same way."""
        for task, path in self.used:
            if task in tasks:
                path.unlink(missing_ok=True)

    def _post(self, model, messages, temperature):
        error = ""
        for attempt in range(8):
            pause = self.last[model] + self.gap - time.monotonic() if model in self.last else 0
            if pause > 0:
                time.sleep(pause)
            self.last[model] = time.monotonic()
            body = {"model": model, "messages": messages}
            if model not in self.no_temperature:
                body["temperature"] = temperature
            req = urllib.request.Request(self.url, json.dumps(body).encode(), {
                "Content-Type": "application/json", "Authorization": f"Bearer {self.key}",
                "User-Agent": "crossword-engine/1.0"})
            try:
                with urllib.request.urlopen(req, timeout=180) as r:
                    return json.load(r)["choices"][0]["message"]["content"] or ""
            except urllib.error.HTTPError as e:
                detail = e.read().decode(errors="replace")[:400]
                if e.code == 400 and "temperature" in detail and model not in self.no_temperature:
                    self.no_temperature.add(model)
                    continue
                if e.code != 429 and e.code < 500:
                    raise SystemExit(f"LLM API error {e.code}: {detail}")
                error = f" Last error {e.code}: {detail}"
                try:
                    wait = float(e.headers.get("Retry-After", ""))
                except ValueError:
                    wait = 2 ** attempt
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                wait = 2 ** attempt
            time.sleep(min(wait, 90))
        raise SystemExit("LLM API is still failing or rate-limited. Run the same command again later; "
                         "finished calls are cached." + error)
