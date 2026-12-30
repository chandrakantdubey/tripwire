import duckdb

from tripwire.insights import HEADLINE_CATEGORIES, PHRASES
from tripwire.metrics.stats import confidence, predictability

MIN_CASTS = 30
MIN_ROUNDS = 10
HABIT_TEMPLATE = (
    "On {side} on {map}, {team} {phrase} from {zone} in {pct}% of those casts "
    "({k} of {n} casts in {rounds} rounds)."
)


def self_scout(con: duckdb.DuckDBPyConnection, team_id: str, map_name: str) -> dict:
    zones = {
        z: label
        for z, label in con.execute(
            "SELECT zone, label FROM zones WHERE map = ? ORDER BY zone", [map_name]
        ).fetchall()
    }
    team_row = con.execute("SELECT name FROM teams WHERE team_id = ?", [team_id]).fetchone()
    team = team_row[0] if team_row else team_id
    habits = []
    for side in ("attacker", "defender"):
        for category in HEADLINE_CATEGORIES:
            rows = con.execute(
                "SELECT c.zone, count(*), count(DISTINCT (c.game_id, c.round_no)) "
                "FROM casts c JOIN games g USING (game_id) "
                "WHERE g.map = ? AND c.team_id = ? AND c.side = ? AND c.category = ? "
                "AND c.zone IS NOT NULL GROUP BY 1",
                [map_name, team_id, side, category],
            ).fetchall()
            casts = sum(r[1] for r in rows)
            rounds = con.execute(
                "SELECT count(DISTINCT (c.game_id, c.round_no)) FROM casts c "
                "JOIN games g USING (game_id) "
                "WHERE g.map = ? AND c.team_id = ? AND c.side = ? AND c.category = ?",
                [map_name, team_id, side, category],
            ).fetchone()[0]
            if casts < MIN_CASTS or rounds < MIN_ROUNDS:
                continue
            counts = {z: n for z, n, _ in rows}
            score = predictability([counts.get(z, 0) for z in zones])
            top_zone, top_n = max(counts.items(), key=lambda kv: (kv[1], -kv[0]))
            habits.append(
                {
                    "side": side,
                    "category": category,
                    "predictability": score,
                    "casts": casts,
                    "n_rounds": rounds,
                    "confidence": confidence(rounds),
                    "top_zone": top_zone,
                    "sentence": HABIT_TEMPLATE.format(
                        side=side,
                        map=map_name,
                        team=team,
                        phrase=PHRASES[category],
                        zone=zones[top_zone],
                        pct=round(top_n / casts * 100),
                        k=top_n,
                        n=casts,
                        rounds=rounds,
                    ),
                    "evidence": {
                        "type": "utility",
                        "team_id": team_id,
                        "map": map_name,
                        "category": category,
                        "side": side,
                        "zone": top_zone,
                    },
                }
            )
    habits.sort(key=lambda h: (-h["predictability"], h["side"], h["category"]))
    total_casts = sum(h["casts"] for h in habits)
    overall = (
        sum(h["predictability"] * h["casts"] for h in habits) / total_casts if total_casts else None
    )
    return {
        "team_id": team_id,
        "team": team,
        "map": map_name,
        "predictability": overall,
        "n_rounds": sum(h["n_rounds"] for h in habits),
        "n_events": total_casts,
        "habits": habits[:3],
        "all_habits": habits,
    }
