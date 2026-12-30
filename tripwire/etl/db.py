import csv
from pathlib import Path

import duckdb

from tripwire.catalog import Catalog
from tripwire.etl.casts import build_casts, read_supplement
from tripwire.etl.parser import ParsedSeries
from tripwire.etl.round_type import classify_round
from tripwire.etl.series_index import Series

SCHEMA = Path(__file__).with_name("schema.sql")
CHILD_TABLES = ("round_teams", "rounds", "players", "weapon_state", "casts", "engagements")


def connect(path: str | Path) -> duckdb.DuckDBPyConnection:
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    con.execute(SCHEMA.read_text())
    return con


def read_patches(root: Path) -> dict[str, str]:
    with open(root / "meta" / "games.csv", newline="", encoding="utf-8") as f:
        return {r["game_id"]: r["patch"] for r in csv.DictReader(f) if r["title"] == "val"}


def _delete_series(con: duckdb.DuckDBPyConnection, series_id: str) -> None:
    ids = "SELECT game_id FROM games WHERE series_id = ?"
    for table in CHILD_TABLES:
        con.execute(f"DELETE FROM {table} WHERE game_id IN ({ids})", [series_id])
    con.execute("DELETE FROM games WHERE series_id = ?", [series_id])
    con.execute("DELETE FROM series WHERE series_id = ?", [series_id])


def write_series(
    con: duckdb.DuckDBPyConnection,
    series: Series,
    parsed: ParsedSeries,
    patches: dict[str, str] | None = None,
) -> None:
    patches = patches or {}
    con.execute("BEGIN")
    try:
        _delete_series(con, series.series_id)
        con.execute(
            "INSERT INTO series VALUES (?, ?, ?, ?)",
            [series.series_id, series.event, series.stage, series.scheduled_start],
        )
        for game in parsed.games:
            _write_game(con, series.series_id, game, patches.get(game.game_id))
            _write_engagements(con, game)
        if series.supplement is not None:
            _write_casts(con, series, parsed)
        con.execute("COMMIT")
    except BaseException:
        con.execute("ROLLBACK")
        raise


def _write_game(con, series_id, game, patch) -> None:
    team_ids = list(game.scores)
    for team_id, name in game.team_names.items():
        con.execute(
            "INSERT INTO teams VALUES (?, ?) "
            "ON CONFLICT (team_id) DO UPDATE SET name = excluded.name",
            [team_id, name],
        )
    bounds = game.bounds or {}
    low, high = bounds.get("min") or {}, bounds.get("max") or {}
    con.execute(
        "INSERT INTO games VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)",
        [
            game.game_id,
            series_id,
            game.game_number,
            game.map,
            patch,
            low.get("x"),
            low.get("y"),
            high.get("x"),
            high.get("y"),
            team_ids[0],
            team_ids[1],
            game.scores[team_ids[0]],
            game.scores[team_ids[1]],
            game.winner_team_id,
        ],
    )
    for player_id, p in game.players.items():
        con.execute(
            "INSERT INTO players VALUES (?, ?, ?, ?, ?)",
            [game.game_id, player_id, p["name"], p["team_id"], p["agent"]],
        )
    for rnd in game.rounds.values():
        if not (rnd.live_start and rnd.winner_team_id and rnd.teams):
            continue
        plant = (rnd.plant_at - rnd.live_start).total_seconds() if rnd.plant_at else None
        con.execute(
            "INSERT INTO rounds VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [
                game.game_id,
                rnd.round_no,
                series_id,
                rnd.freeze_start,
                rnd.live_start,
                rnd.round_end,
                rnd.winner_team_id,
                plant,
            ],
        )
        for team in rnd.teams:
            con.execute(
                "INSERT INTO round_teams VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    game.game_id,
                    rnd.round_no,
                    team["team_id"],
                    team["side"],
                    team["loadout_value"],
                    classify_round(rnd.round_no, team["loadout_value"]),
                    team["team_id"] == rnd.winner_team_id,
                ],
            )
        for holder in rnd.holders:
            con.execute(
                "INSERT INTO weapon_state VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    game.game_id,
                    rnd.round_no,
                    holder["player_id"],
                    holder["team_id"],
                    holder["has_operator"],
                    holder["x"],
                    holder["y"],
                ],
            )


def _write_engagements(con, game) -> None:
    live = {r.round_no: r.live_start for r in game.rounds.values() if r.live_start}
    for e in game.engagements:
        start = live.get(e["round_no"])
        if start is None or e["round_no"] not in game.rounds:
            continue
        ax, ay = e["attacker_pos"] or (None, None)
        vx, vy = e["victim_pos"] or (None, None)
        con.execute(
            "INSERT INTO engagements VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)",
            [
                game.game_id,
                e["round_no"],
                (e["at"] - start).total_seconds(),
                e["kind"],
                e["attacker_id"],
                e["victim_id"],
                e["weapon"],
                e["damage"],
                ax,
                ay,
                vx,
                vy,
            ],
        )


def _write_casts(con, series: Series, parsed: ParsedSeries) -> None:
    games = {g.game_id: g for g in parsed.games}
    rows, low_rate = build_casts(read_supplement(series.supplement), games, Catalog.load())
    for gid, flag in low_rate.items():
        con.execute("UPDATE games SET low_rate = ? WHERE game_id = ?", [flag, gid])
    con.executemany(
        "INSERT INTO casts (game_id, round_no, player_id, team_id, side, agent, ability, category, "
        "x, y, t_s, quality) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            [
                r["game_id"],
                r["round_no"],
                r["player_id"],
                r["team_id"],
                r["side"],
                r["agent"],
                r["ability"],
                r["x"],
                r["y"],
                r["t_s"],
                r["quality"],
            ]
            for r in rows
        ],
    )
