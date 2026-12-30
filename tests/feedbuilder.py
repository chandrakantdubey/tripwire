"""Builds small synthetic GRID-shaped feeds for tests."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import orjson
import zstandard

T0 = datetime(2025, 1, 1, tzinfo=UTC)
TEAM_A, TEAM_B = "10", "20"


def stamp(seconds: float) -> str:
    return (T0 + timedelta(seconds=seconds)).isoformat().replace("+00:00", "Z")


def event(kind: str, actor_id: str, target_id: str | None = None, *, state=None, full=False):
    ev = {
        "id": f"{kind}-{actor_id}-{target_id}",
        "type": kind,
        "actor": {"id": actor_id},
        "includesFullState": full,
    }
    if target_id is not None:
        ev["target"] = {"id": target_id}
    if state is not None:
        ev["seriesState"] = state
    return ev


def player(pid: str, agent: str, items: list[str]):
    return {
        "id": pid,
        "name": f"p{pid}",
        "character": {"id": agent},
        "inventory": {"items": [{"id": i, "equipped": 1} for i in items]},
    }


def game_state(
    game_id: str,
    *,
    side_a="attacker",
    loadout=(20000, 20000),
    operator_holder=None,
    scores=(0, 0),
    finished=False,
    won=None,
):
    def team(tid, side, load, score, base):
        players = []
        for k in range(2):
            pid = f"{base}{k}"
            items = ["vandal", "operator"] if pid == operator_holder else ["vandal"]
            players.append(player(pid, "jett", items))
        return {
            "id": tid,
            "name": f"Team {tid}",
            "side": side,
            "loadoutValue": load,
            "score": score,
            "won": tid == won,
            "players": players,
        }

    side_b = "defender" if side_a == "attacker" else "attacker"
    return {
        "id": game_id,
        "map": {"name": "lotus", "bounds": {"min": {"x": 0, "y": 0}, "max": {"x": 100, "y": 100}}},
        "finished": finished,
        "teams": [
            team(TEAM_A, side_a, loadout[0], scores[0], "a"),
            team(TEAM_B, side_b, loadout[1], scores[1], "b"),
        ],
    }


def envelope(seq: int, seconds: float, events: list[dict]):
    return {"sequenceNumber": seq, "occurredAt": stamp(seconds), "events": events}


def write_feed(path: Path, envelopes: list[dict]) -> Path:
    payload = b"\n".join(orjson.dumps(e) for e in envelopes) + b"\n"
    path.write_bytes(zstandard.ZstdCompressor().compress(payload))
    return path


def one_game_feed(game_id="g1", *, valid=True, rounds=2):
    """Team A wins `rounds` rounds. Round 1 has an Operator holder `a0`, later rounds do not."""
    seq = iter(range(1, 1000))
    envs = [envelope(next(seq), 0, [event("grid-started-feed", "GRID")])]
    envs.append(
        envelope(
            next(seq),
            1,
            [
                event(
                    "series-started-game",
                    "s",
                    game_id,
                    state={"valid": valid, "games": []},
                    full=True,
                )
            ],
        )
    )
    t = 10.0
    for n in range(1, rounds + 1):
        holder = "a0" if n == 1 else None
        live = game_state(game_id, operator_holder=holder)
        envs += [
            envelope(next(seq), t, [event("game-started-round", game_id, f"round-{n}")]),
            envelope(next(seq), t, [event("round-started-freezetime", f"round-{n}", "f")]),
            envelope(
                next(seq),
                t + 20,
                [
                    event(
                        "round-ended-freezetime",
                        f"round-{n}",
                        "f",
                        state={"valid": valid, "games": [live]},
                        full=True,
                    )
                ],
            ),
            envelope(next(seq), t + 50, [event("player-completed-plantBomb", "a0", "plantBomb")]),
            envelope(next(seq), t + 80, [event("team-won-round", TEAM_A, f"round-{n}")]),
            envelope(next(seq), t + 85, [event("game-ended-round", game_id, f"round-{n}")]),
        ]
        t += 100
    final = game_state(game_id, scores=(rounds, 0), finished=True, won=TEAM_A)
    envs.append(
        envelope(
            next(seq),
            t,
            [
                event(
                    "series-ended-game",
                    "s",
                    game_id,
                    state={"valid": valid, "games": [final]},
                    full=True,
                )
            ],
        )
    )
    envs.append(envelope(next(seq), t + 1, [event("grid-ended-feed", "GRID")]))
    return envs
