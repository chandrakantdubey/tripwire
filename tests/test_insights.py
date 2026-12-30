import pytest

from tests.synthetic_db import MAP, TEAM, add_cast, make_db
from tripwire.catalog import Catalog
from tripwire.insights import matchup_brief
from tripwire.responses import load_rules

CATALOG = Catalog.load()
RULES = load_rules()


def hold(con, rnd, player):
    con.execute(
        "INSERT INTO weapon_state VALUES ('g1', ?, ?, '10', true, 1000, 1000)", [rnd, player]
    )


@pytest.fixture
def con():
    con = make_db(rounds=40)
    for rnd in range(1, 21):
        add_cast(con, rnd, 2, 8.0, x=8000, y=8000, half=20)
    for rnd in range(1, 6):
        add_cast(con, rnd, 1, 30.0, x=1000, y=1000, half=20)
    for rnd in range(1, 31):
        hold(con, rnd, "p1" if rnd <= 20 else "p2")
    return con


def brief(con, side="attacker"):
    return matchup_brief(con, CATALOG, RULES, TEAM, MAP, side)


def test_brief_snapshot_for_attacker_side(con):
    result = brief(con)
    utility = [c for c in result["cards"] if c["kind"] == "utility"]
    assert [c["sentence"] for c in utility] == [
        "On attacker on lotus, Alpha casts placeable utility from upper right 2 in 100% "
        "of rounds with a placeable agent (20 of 20 rounds)."
    ]
    card = utility[0]
    assert (card["n_rounds"], card["confidence"], card["role"]) == (20, "medium", "forward")
    assert card["response"]["rule"] == "placeable-attacker-forward"
    assert card["response"]["label"] == "Suggested response"
    assert card["response"]["triggered_by"]["rounds"] == 20


def test_operator_cards_use_fixed_templates(con):
    sentences = [c["sentence"] for c in brief(con)["cards"] if c["kind"] == "operator"]
    assert "Alpha bought an Operator in 75% of full-buy rounds (30 of 40 rounds)." in sentences
    assert (
        "cy (cypher) held the Operator in 67% of the rounds Alpha had one (20 of 30 rounds)."
        in sentences
    )


def test_every_card_carries_evidence_counts(con):
    for card in brief(con)["cards"]:
        assert card["n_rounds"] > 0 and card["n_matches"] >= 1 and card["n_events"] > 0
        assert card["confidence"] in {"medium", "high"}
        assert card["evidence"]["type"] in {"utility", "operator"}


def test_at_most_five_cards(con):
    assert len(brief(con)["cards"]) <= 5


def test_low_sample_team_gets_no_cards():
    con = make_db(rounds=6)
    add_cast(con, 1, 1, 5.0)
    assert brief(con)["cards"] == []


def test_responses_library_is_valid():
    assert len(RULES) >= 8
    assert all(r.suggestion and r.caveat for r in RULES)
