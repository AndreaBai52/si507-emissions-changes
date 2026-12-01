"""Small hand-made facilities so tests do not depend on the real data."""

from emissions.facility import AnnualEmissions, Facility


def make_facility(fid, totals, sector="Power Plants", name=None, state="MI"):
    """Facility whose emissions are all CO2. totals maps year -> total."""
    f = Facility(fid, name or f"Facility {fid}", state, sector)
    for year, total in totals.items():
        f.add(AnnualEmissions(year, total, co2=total))
    return f
