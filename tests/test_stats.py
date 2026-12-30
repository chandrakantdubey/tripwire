import pytest
from hypothesis import given
from hypothesis import strategies as st

from tripwire.metrics.stats import confidence, predictability, rate, wilson_interval


def test_wilson_matches_known_value():
    low, high = wilson_interval(8, 10)
    assert low == pytest.approx(0.4902, abs=1e-3)
    assert high == pytest.approx(0.9433, abs=1e-3)


def test_wilson_empty_sample_is_uninformative():
    assert wilson_interval(0, 0) == (0.0, 1.0)


@given(st.integers(0, 500).flatmap(lambda n: st.tuples(st.integers(0, n), st.just(n))))
def test_interval_brackets_the_rate_and_stays_in_range(pair):
    k, n = pair
    low, high = wilson_interval(k, n)
    assert 0 <= low <= high <= 1
    if n:
        assert low - 1e-9 <= k / n <= high + 1e-9


@pytest.mark.parametrize(
    ("rounds", "label"), [(0, "low"), (9, "low"), (10, "medium"), (24, "medium"), (25, "high")]
)
def test_confidence_labels(rounds, label):
    assert confidence(rounds) == label


def test_rate_reports_evidence():
    r = rate(3, 12)
    assert r["value"] == 0.25
    assert (r["successes"], r["total"], r["confidence"]) == (3, 12, "medium")
    assert rate(0, 0)["value"] is None


def test_predictability_extremes():
    assert predictability([10, 0, 0, 0]) == pytest.approx(1.0)
    assert predictability([5, 5, 5, 5]) == pytest.approx(0.0)
    assert predictability([]) == 0.0


def test_predictability_hand_computed():
    counts = [3, 1]
    assert predictability(counts) == pytest.approx(0.1887, abs=1e-3)


@given(st.lists(st.integers(0, 50), min_size=2, max_size=20))
def test_predictability_is_between_zero_and_one(counts):
    assert -1e-9 <= predictability(counts) <= 1 + 1e-9
