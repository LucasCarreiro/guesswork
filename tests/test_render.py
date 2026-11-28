import io

from rich.console import Console

from guesswork.game import Game
from guesswork.render import board, distribution_chart, keyboard, legend, stats_table
from guesswork.stats import Stats


def render(renderable, width=60):
    console = Console(width=width, record=True, color_system=None, file=io.StringIO())
    console.print(renderable)
    return console.export_text()


def lines(text):
    return [line.strip() for line in text.splitlines() if line.strip()]


def test_plain_board_marks_letters_with_symbols():
    game = Game("CRANE", max_attempts=3)
    game.guess("NACRE")
    assert lines(render(board(game, plain=True))) == [
        "(N) (A) (C) (R) [E]",
        "_   _   _   _   _",
        "_   _   _   _   _",
    ]


def test_plain_board_shows_misses_in_lowercase():
    game = Game("CRANE", max_attempts=1)
    game.guess("FOUND")
    assert lines(render(board(game, plain=True))) == ["f   o   u  [N]  d"]


def test_color_board_shows_letters():
    game = Game("CRANE", max_attempts=2)
    game.guess("SLATE")
    text = render(board(game))
    assert "S   L   A   T   E" in text
    assert "·" in text


def test_plain_keyboard_reflects_letter_states():
    game = Game("CRANE")
    game.guess("SLATE")
    rows = lines(render(keyboard(game.letter_states(), plain=True)))
    assert rows[0].startswith("Q  W [E]")
    assert rows[1].startswith("[A] ·  D")
    assert "Z  X  C  V  B  N  M" in rows[2]


def test_legend_lists_every_mark():
    text = render(legend(plain=True))
    assert "[A] right spot" in text
    assert "(A) wrong spot" in text
    assert "not in word" in text


def test_stats_table():
    stats = Stats()
    stats.record(True, 3)
    stats.record(False, 6)
    text = render(stats_table(stats))
    assert "Played" in text
    assert "50%" in text


def test_distribution_chart_scales_bars():
    stats = Stats(played=3, wins=3, distribution={2: 1, 4: 2})
    rows = lines(render(distribution_chart(stats, width=10)))
    assert rows[0] == "1 0"
    assert rows[1] == "2 █████ 1"
    assert rows[3] == "4 ██████████ 2"
    assert len(rows) == 6


def test_distribution_chart_grows_for_long_games():
    stats = Stats(played=1, wins=1, distribution={9: 1})
    assert len(lines(render(distribution_chart(stats)))) == 9
