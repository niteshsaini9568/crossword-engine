"""Turn one round of plays into the next policy. Input is the plays, never the player's code or notes."""
import copy, json
from .common import PERSONAS, access, letters
from .policy import LEVELS, mean, solve_prob

SPILL = 0.4      # how much one play also teaches the neighbouring directness level
BIAS_RATE = 0.4  # how fast a persona's overall offset moves
MAX_LESSONS = 6
REFLECT = """You coach a crossword clue writer using how three readers played one puzzle.
The aim is that each reader solves 5 or 6 of 8 words. Look for patterns in clue wording only.
Which words are used and how direct each clue is are handled elsewhere, so do not comment on them.
Reply with only JSON: {"lessons": [{"lesson": "...", "evidence": ["<word id>", ...]}], "retire": [<numbers>]}
- At most 2 new lessons, each under 25 words, general enough for any day's news.
- Never mention this puzzle's answers, people or stories.
- Give no lesson if the plays do not support one. Retire a current lesson if these plays contradict it."""


def update(llm, policy, trace, plays):
    """Return (new policy, list of plain-language changes)."""
    new, changes, design = copy.deepcopy(policy), [], trace["design"]
    new["version"] += 1
    for play in plays:
        persona, surprise = play["persona"], 0.0
        # Only attempted words count. Words never reached after giving up say nothing about difficulty.
        for a in play["attempts"]:
            d = design[a["word"]]
            solved = a["guess"] == d["answer"]
            surprise += solved - solve_prob(policy, persona, d["topic"], d["depth"], d["level"])
            for lv in LEVELS:
                gap = abs(lv - d["level"])
                if gap <= 1:
                    cell = new["odds"][f"{access(persona, d['topic'], d['depth'])}/{lv}"]
                    cell[0 if solved else 1] += 1.0 if gap == 0 else SPILL
        old = new["bias"][persona]
        new["bias"][persona] = round(max(-1.5, min(1.5, old + BIAS_RATE * surprise / max(1, len(play["attempts"]) / 4))), 3)
        if abs(new["bias"][persona] - old) >= 0.05:
            changes.append(f"{persona}: expects {'more' if new['bias'][persona] > old else 'fewer'} solves overall "
                           f"(offset {old:+.2f} to {new['bias'][persona]:+.2f})")
    for cell in new["odds"]:
        new["odds"][cell] = [round(x, 3) for x in new["odds"][cell]]
        before, after = mean(policy, cell), mean(new, cell)
        if abs(after - before) >= 0.05:
            kind, lv = cell.split("/")
            changes.append(f"solve odds for {kind.replace('_', '-topic ')} answers at directness {lv}: "
                           f"{before:.0%} to {after:.0%}")
    changes += reflect(llm, new, design, plays)
    return new, changes


def reflect(llm, new, design, plays):
    rows = [{"id": i, "clue": d["clue"], "answer": d["answer"], "guesses": {
        p["persona"]: next((a["guess"] or "(blank)" for a in p["attempts"] if a["word"] == i), "(not reached)")
        for p in plays}} for i, d in design.items()]
    current = [f"{n}. {x['lesson']}" for n, x in enumerate(new["lessons"], 1)]
    user = (f"Solved: {json.dumps({p['persona']: p['words_solved'] for p in plays})}\n"
            f"Current lessons:\n" + ("\n".join(current) or "none") + "\n\nPlays:\n" + json.dumps(rows, indent=1))
    data = llm.ask("creator", "reflect", REFLECT, user, 0.2, lambda d: list(d["lessons"]))
    changes, retire = [], {n for n in data.get("retire") or [] if isinstance(n, int)}
    kept = []
    for n, x in enumerate(new["lessons"], 1):
        if n in retire:
            changes.append(f"retired lesson: {x['lesson']}")
        else:
            kept.append(x)
    for x in data["lessons"][:2]:
        text = str(x.get("lesson", "")).strip() if isinstance(x, dict) else ""
        proof = [i for i in (x.get("evidence") or []) if i in design] if text else []
        # Reject lessons with no evidence and lessons that would leak this day's answers.
        if proof and len(text.split()) <= 30 and not any(d["answer"] in letters(text) for d in design.values()):
            kept.append({"lesson": text, "round": new["version"], "evidence": proof})
            changes.append(f"new lesson (from {', '.join(proof)}): {text}")
    for x in kept[:-MAX_LESSONS]:
        changes.append(f"dropped oldest lesson: {x['lesson']}")
    new["lessons"] = kept[-MAX_LESSONS:]
    return changes
