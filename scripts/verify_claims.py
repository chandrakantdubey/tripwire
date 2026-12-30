"""Recompute insight claims from the raw feeds with code that does not share the loader.

Usage: uv run python scripts/verify_claims.py [N]
Prints a markdown table. Needs the loaded database and the data repository.
"""

import sys
from collections import defaultdict
from math import hypot
from pathlib import Path

import duckdb

from tripwire.catalog import Catalog
from tripwire.etl.casts import read_supplement
from tripwire.etl.feed import iter_events
from tripwire.etl.series_index import read_series
from tripwire.insights import matchup_brief
from tripwire.responses import load_rules

DB = Path("cache/tripwire.duckdb")


def nearest_zone(zones, x, y):
    return min(zones, key=lambda z: hypot(z[1] - x, z[2] - y))[0]


def position(record):
    quality = record["quality"]
    if quality in ("ok", "missing_after", "missing_before") and record.get("interpolated"):
        p = record["interpolated"]["position"]
        return p["x"], p["y"]
    frames = [f for f in (record["frame_before"], record["frame_after"]) if f]
    if quality == "gap_exceeded" and frames:
        p = min(frames, key=lambda f: abs(f["offset_ms"]))["position"]
        return p["x"], p["y"]
    return None


def recompute(series, team_id, map_name, side, category, zone, zones, catalog):
    ability_agent = {a: g for g in catalog.agents() for a in catalog.abilities(g)}
    positions = {}
    if series.supplement:
        for rec in read_supplement(series.supplement):
            if rec["in_grid"] and rec["grid_event_id"]:
                positions[rec["grid_event_id"]] = position(rec)
    games, rolled = {}, set()
    game = rnd = None
    possible, hit = set(), set()
    for env, ev in iter_events(series.feed):
        kind = ev["type"]
        if kind == "series-started-game":
            game = ev["target"]["id"]
            games[game] = {"map": None, "live": {}, "agents": {}}
        elif kind == "series-!started-game":
            rolled.add(ev["target"]["id"])
        elif kind == "game-started-round":
            game = ev["actor"]["id"]
        elif kind == "round-started-freezetime":
            rnd = ev["actor"]["id"]
        elif game in games and kind == "round-ended-freezetime":
            state = next((g for g in ev["seriesState"]["games"] if g["id"] == game), None)
            if state is None:
                continue
            games[game]["map"] = state["map"]["name"]
            games[game]["live"][rnd] = env["occurredAt"]
            for t in state["teams"]:
                if t["id"] == team_id and t["side"] == side:
                    agents = {(p.get("character") or {}).get("id") for p in t["players"]}
                    if any(category in catalog.categories(a) for a in agents if a):
                        possible.add((game, rnd))
        elif game in games and kind == "player-used-ability":
            actor = ev["actor"]["state"]
            if actor.get("teamId") != team_id or actor.get("side") != side:
                continue
            ability = ev["target"]["id"]
            agent = ability_agent.get(ability)
            if agent is None or catalog.category(agent, ability) != category:
                continue
            pos = positions.get(ev["id"])
            if pos and rnd in games[game]["live"] and nearest_zone(zones, *pos) == zone:
                hit.add((game, rnd))
    keep = {g for g, v in games.items() if g not in rolled and v["map"] == map_name}
    return len({k for k in possible if k[0] in keep}), len({k for k in hit if k[0] in keep})


def main(limit: int) -> None:
    con = duckdb.connect(str(DB), read_only=True)
    catalog, rules = Catalog.load(), load_rules()
    index = {s.series_id: s for s in read_series()}
    cards = []
    for team_id, name in con.execute(
        "SELECT t.team_id, t.name FROM teams t JOIN round_teams r USING (team_id) "
        "GROUP BY 1, 2 ORDER BY count(*) DESC"
    ).fetchall():
        if name.startswith("Cloud9"):
            continue
        for (map_name,) in con.execute(
            "SELECT g.map FROM round_teams rt JOIN games g USING (game_id) WHERE team_id = ? "
            "GROUP BY 1 ORDER BY count(*) DESC LIMIT 1",
            [team_id],
        ).fetchall():
            for side in ("attacker", "defender"):
                brief = matchup_brief(con, catalog, rules, team_id, map_name, side)
                cards += [
                    (team_id, map_name, side, c) for c in brief["cards"] if c["kind"] == "utility"
                ]
        if len(cards) >= limit:
            break
    print("| Claim | Loaded database | Raw feed recount | Match |")
    print("|---|---|---|---|")
    for team_id, map_name, side, card in cards[:limit]:
        spec = card["evidence"]
        zones = con.execute("SELECT zone, cx, cy FROM zones WHERE map = ?", [map_name]).fetchall()
        series_ids = [
            r[0]
            for r in con.execute(
                "SELECT DISTINCT g.series_id FROM round_teams rt JOIN games g USING (game_id) "
                "WHERE rt.team_id = ? AND g.map = ?",
                [team_id, map_name],
            ).fetchall()
        ]
        totals = defaultdict(int)
        for sid in series_ids:
            n, k = recompute(
                index[sid], team_id, map_name, side, spec["category"], spec["zone"], zones, catalog
            )
            totals["n"] += n
            totals["k"] += k
        claimed = _parse(card["sentence"])
        found = (totals["k"], totals["n"])
        verdict = "yes" if found == claimed else "no"
        print(
            f"| {card['sentence']} | {claimed[0]} of {claimed[1]} | "
            f"{found[0]} of {found[1]} | {verdict} |"
        )


def _parse(sentence: str) -> tuple[int, int]:
    inner = sentence.rsplit("(", 1)[1].split(" rounds", 1)[0]
    k, n = inner.split(" of ")
    return int(k), int(n)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10)
