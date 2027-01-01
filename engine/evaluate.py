"""Is the improvement real? Compare the first and last policy on the same unseen days."""
from .common import PERSONAS, misses_band


def score(plays):
    solved = {p["persona"]: p["words_solved"] for p in plays}
    return {"solved": solved, "off_target": sum(misses_band(s) for s in solved.values()),
            "personas_on_target": sum(misses_band(s) == 0 for s in solved.values())}


def compare(rows, first, last):
    """rows: [{date, first: plays, last: plays}]"""
    days = [{"date": r["date"], first: score(r["first"]), last: score(r["last"])} for r in rows]
    out = {"days": days, "summary": {}}
    for v in (first, last):
        out["summary"][v] = {
            "personas_on_target": f"{sum(d[v]['personas_on_target'] for d in days)} of {len(days) * len(PERSONAS)}",
            "average_words_off_target": round(sum(d[v]["off_target"] for d in days) / (len(days) * len(PERSONAS)), 2)}
    diff = [d[first]["off_target"] - d[last]["off_target"] for d in days]
    out["summary"]["days"] = {"better": sum(x > 0 for x in diff), "same": sum(x == 0 for x in diff),
                              "worse": sum(x < 0 for x in diff)}
    return out


def table(comparison, first, last):
    lines = [f"| Day | {first} solved | {last} solved |", "|---|---|---|"]
    show = lambda s: " / ".join(str(s["solved"][p]) for p in PERSONAS)
    lines += [f"| {d['date']} | {show(d[first])} | {show(d[last])} |" for d in comparison["days"]]
    s = comparison["summary"]
    lines += [f"| **On target (5-6)** | {s[first]['personas_on_target']} | {s[last]['personas_on_target']} |",
              f"| **Average words off target** | {s[first]['average_words_off_target']} | {s[last]['average_words_off_target']} |"]
    d = s["days"]
    return "\n".join(lines) + (f"\n\nSolved counts are sports / entertainment / current affairs. {last} was closer to target on "
                               f"{d['better']} days, the same on {d['same']} and further away on {d['worse']}. "
                               "This is a small sample, so treat small differences as noise.\n")
