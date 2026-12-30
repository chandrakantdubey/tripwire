PISTOL_ROUNDS = frozenset({1, 13})
ECO_BELOW = 8000
FULL_FROM = 19000


def classify_round(round_no: int, loadout_value: int | None) -> str:
    if round_no in PISTOL_ROUNDS:
        return "pistol"
    if loadout_value is None:
        return "unknown"
    if loadout_value < ECO_BELOW:
        return "eco"
    if loadout_value < FULL_FROM:
        return "force"
    return "full"
