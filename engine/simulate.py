"""Offline stand-ins for the news API and the LLM. For testing the plumbing and the learner only.

Simulated scores say nothing about how the real agents perform.
"""
import random
from .common import PERSONAS, TOPICS, access, tokens

BANK = {
    "sports": "WICKET MEDAL STRIKER PENALTY COACH STADIUM KEEPER BOWLER TROPHY SPRINTER REFEREE INNINGS TRANSFER "
              "DEFENDER CENTURY LEAGUE TENNIS MARATHON CAPTAIN RUGBY GOLFER BOXER RELAY SQUAD UMPIRE DERBY CYCLIST HURDLE",
    "entertainment": "TRAILER ALBUM ACTOR SINGER OSCAR NOVEL SEQUEL FESTIVAL GUITAR GALLERY DRAMA COMEDY CONCERT "
                     "DIRECTOR BALLET MUSICAL ORCHESTRA PODCAST SCREEN THEATRE STUDIO DANCER BIOPIC CINEMA OPERA PIANO CAMEO VINYL",
    "current_affairs": "BUDGET MERGER TARIFF SENATE MINISTER TREATY INFLATION DEBATE ROCKET LAWSUIT ELECTION CLIMATE "
                       "STRIKE PROTEST ECONOMY SUMMIT CABINET EXPORT PENSION REFORM ROBOT BATTERY VACCINE AIRLINE EMBASSY RATES CHIPS BANK",
}
FILLER = ("The announcement was made on the day and people nearby reacted with interest while officials "
          "said more details would follow later in the week after a short review. ")
# The hidden truth, deliberately different from the creator's starting guesses.
TRUTH = {
    "easy": {"own_headline": .97, "own_body": .88, "other_headline": .85, "other_body": .40},
    "hard": {"own_headline": .80, "own_body": .50, "other_headline": .42, "other_body": .06},
}


class SimNews:
    def day(self, date):
        rng, out = random.Random(f"news-{date}"), []
        for topic in TOPICS:
            words = rng.sample(BANK[topic].split(), 18)
            for k in range(6):
                h, b1, b2 = words[3 * k:3 * k + 3]
                n = len(out) + 1
                out.append({"id": f"A{n}", "topic": topic, "published_date": date,
                            "headline": f"Simulated {h.lower()} story number {n}",
                            "url": f"https://example.com/sim/{date}/{n}",
                            "body": f"The {h.lower()} was in the news again today. A {b1.lower()} was also part of the story. "
                                    f"Later the {b2.lower()} drew plenty of attention. {FILLER * 5}"})
        return out


class SimLLM:
    simulated = True
    models = {"creator": "simulated", "player": "simulated"}

    def __init__(self, truth="easy", seed=0):
        self.truth, self.seed, self.clue_words, self.used = TRUTH[truth], seed, {}, []

    def ask(self, role, task, system, user, temperature=0.0, check=None, meta=None):
        data = getattr(self, "_" + task)(meta or {})
        if check:
            check(data)
        return data

    def forget(self, *tasks):
        pass  # nothing is cached here

    def _mine(self, m):
        bank, out = set(BANK[m["topic"]].split()), []
        for a in m["articles"]:
            if a["topic"] == m["topic"]:
                for sentence in a["body"].split(". ")[:3]:
                    for w in sorted(tokens(sentence) & bank):
                        out.append({"answer": w, "article_id": a["id"], "evidence": sentence, "interest": 3})
        return {"answers": out}

    def _clues(self, m):
        out = {}
        for w in m["words"]:
            text = f"Simulated clue number {len(self.clue_words) + 1} for this story"
            self.clue_words[text], out[w["id"]] = w, text
        return {"clues": out}

    def _check(self, m):
        return {"results": {i: {"ok": True, "problem": ""} for i in m["ids"]}}

    def _read(self, m):
        return {"notes": ["simulated note"]}

    def _reflect(self, m):
        return {"lessons": [], "retire": []}

    def chance(self, persona, view, closed):
        if closed:
            return 0.03
        w = self.clue_words[view["clue"]]
        shown = 1 - view["pattern"].count("_") / len(view["pattern"])
        p = self.truth[access(persona, w["topic"], w["depth"])] + 0.1 * (w["level"] - 2) + 0.15 * shown
        return min(0.98, max(0.02, p))

    def _play(self, m):
        best = max(m["view"], key=lambda v: (self.chance(m["persona"], v, m["closed_book"]), v["id"]))
        w = self.clue_words[best["clue"]]
        roll = random.Random(f"{self.seed}-{m['persona']}-{best['clue']}-{w['answer']}").random()
        right = roll < self.chance(m["persona"], best, m["closed_book"])
        return {"word": best["id"], "guess": w["answer"] if right else ""}
