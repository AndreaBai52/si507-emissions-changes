"""EmissionsDataset: all facilities, plus the queries the interface needs."""

from pathlib import Path
from statistics import median

import pandas as pd

from emissions.changes import all_changes, compute_change
from emissions.facility import AnnualEmissions, Facility
from emissions.ranking import score, top_k_heap

PROCESSED_DIR = Path("data/processed")
DIRECTIONS = ("either", "increase", "decrease")


class EmissionsDataset:
    """A collection of Facility objects indexed for fast lookup.

    Invariants:
        * facilities maps facility_id -> Facility, so get() is O(1).
        * by_sector maps each sector string -> list of its Facility objects;
          every facility is in exactly one list. A combined sector such as
          "Other,Waste" is its own group (it is not split into "Other" and "Waste").
    """

    def __init__(self, facilities):
        """Build the indexes from an iterable of Facility objects.

        Raises ValueError if two facilities share an id.
        """
        self.facilities = {}
        self.by_sector = {}
        for f in facilities:
            if f.facility_id in self.facilities:
                raise ValueError(f"duplicate facility id {f.facility_id}")
            self.facilities[f.facility_id] = f
            self.by_sector.setdefault(f.sector, []).append(f)

    @classmethod
    def from_frames(cls, facilities_df, emissions_df):
        """Build a dataset from the two clean tables written by emissions.build."""
        objs = {int(r.facility_id): Facility(int(r.facility_id), str(r.name),
                                             str(r.state), str(r.sector))
                for r in facilities_df.itertuples(index=False)}
        for r in emissions_df.itertuples(index=False):
            objs[int(r.facility_id)].add(AnnualEmissions(
                int(r.year), float(r.total), float(r.co2), float(r.ch4),
                float(r.n2o), float(r.fluorinated)))
        return cls(objs.values())

    @classmethod
    def load(cls, processed_dir=PROCESSED_DIR):
        """Read facilities.csv and emissions.csv from processed_dir."""
        d = Path(processed_dir)
        return cls.from_frames(
            pd.read_csv(d / "facilities.csv", keep_default_na=False,
                        dtype={"state": str, "name": str, "sector": str}),
            pd.read_csv(d / "emissions.csv"))

    def __len__(self):
        return len(self.facilities)

    def get(self, facility_id):
        """Return the Facility with this id, or None. O(1)."""
        return self.facilities.get(facility_id)

    def search(self, text, limit=50):
        """Return up to `limit` facilities whose name contains text (case-insensitive)."""
        text = text.strip().lower()
        if not text:
            return []
        hits = [f for f in self.facilities.values() if text in f.name.lower()]
        return sorted(hits, key=lambda f: f.name)[:limit]

    def years(self):
        """Return every year that appears in any record, sorted."""
        return sorted({y for f in self.facilities.values() for y in f.records})

    def changes(self, year, method, sector=None):
        """All computable changes in year, optionally for one sector only."""
        pool = self.by_sector.get(sector, []) if sector else self.facilities.values()
        return all_changes(pool, year, method)

    def top_changes(self, year, method, metric="absolute", k=10, direction="either"):
        """The k largest changes in year. Uses the heap (emissions.ranking)."""
        if direction not in DIRECTIONS:
            raise ValueError(f"direction must be one of {DIRECTIONS}")
        pool = self.changes(year, method)
        if direction == "increase":
            pool = [c for c in pool if c.abs_change > 0]
        elif direction == "decrease":
            pool = [c for c in pool if c.abs_change < 0]
        return top_k_heap(pool, k, metric)

    def facility_history(self, facility_id, method):
        """List of (year, EmissionChange or None) for every year of one facility."""
        f = self.get(facility_id)
        if f is None:
            return []
        return [(y, compute_change(f, y, method)) for y in self.years()]

    def sector_summary(self, year, method):
        """One dict per sector: facility count, net change, median % change.

        Sorted by net change, most negative (largest drop) first.
        """
        rows = []
        for sector, members in self.by_sector.items():
            ch = all_changes(members, year, method)
            if not ch:
                continue
            pcts = [c.pct_change for c in ch if c.pct_change is not None]
            rows.append({
                "sector": sector,
                "facilities": len(ch),
                "net_change_t": sum(c.abs_change for c in ch),
                "median_pct_change": median(pcts) if pcts else None,
                "increased": sum(c.abs_change > 0 for c in ch),
                "decreased": sum(c.abs_change < 0 for c in ch),
            })
        return sorted(rows, key=lambda r: r["net_change_t"])


__all__ = ["EmissionsDataset", "DIRECTIONS", "score"]
