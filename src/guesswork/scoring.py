from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from enum import IntEnum


class Mark(IntEnum):
    MISS = 0
    PRESENT = 1
    HIT = 2

    @property
    def emoji(self) -> str:
        return SHARE_SQUARES[self]


SHARE_SQUARES = {
    Mark.MISS: "⬛",
    Mark.PRESENT: "🟨",
    Mark.HIT: "🟩",
}


def score(guess: str, answer: str) -> tuple[Mark, ...]:
    if len(guess) != len(answer):
        raise ValueError(f"Cannot compare a {len(guess)}-letter guess with a {len(answer)}-letter answer.")
    marks = [Mark.MISS] * len(answer)
    unmatched: Counter[str] = Counter()
    for index, (letter, target) in enumerate(zip(guess, answer)):
        if letter == target:
            marks[index] = Mark.HIT
        else:
            unmatched[target] += 1
    for index, letter in enumerate(guess):
        if marks[index] is Mark.MISS and unmatched[letter] > 0:
            marks[index] = Mark.PRESENT
            unmatched[letter] -= 1
    return tuple(marks)


def letter_states(rows: Iterable[tuple[str, Iterable[Mark]]]) -> dict[str, Mark]:
    states: dict[str, Mark] = {}
    for word, marks in rows:
        for letter, mark in zip(word, marks):
            if letter not in states or mark > states[letter]:
                states[letter] = mark
    return states
