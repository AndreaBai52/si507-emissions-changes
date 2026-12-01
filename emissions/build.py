"""Turn the raw EPA Excel files into two clean CSV files.

Inputs (in data/raw/):
    ghgp_data_2010.xlsx ... ghgp_data_2023.xlsx  -- one file per year; gives the
        total and the emissions of each gas for every facility that year.
    ghgp_data_by_year_2023.xlsx                  -- multi-year summary; gives the
        latest name, state and sector of each facility, and a second copy of
        the 2011-2023 totals that we use as a cross-check.

Outputs (in data/processed/):
    facilities.csv -- facility_id, name, state, sector
    emissions.csv  -- facility_id, year, total, co2, ch4, n2o, fluorinated

Run once with:  python -m emissions.build
Reading the 15 Excel files takes about half a minute; the app reads the CSVs.
"""

import sys
from pathlib import Path

import pandas as pd

from emissions.facility import FIRST_YEAR, LAST_YEAR

RAW_DIR = Path("data/raw")
OUT_DIR = Path("data/processed")
HEADER_ROW = 3  # rows 0-2 of every sheet are notes

# The first sheet was renamed in 2018, so we look for either name.
SHEET_NAMES = ("Direct Emitters", "Direct Point Emitters")

GAS_COLUMNS = {
    "CO2 emissions (non-biogenic)": "co2",
    "Methane (CH4) emissions": "ch4",
    "Nitrous Oxide (N2O) emissions": "n2o",
}
FLUORINATED_COLUMNS = [
    "HFC emissions", "PFC emissions", "SF6 emissions", "NF3 emissions",
    "Other Fully Fluorinated GHG emissions", "HFE emissions",
    "Very Short-lived Compounds emissions", "Other GHGs (metric tons CO2e)",
]
TOTAL_COLUMN = "Total reported direct emissions"


def read_sheet(path):
    """Read the direct-emitter sheet of one EPA file, with stripped column names."""
    xl = pd.ExcelFile(path)
    sheet = next((s for s in SHEET_NAMES if s in xl.sheet_names), None)
    if sheet is None:
        raise ValueError(f"{path}: none of {SHEET_NAMES} found in {xl.sheet_names}")
    df = pd.read_excel(xl, sheet_name=sheet, header=HEADER_ROW)
    df.columns = [str(c).strip() for c in df.columns]
    return df


def clean_year(raw, year):
    """Return (clean rows, number of rows dropped) for one yearly sheet.

    Cleaning rules:
        * Gas columns missing from the sheet count as 0 (2010 has fewer columns).
        * A blank gas cell is 0: the facility reported, but not that gas.
        * A row whose total or any gas is negative is dropped (invalid report).
    """
    out = pd.DataFrame({"facility_id": raw["Facility Id"].astype(int),
                        "year": year,
                        "total": pd.to_numeric(raw[TOTAL_COLUMN])})
    for column, short in GAS_COLUMNS.items():
        if column in raw.columns:
            out[short] = pd.to_numeric(raw[column]).fillna(0)
        else:
            out[short] = 0.0
    fluorinated = [pd.to_numeric(raw[c]).fillna(0)
                   for c in FLUORINATED_COLUMNS if c in raw.columns]
    out["fluorinated"] = sum(fluorinated) if fluorinated else 0.0

    numbers = out[["total", "co2", "ch4", "n2o", "fluorinated"]]
    valid = numbers.notna().all(axis=1) & (numbers >= 0).all(axis=1)
    return out[valid].reset_index(drop=True), int((~valid).sum())


def facility_metadata(summary, yearly_raw):
    """Return one row per facility: id, name, state, sector.

    Use the multi-year summary (latest name and sector) when the facility is in
    it; otherwise use the most recent yearly file that contains the facility.
    """
    meta = summary[["Facility Id", "Facility Name", "State",
                    "Latest Reported Industry Type (sectors)"]].copy()
    meta.columns = ["facility_id", "name", "state", "sector"]
    known = set(meta["facility_id"])
    extra = []
    for year in sorted(yearly_raw, reverse=True):
        raw = yearly_raw[year]
        rows = raw[~raw["Facility Id"].isin(known)]
        part = rows[["Facility Id", "Facility Name", "State",
                     "Industry Type (sectors)"]].copy()
        part.columns = meta.columns
        extra.append(part)
        known |= set(part["facility_id"])
    meta = pd.concat([meta, *extra], ignore_index=True)
    meta["sector"] = meta["sector"].fillna("Unknown")
    meta["state"] = meta["state"].fillna("")
    return meta


def cross_check(emissions, summary):
    """Count facility-years where the yearly file and the summary differ by >1 t."""
    year_cols = {c: int(c[:4]) for c in summary.columns
                 if c.endswith(TOTAL_COLUMN) and c[:4].isdigit()}
    long = (summary[["Facility Id", *year_cols]]
            .rename(columns={"Facility Id": "facility_id", **year_cols})
            .melt(id_vars="facility_id", var_name="year", value_name="summary_total")
            .dropna())
    both = emissions.merge(long, on=["facility_id", "year"])
    return int(((both["total"] - both["summary_total"]).abs() > 1).sum())


def build(raw_dir=RAW_DIR, out_dir=OUT_DIR):
    """Read every raw file, clean it, write the two CSVs, and return a report."""
    raw_dir, out_dir = Path(raw_dir), Path(out_dir)
    yearly_raw, frames, dropped = {}, [], 0
    for year in range(FIRST_YEAR, LAST_YEAR + 1):
        raw = read_sheet(raw_dir / f"ghgp_data_{year}.xlsx")
        yearly_raw[year] = raw
        clean, n_dropped = clean_year(raw, year)
        frames.append(clean)
        dropped += n_dropped
    emissions = pd.concat(frames, ignore_index=True)

    summary = read_sheet(raw_dir / "ghgp_data_by_year_2023.xlsx")
    meta = facility_metadata(summary, yearly_raw)

    out_dir.mkdir(parents=True, exist_ok=True)
    meta.to_csv(out_dir / "facilities.csv", index=False)
    emissions.to_csv(out_dir / "emissions.csv", index=False)
    return {"facilities": len(meta), "records": len(emissions),
            "dropped_negative": dropped,
            "differ_from_summary": cross_check(emissions, summary)}


if __name__ == "__main__":
    report = build(*sys.argv[1:3])
    print(f"Facilities: {report['facilities']:,}")
    print(f"Facility-year records: {report['records']:,}")
    print(f"Rows dropped (negative values): {report['dropped_negative']}")
    print(f"Facility-years where yearly file and summary differ by >1 t: "
          f"{report['differ_from_summary']}")
