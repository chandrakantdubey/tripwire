from dataclasses import dataclass

import duckdb

from tripwire.catalog import Catalog
from tripwire.metrics.operator import operator_profile
from tripwire.metrics.roles import zone_role
from tripwire.metrics.utility import UtilityFilter, utility_usage
from tripwire.responses import Rule, find_rule

MAX_CARDS = 5
HEADLINE_CATEGORIES = ("placeable", "recon", "smoke", "flash", "stall")
MIN_HEADLINE_ROUNDS = 10
MIN_HEADLINE_RATE = 0.3
MIN_OPERATOR_BUY_RATE = 0.2

UTILITY_TEMPLATE = (
    "On {side} on {map}, {team} {phrase} from {zone} in {pct}% of rounds "
    "with a {category} agent ({k} of {n} rounds)."
)
PHRASES = {
    "placeable": "casts placeable utility",
    "recon": "casts recon",
    "smoke": "casts smokes",
    "flash": "casts flashes",
    "stall": "casts stall utility",
}
OPERATOR_BUY_TEMPLATE = (
    "{team} bought an Operator in {pct}% of full-buy rounds ({k} of {n} rounds)."
)
OPERATOR_HOLDER_TEMPLATE = (
    "{player} ({agent}) held the Operator in {pct}% of the rounds {team} had one "
    "({k} of {n} rounds)."
)
OPERATOR_HANDOFF_TEMPLATE = (
    "{team} passed the Operator to another player in {pct}% of consecutive Operator rounds "
    "({k} of {n} pairs)."
)


@dataclass(frozen=True)
class Candidate:
    kind: str
    score: float
    card: dict


def _pct(value: float) -> int:
    return round(value * 100)


def _team_name(con: duckdb.DuckDBPyConnection, team_id: str) -> str:
    row = con.execute("SELECT name FROM teams WHERE team_id = ?", [team_id]).fetchone()
    return row[0] if row else team_id


def _spawns(con, map_name: str) -> dict[str, tuple[float, float]]:
    rows = con.execute("SELECT side, x, y FROM spawns WHERE map = ?", [map_name]).fetchall()
    return {side: (x, y) for side, x, y in rows}


def utility_candidates(
    con, catalog: Catalog, rules: list[Rule], team_id: str, map_name: str, side: str, team: str
) -> list[Candidate]:
    spawns = _spawns(con, map_name)
    other = "defender" if side == "attacker" else "attacker"
    out = []
    for category in HEADLINE_CATEGORIES:
        usage = utility_usage(con, UtilityFilter(team_id, map_name, category, side=side), catalog)
        stated = [
            z for z in usage["zones"] if z["stated"] and z["usage"]["value"] >= MIN_HEADLINE_RATE
        ]
        if not stated:
            continue
        top = max(stated, key=lambda z: (z["usage"]["ci_low"], z["zone"]))
        rate = top["usage"]
        role = (
            zone_role((top["cx"], top["cy"]), spawns[side], spawns[other])
            if side in spawns and other in spawns
            else None
        )
        rule = (
            find_rule(rules, category, side, role, rate["successes"], rate["value"])
            if role
            else None
        )
        card = {
            "kind": "utility",
            "sentence": UTILITY_TEMPLATE.format(
                side=side,
                map=map_name,
                team=team,
                phrase=PHRASES[category],
                zone=top["label"],
                pct=_pct(rate["value"]),
                category=category,
                k=rate["successes"],
                n=rate["total"],
            ),
            "category": category,
            "zone": top["zone"],
            "zone_label": top["label"],
            "role": role,
            "n_rounds": rate["total"],
            "n_matches": usage["n_matches"],
            "n_events": usage["n_events"],
            "confidence": rate["confidence"],
            "ci": [rate["ci_low"], rate["ci_high"]],
            "evidence": {
                "type": "utility",
                "team_id": team_id,
                "map": map_name,
                "category": category,
                "side": side,
                "zone": top["zone"],
            },
            "response": _response(rule, rate),
        }
        out.append(Candidate(f"utility:{category}", rate["ci_low"], card))
    return out


def _response(rule: Rule | None, rate: dict) -> dict | None:
    if rule is None:
        return None
    return {
        "label": "Suggested response",
        "rule": rule.id,
        "text": rule.suggestion,
        "caveat": rule.caveat,
        "triggered_by": {
            "rounds": rate["successes"],
            "rate": rate["value"],
            "min_rounds": rule.min_rounds,
            "min_rate": rule.min_rate,
        },
    }


def operator_candidates(con, team_id: str, map_name: str, team: str) -> list[Candidate]:
    profile = operator_profile(con, team_id, map_name)
    if profile["n_rounds_with_operator"] < MIN_HEADLINE_ROUNDS:
        return []
    base = {
        "n_rounds": profile["n_rounds"],
        "n_matches": profile["n_matches"],
        "n_events": profile["n_rounds_with_operator"],
        "evidence": {"type": "operator", "team_id": team_id, "map": map_name},
        "response": None,
    }
    out = []
    full = profile["buy_rate"]["full"]
    if (full["value"] or 0) >= MIN_OPERATOR_BUY_RATE and full["total"] >= MIN_HEADLINE_ROUNDS:
        out.append(
            Candidate(
                "operator:buy",
                full["ci_low"],
                {
                    **base,
                    "kind": "operator",
                    "sentence": OPERATOR_BUY_TEMPLATE.format(
                        team=team, pct=_pct(full["value"]), k=full["successes"], n=full["total"]
                    ),
                    "confidence": full["confidence"],
                    "ci": [full["ci_low"], full["ci_high"]],
                },
            )
        )
    if profile["holders_by_player"]:
        top = profile["holders_by_player"][0]
        share = top["share"]
        out.append(
            Candidate(
                "operator:holder",
                share["ci_low"],
                {
                    **base,
                    "kind": "operator",
                    "sentence": OPERATOR_HOLDER_TEMPLATE.format(
                        player=top["name"],
                        agent=top["agent"],
                        team=team,
                        pct=_pct(share["value"]),
                        k=share["successes"],
                        n=share["total"],
                    ),
                    "confidence": share["confidence"],
                    "ci": [share["ci_low"], share["ci_high"]],
                },
            )
        )
    handoff = profile["handoff"]
    if handoff["total"] >= MIN_HEADLINE_ROUNDS:
        out.append(
            Candidate(
                "operator:handoff",
                handoff["ci_low"],
                {
                    **base,
                    "kind": "operator",
                    "sentence": OPERATOR_HANDOFF_TEMPLATE.format(
                        team=team,
                        pct=_pct(handoff["value"]),
                        k=handoff["successes"],
                        n=handoff["total"],
                    ),
                    "confidence": handoff["confidence"],
                    "ci": [handoff["ci_low"], handoff["ci_high"]],
                },
            )
        )
    return out


def matchup_brief(
    con: duckdb.DuckDBPyConnection,
    catalog: Catalog,
    rules: list[Rule],
    team_id: str,
    map_name: str,
    side: str,
) -> dict:
    team = _team_name(con, team_id)
    candidates = utility_candidates(con, catalog, rules, team_id, map_name, side, team)
    candidates += operator_candidates(con, team_id, map_name, team)
    candidates = [c for c in candidates if c.card["confidence"] != "low"]
    candidates.sort(key=lambda c: (-c.score, c.kind))
    cards = [c.card for c in candidates[:MAX_CARDS]]
    return {
        "team_id": team_id,
        "team": team,
        "map": map_name,
        "side": side,
        "cards": cards,
        "n_cards": len(cards),
    }
