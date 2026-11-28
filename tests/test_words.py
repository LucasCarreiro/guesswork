import random
from datetime import date, timedelta

import pytest

from guesswork.words import WordListError, daily_number, daily_word, load_words, pick_word


def test_builtin_list_has_clean_five_letter_words():
    words = load_words()
    assert len(words) > 300
    assert words == sorted(set(words))
    assert all(len(word) == 5 and word.isalpha() and word.isupper() for word in words)


@pytest.mark.parametrize("length", [4, 5, 6])
def test_builtin_list_supports_several_lengths(length):
    words = load_words(length)
    assert len(words) > 100
    assert {len(word) for word in words} == {length}


def test_custom_list_is_cleaned(word_file):
    path = word_file("crane", "Slate  plant", "CRANE", "it's", "naïve", "abcdef", "brick!")
    assert load_words(5, path) == ["CRANE", "PLANT", "SLATE"]


def test_custom_list_respects_length(word_file):
    path = word_file("cat", "dog", "crane")
    assert load_words(3, path) == ["CAT", "DOG"]


def test_missing_file(tmp_path):
    with pytest.raises(WordListError, match="not found"):
        load_words(5, tmp_path / "nope.txt")


def test_folder_instead_of_file(tmp_path):
    with pytest.raises(WordListError, match="folder"):
        load_words(5, tmp_path)


def test_binary_file(tmp_path):
    path = tmp_path / "words.bin"
    path.write_bytes(b"\xff\xfe\x00\x81")
    with pytest.raises(WordListError, match="UTF-8"):
        load_words(5, path)


def test_no_words_of_requested_length(word_file):
    path = word_file("cat", "dog")
    with pytest.raises(WordListError, match="No 5-letter words"):
        load_words(5, path)


def test_builtin_list_without_requested_length():
    with pytest.raises(WordListError, match="built-in word list"):
        load_words(12)


def test_pick_word_is_reproducible_with_seed():
    words = load_words()
    first = pick_word(words, random.Random(42))
    second = pick_word(words, random.Random(42))
    assert first == second
    assert first in words


def test_pick_word_from_empty_list():
    with pytest.raises(WordListError):
        pick_word([])


def test_daily_number_starts_at_one():
    assert daily_number(date(2026, 1, 1)) == 1
    assert daily_number(date(2026, 1, 31)) == 31


def test_daily_word_is_stable_for_a_day():
    words = load_words()
    day = date(2026, 11, 28)
    assert daily_word(words, day) == daily_word(list(reversed(words)), day)


def test_daily_word_cycles_through_every_word_before_repeating():
    words = ["ALPHA", "BRAVO", "DELTA", "ECHOS", "TANGO"]
    start = date(2026, 3, 1)
    picks = [daily_word(words, start + timedelta(days=offset)) for offset in range(len(words))]
    assert sorted(picks) == words
    assert daily_word(words, start + timedelta(days=len(words))) == picks[0]
