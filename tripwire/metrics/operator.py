from collections import defaultdict
from math import hypot

import duckdb

from tripwire.metrics.stats import rate

WINDOWS = ((0, 20), (20, 40), (40, None))
ROUND_TYPES = ("pistol", "eco", "force", "full")


def _scope(map_name: str | None, side: str | None) -> tuple[str, list]:
    clauses, params = [], []
    if map_name:
        clauses.append("g.map = ?")
        params.append(map_name)
    if side:
        clauses.append("rt.side = ?")
        params.append(side)
    return (" AND " + " AND ".join(clauses)) if clauses else "", params


def _round_table(con, team_id, map_name, side):
    scope, params = _scope(map_name, side)
    return con.execute(
        "SELECT rt.game_id, rt.round_no, rt.round_type, rt.side, g.map, g.series_id "
        "FROM round_teams rt JOIN games g USING (game_id) "
        f"WHERE rt.team_id = ?{scope} ORDER BY g.series_id, rt.game_id, rt.round_no",
        [team_id, *params],
    ).fetchall()


def _holders(con, team_id):
    rows = con.execute(
        "SELECT w.game_id, w.round_no, w.player_id, p.name, p.agent FROM weapon_state w "
        "JOIN players p ON p.game_id = w.game_id AND p.player_id = w.player_id "
        "WHERE w.team_id = ? AND w.has_operator",
        [team_id],
    ).fetchall()
    out = defaultdict(list)
    for game, rnd, pid, name, agent in rows:
        out[(game, rnd)].append({"player_id": pid, "name": name, "agent": agent})
    return out


def aggression_index(
    position: tuple[float, float], own_spawn: tuple[float, float], other_spawn: tuple[float, float]
) -> float | None:
    span = hypot(other_spawn[0] - own_spawn[0], other_spawn[1] - own_spawn[1])
    if span == 0:
        return None
    return min(1.0, max(0.0, hypot(position[0] - own_spawn[0], position[1] - own_spawn[1]) / span))


def _window(t: float) -> int:
    return next(i for i, (lo, hi) in enumerate(WINDOWS) if t >= lo and (hi is None or t < hi))


def operator_profile(
    con: duckdb.DuckDBPyConnection,
    team_id: str,
    map_name: str | None = None,
    side: str | None = None,
) -> dict:
    rounds = _round_table(con, team_id, map_name, side)
    holders = _holders(con, team_id)
    keys = [(r[0], r[1]) for r in rounds]
    with_op = [k for k in keys if k in holders]

    buy = {}
    for rtype in ROUND_TYPES:
        total = sum(1 for r in rounds if r[2] == rtype)
        bought = sum(1 for r in rounds if r[2] == rtype and (r[0], r[1]) in holders)
        buy[rtype] = rate(bought, total)

    by_player: dict[str, dict] = {}
    by_agent: dict[str, int] = defaultdict(int)
    for key in with_op:
        for h in holders[key]:
            entry = by_player.setdefault(
                h["player_id"],
                {"player_id": h["player_id"], "name": h["name"], "agent": h["agent"], "rounds": 0},
            )
            entry["rounds"] += 1
            by_agent[h["agent"]] += 1
    n_with = len(with_op)
    player_rows = sorted(
        ({**e, "share": rate(e["rounds"], n_with)} for e in by_player.values()),
        key=lambda e: (-e["rounds"], e["name"]),
    )
    agent_rows = sorted(
        ({"agent": a, "rounds": n, "share": rate(n, n_with)} for a, n in by_agent.items()),
        key=lambda e: (-e["rounds"], e["agent"]),
    )

    pairs = changed = 0
    known = set(keys)
    handoff_rounds = []
    for game, rnd in keys:
        nxt = (game, rnd + 1)
        if (game, rnd) in holders and nxt in holders and nxt in known:
            pairs += 1
            before = {h["player_id"] for h in holders[(game, rnd)]}
            after = {h["player_id"] for h in holders[nxt]}
            if before != after:
                changed += 1
                handoff_rounds.append({"game_id": game, "round": rnd + 1})
    engagements = _first_engagements(con, team_id, map_name, side)
    windows = []
    for i, (lo, hi) in enumerate(WINDOWS):
        items = [e for e in engagements if e["window"] == i]
        scored = [e["aggression"] for e in items if e["aggression"] is not None]
        windows.append(
            {
                "from": lo,
                "to": hi,
                "count": len(items),
                "mean_aggression": sum(scored) / len(scored) if scored else None,
            }
        )
    per_player: dict[str, list[float]] = defaultdict(list)
    for e in engagements:
        if e["aggression"] is not None:
            per_player[e["player_id"]].append(e["aggression"])
    gauges = [
        {"player_id": pid, "mean_aggression": sum(v) / len(v), "n_engagements": len(v)}
        for pid, v in sorted(per_player.items())
    ]
    series = {r[5] for r in rounds}
    return {
        "n_rounds": len(rounds),
        "n_rounds_with_operator": n_with,
        "n_matches": len(series),
        "n_events": len(engagements),
        "buy_rate": buy,
        "holders_by_player": player_rows,
        "holders_by_agent": agent_rows,
        "handoff": {**rate(changed, pairs), "rounds": handoff_rounds},
        "windows": windows,
        "aggression_by_player": gauges,
        "engagements": engagements,
    }


def _first_engagements(con, team_id, map_name, side) -> list[dict]:
    scope, params = _scope(map_name, side)
    rows = con.execute(
        "SELECT e.game_id, e.round_no, e.attacker_id, min(e.t_s), arg_min(e.attacker_x, e.t_s), "
        "arg_min(e.attacker_y, e.t_s), any_value(rt.side), g.map "
        "FROM engagements e JOIN round_teams rt ON rt.game_id = e.game_id "
        "AND rt.round_no = e.round_no AND rt.team_id = ? "
        "JOIN weapon_state w ON w.game_id = e.game_id AND w.round_no = e.round_no "
        "AND w.player_id = e.attacker_id AND w.has_operator AND w.team_id = rt.team_id "
        "JOIN games g ON g.game_id = e.game_id "
        f"WHERE e.weapon = 'operator' AND e.attacker_x IS NOT NULL{scope} "
        "GROUP BY e.game_id, e.round_no, e.attacker_id, g.map",
        [team_id, *params],
    ).fetchall()
    spawns = {
        (m, s): (x, y)
        for m, s, x, y in con.execute("SELECT map, side, x, y FROM spawns").fetchall()
    }
    out = []
    for game, rnd, pid, t, x, y, sd, mp in rows:
        other = "defender" if sd == "attacker" else "attacker"
        own, opp = spawns.get((mp, sd)), spawns.get((mp, other))
        out.append(
            {
                "game_id": game,
                "round": rnd,
                "player_id": pid,
                "t_s": t,
                "x": x,
                "y": y,
                "side": sd,
                "window": _window(t),
                "aggression": aggression_index((x, y), own, opp) if own and opp else None,
            }
        )
    return out


def operator_evidence(
    con: duckdb.DuckDBPyConnection,
    team_id: str,
    map_name: str | None = None,
    side: str | None = None,
    player_id: str | None = None,
    round_type: str | None = None,
    limit: int = 500,
) -> list[dict]:
    scope, params = _scope(map_name, side)
    extra = ""
    if player_id:
        extra += " AND w.player_id = ?"
        params.append(player_id)
    if round_type:
        extra += " AND rt.round_type = ?"
        params.append(round_type)
    rows = con.execute(
        "SELECT s.series_id, s.event, s.scheduled_start, rt.game_id, rt.round_no, rt.side, "
        "rt.round_type, string_agg(p.name, ', ' ORDER BY p.name), "
        "any_value(rt.won) "
        "FROM weapon_state w JOIN round_teams rt ON rt.game_id = w.game_id "
        "AND rt.round_no = w.round_no AND rt.team_id = w.team_id "
        "JOIN players p ON p.game_id = w.game_id AND p.player_id = w.player_id "
        "JOIN games g ON g.game_id = w.game_id JOIN series s ON s.series_id = g.series_id "
        f"WHERE w.has_operator AND w.team_id = ?{scope}{extra} "
        f"GROUP BY 1, 2, 3, 4, 5, 6, 7 ORDER BY 3, 5 LIMIT {int(limit)}",
        [team_id, *params],
    ).fetchall()
    return [
        {
            "series_id": sid,
            "event": event,
            "date": str(start)[:10],
            "game_id": game,
            "round": rnd,
            "side": sd,
            "round_type": rtype,
            "holder": holder,
            "result": "won" if won else "lost",
        }
        for sid, event, start, game, rnd, sd, rtype, holder, won in rows
    ]
