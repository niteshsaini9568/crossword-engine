"""Find answers in the day's news. The LLM proposes; code verifies."""
import re
from .common import SIZE, TOPICS, fold, letters, tokens

# Stories that should not become a game: crime, allegations, death and tragedy.
SENSITIVE = re.compile(
    r"\b(killed|dead|deaths?|died|dies|dying|murder\w*|rap(e|ed|ist)|sexual\w*|assault\w*|abus\w+|alleg\w+|accused|charged|"
    r"police|suicide|stabb\w+|shootings?|terror\w*|massacre|obituary|cancer|funeral|mourn\w*|tragi?c\w*|tragedy|victims?|slur)\b", re.I)

SYSTEM = """You pick answers for a daily news crossword that ordinary readers will enjoy.
Reply with only JSON: {"answers": [{"answer": "...", "article_id": "...", "evidence": "...", "interest": 1-5}]}

Rules for each answer:
- One word, letters A-Z, 3 to 9 letters, copied in the exact form it has in that article.
- Central to the story, so that a clue about the story leads to it. No filler words.
- Well-known names, places, roles, objects and events are good. Avoid obscure surnames.
- For a person, use the name readers know them by, normally the surname, never a first name alone.
- Skip stories about crime, allegations, death, illness or tragedy. Never use part of a hyphenated or joined word.
- evidence: one sentence copied word for word from the article body, containing the answer.
- Pick about half from words in the headline and half from words found only in the body.
- Mix short and long words. Do not repeat a word or its plural."""


def verify(item, articles):
    """Return a clean candidate, or None if the article does not support it."""
    a = articles.get(item.get("article_id"))
    word, evidence = letters(item.get("answer", "")), fold(str(item.get("evidence", "")))
    if not a or not 3 <= len(word) <= SIZE or " " in str(item.get("answer", "")).strip():
        return None
    if len(evidence) < 20 or evidence.lower() not in fold(a["body"]).lower() or word not in tokens(evidence):
        return None
    if SENSITIVE.search(f"{a['headline']} {evidence}") or not whole_word(word, evidence):
        return None
    try:
        interest = min(5, max(1, int(item.get("interest", 3))))
    except (TypeError, ValueError):
        interest = 3
    return {"answer": word, "article": a["id"], "topic": a["topic"], "evidence": evidence,
            "depth": "headline" if word in tokens(a["headline"]) else "body", "interest": interest}


def whole_word(word, text):
    """True if the word stands alone: not NOR in nor'easter or LEWIN in Calvert-Lewin. A plain 's is fine."""
    return bool(re.search(rf"(?<![\w'-]){word}(?![\w-]|'\w\w)", text, re.I))


def same_word(a, b):
    a, b = sorted((a, b), key=len)
    return a == b or (len(a) >= 4 and b.startswith(a) and len(b) - len(a) <= 3)


def mine(llm, articles, cfg):
    by_id, pool = {a["id"]: a for a in articles}, []
    for attempt in range(3):
        for topic in TOPICS:
            have = [c["answer"] for c in pool if c["topic"] == topic]
            if len(have) >= cfg["answers_per_topic"]:
                continue
            text = "\n\n".join(f"[{a['id']}] {a['headline']}\n{a['body']}"
                               for a in articles if a["topic"] == topic)
            user = (f"Pick {cfg['answers_per_topic']} answers from these {topic.replace('_', ' ')} articles."
                    + (f" Already taken: {', '.join(have)}." if have else "")
                    + (f" This is try {attempt + 1}: pick different words that follow every rule." if attempt else "") + f"\n\n{text}")
            data = llm.ask("creator", "mine", SYSTEM, user, 0.4, lambda d: d["answers"][0],
                           {"articles": articles, "topic": topic, "have": have})
            for item in data["answers"]:
                c = verify(item, by_id) if isinstance(item, dict) else None
                if c and not any(same_word(c["answer"], p["answer"]) for p in pool):
                    pool.append(c)
        if len(pool) >= cfg["min_pool"] and all(sum(c["topic"] == t for c in pool) >= 4 for t in TOPICS):
            return pool
    if len(pool) < 16:
        llm.forget("mine")
        raise RuntimeError(f"Only {len(pool)} verified answers were found.")
    return pool
