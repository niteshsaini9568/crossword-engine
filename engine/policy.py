"""The creator's memory: solve odds plus clue-writing lessons. This is all that learning changes."""
import math
from .common import PERSONAS, TARGET, access

LEVELS = (1, 2, 3)  # clue directness: oblique, normal, direct
PRIOR = {"own_headline": 0.85, "own_body": 0.60, "other_headline": 0.60, "other_body": 0.20}
STEP = {1: -0.12, 2: 0.0, 3: 0.12}
STRENGTH = 3.0  # each starting guess counts as this many observed plays


def initial():
    """v0 holds only starting guesses made before any play."""
    odds = {}
    for a, mean in PRIOR.items():
        for lv in LEVELS:
            m = min(0.95, max(0.05, mean + STEP[lv]))
            odds[f"{a}/{lv}"] = [round(m * STRENGTH, 3), round((1 - m) * STRENGTH, 3)]
    return {"version": 0, "odds": odds, "bias": {p: 0.0 for p in PERSONAS}, "lessons": []}


def mean(policy, cell):
    a, b = policy["odds"][cell]
    return a / (a + b)


def solve_prob(policy, persona, topic, depth, level):
    p = mean(policy, f"{access(persona, topic, depth)}/{level}")
    return 1 / (1 + math.exp(-(math.log(p / (1 - p)) + policy["bias"][persona])))


def outcome(probs, limit):
    """Distribution of words solved, playing likeliest first and stopping after `limit` misses in a row."""
    live, done = {(0, 0): 1.0}, {}
    for p in sorted(probs, reverse=True):
        nxt = {}
        for (solved, streak), w in live.items():
            nxt[solved + 1, 0] = nxt.get((solved + 1, 0), 0) + w * p
            if streak + 1 >= limit:
                done[solved] = done.get(solved, 0) + w * (1 - p)
            else:
                k = (solved, streak + 1)
                nxt[k] = nxt.get(k, 0) + w * (1 - p)
        live = nxt
    for (solved, _), w in live.items():
        done[solved] = done.get(solved, 0) + w
    return done


def predict(policy, words, levels):
    """persona -> (chance of landing on 5-6, expected words solved)"""
    out = {}
    for persona, (_, limit) in PERSONAS.items():
        dist = outcome([solve_prob(policy, persona, w["topic"], w["depth"], lv)
                        for w, lv in zip(words, levels)], limit)
        out[persona] = (sum(dist.get(k, 0) for k in range(TARGET[0], TARGET[1] + 1)),
                        sum(k * v for k, v in dist.items()))
    return out
