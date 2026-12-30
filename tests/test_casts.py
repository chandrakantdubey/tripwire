import pytest

from tests.feedbuilder import envelope, event, one_game_feed, stamp, write_feed
from tripwire.etl.casts import build_casts, cast_position
from tripwire.etl.db import connect, write_series
from tripwire.etl.parser import parse_series
from tripwire.etl.series_index import Series


def record(seconds, *, player="a0", ability="trapwire", quality="ok", game="g1", x=1.0, y=2.0):
    frame = {"offset_ms": 0, "position": {"x": x, "y": y, "z": 0}}
    return {
        "game_id": game,
        "player_id": player,
        "ability": ability,
        "occurred_at": stamp(seconds),
        "quality": quality,
        "frame_before": {**frame, "offset_ms": -100},
        "frame_after": {**frame, "offset_ms": 100},
        "interpolated": {"position": {"x": x, "y": y, "z": 0}},
    }


@pytest.fixture
def games(tmp_path):
    parsed = parse_series("s", write_feed(tmp_path / "f.jsonl.zst", one_game_feed(rounds=2)))
    return {g.game_id: g for g in parsed.games}


def test_cast_inside_round_gets_round_side_and_time(games):
    rows, _ = build_casts(iter([record(42)]), games)
    (row,) = rows
    assert (row["round_no"], row["side"], row["agent"], row["t_s"]) == (1, "attacker", "jett", 12)


def test_cast_before_live_start_is_dropped(games):
    rows, _ = build_casts(iter([record(15)]), games)
    assert rows == []


def test_cast_between_rounds_is_dropped(games):
    rows, _ = build_casts(iter([record(97)]), games)
    assert rows == []


def test_unknown_game_player_and_missing_ability_are_dropped(games):
    bad = [record(42, game="other"), record(42, player="zz"), record(42, ability=None)]
    rows, _ = build_casts(iter(bad), games)
    assert rows == []


def test_gap_exceeded_uses_nearest_frame():
    rec = record(0, quality="gap_exceeded")
    rec["frame_before"] = {"offset_ms": -900, "position": {"x": 9.0, "y": 9.0, "z": 0}}
    rec["frame_after"] = {"offset_ms": 40, "position": {"x": 5.0, "y": 6.0, "z": 0}}
    assert cast_position(rec) == (5.0, 6.0)


def test_missing_both_has_no_position():
    assert cast_position({"quality": "missing_both", "interpolated": None}) is None


def test_low_rate_flag_from_frame_spacing(games):
    sparse = record(42)
    sparse["frame_before"]["offset_ms"], sparse["frame_after"]["offset_ms"] = -500, 500
    _, low = build_casts(iter([sparse]), games)
    assert low == {"g1": True}
    _, low = build_casts(iter([record(42)]), games)
    assert low == {"g1": False}


def test_engagements_are_recorded_for_enemy_hits_in_live_rounds(tmp_path):
    def hit(kind, attacker_team, victim_team):
        ev = event(kind, "a0", "b0")
        ev["actor"]["state"] = {"teamId": attacker_team, "game": {"position": {"x": 1, "y": 2}}}
        ev["target"]["state"] = {"teamId": victim_team, "game": {"position": {"x": 3, "y": 4}}}
        ev["actor"]["stateDelta"] = {
            "game": {
                "damageDealtSources": [{"source": {"name": "operator"}}],
                "damageDealt": 150,
                "weaponKills": {"operator": 1},
            }
        }
        return ev

    envs = one_game_feed(rounds=1)
    extra = [
        envelope(900, 40, [hit("player-damaged-player", "10", "20")]),
        envelope(901, 41, [hit("player-killed-player", "10", "20")]),
        envelope(902, 42, [hit("player-damaged-player", "10", "10")]),
    ]
    pre_live = envelope(903, 5, [hit("player-damaged-player", "10", "20")])
    envs[5:5] = extra
    envs.insert(4, pre_live)
    feed = write_feed(tmp_path / "f.jsonl.zst", envs)
    (game,) = parse_series("s", feed).games
    assert [(e["kind"], e["weapon"]) for e in game.engagements] == [
        ("damage", "operator"),
        ("kill", "operator"),
    ]
    series = Series("s", "E", "S", "2025-01-01T00:00:00Z", ("A", "B"), feed, None)
    con = connect(":memory:")
    write_series(con, series, parse_series("s", feed))
    rows = con.execute("SELECT kind, t_s, damage, attacker_x, victim_y FROM engagements").fetchall()
    assert rows == [("damage", 10.0, 150, 1.0, 4.0), ("kill", 11.0, None, 1.0, 4.0)]
