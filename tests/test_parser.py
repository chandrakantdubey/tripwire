import pytest

from tests.feedbuilder import TEAM_A, envelope, event, one_game_feed, write_feed
from tripwire.etl.parser import parse_series


def parse(tmp_path, envelopes):
    return parse_series("s", write_feed(tmp_path / "f.jsonl.zst", envelopes))


def test_parses_game_rounds_and_scores(tmp_path):
    parsed = parse(tmp_path, one_game_feed(rounds=2))
    (game,) = parsed.games
    assert game.map == "lotus"
    assert game.scores == {"10": 2, "20": 0}
    assert game.winner_team_id == TEAM_A
    assert sorted(game.rounds) == [1, 2]
    first = game.rounds[1]
    assert first.winner_team_id == TEAM_A
    assert (first.plant_at - first.live_start).total_seconds() == 30
    assert {t["team_id"]: t["side"] for t in first.teams} == {"10": "attacker", "20": "defender"}


def test_operator_holder_comes_from_live_start_inventory(tmp_path):
    (game,) = parse(tmp_path, one_game_feed(rounds=2)).games
    first = {h["player_id"]: h["has_operator"] for h in game.rounds[1].holders}
    second = {h["player_id"]: h["has_operator"] for h in game.rounds[2].holders}
    assert first["a0"] and not first["a1"]
    assert not any(second.values())


def test_players_record_agent_and_team(tmp_path):
    (game,) = parse(tmp_path, one_game_feed()).games
    assert game.players["a0"] == {"name": "pa0", "team_id": "10", "agent": "jett"}


def test_rolled_back_game_is_dropped(tmp_path):
    envs = one_game_feed("g1")
    rollback = envelope(500, 5000, [event("series-!started-game", "s", "g1")])
    envs.insert(-1, rollback)
    assert parse(tmp_path, envs).games == []


def test_invalid_series_is_skipped(tmp_path):
    assert parse(tmp_path, one_game_feed(valid=False)).games == []


def test_unfinished_game_is_skipped(tmp_path):
    envs = one_game_feed()
    del envs[-2]
    assert parse(tmp_path, envs).games == []


@pytest.mark.parametrize("rounds", [1, 3])
def test_round_count_matches_score(tmp_path, rounds):
    (game,) = parse(tmp_path, one_game_feed(rounds=rounds)).games
    assert len(game.rounds) == sum(game.scores.values())
