from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from tripwire.etl.feed import iter_events

OPERATOR = "operator"


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value)


@dataclass
class RoundBuilder:
    round_no: int
    freeze_start: datetime | None = None
    live_start: datetime | None = None
    round_end: datetime | None = None
    winner_team_id: str | None = None
    plant_at: datetime | None = None
    teams: list[dict[str, Any]] = field(default_factory=list)
    holders: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class GameBuilder:
    game_id: str
    game_number: int
    map: str | None = None
    bounds: dict[str, float] | None = None
    scores: dict[str, int] = field(default_factory=dict)
    winner_team_id: str | None = None
    finished: bool = False
    rounds: dict[int, RoundBuilder] = field(default_factory=dict)
    players: dict[str, dict[str, str]] = field(default_factory=dict)
    team_names: dict[str, str] = field(default_factory=dict)
    engagements: list[dict[str, Any]] = field(default_factory=list)
    ability_events: Counter[str] = field(default_factory=Counter)


@dataclass
class Session:
    games: dict[str, GameBuilder] = field(default_factory=dict)
    valid: bool = True


@dataclass
class ParsedSeries:
    series_id: str
    games: list[GameBuilder]
    casts: list[dict[str, Any]] = field(default_factory=list)
    low_rate: dict[str, bool] = field(default_factory=dict)


def _round_no(round_id: str) -> int:
    return int(round_id.rsplit("-", 1)[1])


def _game_state(series_state: dict[str, Any] | None, game_id: str) -> dict[str, Any] | None:
    for game in (series_state or {}).get("games") or []:
        if game["id"] == game_id:
            return game
    return None


def _snapshot_live_start(game: GameBuilder, rnd: RoundBuilder, state: dict[str, Any]) -> None:
    for team in state.get("teams") or []:
        game.team_names[team["id"]] = team.get("name", team["id"])
        rnd.teams.append(
            {
                "team_id": team["id"],
                "side": team.get("side"),
                "loadout_value": team.get("loadoutValue"),
            }
        )
        for player in team.get("players") or []:
            items = (player.get("inventory") or {}).get("items") or []
            character = (player.get("character") or {}).get("id")
            if character:
                game.players.setdefault(
                    player["id"],
                    {"name": player.get("name", ""), "team_id": team["id"], "agent": character},
                )
            rnd.holders.append(
                {
                    "player_id": player["id"],
                    "team_id": team["id"],
                    "has_operator": any(i["id"] == OPERATOR for i in items),
                    "x": (player.get("position") or {}).get("x"),
                    "y": (player.get("position") or {}).get("y"),
                }
            )


def _finish_game(game: GameBuilder, state: dict[str, Any]) -> None:
    game_map = state.get("map") or {}
    game.map = game_map.get("name")
    game.bounds = game_map.get("bounds")
    game.finished = bool(state.get("finished"))
    for team in state.get("teams") or []:
        game.team_names[team["id"]] = team.get("name", team["id"])
        game.scores[team["id"]] = team.get("score", 0)
        if team.get("won"):
            game.winner_team_id = team["id"]


def _handle(
    session: Session, event: dict[str, Any], at: datetime, current: str | None
) -> str | None:
    kind = event["type"]
    games = session.games
    if kind == "series-started-game":
        game_id = event["target"]["id"]
        games[game_id] = GameBuilder(game_id, len(games) + 1)
        return game_id
    if kind == "series-!started-game":
        games.pop(event["target"]["id"], None)
        return None if current == event["target"]["id"] else current
    if kind == "series-ended-game":
        game_id = event["target"]["id"]
        state = _game_state(event.get("seriesState"), game_id)
        if game_id in games and state:
            _finish_game(games[game_id], state)
        return current
    if kind == "game-started-round":
        game_id = event["actor"]["id"]
        if game_id in games:
            current = game_id
            rnd = _round(games[game_id], event["target"]["id"])
            rnd.freeze_start = rnd.freeze_start or at
        return current
    game = games.get(current) if current else None
    if game is None:
        return current
    if kind == "round-started-freezetime":
        _round(game, event["actor"]["id"]).freeze_start = at
    elif kind == "round-ended-freezetime":
        rnd = _round(game, event["actor"]["id"])
        rnd.live_start = at
        state = _game_state(event.get("seriesState"), game.game_id)
        rnd.teams, rnd.holders = [], []
        if state:
            _snapshot_live_start(game, rnd, state)
    elif kind == "player-completed-plantBomb":
        rnd = _latest_round(game)
        if rnd and rnd.live_start and rnd.plant_at is None:
            rnd.plant_at = at
    elif kind == "player-used-ability":
        game.ability_events[event["target"]["id"]] += 1
    elif kind in ("player-damaged-player", "player-killed-player"):
        _record_engagement(game, event, at)
    elif kind == "team-won-round":
        rnd = _round(game, event["target"]["id"])
        rnd.winner_team_id = event["actor"]["id"]
    elif kind == "game-ended-round":
        _round(game, event["target"]["id"]).round_end = at
    return current


def _position(state: dict[str, Any]) -> tuple[float, float] | None:
    pos = (state.get("game") or {}).get("position")
    return (pos["x"], pos["y"]) if pos else None


def _weapon(event: dict[str, Any], killed: bool) -> str | None:
    delta = (event["actor"].get("stateDelta") or {}).get("game") or {}
    if killed:
        kills = delta.get("weaponKills")
        return next(iter(kills), None) if kills else None
    sources = delta.get("damageDealtSources")
    return sources[0]["source"]["name"] if sources else None


def _damage(event: dict[str, Any]) -> int | None:
    delta = (event["actor"].get("stateDelta") or {}).get("game") or {}
    return delta.get("damageDealt")


def _record_engagement(game: GameBuilder, event: dict[str, Any], at: datetime) -> None:
    rnd = _latest_round(game)
    if rnd is None or rnd.live_start is None or rnd.round_end is not None:
        return
    actor, target = event["actor"].get("state") or {}, event["target"].get("state") or {}
    if not actor.get("teamId") or actor.get("teamId") == target.get("teamId"):
        return
    killed = event["type"] == "player-killed-player"
    game.engagements.append(
        {
            "round_no": rnd.round_no,
            "at": at,
            "kind": "kill" if killed else "damage",
            "attacker_id": event["actor"]["id"],
            "victim_id": event["target"]["id"],
            "weapon": _weapon(event, killed),
            "damage": None if killed else _damage(event),
            "attacker_pos": _position(actor),
            "victim_pos": _position(target),
        }
    )


def _round(game: GameBuilder, round_id: str) -> RoundBuilder:
    number = _round_no(round_id)
    return game.rounds.setdefault(number, RoundBuilder(number))


def _latest_round(game: GameBuilder) -> RoundBuilder | None:
    return game.rounds[max(game.rounds)] if game.rounds else None


def parse_series(series_id: str, feed: Path) -> ParsedSeries:
    sessions: list[Session] = []
    current: str | None = None
    for envelope, event in iter_events(feed):
        kind = event["type"]
        if kind == "grid-started-feed":
            sessions.append(Session())
            current = None
            continue
        if not sessions:
            sessions.append(Session())
        session = sessions[-1]
        state = event.get("seriesState")
        if event.get("includesFullState") and state and "valid" in state:
            session.valid = bool(state["valid"])
        current = _handle(session, event, parse_time(envelope["occurredAt"]), current)
    games = [
        g
        for s in sessions
        if s.valid
        for g in s.games.values()
        if g.finished and g.map and len(g.scores) == 2
    ]
    for number, game in enumerate(games, start=1):
        game.game_number = number
    return ParsedSeries(series_id, games)
