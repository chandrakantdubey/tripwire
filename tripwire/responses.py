from dataclasses import dataclass
from pathlib import Path

import yaml

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "catalog" / "responses.yaml"
REQUIRED = ("id", "category", "side", "role", "min_rounds", "min_rate", "suggestion", "caveat")


@dataclass(frozen=True)
class Rule:
    id: str
    category: str
    side: str
    role: str
    min_rounds: int
    min_rate: float
    suggestion: str
    caveat: str

    def matches(self, category: str, side: str, role: str, rounds: int, rate: float) -> bool:
        return (
            (self.category, self.side, self.role) == (category, side, role)
            and rounds >= self.min_rounds
            and rate >= self.min_rate
        )


def load_rules(path: Path = DEFAULT_PATH) -> list[Rule]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))["rules"]
    rules = []
    for item in raw:
        missing = [k for k in REQUIRED if k not in item]
        if missing:
            raise ValueError(f"rule {item.get('id')}: missing {missing}")
        rules.append(Rule(**{k: item[k] for k in REQUIRED}))
    if len({r.id for r in rules}) != len(rules):
        raise ValueError("duplicate rule id")
    return rules


def find_rule(
    rules: list[Rule], category: str, side: str, role: str, rounds: int, rate: float
) -> Rule | None:
    return next((r for r in rules if r.matches(category, side, role, rounds, rate)), None)
