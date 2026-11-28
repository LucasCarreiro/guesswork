import pytest

from guesswork.scoring import Mark, letter_states, score

H, P, M = Mark.HIT, Mark.PRESENT, Mark.MISS


@pytest.mark.parametrize(
    ("guess", "answer", "expected"),
    [
        ("CRANE", "CRANE", (H, H, H, H, H)),
        ("FOUND", "CRANE", (M, M, M, H, M)),
        ("STARE", "NOISE", (P, M, M, M, H)),
        ("NACRE", "CRANE", (P, P, P, P, H)),
        ("BUMPY", "CRANE", (M, M, M, M, M)),
    ],
)
def test_basic_scoring(guess, answer, expected):
    assert score(guess, answer) == expected


def test_exact_match_wins_over_earlier_duplicate():
    assert score("EERIE", "CRANE") == (M, M, P, M, H)


def test_repeated_guess_letter_is_marked_once_per_occurrence_in_answer():
    assert score("BOBBY", "ABBEY") == (P, M, H, M, H)


def test_two_copies_in_answer_can_both_be_present():
    assert score("HELLO", "LLAMA") == (M, M, P, P, M)


def test_extra_copies_beyond_answer_count_are_misses():
    assert score("SASSY", "BASIS") == (P, H, H, M, M)


def test_length_mismatch_is_rejected():
    with pytest.raises(ValueError, match="5-letter answer"):
        score("CAT", "CRANE")


def test_letter_states_keep_best_mark():
    states = letter_states([("STARE", (P, M, M, M, H)), ("SNORE", (H, P, M, M, H))])
    assert states["S"] is Mark.HIT
    assert states["N"] is Mark.PRESENT
    assert states["T"] is Mark.MISS
    assert "Z" not in states


def test_letter_states_never_downgrade():
    states = letter_states([("ABBEY", (H, M, M, M, M)), ("BABES", (M, M, M, M, M))])
    assert states["A"] is Mark.HIT


def test_share_squares():
    assert [mark.emoji for mark in (H, P, M)] == ["🟩", "🟨", "⬛"]
