from pathlib import Path

import duckdb
import pytest

from tripwire.catalog import Catalog
from tripwire.insights import matchup_brief
from tripwire.responses import load_rules

pytestmark = pytest.mark.data
DB = Path("cache/tripwire.duckdb")


@pytest.fixture(scope="module")
def con():
    if not DB.exists():
        pytest.skip("run `python -m tripwire.etl load` first")
    return duckdb.connect(str(DB), read_only=True)


def test_at_least_eight_rules_trigger_from_loaded_data(con):
    catalog, rules = Catalog.load(), load_rules()
    fired = set()
    teams = con.execute("SELECT team_id FROM teams").fetchall()
    for (team_id,) in teams:
        maps = con.execute(
            "SELECT DISTINCT g.map FROM round_teams rt JOIN games g USING (game_id) "
            "WHERE rt.team_id = ?",
            [team_id],
        ).fetchall()
        for (map_name,) in maps:
            for side in ("attacker", "defender"):
                brief = matchup_brief(con, catalog, rules, team_id, map_name, side)
                fired |= {c["response"]["rule"] for c in brief["cards"] if c["response"]}
    assert len(fired) >= 8, sorted(fired)


def test_no_headline_card_has_low_confidence(con):
    catalog, rules = Catalog.load(), load_rules()
    team_id, map_name = con.execute(
        "SELECT rt.team_id, g.map FROM round_teams rt JOIN games g USING (game_id) "
        "GROUP BY 1, 2 ORDER BY count(*) DESC LIMIT 1"
    ).fetchone()
    for side in ("attacker", "defender"):
        cards = matchup_brief(con, catalog, rules, team_id, map_name, side)["cards"]
        assert all(c["confidence"] != "low" for c in cards)
