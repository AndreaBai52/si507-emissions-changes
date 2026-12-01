"""Top-k ranking: the heap must give exactly what a full sort gives.

The falsification line in SPEC.md is checked by
test_falsification_heap_matches_exhaustive_sort.
"""

import heapq
import random

import pytest

from emissions.changes import EmissionChange
from emissions.facility import GASES
from emissions.ranking import score, top_k_heap, top_k_sorted
from helpers import make_facility


def change(fid, baseline, current, year=2020):
    """An EmissionChange built directly, for ranking tests."""
    f = make_facility(fid, {})
    return EmissionChange(f, year, "yoy", baseline, current,
                          {g: 0.0 for g in GASES})


def random_changes(rng, n):
    """n changes with random sizes, some ties, and some zero baselines."""
    out = []
    for fid in range(n):
        baseline = rng.choice([0.0, 50.0, 100.0, rng.uniform(1, 1e6)])
        current = rng.choice([baseline, baseline + 10, rng.uniform(0, 1e6)])
        out.append(change(fid, baseline, current))
    rng.shuffle(out)
    return out


def ids(changes):
    return [c.facility.facility_id for c in changes]


# ---------------------------------------------------------------------------
# Falsification line
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("seed", range(30))
@pytest.mark.parametrize("metric", ["absolute", "percent"])
def test_falsification_heap_matches_exhaustive_sort(seed, metric):
    """If top_k_heap ever returns a different list than sorting everything and
    taking the first k, the system does not meet its spec."""
    rng = random.Random(seed)
    items = random_changes(rng, rng.randint(0, 300))
    for k in (0, 1, 5, 50, len(items), len(items) + 10):
        assert ids(top_k_heap(items, k, metric)) == ids(top_k_sorted(items, k, metric))


# ---------------------------------------------------------------------------
# The check above must reject plausible broken implementations.
# Each function below is a realistic bug; the test proves our check catches it.
# ---------------------------------------------------------------------------

def broken_keeps_smallest(changes, k, metric="absolute"):
    """Bug: uses heapq.nsmallest by mistake (returns the k SMALLEST changes)."""
    valid = [c for c in changes if score(c, metric) is not None]
    return heapq.nsmallest(k, valid, key=lambda c: score(c, metric))


def broken_signed_value(changes, k, metric="absolute"):
    """Bug: ranks by the signed change, so big decreases are never reported."""
    return sorted(changes, key=lambda c: c.abs_change, reverse=True)[:k]


def broken_never_replaces(changes, k, metric="absolute"):
    """Bug: fills the heap with the first k items and never replaces the root."""
    valid = [c for c in changes if score(c, metric) is not None]
    return sorted(valid[:k], key=lambda c: score(c, metric), reverse=True)


def broken_unordered_output(changes, k, metric="absolute"):
    """Bug: right items, but returned in heap order instead of best first."""
    result = top_k_heap(changes, k, metric)
    return result[::-1]


def check_against_sort(fn, seeds=range(10)):
    """Return True if fn agrees with top_k_sorted on every random case."""
    for seed in seeds:
        rng = random.Random(seed)
        items = random_changes(rng, 100)
        for k in (1, 5, 20):
            if ids(fn(items, k, "absolute")) != ids(top_k_sorted(items, k, "absolute")):
                return False
    return True


def test_check_accepts_the_real_heap():
    assert check_against_sort(top_k_heap)


@pytest.mark.parametrize("broken", [broken_keeps_smallest, broken_signed_value,
                                    broken_never_replaces, broken_unordered_output])
def test_check_rejects_broken_implementations(broken):
    assert not check_against_sort(broken)


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------

def test_largest_decrease_beats_smaller_increase():
    items = [change(1, 100, 150), change(2, 1000, 100)]  # +50 vs -900
    assert ids(top_k_heap(items, 1)) == [2]


def test_ties_are_broken_by_smaller_facility_id():
    items = [change(9, 0, 10), change(3, 0, 10), change(5, 0, 10)]
    assert ids(top_k_heap(items, 2)) == [3, 5]


def test_percent_metric_skips_zero_baseline():
    items = [change(1, 0, 1_000_000), change(2, 100, 120)]
    assert ids(top_k_heap(items, 5, "percent")) == [2]
    assert ids(top_k_heap(items, 5, "absolute")) == [1, 2]


def test_k_larger_than_n_returns_everything_sorted():
    items = [change(1, 0, 1), change(2, 0, 3), change(3, 0, 2)]
    assert ids(top_k_heap(items, 10)) == [2, 3, 1]


def test_k_zero_or_empty_input():
    assert top_k_heap([], 5) == []
    assert top_k_heap([change(1, 0, 1)], 0) == []


def test_unknown_metric_raises():
    with pytest.raises(ValueError):
        top_k_heap([change(1, 0, 1)], 1, "median")
