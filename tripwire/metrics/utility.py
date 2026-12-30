from dataclasses import dataclass

import duckdb

from tripwire.catalog import Catalog
from tripwire.metrics.stats import MIN_ROUNDS_TO_STATE, rate

HEAT_CELL_CM = 300
TIME_WINDOWS = ((0, 20), (20, 40), (40, None))
EVIDENCE_LIMIT = 500


@dataclass(frozen=True)
class UtilityFilter:
    team_id: str
    map: str
    category: str
    side: str | None = None
    agent: str | None = None
    t_from: float = 0.0
    t_to: float | None = None


def _agents_for(catalog: Catalog, category: str, agent: str | None) -> list[str]:
    agents = [a for a in catalog.agents() if category in catalog.categories(a)]
    return [agent] if agent in agents else [] if agent else agents


def _cast_where(f: UtilityFilter) -> tuple[str, list]:
    clauses = ["g.map = ?", "c.team_id = ?", "c.category = ?", "c.t_s >= ?"]
    params: list = [f.map, f.team_id, f.category, f.t_from]
    if f.t_to is not None:
        clauses.append("c.t_s < ?")
        params.append(f.t_to)
    if f.side:
        clauses.append("c.side = ?")
        params.append(f.side)
    if f.agent:
        clauses.append("c.agent = ?")
        params.append(f.agent)
    return " AND ".join(clauses), params


def possible_rounds(
    con: duckdb.DuckDBPyConnection, f: UtilityFilter, catalog: Catalog
) -> list[tuple[str, int]]:
    agents = _agents_for(catalog, f.category, f.agent)
    if not agents:
        return []
    marks = ", ".join("?" for _ in agents)
    side = "AND rt.side = ?" if f.side else ""
    sql = (
        "SELECT DISTINCT rt.game_id, rt.round_no FROM round_teams rt "
        "JOIN games g ON g.game_id = rt.game_id "
        "JOIN players p ON p.game_id = rt.game_id AND p.team_id = rt.team_id "
        f"WHERE g.map = ? AND rt.team_id = ? AND p.agent IN ({marks}) {side}"
    )
    params = [f.map, f.team_id, *agents, *([f.side] if f.side else [])]
    return con.execute(sql, params).fetchall()


def utility_usage(con: duckdb.DuckDBPyConnection, f: UtilityFilter, catalog: Catalog) -> dict:
    possible = possible_rounds(con, f, catalog)
    where, params = _cast_where(f)
    base = f"FROM casts c JOIN games g USING (game_id) WHERE {where}"
    by_zone = con.execute(
        f"SELECT c.zone, count(DISTINCT (c.game_id, c.round_no)), count(*) {base} GROUP BY 1",
        params,
    ).fetchall()
    labels = {
        r[0]: r[1:]
        for r in con.execute(
            "SELECT zone, label, cx, cy FROM zones WHERE map = ?", [f.map]
        ).fetchall()
    }
    total = len(possible)
    zones = []
    for zone, rounds, casts in by_zone:
        if zone is None or zone not in labels:
            continue
        label, cx, cy = labels[zone]
        zones.append(
            {
                "zone": zone,
                "label": label,
                "cx": cx,
                "cy": cy,
                "casts": casts,
                "usage": rate(rounds, total),
                "stated": rounds >= MIN_ROUNDS_TO_STATE,
            }
        )
    zones.sort(key=lambda z: (-z["usage"]["successes"], z["zone"]))
    heat = con.execute(
        f"SELECT floor(c.x / {HEAT_CELL_CM}) * {HEAT_CELL_CM}, floor(c.y / {HEAT_CELL_CM}) * "
        f"{HEAT_CELL_CM}, count(*) {base} GROUP BY 1, 2",
        params,
    ).fetchall()
    n_events = sum(z["casts"] for z in zones)
    n_matches = con.execute(f"SELECT count(DISTINCT g.series_id) {base}", params).fetchone()[0]
    return {
        "n_rounds": total,
        "n_matches": n_matches,
        "n_events": n_events,
        "zones": zones,
        "heat": [{"x": x, "y": y, "count": n} for x, y, n in heat],
        "cell_cm": HEAT_CELL_CM,
        "time_profile": time_profile(con, f),
        "precision": precision(con, f),
    }


def time_profile(con: duckdb.DuckDBPyConnection, f: UtilityFilter) -> list[dict]:
    where, params = _cast_where(UtilityFilter(**{**f.__dict__, "t_from": 0.0, "t_to": None}))
    rows = con.execute(
        f"SELECT c.t_s FROM casts c JOIN games g USING (game_id) WHERE {where}", params
    ).fetchall()
    times = [r[0] for r in rows]
    out = []
    for start, end in TIME_WINDOWS:
        count = sum(1 for t in times if t >= start and (end is None or t < end))
        out.append(
            {
                "from": start,
                "to": end,
                "count": count,
                "share": count / len(times) if times else None,
            }
        )
    return out


def precision(con: duckdb.DuckDBPyConnection, f: UtilityFilter) -> dict:
    rows = con.execute(
        "SELECT g.low_rate, count(DISTINCT g.game_id) FROM casts c JOIN games g USING (game_id) "
        "WHERE g.map = ? AND c.team_id = ? GROUP BY 1",
        [f.map, f.team_id],
    ).fetchall()
    counts = {bool(low): n for low, n in rows}
    low, high = counts.get(True, 0), counts.get(False, 0)
    label = "mixed" if low and high else "1 Hz" if low else "5 Hz" if high else "unknown"
    return {"label": label, "low_rate_games": low, "high_rate_games": high}


def utility_evidence(
    con: duckdb.DuckDBPyConnection, f: UtilityFilter, zone: int | None = None
) -> list[dict]:
    where, params = _cast_where(f)
    if zone is not None:
        where += " AND c.zone = ?"
        params = [*params, zone]
    rows = con.execute(
        "SELECT s.series_id, s.event, s.scheduled_start, c.game_id, c.round_no, min(c.t_s), "
        "any_value(c.side), count(*), any_value(r.winner_team_id = c.team_id) "
        "FROM casts c JOIN games g USING (game_id) JOIN series s ON s.series_id = g.series_id "
        "JOIN rounds r ON r.game_id = c.game_id AND r.round_no = c.round_no "
        f"WHERE {where} GROUP BY 1, 2, 3, 4, 5 ORDER BY 3, 5 LIMIT {EVIDENCE_LIMIT}",
        params,
    ).fetchall()
    return [
        {
            "series_id": sid,
            "event": event,
            "date": str(start)[:10],
            "game_id": game,
            "round": rnd,
            "time_in_round": first,
            "side": side,
            "casts": n,
            "result": "won" if won else "lost",
        }
        for sid, event, start, game, rnd, first, side, n, won in rows
    ]
