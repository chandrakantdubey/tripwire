import duckdb

from tripwire.metrics.stats import confidence


def team_coverage(con: duckdb.DuckDBPyConnection, limit: int = 20) -> list[dict]:
    rows = con.execute(
        "SELECT t.team_id, t.name, count(DISTINCT g.series_id), count(*), "
        "count(*) FILTER (WHERE EXISTS (SELECT 1 FROM weapon_state w WHERE w.game_id = rt.game_id "
        "AND w.round_no = rt.round_no AND w.team_id = rt.team_id AND w.has_operator)) "
        "FROM round_teams rt JOIN teams t USING (team_id) JOIN games g USING (game_id) "
        "GROUP BY 1, 2 ORDER BY 4 DESC LIMIT ?",
        [limit],
    ).fetchall()
    out = []
    for team_id, name, series, rounds, operator_rounds in rows:
        casts = con.execute("SELECT count(*) FROM casts WHERE team_id = ?", [team_id]).fetchone()[0]
        out.append(
            {
                "team_id": team_id,
                "name": name,
                "series": series,
                "rounds": rounds,
                "operator_rounds": operator_rounds,
                "casts": casts,
                "confidence": confidence(rounds),
            }
        )
    return out


def map_coverage(con: duckdb.DuckDBPyConnection, limit: int = 10) -> list[dict]:
    rows = con.execute(
        "SELECT t.name, g.map, count(DISTINCT g.series_id), count(*) "
        "FROM round_teams rt JOIN teams t USING (team_id) JOIN games g USING (game_id) "
        "GROUP BY 1, 2 ORDER BY 4 DESC LIMIT ?",
        [limit],
    ).fetchall()
    return [{"team": n, "map": m, "series": s, "rounds": r} for n, m, s, r in rows]


def markdown(con: duckdb.DuckDBPyConnection) -> str:
    lines = [
        "| Team | Series | Rounds | Rounds with an Operator | Casts | Sample |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for r in team_coverage(con):
        lines.append(
            f"| {r['name']} | {r['series']} | {r['rounds']} | {r['operator_rounds']} | "
            f"{r['casts']} | {r['confidence']} |"
        )
    lines += ["", "| Team | Map | Series | Rounds |", "|---|---|---:|---:|"]
    for r in map_coverage(con):
        lines.append(f"| {r['team']} | {r['map']} | {r['series']} | {r['rounds']} |")
    return "\n".join(lines)
