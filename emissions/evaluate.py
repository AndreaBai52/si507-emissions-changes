"""Evidence for the SPEC.md: compare the two detection methods on real data.

Run with:  python -m emissions.evaluate

Rebound rate. A flag in year Y is a "rebound" when year Y-1 was more than 10%
away from year Y-2, and year Y is back within 10% of year Y-2. That means year
Y-1 was the odd year, and year Y is a return to normal, not a new change. A good detector should rarely put rebounds in its
top-k list. Year-over-year comparison is fooled by them; a 3-year baseline
mostly is not, because one odd year is only a third of the baseline.
"""

import time
import random

from emissions.dataset import EmissionsDataset
from emissions.ranking import top_k_heap, top_k_sorted

REBOUND_TOLERANCE = 0.10


def _close(a, b, tolerance=REBOUND_TOLERANCE):
    """True if a and b differ by at most `tolerance` of the larger one."""
    larger = max(a, b)
    return larger == 0 or abs(a - b) <= tolerance * larger


def is_rebound(change):
    """True if year Y-1 was a one-year blip and year Y returned to normal.

    Both must hold:
        * Y-1 differs from Y-2 by more than 10%   (the previous year was unusual)
        * Y is within 10% of Y-2                   (this year is back to normal)
    A facility whose emissions are flat is NOT a rebound.
    """
    f, y = change.facility, change.year
    two_back, one_back = f.total(y - 2), f.total(y - 1)
    if two_back is None or one_back is None:
        return False
    return (not _close(one_back, two_back)) and _close(change.current, two_back)


def rebound_rate(dataset, method, metric, years, k=50):
    """Return (rebounds, flags) over the top-k lists of each year in years."""
    rebounds = flags = 0
    for year in years:
        for change in dataset.top_changes(year, method, metric, k):
            if change.facility.total(year - 2) is None:
                continue
            flags += 1
            rebounds += is_rebound(change)
    return rebounds, flags


class _Item:
    """Minimal stand-in for EmissionChange, used only for timing."""

    __slots__ = ("abs_change", "pct_change", "facility", "facility_id")

    def __init__(self, value, fid):
        self.abs_change = value
        self.pct_change = None
        self.facility = self
        self.facility_id = fid


def time_top_k(n, k=10, repeats=3, seed=0):
    """Return (heap seconds, sort seconds) for n random items, best of repeats."""
    rng = random.Random(seed)
    items = [_Item(rng.uniform(-1e6, 1e6), i) for i in range(n)]
    best = {}
    for name, fn in (("heap", top_k_heap), ("sort", top_k_sorted)):
        runs = []
        for _ in range(repeats):
            start = time.perf_counter()
            fn(items, k)
            runs.append(time.perf_counter() - start)
        best[name] = min(runs)
    return best["heap"], best["sort"]


def main():
    ds = EmissionsDataset.load()
    years = range(2013, 2024)  # need Y-3 for the baseline and Y-2 for the check
    print("Rebounds in the top-50 list, summed over 2013-2023")
    for metric in ("absolute", "percent"):
        for method in ("yoy", "baseline"):
            r, n = rebound_rate(ds, method, metric, years)
            print(f"  {metric:8s} {method:8s} {r:4d} / {n:4d} = {100 * r / n:5.1f}%")
    print("\nTop-10 timing, best of 3 runs (seconds)")
    for n in (8_778, 100_000, 1_000_000):
        heap_s, sort_s = time_top_k(n)
        print(f"  n={n:>9,}  heap {heap_s:.4f}  sort {sort_s:.4f}  "
              f"sort/heap {sort_s / heap_s:.1f}x")


if __name__ == "__main__":
    main()
