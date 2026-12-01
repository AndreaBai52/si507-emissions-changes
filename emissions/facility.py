"""Domain classes for one facility and its emissions in one year."""

from dataclasses import dataclass, field

FIRST_YEAR = 2010
LAST_YEAR = 2023
GASES = ("co2", "ch4", "n2o", "fluorinated")
GAS_LABELS = {"co2": "CO2", "ch4": "Methane (CH4)",
              "n2o": "Nitrous oxide (N2O)", "fluorinated": "Fluorinated gases"}
SUM_TOLERANCE = 1.0  # metric tons CO2e allowed for rounding in the EPA files


@dataclass(frozen=True)
class AnnualEmissions:
    """What one facility reported for one year, in metric tons CO2e.

    Invariants (checked in __post_init__, ValueError if broken):
        * FIRST_YEAR <= year <= LAST_YEAR
        * every gas value is >= 0
        * co2 + ch4 + n2o + fluorinated equals total within SUM_TOLERANCE

    "fluorinated" groups every gas that is not CO2, CH4 or N2O
    (HFC, PFC, SF6, NF3, HFE, other fluorinated, very short-lived, other GHGs).
    Biogenic CO2 is not part of the EPA total and is not stored.
    """

    year: int
    total: float
    co2: float = 0.0
    ch4: float = 0.0
    n2o: float = 0.0
    fluorinated: float = 0.0

    def __post_init__(self):
        if not FIRST_YEAR <= self.year <= LAST_YEAR:
            raise ValueError(f"year {self.year} outside {FIRST_YEAR}-{LAST_YEAR}")
        for name in ("total", *GASES):
            if getattr(self, name) < 0:
                raise ValueError(f"{name} is negative in {self.year}")
        if abs(self.gas_sum() - self.total) > SUM_TOLERANCE:
            raise ValueError(f"gases sum to {self.gas_sum():.1f}, "
                             f"but total is {self.total:.1f} in {self.year}")

    def gas_sum(self):
        """Return co2 + ch4 + n2o + fluorinated."""
        return sum(getattr(self, g) for g in GASES)

    def gas(self, name):
        """Return the emissions of one gas group by name (see GASES)."""
        if name not in GASES:
            raise KeyError(name)
        return getattr(self, name)


@dataclass
class Facility:
    """One facility that reports direct emissions to the EPA GHGRP.

    Invariants:
        * facility_id is the EPA Facility Id and is unique in a dataset.
        * records maps year -> AnnualEmissions, and records[y].year == y.
        * A year the facility did not report is ABSENT from records.
          It is never stored as 0, because "did not report" is not "emitted 0".
    """

    facility_id: int
    name: str
    state: str
    sector: str
    records: dict = field(default_factory=dict)

    def add(self, record):
        """Add one AnnualEmissions record. Raises ValueError on a duplicate year."""
        if record.year in self.records:
            raise ValueError(f"facility {self.facility_id} already has {record.year}")
        self.records[record.year] = record

    def total(self, year):
        """Return total emissions for year, or None if the facility did not report."""
        record = self.records.get(year)
        return None if record is None else record.total

    def reported_years(self):
        """Return the years with a record, in increasing order."""
        return sorted(self.records)

    def has_years(self, years):
        """Return True if the facility reported in every year in years."""
        return all(y in self.records for y in years)
