# News crossword engine: one page

**Result: all 3 final puzzles are valid and 6 of 9 persona scores hit the target, but the creator did not improve.**

## Key choices
- **Code decides, the LLM writes.** The LLM proposes answers and writes clues. Code checks each answer is in the article,
  builds the grid, picks the words and referees the player. An LLM fact-check can reject a clue.
- **Grid: seeded random search.** 1,500 attempts per puzzle, then the best 40 are tuned. Simple and repeatable.
- **Learning: a small table of solve odds** by what a persona could have read (own or other topic, headline or body) and how
  direct the clue is. Plays update it; the next puzzle is the one likeliest to give everyone 5 or 6. An LLM can also add
  clue-writing lessons, which code rejects without evidence.
- **News: the Guardian API**, for full text and exact dates. Its UK focus is a drawback.
- **Models:** Gemini 3.1 Flash-Lite creates and 3.5 Flash-Lite plays. Free-plan limits decided this.

## What I rejected
- An LLM-built grid: code can guarantee a valid one.
- Remaking a puzzle because it scored badly: that would hide whether the creator had learned.
- Only rewriting the prompt each round: it is hard to tell which change helped.

## What the creator learned
- Headlines outside a persona's topic are easier than it assumed (60% to 77% at normal directness).
- Details from full articles are harder, even for fans of that topic (72% to 46% for direct clues).
- Its wording lessons did not last: every lesson from rounds 1-4 was retired a round later.

## Did it improve? No.
| Same 4 unseen days | Before (v0) | After (v5) |
|---|---|---|
| Persona scores on target | 10 of 12 | 6 of 12 |
| Average words off target | 0.17 | 0.67 |

Training hit the target 8 times in 15, with no upward trend. My starting guesses were already good, and 8 words a round is
little, noisy evidence, so updates mostly chased noise; v5 ended up too easy. Four days is a small sample. Next I would
learn more slowly, keep a change only if it beats the old policy on a held-out day, and train on more days.

**This was my second full run.** I discarded the first after reading its puzzles: one clue tied a real cricketer to a criminal
case he was not accused in. I added rules against crime, death and word fragments, swapped the two models, cut the extra
comparison days from 5 to 1 to fit the free quota, and restarted from v0. The learning code did not change. In the
first run, 13 of 15 training scores and 4 of 9 final scores hit the target. I had seen the final days' news by then; the creator had not.

## Where the player is unlike a real person
- **It knows too much.** With no news at all, it still solved 6 of 8 on two of the three final days (0 on the other). So
  scores partly measure general knowledge, not reading, and the three personas often score alike.
- It gets one try per clue and is told at once if it is right. People go back and change answers.
- It remembers every headline perfectly and never skims or gets bored.

Known flaw: in final-1, the clue for NEWSROOM names Sorkin, which is another answer. I left it, as I don't edit puzzles by hand.
