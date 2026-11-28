import json
import re
import subprocess
import sys

import pytest

from guesswork import __version__
from guesswork.cli import app


def play(runner, args, guesses):
    return runner.invoke(app, ["play", *args], input="".join(f"{guess}\n" for guess in guesses))


def read_stats(home):
    return json.loads((home / "stats.json").read_text(encoding="utf-8"))


def revealed_word(output):
    match = re.search(r"The word was ([A-Z]+)\.", output)
    assert match, output
    return match.group(1)


def test_version(runner):
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert f"guesswork {__version__}" in result.output


def test_module_entry_point():
    completed = subprocess.run(
        [sys.executable, "-m", "guesswork", "--version"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0
    assert __version__ in completed.stdout


def test_help_lists_commands(runner):
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    for command in ("play", "stats", "rules"):
        assert command in result.output


def test_win_on_first_guess(runner, home, word_file):
    path = word_file("crane")
    result = play(runner, ["--words", str(path)], ["crane"])
    assert result.exit_code == 0, result.output
    assert "Unbelievable!" in result.output
    assert "You found CRANE in 1/6" in result.output
    assert "guesswork 1/6" in result.output
    assert "🟩🟩🟩🟩🟩" in result.output
    assert "Played 1 · Won 100% · Streak 1 · Best 1" in result.output
    stats = read_stats(home)
    assert stats["wins"] == 1
    assert stats["distribution"] == {"1": 1}


def test_board_shows_feedback_between_guesses(runner, home, word_file):
    path = word_file("crane")
    result = play(runner, ["--words", str(path)], ["slate", "crane"])
    assert result.exit_code == 0
    assert "s   l  [A]  t  [E]" in result.output
    assert "guess 2 of 6" in result.output
    assert "solved in 2" in result.output


def test_loss_reveals_word_and_breaks_streak(runner, home, word_file):
    path = word_file("crane")
    play(runner, ["--words", str(path)], ["crane"])
    result = play(runner, ["--words", str(path), "--attempts", "2"], ["slate", "brick"])
    assert result.exit_code == 0
    assert "Out of guesses" in result.output
    assert revealed_word(result.output) == "CRANE"
    assert "guesswork X/2" in result.output
    stats = read_stats(home)
    assert stats["played"] == 2
    assert stats["current_streak"] == 0
    assert stats["max_streak"] == 1


def test_invalid_guess_is_explained_and_does_not_count(runner, home, word_file):
    path = word_file("crane")
    result = play(runner, ["--words", str(path)], ["cr4ne", "cranes", "crane"])
    assert result.exit_code == 0
    assert "Use only the letters A to Z." in result.output
    assert "Your guess needs 5 letters, not 6." in result.output
    assert "in 1/6" in result.output


def test_strict_mode_rejects_unknown_words(runner, home, word_file):
    path = word_file("crane", "slate")
    result = play(runner, ["--words", str(path), "--strict", "--seed", "1"], ["qwert", "crane", "slate"])
    assert result.exit_code == 0
    assert "QWERT is not in the word list." in result.output


def test_hard_mode_enforces_hints(runner, home, word_file):
    path = word_file("crane")
    result = play(runner, ["--words", str(path), "--hard"], ["slate", "brick", "crane"])
    assert result.exit_code == 0
    assert "hard mode" in result.output
    assert "Hard mode: letter 3 must be A." in result.output
    assert "guesswork 2/6*" in result.output


def test_longer_words(runner, home, word_file):
    path = word_file("crane", "planet")
    result = play(runner, ["--words", str(path), "--length", "6"], ["planet"])
    assert result.exit_code == 0
    assert "You found PLANET" in result.output


def test_abandon_without_guesses_does_not_count(runner, home, word_file):
    path = word_file("crane")
    result = play(runner, ["--words", str(path)], [])
    assert result.exit_code == 0
    assert "Game abandoned" in result.output
    assert revealed_word(result.output) == "CRANE"
    assert not (home / "stats.json").exists()


def test_abandon_after_guessing_counts_as_loss(runner, home, word_file):
    path = word_file("crane")
    result = play(runner, ["--words", str(path)], ["slate"])
    assert result.exit_code == 0
    assert "Game abandoned" in result.output
    stats = read_stats(home)
    assert stats["played"] == 1
    assert stats["wins"] == 0


def test_seed_makes_word_reproducible(runner, home):
    first = play(runner, ["--seed", "2026", "--no-stats"], [])
    second = play(runner, ["--seed", "2026", "--no-stats"], [])
    assert revealed_word(first.output) == revealed_word(second.output)


def test_no_stats_leaves_no_file(runner, home, word_file):
    path = word_file("crane")
    result = play(runner, ["--words", str(path), "--no-stats"], ["crane"])
    assert result.exit_code == 0
    assert "Played" not in result.output
    assert not (home / "stats.json").exists()


def test_daily_can_only_be_played_once(runner, home, word_file):
    path = word_file("crane")
    first = play(runner, ["--words", str(path), "--daily"], ["crane"])
    assert first.exit_code == 0
    assert "guesswork daily #" in first.output
    assert re.search(r"guesswork #\d+ 1/6", first.output)
    second = play(runner, ["--words", str(path), "--daily"], ["crane"])
    assert second.exit_code == 0
    assert "already played today's puzzle" in second.output
    assert read_stats(home)["played"] == 1


def test_daily_and_seed_conflict(runner, home):
    result = play(runner, ["--daily", "--seed", "3"], [])
    assert result.exit_code == 1
    assert "cannot be used together" in result.output


def test_missing_word_list(runner, home, tmp_path):
    result = play(runner, ["--words", str(tmp_path / "missing.txt")], [])
    assert result.exit_code == 1
    assert "Word list not found" in result.output


def test_word_list_without_matching_length(runner, home, word_file):
    path = word_file("cat", "dog")
    result = play(runner, ["--words", str(path)], [])
    assert result.exit_code == 1
    assert "No 5-letter words found" in result.output


@pytest.mark.parametrize("args", [["--length", "2"], ["--attempts", "0"], ["--attempts", "13"]])
def test_out_of_range_options(runner, home, args):
    result = play(runner, args, [])
    assert result.exit_code == 2


def test_damaged_stats_file(runner, home, word_file):
    home.mkdir(parents=True)
    (home / "stats.json").write_text("{oops", encoding="utf-8")
    result = play(runner, ["--words", str(word_file("crane"))], ["crane"])
    assert result.exit_code == 1
    assert "damaged" in result.output


def test_running_without_command_starts_a_game(runner, home):
    result = runner.invoke(app, [], input="")
    assert result.exit_code == 0
    assert "guess 1 of 6" in result.output
    assert "Game abandoned" in result.output


def test_stats_before_any_game(runner, home):
    result = runner.invoke(app, ["stats"])
    assert result.exit_code == 0
    assert "No games yet" in result.output


def test_stats_after_games(runner, home, word_file):
    path = word_file("crane")
    play(runner, ["--words", str(path)], ["slate", "crane"])
    play(runner, ["--words", str(path)], ["crane"])
    result = runner.invoke(app, ["stats"])
    assert result.exit_code == 0
    assert "100%" in result.output
    assert "Guess distribution" in result.output
    assert re.search(r"1 █+ 1", result.output)
    assert re.search(r"2 █+ 1", result.output)


def test_stats_reset_asks_first(runner, home, word_file):
    play(runner, ["--words", str(word_file("crane"))], ["crane"])
    canceled = runner.invoke(app, ["stats", "--reset"], input="n\n")
    assert "Canceled." in canceled.output
    assert read_stats(home)["played"] == 1
    confirmed = runner.invoke(app, ["stats", "--reset", "--force"])
    assert confirmed.exit_code == 0
    assert read_stats(home)["played"] == 0


def test_rules(runner, home):
    result = runner.invoke(app, ["rules"])
    assert result.exit_code == 0
    assert " c  [L] [A]  s  (P)" in result.output
    assert "Hard mode" in result.output
