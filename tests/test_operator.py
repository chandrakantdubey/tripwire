import pytest

from tests.synthetic_db import TEAM, make_db
from tripwire.metrics.operator import aggression_index, operator_profile


def hold(con, rnd, player):
    con.execute(
        "INSERT INTO weapon_state VALUES ('g1', ?, ?, '10', true, 1000, 1000)", [rnd, player]
    )


def engage(con, rnd, player, t, x, y, weapon="operator"):
    con.execute(
        "INSERT INTO engagements VALUES ('g1', ?, ?, 'damage', ?, 'q1', ?, 100, ?, ?, 0, 0, NULL)",
        [rnd, t, player, weapon, x, y],
    )


@pytest.fixture
def con():
    con = make_db()
    for rnd, player in [(1, "p1"), (2, "p1"), (3, "p2"), (5, "p1"), (6, "p1"), (7, "p2")]:
        hold(con, rnd, player)
    engage(con, 1, "p1", 12.0, 1000, 1000)
    engage(con, 1, "p1", 30.0, 5000, 5000)
    engage(con, 2, "p1", 25.0, 5000, 5000)
    engage(con, 3, "p2", 50.0, 9000, 9000)
    engage(con, 5, "p1", 10.0, 5000, 5000, weapon="vandal")
    return con


def test_buy_rate_by_round_type(con):
    buy = operator_profile(con, TEAM)["buy_rate"]
    assert buy["full"]["successes"] == 6 and buy["full"]["total"] == 10
    assert buy["pistol"]["total"] == 0 and buy["pistol"]["value"] is None


def test_holder_shares(con):
    profile = operator_profile(con, TEAM)
    assert profile["n_rounds_with_operator"] == 6
    top = profile["holders_by_player"][0]
    assert (top["player_id"], top["rounds"]) == ("p1", 4)
    assert top["share"]["value"] == pytest.approx(4 / 6)
    assert {a["agent"]: a["rounds"] for a in profile["holders_by_agent"]} == {
        "cypher": 4,
        "jett": 2,
    }


def test_handoff_rate_counts_consecutive_operator_rounds(con):
    handoff = operator_profile(con, TEAM)["handoff"]
    assert (handoff["successes"], handoff["total"]) == (2, 4)
    assert handoff["rounds"] == [{"game_id": "g1", "round": 3}, {"game_id": "g1", "round": 7}]


def test_first_engagement_per_holder_round_uses_operator_only(con):
    engagements = operator_profile(con, TEAM)["engagements"]
    keyed = {(e["round"], e["player_id"]): e for e in engagements}
    assert set(keyed) == {(1, "p1"), (2, "p1"), (3, "p2")}
    assert keyed[(1, "p1")]["t_s"] == 12.0


def test_aggression_and_windows(con):
    profile = operator_profile(con, TEAM)
    by_round = {e["round"]: e["aggression"] for e in profile["engagements"]}
    assert by_round[1] == pytest.approx(0.0)
    assert by_round[2] == pytest.approx(0.5)
    assert by_round[3] == pytest.approx(1.0)
    assert [w["count"] for w in profile["windows"]] == [1, 1, 1]
    assert profile["windows"][1]["mean_aggression"] == pytest.approx(0.5)
    gauges = {g["player_id"]: g for g in profile["aggression_by_player"]}
    assert gauges["p1"]["mean_aggression"] == pytest.approx(0.25)


def test_side_filter(con):
    attackers = operator_profile(con, TEAM, side="attacker")
    assert attackers["n_rounds"] == 5
    assert attackers["n_rounds_with_operator"] == 4


@pytest.mark.parametrize(
    ("pos", "expected"), [((1000, 1000), 0.0), ((5000, 5000), 0.5), ((99999, 99999), 1.0)]
)
def test_aggression_index_is_normalised(pos, expected):
    assert aggression_index(pos, (1000, 1000), (9000, 9000)) == pytest.approx(expected, abs=0.01)


def test_aggression_index_without_span():
    assert aggression_index((1, 1), (5, 5), (5, 5)) is None
