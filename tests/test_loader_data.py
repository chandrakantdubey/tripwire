import csv

import pytest

from tripwire.config import data_dir
from tripwire.etl.casts import read_supplement
from tripwire.etl.parser import parse_series
from tripwire.etl.series_index import team_series

pytestmark = pytest.mark.data


@pytest.fixture(scope="module")
def expected():
    with open(data_dir() / "meta" / "games.csv", newline="", encoding="utf-8") as f:
        return {r["game_id"]: r for r in csv.DictReader(f) if r["title"] == "val"}


@pytest.fixture(scope="module")
def parsed():
    series = team_series("Cloud9") + team_series("Cloud9 GC")
    return [parse_series(s.series_id, s.feed) for s in series]


def test_games_match_meta(parsed, expected):
    mismatches = []
    for series in parsed:
        found = {g.game_id for g in series.games}
        wanted = {
            gid
            for gid, r in expected.items()
            if r["series_id"] == series.series_id and r["session_valid"] == "True"
        }
        if found != wanted:
            mismatches.append((series.series_id, sorted(found ^ wanted)))
    assert mismatches == []


def test_scores_and_maps_match_meta(parsed, expected):
    bad = []
    for series in parsed:
        for game in series.games:
            row = expected[game.game_id]
            scores = {
                row["team1_id"]: int(row["team1_score"]),
                row["team2_id"]: int(row["team2_score"]),
            }
            if game.scores != scores or game.map != row["map"]:
                bad.append(game.game_id)
    assert bad == []


def test_round_count_equals_total_score(parsed):
    bad = [
        (g.game_id, len(g.rounds), sum(g.scores.values()))
        for series in parsed
        for g in series.games
        if len([r for r in g.rounds.values() if r.live_start and r.winner_team_id])
        != sum(g.scores.values())
    ]
    assert bad == []


def test_supplement_counts_match_feed_ability_events(parsed):
    series_by_id = {s.series_id: s for s in team_series("Cloud9") + team_series("Cloud9 GC")}
    bad = []
    for series in parsed:
        in_grid: dict[str, int] = {}
        for rec in read_supplement(series_by_id[series.series_id].supplement):
            if rec["in_grid"] and rec["ability"] != "sky-smoke":
                in_grid[rec["game_id"]] = in_grid.get(rec["game_id"], 0) + 1
        for game in series.games:
            fed = sum(n for ability, n in game.ability_events.items() if ability != "sky-smoke")
            if in_grid.get(game.game_id, 0) != fed:
                bad.append((game.game_id, in_grid.get(game.game_id, 0), fed))
    assert bad == []
