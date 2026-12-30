from collections import Counter
from dataclasses import dataclass
from math import hypot

CELL_CM = 300
ZONE_RADIUS_CM = 1500


@dataclass(frozen=True)
class Zone:
    zone: int
    cx: float
    cy: float
    weight: int
    label: str


def _label(cx: float, cy: float, bounds: tuple[float, float, float, float], n: int) -> str:
    min_x, min_y, max_x, max_y = bounds
    fx = (cx - min_x) / (max_x - min_x) if max_x > min_x else 0.5
    fy = (cy - min_y) / (max_y - min_y) if max_y > min_y else 0.5
    vertical = "lower" if fy < 1 / 3 else "upper" if fy > 2 / 3 else "middle"
    horizontal = "left" if fx < 1 / 3 else "right" if fx > 2 / 3 else "centre"
    return f"{vertical} {horizontal} {n}"


def fit_zones(
    points: list[tuple[float, float]],
    bounds: tuple[float, float, float, float],
    cell: int = CELL_CM,
    radius: float = ZONE_RADIUS_CM,
) -> list[Zone]:
    """Deterministic density-ordered clustering of a 300 cm grid into coach-sized zones."""
    cells: Counter[tuple[int, int]] = Counter((int(x // cell), int(y // cell)) for x, y in points)
    centres_of = {c: ((c[0] + 0.5) * cell, (c[1] + 0.5) * cell) for c in cells}
    unassigned = set(cells)
    chosen: list[tuple[float, float, int]] = []
    for seed in sorted(cells, key=lambda c: (-cells[c], c)):
        if seed not in unassigned:
            continue
        sx, sy = centres_of[seed]
        members = [
            c for c in unassigned if hypot(centres_of[c][0] - sx, centres_of[c][1] - sy) <= radius
        ]
        weight = sum(cells[c] for c in members)
        wx = sum(centres_of[c][0] * cells[c] for c in members) / weight
        wy = sum(centres_of[c][1] * cells[c] for c in members) / weight
        chosen.append((wx, wy, weight))
        unassigned.difference_update(members)
    chosen.sort(key=lambda z: (-z[2], z[0], z[1]))
    return [
        Zone(i, cx, cy, weight, _label(cx, cy, bounds, i))
        for i, (cx, cy, weight) in enumerate(chosen, start=1)
    ]


def assign_zone(zones: list[Zone], x: float, y: float) -> int | None:
    if not zones:
        return None
    return min(zones, key=lambda z: (hypot(z.cx - x, z.cy - y), z.zone)).zone
