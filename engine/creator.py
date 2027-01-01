"""Creator agent: a day's news + a policy -> a validated puzzle.

It retries for broken grids or bad clues only. It never sees how a puzzle plays before releasing it.
"""
from check_puzzle import check
from . import clues, grid, miner
from .common import PERSONAS
from .policy import predict


def create(llm, policy, articles, date, puzzle_id, cfg):
    llm.used.clear()
    pool, banned = miner.mine(llm, articles, cfg), set()
    for _ in range(4):
        rows, words, crossed = grid.build(policy, pool, f"{cfg['seed']}-{date}", cfg["layout_attempts"], banned)
        good, problems = clues.write(llm, policy, words, articles, cfg["clue_rewrites"])
        if not problems:
            break
        banned |= {w["answer"] for w in words if w["id"] in problems}
    else:
        llm.forget("clues", "check")
        raise RuntimeError(f"Clues for {date} kept failing the fact-check: {problems}")
    by_id = {a["id"]: a for a in articles}
    for w in words:
        w["clue"] = good[w["id"]]
    puzzle = {"puzzle_id": puzzle_id, "news_date": date, "grid": rows, "words": [{
        "id": w["id"], "direction": w["direction"], "row": w["row"], "col": w["col"],
        "answer": w["answer"], "clue": w["clue"], "topic": w["topic"],
        "source": {"title": by_id[w["article"]]["headline"], "url": by_id[w["article"]]["url"],
                   "published_date": by_id[w["article"]]["published_date"]}} for w in words]}
    # Validate everything except the plays, which do not exist yet.
    blank = [{"persona": p, "attempts": [], "gave_up": False, "words_solved": 0} for p in PERSONAS]
    errors = check({**puzzle, "plays": blank})
    if errors:
        raise RuntimeError(f"Built an invalid puzzle: {errors}")
    expected = predict(policy, words, [w["level"] for w in words])
    trace = {"policy_version": policy["version"], "crossings": crossed, "pool_size": len(pool),
             "predicted_solved": {p: round(e, 2) for p, (_, e) in expected.items()},
             "design": {w["id"]: {"answer": w["answer"], "clue": w["clue"], "topic": w["topic"],
                                  "depth": w["depth"], "level": w["level"]} for w in words}}
    return puzzle, trace
