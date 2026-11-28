from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import typer

APP_NAME = "guesswork"
HOME_ENV_VAR = "GUESSWORK_HOME"


class StatsError(Exception):
    pass


def data_dir() -> Path:
    override = os.environ.get(HOME_ENV_VAR)
    return Path(override).expanduser() if override else Path(typer.get_app_dir(APP_NAME))


def default_stats_path() -> Path:
    return data_dir() / "stats.json"


def _count(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")
    return value


@dataclass
class Stats:
    played: int = 0
    wins: int = 0
    current_streak: int = 0
    max_streak: int = 0
    distribution: dict[int, int] = field(default_factory=dict)
    last_daily: dict[int, str] = field(default_factory=dict)

    @property
    def losses(self) -> int:
        return self.played - self.wins

    @property
    def win_rate(self) -> float:
        return self.wins / self.played if self.played else 0.0

    def record(self, won: bool, attempts: int) -> None:
        self.played += 1
        if won:
            if attempts < 1:
                raise ValueError("A win needs at least one attempt.")
            self.wins += 1
            self.current_streak += 1
            self.max_streak = max(self.max_streak, self.current_streak)
            self.distribution[attempts] = self.distribution.get(attempts, 0) + 1
        else:
            self.current_streak = 0

    def played_daily(self, length: int, day: date) -> bool:
        return self.last_daily.get(length) == day.isoformat()

    def mark_daily(self, length: int, day: date) -> None:
        self.last_daily[length] = day.isoformat()

    def to_dict(self) -> dict[str, Any]:
        return {
            "played": self.played,
            "wins": self.wins,
            "current_streak": self.current_streak,
            "max_streak": self.max_streak,
            "distribution": {str(key): self.distribution[key] for key in sorted(self.distribution)},
            "last_daily": {str(key): self.last_daily[key] for key in sorted(self.last_daily)},
        }

    @classmethod
    def from_dict(cls, raw: Any) -> Stats:
        if not isinstance(raw, dict):
            raise ValueError("stats must be a JSON object")
        distribution = raw.get("distribution", {})
        last_daily = raw.get("last_daily", {})
        if not isinstance(distribution, dict) or not isinstance(last_daily, dict):
            raise ValueError("distribution and last_daily must be JSON objects")
        stats = cls(
            played=_count(raw.get("played", 0), "played"),
            wins=_count(raw.get("wins", 0), "wins"),
            current_streak=_count(raw.get("current_streak", 0), "current_streak"),
            max_streak=_count(raw.get("max_streak", 0), "max_streak"),
            distribution={int(key): _count(value, "distribution") for key, value in distribution.items()},
            last_daily={int(key): date.fromisoformat(str(value)).isoformat() for key, value in last_daily.items()},
        )
        if stats.wins > stats.played:
            raise ValueError("wins cannot exceed games played")
        return stats


class StatsStore:
    def __init__(self, path: Path | str) -> None:
        self.path = Path(path).expanduser()

    def load(self) -> Stats:
        if not self.path.is_file():
            return Stats()
        try:
            content = self.path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise StatsError(f"Could not read stats file {self.path}.") from exc
        if not content.strip():
            return Stats()
        try:
            return Stats.from_dict(json.loads(content))
        except (ValueError, TypeError) as exc:
            raise StatsError(
                f"Stats file {self.path} is damaged. Fix or remove it, or play with --no-stats."
            ) from exc

    def save(self, stats: Stats) -> None:
        temporary = self.path.with_name(self.path.name + ".tmp")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary.write_text(json.dumps(stats.to_dict(), indent=2) + "\n", encoding="utf-8")
            temporary.replace(self.path)
        except OSError as exc:
            raise StatsError(f"Could not save stats to {self.path}: {exc.strerror}") from exc
