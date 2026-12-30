"""Profile the Cloud9 feeds to answer the open data questions in docs/data-notes.md."""

from collections import Counter, defaultdict
from typing import Any

from tripwire.etl.feed import iter_events
from tripwire.etl.series_index import Series, team_series

OPERATOR = "operator"


def _pos(state: dict[str, Any]) -> dict[str, float] | None:
    return (state.get("game") or {}).get("position")


def _damage_weapon(event: dict[str, Any]) -> str | None:
    sources = ((event["actor"].get("stateDelta") or {}).get("game") or {}).get("damageDealtSources")
    return sources[0]["source"]["name"] if sources else None


def _kill_weapon(event: dict[str, Any]) -> str | None:
    kills = ((event["actor"].get("stateDelta") or {}).get("game") or {}).get("weaponKills")
    return next(iter(kills), None) if kills else None


def _players(full_state: dict[str, Any]) -> list[dict[str, Any]]:
    games = full_state.get("games") or []
    if not games:
        return []
    return [p for t in games[-1].get("teams", []) for p in t.get("players", [])]


def profile_series(series: Series, acc: dict[str, Any]) -> None:
    round_no = 0
    full_states_in_round = Counter()
    in_round = False
    for _, event in iter_events(series.feed):
        kind = event["type"]
        if kind in ("player-damaged-player", "player-killed-player"):
            key = "damage" if kind == "player-damaged-player" else "kill"
            acc[f"{key}_total"] += 1
            if _pos(event["actor"].get("state") or {}):
                acc[f"{key}_actor_pos"] += 1
            if _pos(event["target"].get("state") or {}):
                acc[f"{key}_target_pos"] += 1
            weapon = _damage_weapon(event) if key == "damage" else _kill_weapon(event)
            if weapon:
                acc[f"{key}_weapon"] += 1
                if weapon == OPERATOR:
                    acc[f"{key}_operator"] += 1
        elif kind in ("player-pickedUp-item", "player-dropped-item"):
            item = event["target"]["id"]
            acc["item_events"][(kind, item)] += 1
        elif kind == "round-started-freezetime":
            round_no += 1
            in_round = True
        elif kind == "round-ended-freezetime":
            players = _players(event.get("seriesState") or {})
            acc["live_start_rounds"] += 1
            holders = []
            for p in players:
                for item in (p.get("inventory") or {}).get("items", []):
                    acc["item_ids"][item["id"]] += 1
                    if item["id"] == OPERATOR:
                        holders.append(item.get("equipped"))
            acc["live_start_with_operator"] += bool(holders)
            for equipped in holders:
                acc["operator_equipped_values"][equipped] += 1
            for team in ((event.get("seriesState") or {}).get("games") or [{}])[-1].get(
                "teams", []
            ):
                acc["team_loadout"].append((round_no, team.get("side"), team.get("loadoutValue")))
            for p in players:
                character = (p.get("character") or {}).get("id")
                if character:
                    acc["agent_abilities"][character].update(
                        a["id"] for a in p.get("abilities", [])
                    )
        elif kind == "game-ended-round":
            in_round = False
        if event.get("includesFullState") and in_round:
            full_states_in_round[round_no] += 1
        if kind == "player-used-ability":
            acc["ability_events"] += 1
            if _pos(event["actor"].get("state") or {}):
                acc["ability_actor_pos"] += 1
    acc["full_states_per_round"].extend(full_states_in_round.values())
    acc["series"] += 1


def new_accumulator() -> dict[str, Any]:
    return {
        "series": 0,
        "item_events": Counter(),
        "item_ids": Counter(),
        "operator_equipped_values": Counter(),
        "agent_abilities": defaultdict(Counter),
        "team_loadout": [],
        "full_states_per_round": [],
        **{
            k: 0
            for k in (
                "damage_total damage_actor_pos damage_target_pos damage_weapon damage_operator "
                "kill_total kill_actor_pos kill_target_pos kill_weapon kill_operator "
                "live_start_rounds live_start_with_operator ability_events ability_actor_pos"
            ).split()
        },
    }


def main() -> None:
    series = team_series("Cloud9") + team_series("Cloud9 GC")
    acc = new_accumulator()
    for s in series:
        profile_series(s, acc)
    opponents = Counter(t for s in series for t in s.teams if not t.startswith("Cloud9"))
    print(f"series profiled: {acc['series']}")
    for key in sorted(k for k, v in acc.items() if isinstance(v, int)):
        print(f"{key}: {acc[key]}")
    print("item events (kind, item):", dict(acc["item_events"]))
    print("operator equipped values at live start:", dict(acc["operator_equipped_values"]))
    print("item ids at live start:", acc["item_ids"].most_common(40))
    fs = acc["full_states_per_round"]
    print("full states per round: mean", sum(fs) / max(len(fs), 1), "max", max(fs, default=0))
    print("agents:", len(acc["agent_abilities"]))
    for agent, abilities in sorted(acc["agent_abilities"].items()):
        print(f"  {agent}: {sorted(abilities)}")
    print("opponents:", opponents.most_common(12))
    loadouts = sorted(v for _, _, v in acc["team_loadout"] if v is not None)
    if loadouts:
        n = len(loadouts)
        print(
            "team loadout quantiles:",
            [loadouts[int(n * q)] for q in (0, 0.1, 0.25, 0.5, 0.75, 0.9)],
        )


if __name__ == "__main__":
    main()
