"""A hand-made database. Team 10 plays 10 rounds on map "lotus" with a Cypher and a Jett."""

from tripwire.etl.db import connect

TEAM, OPPONENT, GAME, MAP = "10", "20", "g1", "lotus"


def make_db(rounds: int = 10, path: str = ":memory:"):
    con = connect(path)
    con.execute("INSERT INTO series VALUES ('s1', 'Event', 'Swiss', '2025-03-01')")
    con.execute("INSERT INTO teams VALUES ('10', 'Alpha'), ('20', 'Beta')")
    con.execute(
        "INSERT INTO games VALUES ('g1', 's1', 1, 'lotus', '12.1', 0, 0, 10000, 10000, "
        "'10', '20', 6, 4, '10', false)"
    )
    con.execute(
        "INSERT INTO zones VALUES ('lotus', 1, 1000, 1000, 10, 'lower left 1'), "
        "('lotus', 2, 8000, 8000, 10, 'upper right 2')"
    )
    con.execute(
        "INSERT INTO spawns VALUES ('lotus', 'attacker', 1000, 1000), "
        "('lotus', 'defender', 9000, 9000)"
    )
    con.execute(
        "INSERT INTO players VALUES ('g1', 'p1', 'cy', '10', 'cypher'), "
        "('g1', 'p2', 'jt', '10', 'jett'), ('g1', 'q1', 'xx', '20', 'sova')"
    )
    half = rounds // 2
    for n in range(1, rounds + 1):
        side = "attacker" if n <= half else "defender"
        other = "defender" if n <= half else "attacker"
        winner = "10" if n <= rounds * 0.6 else "20"
        con.execute(
            "INSERT INTO rounds VALUES ('g1', ?, 's1', NULL, '2025-03-01 10:00:00', NULL, ?, NULL)",
            [n, winner],
        )
        con.execute(
            "INSERT INTO round_teams VALUES ('g1', ?, '10', ?, 20000, 'full', ?), "
            "('g1', ?, '20', ?, 20000, 'full', ?)",
            [n, side, winner == "10", n, other, winner == "20"],
        )
    return con


def add_cast(
    con,
    rnd,
    zone,
    t_s,
    *,
    ability="trapwire",
    category="placeable",
    agent="cypher",
    player="p1",
    team="10",
    x=1000.0,
    y=1000.0,
    half=5,
):
    side = "attacker" if rnd <= half else "defender"
    con.execute(
        "INSERT INTO casts VALUES ('g1', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ok', ?)",
        [rnd, player, team, side, agent, ability, category, x, y, t_s, zone],
    )
