# News crossword engine: one page

## Key choices
- **Code decides, the LLM writes.** The LLM proposes answers and writes clues. Code checks that each answer is in the
  article, builds the grid, picks the words and referees the player. An LLM fact-check can reject a clue.
- **Grid: seeded random search.** 1,500 attempts per puzzle, then the 40 best grids are tuned. It is simple and repeatable.
- **Learning: a small table of solve odds.** Each clue is labelled by what a persona could have read (own or other topic,
  headline or body) and how direct it is (1-3). Plays update those odds, and the next puzzle is the one likeliest to give
  every persona 5 or 6. Five rounds is only 120 plays at most, so a small model suits the data.
- **Clue lessons.** The LLM may add up to 2 short lessons a round. Code rejects any without evidence or that leak an answer.
- **News: Guardian Open Platform.** It gives full text and exact dates through one API. Its UK focus is a drawback.
- **Models:** TODO: creator model, player model, and why.

## What I rejected
- Letting the LLM build the grid: code can guarantee a valid one.
- Remaking a puzzle because it scored badly: that would hide whether the creator had learned.
- Only rewriting the prompt each round: it is hard to tell which change helped.

## What the creator learned
TODO after the real run: the 2 or 3 biggest changes, from `outputs/improvement_log.md`.

## Did it improve?
TODO after the real run: v0 against v5 on the same 8 unseen days, from `outputs/comparison.md`. Say so if it did not.

In simulation, with a fake player, personas on target went from 23 to 44 of 72 when puzzles started too easy, but only from
22 to 28 of 72 when they started too hard, and one of those three runs got worse. This tests the learning logic only.

## Where the player is unlike a real person
- It gets one try per clue and is told at once if it is right. People go back and change answers.
- It is an LLM told to forget, so its general knowledge can leak in. TODO: its no-news score, from `outputs/comparison.md`.
- It remembers every headline perfectly and never skims, gets bored or misspells a word it knows.
- Each persona is one fixed reader. Real sports fans differ from each other.
