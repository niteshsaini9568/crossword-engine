"""Run with: python -m unittest discover tests"""
import json, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from check_puzzle import check
from engine import clues, learner, miner, player, policy
from engine.common import PERSONAS, read_json
from engine.llm import parse_json
from engine.simulate import SimLLM, SimNews
from run import Run

SAMPLE = read_json(ROOT / "tests" / "sample_puzzle.json")


class TestEngine(unittest.TestCase):
    def test_full_run_is_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Run(sim=True, fresh=True, out=Path(tmp))
            run.compare(run.train(), run.final(run.trained()))
            files = [f for d in ("rounds", "final", "comparison") for f in (Path(tmp) / d).glob("*.json")]
            self.assertEqual(len(files), 5 + 3 + run.cfg["comparison_days"] * 2 + 3)
            for f in files:
                self.assertEqual(check(read_json(f)), [], f.name)
            self.assertEqual(len(read_json(Path(tmp) / "improvement_log.json")), 5)
            m = read_json(Path(tmp) / "manifest.json")
            days = m["training_days"] + m["final_days"] + m["comparison_days"]
            self.assertEqual(len(days), len(set(days)))

    def test_player_prompts_never_hold_unsolved_answers(self):
        seen = []

        class Spy:
            models = {"player": "spy"}
            def ask(self, role, task, system, user, *a, **k):
                seen.append(system + user)
                if task == "read":
                    return {"notes": ["nothing"]}
                return {"word": a[2]["view"][0]["id"], "guess": ""}
        art = [{"topic": t, "headline": "h", "body": "b"} for t, _ in PERSONAS.values()]
        plays = player.play_all(Spy(), SAMPLE, art)
        self.assertEqual([len(p["attempts"]) for p in plays], [3, 4, 6])
        self.assertTrue(all(p["gave_up"] for p in plays))
        for w in SAMPLE["words"]:
            self.assertFalse(any(w["answer"] in s for s in seen), w["answer"])

    def test_personas_get_full_text_only_for_their_topic(self):
        sent = []

        class Spy:
            def ask(self, role, task, system, user, *a, **k):
                sent.append(user)
                return {"notes": ["n"]}
        art = [{"topic": t, "headline": f"head-{t}", "body": f"body-{t}"} for t, _ in PERSONAS.values()]
        memory = player.read(Spy(), "sports_fan", art)
        self.assertIn("body-sports", sent[0])
        self.assertNotIn("body-current_affairs", sent[0] + memory)
        self.assertIn("head-current_affairs", memory)

    def test_unreached_words_do_not_teach(self):
        design = {f"{i}A": {"answer": "WORD", "clue": "c", "topic": "sports", "depth": "body", "level": 2} for i in range(8)}
        plays = [{"persona": "sports_fan", "attempts": [{"word": f"{i}A", "guess": ""} for i in range(3)],
                  "gave_up": True, "words_solved": 0}]
        old = policy.initial()
        new, _ = learner.update(SimLLM(), old, {"design": design}, plays)
        self.assertAlmostEqual(sum(new["odds"]["own_body/2"]) - sum(old["odds"]["own_body/2"]), 3)

    def test_miner_rejects_unsupported_answers(self):
        art = {"A1": {"id": "A1", "topic": "sports", "headline": "Late goal", "body": "The striker scored a late goal to win the cup."}}
        ok = {"answer": "striker", "article_id": "A1", "evidence": "The striker scored a late goal to win the cup."}
        self.assertEqual(miner.verify(ok, art)["depth"], "body")
        self.assertIsNone(miner.verify({**ok, "answer": "KEEPER"}, art))
        self.assertIsNone(miner.verify({**ok, "evidence": "The striker scored twice in the final."}, art))

    def test_sensitive_stories_and_word_fragments_are_rejected(self):
        def verify(answer, headline, sentence):
            art = {"A1": {"id": "A1", "topic": "sports", "headline": headline, "body": sentence}}
            return miner.verify({"answer": answer, "article_id": "A1", "evidence": sentence}, art)
        self.assertIsNone(verify("BUTTLER", "Cricketer could face charges over sexual assault", "The pub is co-owned by Jos Buttler and others."))
        self.assertIsNone(verify("PITCHER", "Marlins name squad", "The club mourned the death of a young pitcher."))
        self.assertIsNone(verify("NOR", "Storm hits coast", "A powerful nor'easter hit the coast overnight."))
        self.assertIsNone(verify("LEWIN", "Leeds win again", "Dominic Calvert-Lewin scored twice for Leeds."))
        self.assertTrue(verify("ENGLAND", "Late drama", "It was England's best result in many years."))

    def test_clue_leaks_are_caught(self):
        self.assertTrue(clues.code_problem("The bowlers took every last wicket", "BOWLER"))
        self.assertTrue(clues.code_problem("Minister who ministers to many", "MINISTER"))
        self.assertEqual(clues.code_problem("It fell on the last ball", "WICKET"), "")

    def test_outcome_distribution(self):
        for limit in (3, 4, 6):
            d = policy.outcome([0.9, 0.7, 0.7, 0.5, 0.5, 0.4, 0.2, 0.1], limit)
            self.assertAlmostEqual(sum(d.values()), 1)
        self.assertEqual(policy.outcome([1.0] * 5 + [0.0] * 3, 3), {5: 1.0} | {k: 0.0 for k in policy.outcome([1.0] * 5 + [0.0] * 3, 3) if k != 5})

    def test_json_parsing(self):
        self.assertEqual(parse_json('<think>{x}</think>```json\n{"a": 1}\n``` done'), {"a": 1})


if __name__ == "__main__":
    unittest.main()
