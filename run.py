"""Self-improving news crossword engine.

  python run.py all      train for 5 rounds, make the 3 final puzzles, compare v0 with the final policy
  python run.py final    redo only the final puzzles with the trained policy, for the latest 3 days
  python run.py check    test the API keys with one small call to each service
Options:  --sim    offline simulation, no keys needed (writes to outputs_sim/)
          --fresh  choose new dates and start again
"""
import argparse, datetime as dt
from check_puzzle import check
from engine import evaluate, learner, player, policy as pol
from engine.common import PERSONAS, ROOT, load_env, read_json, write_json
from engine.creator import create


class Run:
    def __init__(self, sim, fresh, truth="easy", seed=0, out=None):
        self.cfg = read_json(ROOT / "config.json")
        self.out = out or ROOT / ("outputs_sim" if sim else "outputs")
        if sim:
            from engine.simulate import SimLLM, SimNews
            self.llm, self.news = SimLLM(truth, seed), SimNews()
        else:
            from engine.llm import LLM
            from engine.news import Guardian
            load_env()
            self.llm, self.news = LLM(), Guardian(self.cfg)
        self.frozen = player.fingerprint(self.llm)
        path = self.out / "manifest.json"
        self.manifest = read_json(path) if path.exists() and not fresh else self.new_manifest()
        if self.manifest["player_fingerprint"] != self.frozen:
            raise SystemExit("The player or its model changed since this run began. Use --fresh to start again.")
        write_json(path, self.manifest)

    def new_manifest(self):
        """Newest 3 full days are final, the 5 before are training, the days before that are for comparison."""
        n, extra = self.cfg["training_rounds"], self.cfg["comparison_days"]
        days = self.recent(3 + n + extra)
        return {"simulated": self.llm.simulated, "models": self.llm.models, "player_fingerprint": self.frozen,
                "comparison_days": days[:extra], "training_days": days[extra:extra + n], "final_days": days[-3:]}

    @staticmethod
    def recent(count):
        today = dt.datetime.now(dt.timezone.utc).date()  # the news API dates articles in UTC
        return [str(today - dt.timedelta(days=k)) for k in range(count, 0, -1)]

    def puzzle(self, policy, date, puzzle_id, path):
        """Create, play, validate and save one puzzle."""
        if player.fingerprint(self.llm) != self.frozen:
            raise SystemExit("The player changed during the run.")
        articles = self.news.day(date)
        puzzle, trace = create(self.llm, policy, articles, date, puzzle_id, self.cfg)
        puzzle["plays"] = player.play_all(self.llm, puzzle, articles)
        errors = check(puzzle)
        if errors:
            raise RuntimeError(f"{puzzle_id} failed check_puzzle.py: {errors}")
        write_json(self.out / path, puzzle)
        write_json(self.out / "traces" / path, trace)
        print(f"  {puzzle_id} {date} (policy v{policy['version']}): " + ", ".join(
            f"{p['persona']} {p['words_solved']}/8" for p in puzzle["plays"]), flush=True)
        return puzzle, trace

    def train(self):
        print("Training")
        policy, log = pol.initial(), []
        write_json(self.out / "policies" / "v0.json", policy)
        for n, date in enumerate(self.manifest["training_days"], 1):
            puzzle, trace = self.puzzle(policy, date, f"round-{n}", f"rounds/round-{n}.json")
            new, changes = learner.update(self.llm, policy, trace, puzzle["plays"])
            log.append({"round": n, "news_date": date, "policy_used": f"v{policy['version']}",
                        "policy_created": f"v{new['version']}",
                        "words_solved": {p["persona"]: p["words_solved"] for p in puzzle["plays"]},
                        "gave_up": {p["persona"]: p["gave_up"] for p in puzzle["plays"]},
                        "predicted_solved": trace["predicted_solved"],
                        "creator_changed": changes or ["no change large enough to report"]})
            policy = new
            write_json(self.out / "policies" / f"v{policy['version']}.json", policy)
            self.write_log(log)
        return policy

    def write_log(self, log):
        write_json(self.out / "improvement_log.json", log)
        lines = ["# Improvement log", "", "Written by run.py. " + (
            "**SIMULATED: made with a fake player and fake news.**" if self.llm.simulated else
            "Target: each persona solves 5 or 6 of 8 words."), ""]
        for r in log:
            lines += [f"## Round {r['round']}: {r['news_date']} ({r['policy_used']} to {r['policy_created']})", "",
                      "| Persona | Predicted | Solved | Gave up |", "|---|---|---|---|"]
            lines += [f"| {p} | {r['predicted_solved'][p]} | {r['words_solved'][p]} | {'yes' if r['gave_up'][p] else 'no'} |"
                      for p in PERSONAS]
            lines += ["", "Creator changed:", *[f"- {c}" for c in r["creator_changed"]], ""]
        (self.out / "improvement_log.md").write_text("\n".join(lines), encoding="utf-8")

    def trained(self):
        path = self.out / "policies" / f"v{self.cfg['training_rounds']}.json"
        if not path.exists():
            raise SystemExit("No trained policy yet. Run: python run.py all")
        return read_json(path)

    def final(self, policy):
        print("Final run (learning is off)")
        return {d: self.puzzle(policy, d, f"final-{n}", f"final/final-{n}.json")[0]
                for n, d in enumerate(self.manifest["final_days"], 1)}

    def compare(self, policy, finals):
        print("Comparison on days no policy learned from")
        first, last, rows, closed = pol.initial(), policy, [], []
        name = f"v{last['version']}"
        for d in self.manifest["comparison_days"] + self.manifest["final_days"]:
            a = self.puzzle(first, d, f"v0-{d}", f"comparison/v0-{d}.json")[0]
            b = finals.get(d) or self.puzzle(last, d, f"{name}-{d}", f"comparison/{name}-{d}.json")[0]
            rows.append({"date": d, "first": a["plays"], "last": b["plays"]})
        for d, p in finals.items():
            plays = player.play_all(self.llm, p, self.news.day(d), closed_book=True)
            closed.append({"date": d, "solved": {x["persona"]: x["words_solved"] for x in plays}})
        result = evaluate.compare(rows, "v0", name)
        result["solved_without_reading_any_news"] = closed
        write_json(self.out / "comparison.json", result)
        text = ("# SIMULATED comparison\n\n" if self.llm.simulated else "# Comparison\n\n") + evaluate.table(result, "v0", name)
        text += "\nWithout reading any news, the player solved: " + "; ".join(
            f"{c['date']} {' / '.join(str(v) for v in c['solved'].values())}" for c in closed) + ".\n"
        (self.out / "comparison.md").write_text(text, encoding="utf-8")
        print("\n" + text)
        return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["all", "final", "check"])
    ap.add_argument("--sim", action="store_true")
    ap.add_argument("--fresh", action="store_true")
    a = ap.parse_args()
    if a.command == "final" and a.fresh:
        ap.error("final always uses the latest days; --fresh would discard the training record")
    run = None
    if a.command == "check":
        load_env()
        from engine.llm import LLM
        from engine.news import Guardian
        day = Run.recent(1)[0]
        print(f"News: {len(Guardian(read_json(ROOT / 'config.json')).day(day))} articles for {day}")
        llm = LLM()
        for role in ("creator", "player"):
            llm.ask(role, "ping", "Reply with only JSON.", 'Reply with {"ok": true}', 0.0, lambda d: d["ok"])
            print(f"{role} model: {llm.models[role]} works")
        return
    run = Run(a.sim, a.fresh)
    if a.command == "all":
        policy = run.train()
        run.compare(policy, run.final(policy))
    else:
        policy = run.trained()
        days = run.recent(3)
        if set(days) & set(run.manifest["training_days"]):
            raise SystemExit("The latest days overlap the training days.")
        run.manifest["final_days"] = days
        write_json(run.out / "manifest.json", run.manifest)
        run.compare(policy, run.final(policy))
    print(f"Saved to {run.out}")


if __name__ == "__main__":
    main()
