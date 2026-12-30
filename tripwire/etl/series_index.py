import csv
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from tripwire.config import data_dir


@dataclass(frozen=True)
class Series:
    series_id: str
    event: str
    stage: str
    scheduled_start: str
    teams: tuple[str, ...]
    feed: Path
    supplement: Path | None


def read_series(root: Path | None = None) -> Iterator[Series]:
    root = root or data_dir()
    with open(root / "val" / "series.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            supplement = row["ability_supplement"]
            yield Series(
                series_id=row["series_id"],
                event=row["event"],
                stage=row["stage"],
                scheduled_start=row["scheduled_start"],
                teams=tuple(t.strip() for t in row["teams"].split(" vs ")),
                feed=root / row["file"],
                supplement=root / supplement if supplement else None,
            )


def team_series(team: str, root: Path | None = None) -> list[Series]:
    return [s for s in read_series(root) if team in s.teams]
