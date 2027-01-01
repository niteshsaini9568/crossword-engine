"""Choose 8 words, their positions and their clue directness. Pure code, seeded."""
import random
from collections import Counter
from .common import SIZE, TOPICS, WORDS
from .policy import LEVELS, predict

STEPS = {"across": (0, 1), "down": (1, 0)}


def crossings(cells, word, r, c, d):
    """Crossings if the word fits here legally, else -1."""
    dr, dc = STEPS[d]
    n = len(word)
    if r < 0 or c < 0 or r + dr * (n - 1) >= SIZE or c + dc * (n - 1) >= SIZE:
        return -1
    if (r - dr, c - dc) in cells or (r + dr * n, c + dc * n) in cells:
        return -1
    x = 0
    for i, ch in enumerate(word):
        y, z = r + dr * i, c + dc * i
        if (y, z) in cells:
            if cells[y, z] != ch:
                return -1
            x += 1
        elif (y + dc, z + dr) in cells or (y - dc, z - dr) in cells:
            return -1  # would touch a parallel word and make an unintended one
    return x if x < n else -1


def try_layout(pool, rng):
    order = pool[:]
    rng.shuffle(order)
    cells, placed, total = {}, [], 0
    for cand in order:
        w = cand["answer"]
        if cells:  # only positions that line up with a letter already placed
            tries = sorted({(y - STEPS[d][0] * i, z - STEPS[d][1] * i, d)
                            for (y, z), ch in cells.items() for i, x in enumerate(w) if x == ch for d in STEPS})
        else:
            tries = [(r, c, d) for d in STEPS for r in range(SIZE) for c in range(SIZE)]
        spots = [(crossings(cells, w, r, c, d), rng.random(), r, c, d) for r, c, d in tries]
        spots = [s for s in spots if s[0] >= (1 if cells else 0)]
        if not spots:
            continue
        x, _, r, c, d = max(spots)
        for i, ch in enumerate(w):
            cells[r + STEPS[d][0] * i, c + STEPS[d][1] * i] = ch
        placed.append({**cand, "row": r + 1, "col": c + 1, "direction": d})
        total += x
        if len(placed) == WORDS:
            return placed, cells, total
    return None


def value(policy, words, levels, crossed):
    on_target = sum(p for p, _ in predict(policy, words, levels).values())
    topics, arts = Counter(w["topic"] for w in words), Counter(w["article"] for w in words)
    return (on_target + 0.02 * crossed + 0.01 * sum(w["interest"] for w in words)
            - 0.3 * sum(topics[t] < 2 for t in TOPICS) - 0.2 * sum(n - 2 for n in arts.values() if n > 2))


def tune(policy, words, crossed):
    """Pick each clue's directness by coordinate ascent."""
    levels = [2] * WORDS
    best = value(policy, words, levels, crossed)
    improved = True
    while improved:
        improved = False
        for i in range(WORDS):
            for lv in LEVELS:
                trial = levels[:i] + [lv] + levels[i + 1:]
                v = value(policy, words, trial, crossed)
                if v > best + 1e-9:
                    best, levels, improved = v, trial, True
    return best, levels


def build(policy, pool, seed, attempts, banned=()):
    rng = random.Random(seed)
    pool = [c for c in pool if c["answer"] not in banned]
    found = {}
    for _ in range(attempts):
        got = try_layout(pool, rng)
        if got:
            key = tuple(sorted(w["answer"] for w in got[0]))
            if key not in found or got[2] > found[key][2]:
                found[key] = got
    if not found:
        raise RuntimeError("No valid 8-word grid could be built from these answers.")
    ranked = sorted(found.items(), key=lambda kv: (-value(policy, kv[1][0], [2] * WORDS, kv[1][2]), kv[0]))
    tuned = [(*tune(policy, g[0], g[2]), k, g) for k, g in ranked[:40]]
    _, levels, _, (words, cells, crossed) = max(tuned, key=lambda t: (t[0], t[2]))
    words = [{**w, "level": lv} for w, lv in zip(words, levels)]
    rows = ["".join(cells.get((r, c), "#") for c in range(SIZE)) for r in range(SIZE)]
    return rows, number(words), crossed


def number(words):
    starts = sorted({(w["row"], w["col"]) for w in words})
    for w in words:
        w["id"] = f"{starts.index((w['row'], w['col'])) + 1}{w['direction'][0].upper()}"
    return sorted(words, key=lambda w: (int(w["id"][:-1]), w["id"][-1]))
