import pytest

from guesswork.game import Game, GameOver, InvalidGuess
from guesswork.scoring import Mark


def test_guess_is_normalized_and_scored():
    game = Game("crane")
    attempt = game.guess("  Slate ")
    assert attempt.word == "SLATE"
    assert attempt.marks == (Mark.MISS, Mark.MISS, Mark.HIT, Mark.MISS, Mark.HIT)
    assert game.turn == 2
    assert game.remaining == 5
    assert not game.over


def test_winning():
    game = Game("CRANE")
    game.guess("SLATE")
    game.guess("CRANE")
    assert game.won
    assert game.over
    assert not game.lost


def test_losing_after_last_attempt():
    game = Game("CRANE", max_attempts=2)
    game.guess("SLATE")
    game.guess("BRICK")
    assert game.lost
    assert game.over
    assert not game.won


def test_no_guesses_after_game_over():
    game = Game("CRANE", max_attempts=1)
    game.guess("CRANE")
    with pytest.raises(GameOver):
        game.guess("SLATE")


@pytest.mark.parametrize(
    ("raw", "message"),
    [
        ("", "Type a word"),
        ("   ", "Type a word"),
        ("cr4ne", "letters A to Z"),
        ("crème", "letters A to Z"),
        ("cran", "needs 5 letters, not 4"),
        ("cranes", "needs 5 letters, not 6"),
    ],
)
def test_invalid_guesses(raw, message):
    game = Game("CRANE")
    with pytest.raises(InvalidGuess, match=message):
        game.guess(raw)
    assert game.attempts == []


def test_repeated_guess_is_rejected():
    game = Game("CRANE")
    game.guess("slate")
    with pytest.raises(InvalidGuess, match="already tried SLATE"):
        game.guess("SLATE")


def test_strict_mode_uses_dictionary():
    game = Game("CRANE", dictionary=["crane", "slate"])
    with pytest.raises(InvalidGuess, match="QWERT is not in the word list"):
        game.guess("qwert")
    assert game.guess("slate").word == "SLATE"


def test_any_letters_allowed_without_dictionary():
    game = Game("CRANE")
    assert game.guess("QWERT").word == "QWERT"


def test_hard_mode_keeps_hits_in_place():
    game = Game("CRANE", hard=True)
    game.guess("SLATE")
    with pytest.raises(InvalidGuess, match="letter 3 must be A"):
        game.guess("BRICE")


def test_hard_mode_requires_present_letters():
    game = Game("CRANE", hard=True)
    game.guess("NOTES")
    with pytest.raises(InvalidGuess, match="must use N"):
        game.guess("PLACE")
    assert game.guess("CRANE").solved


def test_hard_mode_counts_repeated_hints():
    game = Game("LLAMA", hard=True)
    game.guess("HELLO")
    with pytest.raises(InvalidGuess, match="must use L 2 times"):
        game.guess("BLAST")
    game.guess("ALLOY")
    assert len(game.attempts) == 2


def test_normal_mode_ignores_hints():
    game = Game("CRANE")
    game.guess("SLATE")
    assert game.guess("BRICK").word == "BRICK"


def test_letter_states_follow_attempts():
    game = Game("CRANE")
    game.guess("NACRE")
    states = game.letter_states()
    assert states["E"] is Mark.HIT
    assert states["N"] is Mark.PRESENT


def test_share_text_for_win():
    game = Game("CRANE")
    game.guess("SLATE")
    game.guess("CRANE")
    assert game.share_text() == "guesswork 2/6\n⬛⬛🟩⬛🟩\n🟩🟩🟩🟩🟩"


def test_share_text_for_hard_loss():
    game = Game("CRANE", max_attempts=1, hard=True)
    game.guess("FOUND")
    assert game.share_text("guesswork #5") == "guesswork #5 X/1*\n⬛⬛⬛🟩⬛"


def test_works_with_other_lengths():
    game = Game("PLANET")
    with pytest.raises(InvalidGuess, match="needs 6 letters"):
        game.guess("PLANT")
    assert game.guess("planet").solved


@pytest.mark.parametrize(("answer", "attempts"), [("", 6), ("CR4NE", 6), ("CRANE", 0)])
def test_invalid_game_setup(answer, attempts):
    with pytest.raises(ValueError):
        Game(answer, max_attempts=attempts)
