# Self-improving news crossword engine

Two agents: a **creator** that turns one day's news into a 9x9, 8-word crossword, and a frozen **player** that
solves it as three personas. After each of 5 rounds the creator updates its own policy from the plays alone.

## Setup

Needs Python 3.10+. There are no packages to install.

1. Copy `.env.example` to `.env`.
2. Add a Guardian Open Platform key and the details of any OpenAI-compatible LLM API.
3. Test the keys: `python run.py check`

## Run

| Command | What it does |
|---|---|
| `python run.py all` | 5 training rounds, 3 final puzzles, then v0 against v5 on unseen days |
| `python run.py final` | Remakes the final puzzles for the latest 3 days with the trained policy |
| `python run.py all --sim` | Offline test with fake news and a fake player; writes to `outputs_sim/` |
| `python -m unittest discover tests` | Runs the tests |

If a run is interrupted, run the same command again. Finished LLM calls are cached. `--fresh` picks new dates.

## How the creator improves

1. Every clue has a label for each persona: could they read the full article, was the answer in a headline,
   and how direct was the clue (1-3).
2. The policy stores the odds of solving each kind of clue, plus an overall offset for each persona.
   Each attempt updates them. Words never reached after giving up are ignored.
3. The next puzzle is the valid grid whose words and directness are likeliest to give every persona 5 or 6.
4. An LLM may add short clue-writing lessons. Code rejects any with no evidence, or that contain an answer.

## What keeps it honest

- The player gets clues, lengths and won letters only. Its answers are checked by code.
- The player's file and model are fingerprinted. The run stops if they change.
- The creator retries for bad grids or clues, never because a puzzle scored badly.
- Training, final and comparison days never overlap, and learning is off after round 5.
- The player also tries each final puzzle without reading any news, to show how much it solves from general knowledge.

## Outputs

| Path in `outputs/` | Contents |
|---|---|
| `final/final-1.json` to `final-3.json` | The puzzles to submit |
| `improvement_log.md` and `.json` | One entry per round, written by the code |
| `comparison.md` and `.json` | v0 against v5 on the same unseen days |
| `policies/` | v0 to v5 |
| `rounds/`, `traces/` | Training puzzles, and the creator's design choices |

`cache/` holds article text and is not committed.
