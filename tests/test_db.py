import orjson
import pytest
import zstandard

from tests.feedbuilder import one_game_feed, stamp, write_feed
from tripwire.etl.db import connect, write_series
from tripwire.etl.load import load_series
from tripwire.etl.parser import parse_series
from tripwire.etl.series_index import Series


@pytest.fixture
def loaded(tmp_path):
    feed = write_feed(tmp_path / "f.jsonl.zst", one_game_feed(rounds=2))
    series = Series("s1", "Event", "Swiss", "2025-01-01T00:00:00Z", ("A", "B"), feed, None)
    con = connect(":memory:")
    write_series(con, series, parse_series("s1", feed), {"g1": "12.11"})
    return con, series, feed


def scalar(con, sql):
    return con.execute(sql).fetchone()[0]


def test_rows_written(loaded):
    con, _, _ = loaded
    assert scalar(con, "SELECT count(*) FROM games") == 1
    assert scalar(con, "SELECT patch FROM games") == "12.11"
    assert scalar(con, "SELECT count(*) FROM rounds") == 2
    assert scalar(con, "SELECT count(*) FROM round_teams") == 4
    assert scalar(con, "SELECT count(*) FROM players") == 4
    assert scalar(con, "SELECT count(*) FROM weapon_state WHERE has_operator") == 1


def test_round_types_and_plant_time(loaded):
    con, _, _ = loaded
    assert scalar(con, "SELECT round_type FROM round_teams WHERE round_no = 1 LIMIT 1") == "pistol"
    assert scalar(con, "SELECT round_type FROM round_teams WHERE round_no = 2 LIMIT 1") == "full"
    assert scalar(con, "SELECT plant_time_s FROM rounds WHERE round_no = 1") == 30


def test_reload_is_idempotent(loaded):
    con, series, feed = loaded
    write_series(con, series, parse_series("s1", feed), {})
    assert scalar(con, "SELECT count(*) FROM games") == 1
    assert scalar(con, "SELECT count(*) FROM rounds") == 2
    assert scalar(con, "SELECT count(*) FROM weapon_state") == 8


def test_casts_with_category_are_written(tmp_path):
    feed = write_feed(tmp_path / "f.jsonl.zst", one_game_feed(rounds=2))
    record = {
        "game_id": "g1",
        "player_id": "a0",
        "ability": "trapwire",
        "occurred_at": stamp(42),
        "quality": "ok",
        "in_grid": True,
        "frame_before": {"offset_ms": -100, "position": {"x": 1, "y": 2, "z": 0}},
        "frame_after": {"offset_ms": 100, "position": {"x": 1, "y": 2, "z": 0}},
        "interpolated": {"position": {"x": 1.0, "y": 2.0, "z": 0}},
    }
    supplement = tmp_path / "s.jsonl.zst"
    supplement.write_bytes(zstandard.ZstdCompressor().compress(orjson.dumps(record) + b"\n"))
    series = Series("s1", "E", "S", "2025-01-01T00:00:00Z", ("A", "B"), feed, supplement)
    con = connect(":memory:")
    write_series(con, series, load_series(series))
    assert con.execute("SELECT category, agent, round_no, t_s FROM casts").fetchall() == [
        ("unclassified", "jett", 1, 12.0)
    ]
    assert con.execute("SELECT low_rate FROM games").fetchone()[0] is False
