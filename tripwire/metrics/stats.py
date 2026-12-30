from math import log, sqrt

Z95 = 1.959964
HIGH_ROUNDS = 25
MEDIUM_ROUNDS = 10
MIN_ROUNDS_TO_STATE = 8


def wilson_interval(successes: int, total: int, z: float = Z95) -> tuple[float, float]:
    if total <= 0:
        return 0.0, 1.0
    p = successes / total
    denom = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / denom
    half = z * sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def confidence(rounds: int) -> str:
    if rounds >= HIGH_ROUNDS:
        return "high"
    if rounds >= MEDIUM_ROUNDS:
        return "medium"
    return "low"


def rate(successes: int, total: int) -> dict:
    low, high = wilson_interval(successes, total)
    return {
        "value": successes / total if total else None,
        "successes": successes,
        "total": total,
        "ci_low": low,
        "ci_high": high,
        "confidence": confidence(total),
    }


def predictability(counts: list[int]) -> float:
    """One minus normalised Shannon entropy of a distribution over zones."""
    total = sum(counts)
    used = [c for c in counts if c > 0]
    if total == 0 or len(counts) < 2:
        return 0.0
    entropy = -sum(c / total * log(c / total) for c in used)
    return 1 - entropy / log(len(counts))
