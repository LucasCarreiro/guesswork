import json
from datetime import date

import pytest

from guesswork.stats import Stats, StatsError, StatsStore, default_stats_path


def test_record_tracks_wins_streaks_and_distribution():
    stats = Stats()
    stats.record(True, 3)
    stats.record(True, 4)
    stats.record(False, 6)
    stats.record(True, 3)
    assert stats.played == 4
    assert stats.wins == 3
    assert stats.losses == 1
    assert stats.current_streak == 1
    assert stats.max_streak == 2
    assert stats.distribution == {3: 2, 4: 1}
    assert stats.win_rate == 0.75


def test_empty_stats_have_zero_win_rate():
    assert Stats().win_rate == 0.0


def test_win_needs_an_attempt():
    with pytest.raises(ValueError):
        Stats().record(True, 0)


def test_daily_tracking_is_per_length():
    stats = Stats()
    day = date(2026, 11, 28)
    stats.mark_daily(5, day)
    assert stats.played_daily(5, day)
    assert not stats.played_daily(6, day)
    assert not stats.played_daily(5, date(2026, 11, 29))


def test_missing_file_gives_empty_stats(tmp_path):
    assert StatsStore(tmp_path / "stats.json").load() == Stats()


def test_empty_file_gives_empty_stats(tmp_path):
    path = tmp_path / "stats.json"
    path.write_text("  \n", encoding="utf-8")
    assert StatsStore(path).load() == Stats()


def test_round_trip(tmp_path):
    store = StatsStore(tmp_path / "nested" / "stats.json")
    stats = Stats()
    stats.record(True, 2)
    stats.record(False, 6)
    stats.mark_daily(5, date(2026, 11, 28))
    store.save(stats)
    assert store.load() == stats
    raw = json.loads(store.path.read_text(encoding="utf-8"))
    assert raw["distribution"] == {"2": 1}
    assert raw["last_daily"] == {"5": "2026-11-28"}
    assert not store.path.with_name("stats.json.tmp").exists()


@pytest.mark.parametrize(
    "content",
    [
        "{not json",
        "[]",
        '{"played": -1}',
        '{"played": "three"}',
        '{"played": true}',
        '{"played": 1, "wins": 2}',
        '{"distribution": []}',
        '{"distribution": {"x": 1}}',
        '{"last_daily": {"5": "yesterday"}}',
    ],
)
def test_damaged_file_is_reported(tmp_path, content):
    path = tmp_path / "stats.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(StatsError, match="damaged"):
        StatsStore(path).load()


def test_default_path_honors_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("GUESSWORK_HOME", str(tmp_path))
    assert default_stats_path() == tmp_path / "stats.json"
