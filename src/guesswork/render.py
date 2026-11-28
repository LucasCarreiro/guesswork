from __future__ import annotations

from collections.abc import Iterable, Mapping

from rich import box
from rich.align import Align
from rich.console import Group
from rich.table import Table
from rich.text import Text

from guesswork.game import Game
from guesswork.scoring import Mark
from guesswork.stats import Stats

KEYBOARD_ROWS = ("QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM")

TILE_STYLES = {
    Mark.HIT: "bold white on green4",
    Mark.PRESENT: "bold black on yellow3",
    Mark.MISS: "bold white on grey35",
}
EMPTY_TILE_STYLE = "grey50 on grey15"
KEY_STYLES = {
    Mark.HIT: "bold white on green4",
    Mark.PRESENT: "bold black on yellow3",
    Mark.MISS: "grey35",
}
UNUSED_KEY_STYLE = "bold"
LEGEND = (
    (Mark.HIT, "right spot"),
    (Mark.PRESENT, "wrong spot"),
    (Mark.MISS, "not in word"),
)


def tile(letter: str, mark: Mark, plain: bool = False) -> Text:
    if not plain:
        return Text(f" {letter} ", style=TILE_STYLES[mark])
    if mark is Mark.HIT:
        return Text(f"[{letter}]")
    if mark is Mark.PRESENT:
        return Text(f"({letter})")
    return Text(f" {letter.lower()} ")


def empty_tile(plain: bool = False) -> Text:
    return Text(" _ ") if plain else Text(" · ", style=EMPTY_TILE_STYLE)


def row(word: str, marks: Iterable[Mark], plain: bool = False) -> Text:
    return Text(" ").join(tile(letter, mark, plain) for letter, mark in zip(word, marks))


def blank_row(length: int, plain: bool = False) -> Text:
    return Text(" ").join(empty_tile(plain) for _ in range(length))


def board(game: Game, plain: bool = False) -> Group:
    lines = [row(attempt.word, attempt.marks, plain) for attempt in game.attempts]
    lines.extend(blank_row(game.length, plain) for _ in range(game.remaining))
    return Group(*(Align.center(line) for line in lines))


def key(letter: str, mark: Mark | None, plain: bool = False) -> Text:
    if not plain:
        style = UNUSED_KEY_STYLE if mark is None else KEY_STYLES[mark]
        return Text(f" {letter} ", style=style)
    if mark is None:
        return Text(f" {letter} ")
    if mark is Mark.MISS:
        return Text(" · ")
    return tile(letter, mark, plain=True)


def keyboard(states: Mapping[str, Mark], plain: bool = False) -> Group:
    rows = (Text("").join(key(letter, states.get(letter), plain) for letter in keys) for keys in KEYBOARD_ROWS)
    return Group(*(Align.center(line) for line in rows))


def legend(plain: bool = False) -> Text:
    text = Text()
    for index, (mark, label) in enumerate(LEGEND):
        if index:
            text.append("   ")
        text.append_text(tile("A", mark, plain))
        text.append(f" {label}", style="dim")
    return text


def stats_table(stats: Stats) -> Table:
    table = Table(box=box.SIMPLE_HEAD, header_style="bold cyan")
    for header in ("Played", "Win %", "Streak", "Best streak"):
        table.add_column(header, justify="center")
    table.add_row(
        str(stats.played),
        f"{stats.win_rate:.0%}",
        str(stats.current_streak),
        str(stats.max_streak),
    )
    return table


def distribution_chart(stats: Stats, highlight: int | None = None, width: int = 28) -> Table:
    longest = max([6, *stats.distribution])
    peak = max(stats.distribution.values(), default=0)
    chart = Table.grid(padding=(0, 1))
    chart.add_column(justify="right", style="bold")
    chart.add_column()
    for attempts in range(1, longest + 1):
        count = stats.distribution.get(attempts, 0)
        size = max(1, round(count / peak * width)) if count else 0
        style = "bold green" if attempts == highlight else "cyan"
        bar = Text("█" * size + (" " if size else ""), style=style)
        bar.append(str(count), style="bold" if attempts == highlight else "")
        chart.add_row(str(attempts), bar)
    return chart
