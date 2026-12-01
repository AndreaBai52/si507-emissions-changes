"""Detect how much a facility's emissions changed in a given year.

Two methods, and this choice is the project's main algorithm decision:

    "yoy"       year-over-year: compare year Y with year Y-1.
    "baseline"  3-year baseline: compare year Y with the mean of Y-3, Y-2, Y-1.

Both methods are strict: if any year they need is missing, they return None
instead of guessing. A missing year means "did not report", not "emitted 0".
"""

from dataclasses import dataclass

from emissions.facility import GASES

BASELINE_WINDOW = 3
METHODS = ("yoy", "baseline")


@dataclass(frozen=True)
class EmissionChange:
    """The change in one facility's emissions in one year, under one method.

    Invariants:
        * method is "yoy" or "baseline".
        * abs_change == current - baseline.
        * pct_change is 100 * abs_change / baseline, or None when baseline == 0
          (a percent change from zero is undefined).
        * gas_changes[g] == current gas g - baseline gas g, for every g in GASES.
    """

    facility: object  # a Facility; typed loosely to avoid a circular import
    year: int
    method: str
    baseline: float
    current: float
    gas_changes: dict

    @property
    def abs_change(self):
        """Current total minus baseline total, in metric tons CO2e."""
        return self.current - self.baseline

    @property
    def pct_change(self):
        """Percent change from the baseline, or None if the baseline is 0."""
        if self.baseline == 0:
            return None
        return 100.0 * self.abs_change / self.baseline

    def driver_gas(self):
        """Return the gas whose change has the largest magnitude.

        Ties go to the gas listed first in GASES, so the answer is deterministic.
        """
        return max(GASES, key=lambda g: abs(self.gas_changes[g]))


def _make_change(facility, year, method, base_years):
    """Build an EmissionChange comparing year with the mean of base_years."""
    if not facility.has_years([year, *base_years]):
        return None
    now = facility.records[year]
    past = [facility.records[y] for y in base_years]
    n = len(past)
    baseline = sum(r.total for r in past) / n
    gas_changes = {g: now.gas(g) - sum(r.gas(g) for r in past) / n for g in GASES}
    return EmissionChange(facility, year, method, baseline, now.total, gas_changes)


def yoy_change(facility, year):
    """Change from year-1 to year, or None if either year is missing."""
    return _make_change(facility, year, "yoy", [year - 1])


def baseline_change(facility, year, window=BASELINE_WINDOW):
    """Change from the mean of the previous `window` years, or None if any is missing."""
    return _make_change(facility, year, "baseline",
                        list(range(year - window, year)))


def compute_change(facility, year, method):
    """Dispatch to yoy_change or baseline_change by method name."""
    if method == "yoy":
        return yoy_change(facility, year)
    if method == "baseline":
        return baseline_change(facility, year)
    raise ValueError(f"unknown method {method!r}; use one of {METHODS}")


def all_changes(facilities, year, method):
    """Return the EmissionChange of every facility where one can be computed.

    Runs in O(n) for n facilities: each facility needs at most 4 dict lookups.
    """
    changes = (compute_change(f, year, method) for f in facilities)
    return [c for c in changes if c is not None]
