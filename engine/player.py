"""Player agent. Frozen: it never learns, and run.py stops if this file or its model changes.

`Game` holds the answers. The player's prompts receive only clues, lengths and letters won so far.
"""
import hashlib
from pathlib import Path
from .common import PERSONAS, letters

READ = """You are an ordinary person reading today's news with normal, imperfect memory.
Write what you would still remember an hour later: for each article, up to 3 short notes in plain words.
Keep main names, results and striking details; forget minor ones.
Reply with only JSON: {"notes": ["...", "..."]}"""
PLAY = """You are playing a news crossword as an ordinary reader, not an expert.
Use only what you remember below, everyday vocabulary, and the letters shown.
Do not use any other knowledge of the news. If you do not know a word, leave the guess empty.
Choose the open clue you find easiest and answer it. You get one try per clue.
Reply with only JSON: {"word": "<id>", "guess": "<WORD, or empty>"}"""


def fingerprint(llm):
    source = Path(__file__).read_text(encoding="utf-8")  # universal newlines, so git settings do not matter
    return hashlib.sha256((source + llm.models["player"]).encode()).hexdigest()[:16]


class Game:
    """Referee: checks guesses, reveals crossing letters, counts misses."""

    def __init__(self, puzzle, limit):
        self._answers = {w["id"]: w["answer"] for w in puzzle["words"]}
        self._cells = {}
        for w in puzzle["words"]:
            dr, dc = (0, 1) if w["direction"] == "across" else (1, 0)
            self._cells[w["id"]] = [(w["row"] + dr * i, w["col"] + dc * i) for i in range(len(w["answer"]))]
        self._clues = {w["id"]: w["clue"] for w in puzzle["words"]}
        self._known, self.open = {}, list(self._answers)
        self.limit, self.streak, self.solved, self.attempts = limit, 0, 0, []

    @property
    def over(self):
        return not self.open or self.streak >= self.limit

    def view(self):
        return [{"id": i, "clue": self._clues[i],
                 "pattern": "".join(self._known.get(c, "_") for c in self._cells[i])} for i in self.open]

    def guess(self, word, text):
        self.open.remove(word)
        right = text == self._answers[word]
        self.attempts.append({"word": word, "guess": text})
        if right:
            self.solved, self.streak = self.solved + 1, 0
            self._known.update(zip(self._cells[word], text))
        else:
            self.streak += 1
        return right


def read(llm, persona, articles):
    """Headlines for everything; short notes from full articles on the persona's own topic."""
    own = [a for a in articles if a["topic"] == PERSONAS[persona][0]]
    text = "\n\n".join(f"{a['headline']}\n{a['body']}" for a in own)
    notes = llm.ask("player", "read", READ, text, 0.0, lambda d: d["notes"][0])["notes"]
    return ("Headlines you saw:\n" + "\n".join(f"- {a['headline']}" for a in articles)
            + "\n\nWhat you remember from articles you read in full:\n" + "\n".join(f"- {n}" for n in notes))


def play(llm, persona, puzzle, articles, closed_book=False):
    game = Game(puzzle, PERSONAS[persona][1])
    memory = "You have not read any news today." if closed_book else read(llm, persona, articles)
    history = []
    while not game.over:
        view = game.view()
        clues = "\n".join(f"{v['id']}: {v['clue']} ({len(v['pattern'])}) {v['pattern']}" for v in view)
        user = (f"{memory}\n\nTries so far:\n" + ("\n".join(history) or "none")
                + f"\n\nOpen clues (length) pattern:\n{clues}")
        reply = llm.ask("player", "play", PLAY, user, 0.0, lambda d: (d["word"], d["guess"]),
                        {"persona": persona, "view": view, "closed_book": closed_book})
        word = str(reply["word"]).strip().upper()
        guess = letters(reply["guess"] or "")
        if word not in game.open:  # an invalid choice costs a miss on the first open clue
            word, guess = game.open[0], ""
        right = game.guess(word, guess)
        history.append(f"{word}: {guess or 'left empty'} - {'right' if right else 'wrong'}")
    return {"persona": persona, "attempts": game.attempts, "gave_up": game.streak >= game.limit,
            "words_solved": game.solved}


def play_all(llm, puzzle, articles, closed_book=False):
    return [play(llm, p, puzzle, articles, closed_book) for p in PERSONAS]
