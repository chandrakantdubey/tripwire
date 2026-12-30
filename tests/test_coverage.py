from tests.synthetic_db import make_db
from tripwire.etl.coverage import map_coverage, markdown, team_coverage


def test_team_coverage_counts_rounds_and_operator_rounds():
    con = make_db(rounds=10)
    for rnd in (1, 2, 3):
        con.execute("INSERT INTO weapon_state VALUES ('g1', ?, 'p1', '10', true, 0, 0)", [rnd])
    rows = {r["name"]: r for r in team_coverage(con)}
    assert rows["Alpha"]["rounds"] == 10
    assert rows["Alpha"]["operator_rounds"] == 3
    assert rows["Alpha"]["confidence"] == "medium"
    assert rows["Beta"]["operator_rounds"] == 0


def test_map_coverage_and_markdown():
    con = make_db(rounds=10)
    assert map_coverage(con)[0]["rounds"] == 10
    text = markdown(con)
    assert "| Alpha | 1 | 10 | 0 | 0 | medium |" in text
    assert "| Alpha | lotus | 1 | 10 |" in text
