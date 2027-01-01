"""Shared constants and small helpers."""
import json, os, re, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SIZE, WORDS = 9, 8
TARGET = (5, 6)
TOPICS = ("sports", "entertainment", "current_affairs")
# persona -> (topic read in full, misses in a row before giving up)
PERSONAS = {
    "sports_fan": ("sports", 3),
    "entertainment_fan": ("entertainment", 4),
    "current_affairs_fan": ("current_affairs", 6),
}


def fold(text):
    """Plain-ASCII version of text with straight quotes and single spaces."""
    text = text.translate(str.maketrans("\u2018\u2019\u201c\u201d\u2013\u2014", "''\"\"--"))
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", text).strip()


def tokens(text):
    return set(re.findall(r"[A-Z]+", fold(text).upper()))


def letters(text):
    return re.sub(r"[^A-Z]", "", fold(str(text)).upper())


def access(persona, topic, depth):
    """What a persona could have read about an answer, e.g. own_body or other_headline."""
    return ("own_" if PERSONAS[persona][0] == topic else "other_") + depth


def misses_band(solved):
    """How many words outside the 5-6 target a result is (0 means on target)."""
    return max(TARGET[0] - solved, solved - TARGET[1], 0)


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_env():
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8-sig").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip("\"'"))


def need(name):
    if not os.environ.get(name):
        raise SystemExit(f"Missing {name}. Copy .env.example to .env and fill it in.")
    return os.environ[name]
