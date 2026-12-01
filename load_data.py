"""Load facility-level emissions from the EPA GHGRP multi-year summary file.

Data source: EPA Greenhouse Gas Reporting Program, "2023 Data Summary
Spreadsheets" (https://www.epa.gov/ghgreporting/data-sets), file
``ghgp_data_by_year_2023.xlsx``, sheet "Direct Point Emitters".

The sheet has three lines of notes above the header, one row per facility,
and one column per reporting year (2011-2023) named like
"2023 Total reported direct emissions". Units are metric tons CO2e (AR4 GWPs).
A blank cell means the facility did not report that year; it is NOT zero.
"""

import re
import sys

import pandas as pd

SHEET = "Direct Point Emitters"
HEADER_ROW = 3  # zero-based: rows 0-2 are notes
YEAR_COL = re.compile(r"^(\d{4}) Total reported direct emissions$")


def load_emissions(path):
    """Read the sheet and return (facilities, emissions).

    facilities: one row per facility with id, name, state, sector.
    emissions: long table with columns facility_id, year, emissions_tco2e.
               Only years a facility actually reported are included.
    """
    raw = pd.read_excel(path, sheet_name=SHEET, header=HEADER_ROW)

    year_cols = {c: int(m.group(1)) for c in raw.columns
                 if (m := YEAR_COL.match(str(c).strip()))}
    if not year_cols:
        raise ValueError("No year columns found; check the sheet format.")

    facilities = raw[["Facility Id", "Facility Name", "State",
                      "Latest Reported Industry Type (sectors)"]].rename(
        columns={"Facility Id": "facility_id",
                 "Facility Name": "name",
                 "State": "state",
                 "Latest Reported Industry Type (sectors)": "sector"})

    emissions = (raw[["Facility Id", *year_cols]]
                 .rename(columns={"Facility Id": "facility_id", **year_cols})
                 .melt(id_vars="facility_id", var_name="year",
                       value_name="emissions_tco2e")
                 .dropna(subset=["emissions_tco2e"]))
    emissions["emissions_tco2e"] = pd.to_numeric(emissions["emissions_tco2e"])
    emissions["year"] = emissions["year"].astype(int)
    return facilities, emissions


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "data/raw/ghgp_data_by_year_2023.xlsx"
    facilities, emissions = load_emissions(path)
    years = sorted(emissions["year"].unique())
    per_facility = emissions.groupby("facility_id").size()
    print(f"Loaded {len(facilities):,} facilities from '{SHEET}'")
    print(f"Loaded {len(emissions):,} facility-year emission records")
    print(f"Years covered: {years[0]}-{years[-1]}")
    print(f"Facilities reporting in all {len(years)} years: "
          f"{(per_facility == len(years)).sum():,}")


if __name__ == "__main__":
    main()
