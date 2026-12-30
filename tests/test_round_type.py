import pytest

from tripwire.etl.round_type import classify_round


@pytest.mark.parametrize(
    ("round_no", "loadout", "expected"),
    [
        (1, 3750, "pistol"),
        (13, 30000, "pistol"),
        (2, 3000, "eco"),
        (3, 12000, "force"),
        (4, 24000, "full"),
        (5, None, "unknown"),
    ],
)
def test_classify_round(round_no, loadout, expected):
    assert classify_round(round_no, loadout) == expected
