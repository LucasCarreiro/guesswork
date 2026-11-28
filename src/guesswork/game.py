from __future__ import annotations

from collections import Counter
from collections.abc import Collection
from dataclasses import dataclass, field

from guesswork.scoring import Mark, letter_states, score
from guesswork.words import LETTERS, normalize


class InvalidGuess(ValueError):
    pass


class GameOver(RuntimeError):
    pass


@dataclass(frozen=True)
class Attempt:
    word: str
    marks: tuple[Mark, ...]

    @property
    def solved(self) -> bool:
        return all(mark is Mark.HIT for mark in self.marks)


@dataclass
class Game:
    answer: str
    max_attempts: int = 6
    hard: bool = False
    dictionary: Collection[str] | None = None
    attempts: list[Attempt] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.answer = normalize(self.answer)
        if not self.answer or not set(self.answer) <= LETTERS:
            raise ValueError("The answer must use only the letters A to Z.")
        if self.max_attempts < 1:
            raise ValueError("A game needs at least one attempt.")
        if self.dictionary is not None:
            self.dictionary = frozenset(normalize(word) for word in self.dictionary)

    @property
    def length(self) -> int:
        return len(self.answer)

    @property
    def won(self) -> bool:
        return bool(self.attempts) and self.attempts[-1].solved

    @property
    def lost(self) -> bool:
        return not self.won and len(self.attempts) >= self.max_attempts

    @property
    def over(self) -> bool:
        return self.won or self.lost

    @property
    def turn(self) -> int:
        return len(self.attempts) + 1

    @property
    def remaining(self) -> int:
        return self.max_attempts - len(self.attempts)

    def letter_states(self) -> dict[str, Mark]:
        return letter_states((attempt.word, attempt.marks) for attempt in self.attempts)

    def check(self, raw: str) -> str:
        if self.over:
            raise GameOver("This game is already over.")
        word = normalize(raw)
        if not word:
            raise InvalidGuess("Type a word first.")
        if not set(word) <= LETTERS:
            raise InvalidGuess("Use only the letters A to Z.")
        if len(word) != self.length:
            raise InvalidGuess(f"Your guess needs {self.length} letters, not {len(word)}.")
        if any(attempt.word == word for attempt in self.attempts):
            raise InvalidGuess(f"You already tried {word}.")
        if self.dictionary is not None and word not in self.dictionary:
            raise InvalidGuess(f"{word} is not in the word list.")
        if self.hard:
            self._enforce_hints(word)
        return word

    def _enforce_hints(self, word: str) -> None:
        available = Counter(word)
        for attempt in self.attempts:
            for position, (letter, mark) in enumerate(zip(attempt.word, attempt.marks), start=1):
                if mark is Mark.HIT and word[position - 1] != letter:
                    raise InvalidGuess(f"Hard mode: letter {position} must be {letter}.")
            required = Counter(
                letter for letter, mark in zip(attempt.word, attempt.marks) if mark is not Mark.MISS
            )
            for letter, count in sorted(required.items()):
                if available[letter] < count:
                    times = "" if count == 1 else f" {count} times"
                    raise InvalidGuess(f"Hard mode: your guess must use {letter}{times}.")

    def guess(self, raw: str) -> Attempt:
        word = self.check(raw)
        attempt = Attempt(word, score(word, self.answer))
        self.attempts.append(attempt)
        return attempt

    def share_text(self, title: str = "guesswork") -> str:
        result = str(len(self.attempts)) if self.won else "X"
        suffix = "*" if self.hard else ""
        rows = ["".join(mark.emoji for mark in attempt.marks) for attempt in self.attempts]
        return "\n".join([f"{title} {result}/{self.max_attempts}{suffix}", *rows])
