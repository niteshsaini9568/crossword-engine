"""Write clues at the chosen directness, then check them against the source article."""
import re
from .common import letters

LEVEL_TEXT = {
    1: "oblique: a fair hint at the story that leaves out its most recognisable detail",
    2: "normal: names the event clearly enough for someone who followed the story",
    3: "direct: gives the most recognisable detail and says what kind of thing the answer is",
}
WRITE = """You write clues for a daily news crossword. Make them lively, short and fair.
Reply with only JSON: {"clues": {"<id>": "<clue>"}}

Rules:
- 4 to 16 words, about the news story given, true according to its text.
- Must lead to exactly the answer given, matching its number and part of speech.
- Never link a real person to a crime, allegation, death or scandal, even by association.
- Never include the answer, a form of it, or its first letter or length.
- Follow the directness asked for on each word."""
CHECK = """You fact-check crossword clues against their source article.
Reply with only JSON: {"results": {"<id>": {"ok": true or false, "problem": "<short reason, or empty>"}}}
Mark ok false only if the clue states something the article does not support, does not fit the answer,
fits another common word equally well given the story, gives the answer away, is misleading or unkind about a real
person, or makes a game of a crime, allegation, death or tragedy. Be strict: check every detail in the clue."""


def code_problem(clue, answer):
    if not isinstance(clue, str) or not 3 <= len(clue.split()) <= 20:
        return "clue must be 4 to 16 words"
    if answer in letters(clue):
        return "clue contains the answer"
    stem = answer[:max(4, len(answer) - 2)]
    if any(w.startswith(stem) for w in re.findall(r"[A-Z]+", clue.upper())):
        return "clue contains a form of the answer"
    return ""


def write(llm, policy, words, articles, rewrites):
    """Return ({id: clue}, {id: problem}) with only checked clues in the first."""
    by_id = {a["id"]: a for a in articles}
    todo, good, problems = {w["id"]: w for w in words}, {}, {}
    lessons = "".join(f"\n- {x['lesson']}" for x in policy["lessons"])
    system = WRITE + (f"\n\nLessons from earlier puzzles:{lessons}" if lessons else "")
    for _ in range(rewrites):
        blocks = []
        for i, w in todo.items():
            a = by_id[w["article"]]
            blocks.append(f"id: {i}\nanswer: {w['answer']}\ndirectness: {LEVEL_TEXT[w['level']]}\n"
                          f"headline: {a['headline']}\nkey sentence: {w['evidence']}\n"
                          f"story: {' '.join(a['body'].split()[:180])}"
                          + (f"\nlast clue was rejected: {problems[i]}" if i in problems else ""))
        meta = {"words": list(todo.values())}
        draft = llm.ask("creator", "clues", system, "\n\n".join(blocks), 0.7,
                        lambda d: d["clues"].items(), meta)["clues"]
        problems = {i: code_problem(draft.get(i), w["answer"]) for i, w in todo.items()}
        ask = {i: w for i, w in todo.items() if not problems[i]}
        if ask:
            text = "\n\n".join(f"id: {i}\nclue: {draft[i]}\nanswer: {w['answer']}\n"
                               f"article: {by_id[w['article']]['headline']}\n{by_id[w['article']]['body']}"
                               for i, w in ask.items())
            verdict = llm.ask("creator", "check", CHECK, text, 0.0,
                              lambda d: d["results"].items(), {"ids": list(ask)})["results"]
            for i in ask:
                v = verdict.get(i)
                if isinstance(v, dict) and v.get("ok") is True:
                    good[i] = draft[i].strip()
                else:
                    problems[i] = str((v or {}).get("problem") if isinstance(v, dict) else "") or "not verified"
        todo = {i: w for i, w in todo.items() if i not in good}
        problems = {i: problems[i] for i in todo}
        if not todo:
            break
    return good, problems
