from tests.synthetic_db import MAP, add_cast, make_db
from tripwire.metrics.zone_build import build_zones


def test_build_zones_assigns_casts_engagements_and_spawns():
    con = make_db(rounds=10)
    con.execute("DELETE FROM zones")
    con.execute("DELETE FROM spawns")
    for rnd in range(1, 9):
        add_cast(con, rnd, None, 5.0, x=1000, y=1000)
        add_cast(con, rnd, None, 6.0, x=8000, y=8000)
    con.execute(
        "INSERT INTO engagements VALUES ('g1', 1, 12.0, 'kill', 'p1', 'q1', 'operator', NULL, "
        "8100, 8100, 0, 0, NULL)"
    )
    for rnd in range(1, 9):
        con.execute(
            "INSERT INTO weapon_state VALUES ('g1', ?, 'p1', '10', false, 1000, 1000)", [rnd]
        )
    build_zones(con)
    zones = con.execute(
        "SELECT zone, cx, cy FROM zones WHERE map = ? ORDER BY zone", [MAP]
    ).fetchall()
    assert len(zones) == 2
    assigned = dict(con.execute("SELECT round(x), zone FROM casts GROUP BY 1, 2").fetchall())
    assert assigned[1000.0] != assigned[8000.0]
    assert con.execute("SELECT count(*) FROM casts WHERE zone IS NULL").fetchone()[0] == 0
    assert con.execute("SELECT attacker_zone FROM engagements").fetchone()[0] == assigned[8000.0]
    spawn = con.execute("SELECT side, x, y FROM spawns").fetchall()
    assert spawn == [("attacker", 1000.0, 1000.0)] or spawn == [("defender", 1000.0, 1000.0)]


def test_rebuild_is_repeatable():
    con = make_db(rounds=10)
    for rnd in range(1, 6):
        add_cast(con, rnd, None, 5.0, x=2000, y=2000)
    build_zones(con)
    first = con.execute("SELECT * FROM zones").fetchall()
    build_zones(con)
    assert con.execute("SELECT * FROM zones").fetchall() == first
