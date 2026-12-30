import os
from collections import Counter
from pathlib import Path
from typing import Annotated

import duckdb
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware

from tripwire.catalog import CATEGORIES, Catalog
from tripwire.insights import HEADLINE_CATEGORIES, matchup_brief
from tripwire.metrics.operator import operator_evidence, operator_profile
from tripwire.metrics.utility import (
    HEAT_CELL_CM,
    UtilityFilter,
    utility_evidence,
    utility_usage,
)
from tripwire.responses import load_rules
from tripwire.selfscout import self_scout

DEFAULT_DB = Path("cache/tripwire.duckdb")
SIDES = ("attacker", "defender")
ATTRIBUTION = (
    "Match data provided by GRID. VALORANT and League of Legends are trademarks of "
    "Riot Games, Inc. Not endorsed by Riot Games."
)
OUTLINE_MIN_POINTS = 3


def create_app(db_path: Path | str | None = None) -> FastAPI:
    path = Path(db_path or os.environ.get("TRIPWIRE_DB", DEFAULT_DB))
    app = FastAPI(title="Tripwire", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_methods=["GET"],
        allow_headers=["*"],
    )
    app.state.con = duckdb.connect(str(path), read_only=True)
    app.state.catalog = Catalog.load()
    app.state.rules = load_rules()

    def db(request: Request):
        return request.app.state.con.cursor()

    Db = Annotated[duckdb.DuckDBPyConnection, Depends(db)]
    TeamId = Annotated[str, Query(min_length=1)]
    MapName = Annotated[str, Query(min_length=1)]
    Side = Annotated[str | None, Query(pattern="^(attacker|defender)$")]

    def known_team(con, team_id: str) -> None:
        if not con.execute("SELECT 1 FROM teams WHERE team_id = ?", [team_id]).fetchone():
            raise HTTPException(404, "unknown team")

    @app.get("/api/meta")
    def meta(con: Db, request: Request):
        counts = {
            t: con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
            for t in ("series", "games", "rounds", "casts", "engagements")
        }
        return {
            "attribution": ATTRIBUTION,
            "categories": sorted(CATEGORIES),
            "headline_categories": list(HEADLINE_CATEGORIES),
            "agents": request.app.state.catalog.agents(),
            "counts": counts,
            "n_rounds": counts["rounds"],
            "n_matches": counts["series"],
            "n_events": counts["casts"] + counts["engagements"],
        }

    @app.get("/api/teams")
    def teams(con: Db):
        rows = con.execute(
            "SELECT t.team_id, t.name, count(DISTINCT g.series_id), count(*) "
            "FROM teams t JOIN round_teams rt ON rt.team_id = t.team_id "
            "JOIN games g ON g.game_id = rt.game_id GROUP BY 1, 2 ORDER BY 3 DESC, 2"
        ).fetchall()
        items = [
            {
                "team_id": tid,
                "name": name,
                "n_matches": series,
                "n_rounds": rounds,
                "is_cloud9": name.startswith("Cloud9"),
            }
            for tid, name, series, rounds in rows
        ]
        return {
            "teams": items,
            "n_rounds": sum(i["n_rounds"] for i in items),
            "n_matches": con.execute("SELECT count(*) FROM series").fetchone()[0],
            "n_events": len(items),
        }

    @app.get("/api/maps")
    def maps(con: Db, team_id: TeamId):
        known_team(con, team_id)
        rows = con.execute(
            "SELECT g.map, count(DISTINCT g.series_id), count(*) FROM round_teams rt "
            "JOIN games g USING (game_id) WHERE rt.team_id = ? GROUP BY 1 ORDER BY 3 DESC",
            [team_id],
        ).fetchall()
        items = [{"map": m, "n_matches": s, "n_rounds": r} for m, s, r in rows]
        return {
            "maps": items,
            "n_rounds": sum(i["n_rounds"] for i in items),
            "n_matches": sum(i["n_matches"] for i in items),
            "n_events": len(items),
        }

    @app.get("/api/brief")
    def brief(
        con: Db,
        team_id: TeamId,
        map: MapName,
        side: Annotated[str, Query(pattern="^(attacker|defender)$")],
    ):
        known_team(con, team_id)
        result = matchup_brief(con, app.state.catalog, app.state.rules, team_id, map, side)
        result["n_rounds"] = max((c["n_rounds"] for c in result["cards"]), default=0)
        result["n_matches"] = max((c["n_matches"] for c in result["cards"]), default=0)
        result["n_events"] = sum(c["n_events"] for c in result["cards"])
        return result

    @app.get("/api/utility")
    def utility(
        con: Db,
        team_id: TeamId,
        map: MapName,
        category: Annotated[str, Query(pattern="^[a-z]+$")],
        side: Side = None,
        agent: str | None = None,
        t_from: Annotated[float, Query(ge=0)] = 0.0,
        t_to: Annotated[float | None, Query(gt=0)] = None,
    ):
        known_team(con, team_id)
        if category not in CATEGORIES:
            raise HTTPException(422, "unknown category")
        f = UtilityFilter(team_id, map, category, side, agent, t_from, t_to)
        result = utility_usage(con, f, app.state.catalog)
        result["bounds"] = _bounds(con, map)
        return result

    @app.get("/api/utility/evidence")
    def utility_rounds(
        con: Db,
        team_id: TeamId,
        map: MapName,
        category: str,
        side: Side = None,
        agent: str | None = None,
        t_from: Annotated[float, Query(ge=0)] = 0.0,
        t_to: Annotated[float | None, Query(gt=0)] = None,
        zone: int | None = None,
    ):
        known_team(con, team_id)
        f = UtilityFilter(team_id, map, category, side, agent, t_from, t_to)
        rounds = utility_evidence(con, f, zone)
        return {
            "rounds": rounds,
            "n_rounds": len(rounds),
            "n_matches": len({r["series_id"] for r in rounds}),
            "n_events": sum(r["casts"] for r in rounds),
        }

    @app.get("/api/operator")
    def operator(con: Db, team_id: TeamId, map: str | None = None, side: Side = None):
        known_team(con, team_id)
        profile = operator_profile(con, team_id, map, side)
        profile["engagement_bins"] = _bin_engagements(profile.pop("engagements"))
        profile["bounds"] = _bounds(con, map) if map else None
        return profile

    @app.get("/api/operator/evidence")
    def operator_rounds(
        con: Db,
        team_id: TeamId,
        map: str | None = None,
        side: Side = None,
        player_id: str | None = None,
        round_type: str | None = None,
    ):
        known_team(con, team_id)
        rounds = operator_evidence(con, team_id, map, side, player_id, round_type)
        return {
            "rounds": rounds,
            "n_rounds": len(rounds),
            "n_matches": len({r["series_id"] for r in rounds}),
            "n_events": len(rounds),
        }

    @app.get("/api/selfscout")
    def selfscout(con: Db, team_id: TeamId, map: MapName):
        known_team(con, team_id)
        result = self_scout(con, team_id, map)
        result["n_matches"] = con.execute(
            "SELECT count(DISTINCT g.series_id) FROM round_teams rt JOIN games g USING (game_id) "
            "WHERE rt.team_id = ? AND g.map = ?",
            [team_id, map],
        ).fetchone()[0]
        return result

    @app.get("/api/outline")
    def outline(con: Db, map: MapName):
        bounds = _bounds(con, map)
        if bounds is None:
            raise HTTPException(404, "unknown map")
        rows = con.execute(
            f"SELECT floor(x / {HEAT_CELL_CM}) * {HEAT_CELL_CM}, "
            f"floor(y / {HEAT_CELL_CM}) * {HEAT_CELL_CM}, count(*) "
            "FROM (SELECT c.x, c.y FROM casts c JOIN games g USING (game_id) WHERE g.map = ? "
            "UNION ALL SELECT e.attacker_x, e.attacker_y FROM engagements e "
            "JOIN games g USING (game_id) WHERE g.map = ? AND e.attacker_x IS NOT NULL) "
            "GROUP BY 1, 2 HAVING count(*) >= ?",
            [map, map, OUTLINE_MIN_POINTS],
        ).fetchall()
        spawns = con.execute("SELECT side, x, y FROM spawns WHERE map = ?", [map]).fetchall()
        zones = con.execute(
            "SELECT zone, label, cx, cy, weight FROM zones WHERE map = ? ORDER BY zone", [map]
        ).fetchall()
        return {
            "map": map,
            "bounds": bounds,
            "cell_cm": HEAT_CELL_CM,
            "cells": [{"x": x, "y": y, "count": n} for x, y, n in rows],
            "spawns": [{"side": s, "x": x, "y": y} for s, x, y in spawns],
            "zones": [
                {"zone": z, "label": label, "cx": cx, "cy": cy, "weight": w}
                for z, label, cx, cy, w in zones
            ],
            "n_rounds": 0,
            "n_matches": 0,
            "n_events": sum(r[2] for r in rows),
        }

    return app


def _bounds(con, map_name: str) -> dict | None:
    row = con.execute(
        "SELECT min(min_x), min(min_y), max(max_x), max(max_y) FROM games WHERE map = ?",
        [map_name],
    ).fetchone()
    if row is None or row[0] is None:
        return None
    return {"min_x": row[0], "min_y": row[1], "max_x": row[2], "max_y": row[3]}


def _bin_engagements(engagements: list[dict]) -> list[dict]:
    bins: Counter[tuple[int, float, float]] = Counter()
    for e in engagements:
        bins[
            (
                e["window"],
                e["x"] // HEAT_CELL_CM * HEAT_CELL_CM,
                e["y"] // HEAT_CELL_CM * HEAT_CELL_CM,
            )
        ] += 1
    return [{"window": w, "x": x, "y": y, "count": n} for (w, x, y), n in sorted(bins.items())]
