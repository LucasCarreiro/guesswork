# guesswork

[![tests](https://github.com/LucasCarreiro/guesswork/actions/workflows/tests.yml/badge.svg)](https://github.com/LucasCarreiro/guesswork/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

A word guessing game for your terminal. Find the hidden five-letter word in six tries, with colored tiles, a live keyboard, hard mode, a daily puzzle and statistics that follow you between games. Built with [Typer](https://typer.tiangolo.com/) and [Rich](https://rich.readthedocs.io/).

In a color terminal every letter becomes a green, yellow or gray tile. The output below was captured with `--plain`, which swaps colors for symbols: `[E]` right spot, `(E)` wrong spot, lowercase not in the word.

```text
$ guesswork play --plain
─────────────── guesswork · solved in 4 ────────────────

                   s   l   a   t  (E)
                  (R)  i   p  [E]  n
                  [C]  h  [E] [E] (R)
                  [C] [R] [E] [E] [K]
                   _   _   _   _   _
                   _   _   _   _   _

              Q  W [E][R] ·  Y  U  ·  O  ·
               ·  ·  D  F  G  ·  J [K] ·
                  Z  X [C] V  B  ·  M

   [A] right spot   (A) wrong spot    a  not in word

✔ Solid! You found CREEK in 4/6.
╭──── Share ────╮
│ guesswork 4/6 │
│ ⬛⬛⬛⬛🟨    │
│ 🟨⬛⬛🟩⬛    │
│ 🟩⬛🟩🟩🟨    │
│ 🟩🟩🟩🟩🟩    │
╰───────────────╯
Played 1 · Won 100% · Streak 1 · Best 1
```

## Features

- Correct scoring for repeated letters: exact matches are counted first, and a letter is never marked more times than it appears in the hidden word
- On-screen keyboard that shows the best result found so far for every letter
- **Hard mode** (`--hard`): every hint you have revealed must be used in later guesses
- **Daily puzzle** (`--daily`): the same word for everyone on a given day, playable once per day, with a numbered share line
- **Statistics** saved between games: win rate, current and best streak, and a guess distribution chart
- Emoji result grid at the end of each game, ready to paste into a chat
- Words of 3 to 12 letters (`--length`) and 1 to 12 attempts (`--attempts`); the built-in list covers 4, 5 and 6 letters
- Bring your own word list with `--words`, and accept only listed words with `--strict`
- Reproducible games with `--seed`, practice games with `--no-stats`
- Accessible plain mode that marks letters with symbols, turned on automatically when `NO_COLOR` is set
- Clear messages for invalid guesses, missing word lists and damaged statistics files

## Installation

Requires Python 3.10 or newer.

```bash
git clone https://github.com/LucasCarreiro/guesswork.git
cd guesswork
python -m venv .venv
source .venv/bin/activate
pip install .
```

On Windows, activate the environment with `.venv\Scripts\activate`.

## Usage

Start a game with `guesswork` (or `guesswork play`), type a guess and press Enter. Press Ctrl+C or Ctrl+D to give up and reveal the word.

```bash
guesswork                       # a random five-letter word
guesswork play --hard           # hints must be reused
guesswork play --daily          # today's puzzle
guesswork play --length 6       # six-letter words
guesswork play --attempts 4     # only four guesses
guesswork play --seed 42        # the same word every time
guesswork play --words animals.txt --strict
```

Invalid guesses do not cost an attempt; the board is redrawn with a short explanation instead, for example `Your guess needs 5 letters, not 6.` or `Hard mode: letter 3 must be A.`

### Options for `guesswork play`

| Option | What it does |
| --- | --- |
| `-l, --length N` | Number of letters in the word (3 to 12, default 5) |
| `-a, --attempts N` | How many guesses you get (1 to 12, default 6) |
| `--hard` | Every revealed hint must be used in later guesses |
| `--strict` | Only accept guesses that are in the word list |
| `-d, --daily` | Play today's puzzle, once per day and word length |
| `--seed N` | Pick the word with a fixed random seed |
| `-w, --words PATH` | Use your own word list |
| `--plain` | Mark letters with symbols instead of colors |
| `--no-stats` | Practice without recording statistics |

### Statistics

```text
$ guesswork stats

  Played   Win %   Streak   Best streak
 ───────────────────────────────────────
    1      100%      1           1

Guess distribution
1 0
2 0
3 0
4 ████████████████████████████ 1
5 0
6 0
```

Reset them with `guesswork stats --reset` (add `--force` to skip the confirmation). Giving up after at least one guess counts as a loss, so quitting cannot protect a streak.

### Rules

`guesswork rules` explains the marks with a worked example:

```text
$ guesswork rules --plain
───────────────────────────── How to play ──────────────────────────────
Find the hidden word. After each guess, every letter is marked:

                           c  [L] [A]  s  (P)

           [A] right spot   (A) wrong spot    a  not in word

Here the hidden word is PLANT: L and A are in the right spot, P is in
the word but somewhere else, and C and S are not in it at all.

A letter is only marked as many times as it appears in the hidden word,
so guessing a letter twice can earn one hint and one miss.

Hard mode (--hard) makes you reuse every hint you have found. Press
Ctrl+C or Ctrl+D at the prompt to give up and see the word.
```

### Custom word lists

Any UTF-8 text file works. Words can be split across lines or separated by spaces; case does not matter. Entries with digits, punctuation or accented letters are skipped, and only words of the requested length are used.

```text
otter panda tiger
Zebra
camel
```

## Configuration

| Setting | How to change it |
| --- | --- |
| Statistics folder | Defaults to your OS app-data folder; override with `GUESSWORK_HOME` |
| Plain output | `--plain`, or set `NO_COLOR` to any value |

Statistics are stored as readable JSON in `stats.json`:

```json
{
  "played": 1,
  "wins": 1,
  "current_streak": 1,
  "max_streak": 1,
  "distribution": {
    "4": 1
  },
  "last_daily": {}
}
```

## Project structure

```text
src/guesswork/
├── cli.py        Typer commands, game loop and Rich output
├── game.py       Game state, guess validation and hard mode
├── scoring.py    Letter scoring with repeated-letter handling
├── words.py      Word list loading, random and daily word selection
├── stats.py      Statistics model and JSON persistence
├── render.py     Board, keyboard, legend and charts
└── data/words.txt  Built-in word list
tests/            pytest suite for every module and the CLI
```

## Running the tests

```bash
pip install -e ".[dev]"
pytest
```

## License

[MIT](LICENSE)
