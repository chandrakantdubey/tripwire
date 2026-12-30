import pytest

from tests.synthetic_db import MAP, TEAM, add_cast, make_db
from tripwire.catalog import Catalog
from tripwire.metrics.utility import UtilityFilter, utility_evidence, utility_usage

CATALOG = Catalog.load()


@pytest.fixture
def con():
    con = make_db()
    for rnd in range(1, 9):
        add_cast(con, rnd, 1, 5.0 + rnd, x=1000, y=1000)
    for rnd in (2, 3):
        add_cast(con, rnd, 2, 45.0, x=8000, y=8000)
    add_cast(con, 1, 1, 12.0, x=1050, y=1050)
    add_cast(con, 4, 2, 30.0, ability="tailwind", category="mobility", agent="jett", player="p2")
    return con


def query(**kw):
    return UtilityFilter(team_id=TEAM, map=MAP, category="placeable", **kw)


def test_usage_matches_hand_computed_values(con):
    result = utility_usage(con, query(), CATALOG)
    assert result["n_rounds"] == 10
    by_zone = {z["zone"]: z for z in result["zones"]}
    assert by_zone[1]["usage"]["successes"] == 8
    assert by_zone[1]["usage"]["value"] == 0.8
    assert by_zone[1]["casts"] == 9
    assert by_zone[2]["usage"]["successes"] == 2
    assert by_zone[1]["stated"] and not by_zone[2]["stated"]
    assert [z["zone"] for z in result["zones"]] == [1, 2]
    assert result["n_events"] == 11
    assert result["n_matches"] == 1


def test_side_filter_narrows_denominator_and_numerator(con):
    result = utility_usage(con, query(side="attacker"), CATALOG)
    assert result["n_rounds"] == 5
    by_zone = {z["zone"]: z for z in result["zones"]}
    assert by_zone[1]["usage"]["successes"] == 5
    assert by_zone[2]["usage"]["successes"] == 2


def test_time_window_filters_casts(con):
    result = utility_usage(con, query(t_from=40.0), CATALOG)
    assert [z["zone"] for z in result["zones"]] == [2]
    assert result["n_rounds"] == 10


def test_time_profile_shares(con):
    profile = utility_usage(con, query(), CATALOG)["time_profile"]
    assert [w["count"] for w in profile] == [9, 0, 2]
    assert profile[0]["share"] == pytest.approx(9 / 11)


def test_category_without_present_agent_has_no_rounds(con):
    result = utility_usage(con, UtilityFilter(TEAM, MAP, "flash"), CATALOG)
    assert result["n_rounds"] == 0 and result["zones"] == []


def test_agent_filter(con):
    assert utility_usage(con, query(agent="jett"), CATALOG)["n_rounds"] == 0
    mobility = UtilityFilter(TEAM, MAP, "mobility", agent="jett")
    assert utility_usage(con, mobility, CATALOG)["n_rounds"] == 10


def test_evidence_counts_match_zone_numerator(con):
    rounds = utility_evidence(con, query(), zone=1)
    assert len(rounds) == 8
    assert {r["result"] for r in rounds} == {"won", "lost"}
    assert rounds[0]["date"] == "2025-03-01"
    assert sum(r["casts"] for r in rounds) == 9


def test_precision_label(con):
    assert utility_usage(con, query(), CATALOG)["precision"]["label"] == "5 Hz"


def test_heat_bins_sum_to_events(con):
    result = utility_usage(con, query(), CATALOG)
    assert sum(b["count"] for b in result["heat"]) == result["n_events"]
