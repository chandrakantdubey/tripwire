from collections import defaultdict

import duckdb

from tripwire.metrics.zones import fit_zones

SPAWN_MIN_ROUNDS = 5


def _median(values: list[float]) -> float:
    ordered = sorted(values)
    mid = len(ordered) // 2
    return ordered[mid] if len(ordered) % 2 else (ordered[mid - 1] + ordered[mid]) / 2


def build_zones(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("DELETE FROM zones")
    con.execute("DELETE FROM spawns")
    maps = con.execute(
        "SELECT map, min(min_x), min(min_y), max(max_x), max(max_y) FROM games GROUP BY map"
    ).fetchall()
    for name, min_x, min_y, max_x, max_y in maps:
        points = con.execute(
            "SELECT c.x, c.y FROM casts c JOIN games g USING (game_id) WHERE g.map = ? "
            "UNION ALL "
            "SELECT e.attacker_x, e.attacker_y FROM engagements e JOIN games g USING (game_id) "
            "WHERE g.map = ? AND e.attacker_x IS NOT NULL",
            [name, name],
        ).fetchall()
        zones = fit_zones(points, (min_x, min_y, max_x, max_y))
        for z in zones:
            con.execute(
                "INSERT INTO zones VALUES (?, ?, ?, ?, ?, ?)",
                [name, z.zone, z.cx, z.cy, z.weight, z.label],
            )
        _assign(con, name)
        _build_spawns(con, name)


def _assign(con, map_name) -> None:
    for table, xcol, ycol, zcol in (
        ("casts", "x", "y", "zone"),
        ("engagements", "attacker_x", "attacker_y", "attacker_zone"),
    ):
        con.execute(
            f"UPDATE {table} SET {zcol} = a.zone FROM ("
            f"SELECT t.rowid AS rid, arg_min(z.zone, (t.{xcol} - z.cx) * (t.{xcol} - z.cx) "
            f"+ (t.{ycol} - z.cy) * (t.{ycol} - z.cy)) AS zone "
            f"FROM {table} t JOIN games g USING (game_id) JOIN zones z ON z.map = g.map "
            f"WHERE g.map = ? AND t.{xcol} IS NOT NULL GROUP BY t.rowid) a "
            f"WHERE {table}.rowid = a.rid",
            [map_name],
        )


def _build_spawns(con, map_name) -> None:
    by_side: dict[str, list[tuple[float, float]]] = defaultdict(list)
    rows = con.execute(
        "SELECT rt.side, w.start_x, w.start_y FROM weapon_state w "
        "JOIN round_teams rt ON rt.game_id = w.game_id AND rt.round_no = w.round_no "
        "AND rt.team_id = w.team_id JOIN games g ON g.game_id = w.game_id "
        "WHERE g.map = ? AND w.start_x IS NOT NULL",
        [map_name],
    ).fetchall()
    for side, x, y in rows:
        by_side[side].append((x, y))
    for side, points in by_side.items():
        if len(points) >= SPAWN_MIN_ROUNDS:
            con.execute(
                "INSERT INTO spawns VALUES (?, ?, ?, ?)",
                [map_name, side, _median([p[0] for p in points]), _median([p[1] for p in points])],
            )
