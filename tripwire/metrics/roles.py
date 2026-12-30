from math import hypot


def zone_role(
    zone: tuple[float, float], own_spawn: tuple[float, float], other_spawn: tuple[float, float]
) -> str:
    """Where a zone sits along the line from a team's own spawn to the opposing spawn."""
    dx, dy = other_spawn[0] - own_spawn[0], other_spawn[1] - own_spawn[1]
    span = hypot(dx, dy)
    if span == 0:
        return "middle"
    t = ((zone[0] - own_spawn[0]) * dx + (zone[1] - own_spawn[1]) * dy) / (span * span)
    if t < 1 / 3:
        return "home"
    if t < 2 / 3:
        return "middle"
    return "forward"
