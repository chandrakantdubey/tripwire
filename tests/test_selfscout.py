import pytest

from tests.synthetic_db import MAP, TEAM, add_cast, make_db
from tripwire.selfscout import self_scout


@pytest.fixture
def con():
    con = make_db(rounds=40)
    for rnd in range(1, 21):
        for k in range(2):
            add_cast(con, rnd, 2, 8.0 + k, x=8000, y=8000, half=20)
    for rnd in range(21, 41):
        add_cast(con, rnd, 1 if rnd % 2 else 2, 8.0, half=20)
        add_cast(con, rnd, 2 if rnd % 2 else 1, 9.0, half=20)
    return con


def test_predictability_by_hand(con):
    result = self_scout(con, TEAM, MAP)
    by_side = {h["side"]: h for h in result["all_habits"]}
    assert by_side["attacker"]["predictability"] == pytest.approx(1.0)
    assert by_side["defender"]["predictability"] == pytest.approx(0.0, abs=1e-9)
    assert by_side["attacker"]["top_zone"] == 2


def test_habits_are_ranked_and_capped_at_three(con):
    result = self_scout(con, TEAM, MAP)
    scores = [h["predictability"] for h in result["habits"]]
    assert scores == sorted(scores, reverse=True)
    assert len(result["habits"]) <= 3


def test_overall_score_is_cast_weighted(con):
    assert self_scout(con, TEAM, MAP)["predictability"] == pytest.approx(0.5)


def test_sentence_carries_counts(con):
    sentence = self_scout(con, TEAM, MAP)["habits"][0]["sentence"]
    assert "100% of those casts (40 of 40 casts in 20 rounds)" in sentence


def test_small_samples_are_excluded():
    con = make_db(rounds=10)
    add_cast(con, 1, 1, 5.0)
    assert self_scout(con, TEAM, MAP)["habits"] == []
    assert self_scout(con, TEAM, MAP)["predictability"] is None
