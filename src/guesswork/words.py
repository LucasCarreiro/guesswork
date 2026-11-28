from __future__ import annotations

import random
import string
from collections.abc import Sequence
from datetime import date
from importlib import resources
from pathlib import Path

LETTERS = frozenset(string.ascii_uppercase)
DAILY_EPOCH = date(2026, 1, 1)


class WordListError(Exception):
    pass


def normalize(word: str) -> str:
    return word.strip().upper()


def is_playable(word: str, length: int) -> bool:
    return len(word) == length and set(word) <= LETTERS


def read_source(path: Path | str | None) -> str:
    if path is None:
        return resources.files("guesswork").joinpath("data").joinpath("words.txt").read_text(encoding="utf-8")
    source = Path(path).expanduser()
    try:
        return source.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise WordListError(f"Word list not found: {source}") from exc
    except IsADirectoryError as exc:
        raise WordListError(f"Word list {source} is a folder, not a file.") from exc
    except UnicodeDecodeError as exc:
        raise WordListError(f"Word list {source} is not a UTF-8 text file.") from exc
    except OSError as exc:
        raise WordListError(f"Could not read word list {source}: {exc.strerror}") from exc


def load_words(length: int = 5, path: Path | str | None = None) -> list[str]:
    candidates = (normalize(token) for token in read_source(path).split())
    words = sorted({word for word in candidates if is_playable(word, length)})
    if not words:
        origin = "the built-in word list" if path is None else str(path)
        raise WordListError(f"No {length}-letter words found in {origin}.")
    return words


def pick_word(words: Sequence[str], rng: random.Random | None = None) -> str:
    if not words:
        raise WordListError("Cannot pick a word from an empty list.")
    return (rng or random.Random()).choice(list(words))


def daily_number(day: date) -> int:
    return (day - DAILY_EPOCH).days + 1


def daily_word(words: Sequence[str], day: date) -> str:
    if not words:
        raise WordListError("Cannot pick a word from an empty list.")
    rotation = sorted(set(words))
    random.Random(f"guesswork-daily-{len(rotation[0])}").shuffle(rotation)
    return rotation[(day - DAILY_EPOCH).days % len(rotation)]
