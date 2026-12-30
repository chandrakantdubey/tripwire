from pathlib import Path

import yaml

CATEGORIES = frozenset(
    {
        "placeable",
        "recon",
        "smoke",
        "flash",
        "stall",
        "mobility",
        "damage",
        "ultimate",
        "support",
        "other",
    }
)
UNCLASSIFIED = "unclassified"
DEFAULT_PATH = Path(__file__).resolve().parent.parent / "catalog" / "abilities.yaml"


class Catalog:
    def __init__(self, entries: dict[str, dict[str, dict[str, str]]]):
        self._entries = entries

    @classmethod
    def load(cls, path: Path = DEFAULT_PATH) -> "Catalog":
        entries = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for agent, abilities in entries.items():
            for ability, entry in abilities.items():
                if entry.get("category") not in CATEGORIES:
                    raise ValueError(f"{agent}/{ability}: invalid category {entry.get('category')}")
                if not entry.get("source"):
                    raise ValueError(f"{agent}/{ability}: missing source")
        return cls(entries)

    def category(self, agent: str, ability: str) -> str:
        entry = self._entries.get(agent, {}).get(ability)
        return entry["category"] if entry else UNCLASSIFIED

    def abilities(self, agent: str) -> list[str]:
        return sorted(self._entries.get(agent, {}))

    def agents(self) -> list[str]:
        return sorted(self._entries)

    def categories(self, agent: str) -> set[str]:
        return {e["category"] for e in self._entries.get(agent, {}).values()}
