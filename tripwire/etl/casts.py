from bisect import bisect_right
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from statistics import median
from typing import Any

import orjson
import zstandard

from tripwire.catalog import Catalog
from tripwire.etl.parser import GameBuilder, RoundBuilder, parse_time

USABLE_QUALITIES = frozenset({"ok", "missing_after", "missing_before"})
LOW_RATE_INTERVAL_MS = 600


def read_supplement(path: Path) -> Iterator[dict[str, Any]]:
    with open(path, "rb") as raw, zstandard.ZstdDecompressor().stream_reader(raw) as reader:
        buffer = b""
        while chunk := reader.read(1 << 20):
            buffer += chunk
            *lines, buffer = buffer.split(b"\n")
            for line in lines:
                if line:
                    yield orjson.loads(line)
        if buffer.strip():
            yield orjson.loads(buffer)


def cast_position(record: dict[str, Any]) -> tuple[float, float] | None:
    quality = record.get("quality")
    if quality in USABLE_QUALITIES and record.get("interpolated"):
        pos = record["interpolated"]["position"]
    elif quality == "gap_exceeded":
        frames = [f for f in (record.get("frame_before"), record.get("frame_after")) if f]
        if not frames:
            return None
        pos = min(frames, key=lambda f: abs(f["offset_ms"]))["position"]
    else:
        return None
    return pos["x"], pos["y"]


def frame_interval_ms(record: dict[str, Any]) -> int | None:
    before, after = record.get("frame_before"), record.get("frame_after")
    if before and after:
        return after["offset_ms"] - before["offset_ms"]
    return None


class RoundIndex:
    def __init__(self, rounds: list[RoundBuilder]):
        self._rounds = sorted(
            (r for r in rounds if r.live_start and r.teams), key=lambda r: r.live_start
        )
        self._starts = [r.live_start for r in self._rounds]

    def find(self, at: datetime) -> RoundBuilder | None:
        i = bisect_right(self._starts, at) - 1
        if i < 0:
            return None
        rnd = self._rounds[i]
        if rnd.round_end is not None and at > rnd.round_end:
            return None
        return rnd


def build_casts(
    records: Iterator[dict[str, Any]],
    games: dict[str, GameBuilder],
    catalog: Catalog | None = None,
) -> tuple[list[dict[str, Any]], dict[str, bool]]:
    catalog = catalog or Catalog({})
    indexes = {gid: RoundIndex(list(g.rounds.values())) for gid, g in games.items()}
    intervals: dict[str, list[int]] = {gid: [] for gid in games}
    rows: list[dict[str, Any]] = []
    for record in records:
        game = games.get(record["game_id"])
        if game is None:
            continue
        interval = frame_interval_ms(record)
        if interval is not None and interval > 0:
            intervals[game.game_id].append(interval)
        position = cast_position(record)
        player = game.players.get(record["player_id"])
        if position is None or player is None or not record.get("ability"):
            continue
        at = parse_time(record["occurred_at"])
        rnd = indexes[game.game_id].find(at)
        if rnd is None:
            continue
        sides = {t["team_id"]: t["side"] for t in rnd.teams}
        side = sides.get(player["team_id"])
        if side is None:
            continue
        rows.append(
            {
                "game_id": game.game_id,
                "round_no": rnd.round_no,
                "player_id": record["player_id"],
                "team_id": player["team_id"],
                "side": side,
                "agent": player["agent"],
                "ability": record["ability"],
                "category": catalog.category(player["agent"], record["ability"]),
                "x": position[0],
                "y": position[1],
                "t_s": (at - rnd.live_start).total_seconds(),
                "quality": record["quality"],
            }
        )
    low_rate = {
        gid: bool(values) and median(values) > LOW_RATE_INTERVAL_MS
        for gid, values in intervals.items()
    }
    return rows, low_rate
