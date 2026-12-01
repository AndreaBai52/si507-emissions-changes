"""Streamlit interface: three ways to explore U.S. facility emission changes.

Start with:  streamlit run app.py

Tabs:
    1. Biggest changes  -- top-k ranking for a year (uses the heap and the
                           3-year baseline from SPEC.md)
    2. Facility lookup  -- search one facility and see its full history
    3. Sector comparison -- net and median change by industry sector
"""

from pathlib import Path

import pandas as pd
import streamlit as st

from emissions.changes import METHODS
from emissions.dataset import EmissionsDataset
from emissions.evaluate import is_rebound
from emissions.facility import GAS_LABELS, GASES
from emissions.ranking import METRICS

PROCESSED = Path(__file__).resolve().parent / "data" / "processed"
METHOD_LABELS = {"baseline": "3-year baseline", "yoy": "Year over year"}
METRIC_LABELS = {"absolute": "Tons CO2e", "percent": "Percent"}
FIRST_YEAR = {"yoy": 2011, "baseline": 2013}


@st.cache_resource
def load_dataset():
    """Load the clean CSVs once per server process."""
    return EmissionsDataset.load(PROCESSED)


def fmt_pct(value):
    return "n/a" if value is None else f"{value:+.1f}%"


def change_rows(changes, other_ids=None):
    """Turn a list of EmissionChange into display rows."""
    rows = []
    for rank, c in enumerate(changes, start=1):
        f = c.facility
        row = {"Rank": rank, "Facility": f.name, "State": f.state,
               "Sector": f.sector, "Baseline (t)": round(c.baseline),
               "This year (t)": round(c.current),
               "Change (t)": round(c.abs_change),
               "Change (%)": fmt_pct(c.pct_change),
               "Main gas": GAS_LABELS[c.driver_gas()],
               "Rebound?": "yes" if is_rebound(c) else ""}
        if other_ids is not None:
            row["Also in other method's list?"] = "yes" if f.facility_id in other_ids else "no"
        rows.append(row)
    return pd.DataFrame(rows)


def rankings_tab(ds):
    st.subheader("Which facilities changed the most?")
    c1, c2, c3 = st.columns(3)
    method = c1.radio("Compare with", METHODS, index=1,
                      format_func=METHOD_LABELS.get, key="r_method")
    metric = c2.radio("Rank by", METRICS, format_func=METRIC_LABELS.get,
                      key="r_metric")
    direction = c3.radio("Direction", ["either", "increase", "decrease"],
                         key="r_dir")
    c4, c5 = st.columns(2)
    year = c4.selectbox("Year", list(range(2023, FIRST_YEAR[method] - 1, -1)),
                        key="r_year")
    k = c5.slider("How many facilities (k)", 5, 100, 20, key="r_k")

    top = ds.top_changes(year, method, metric, k, direction)
    other = "yoy" if method == "baseline" else "baseline"
    other_ids = {c.facility.facility_id
                 for c in ds.top_changes(year, other, metric, k, direction)}
    compared = len(ds.changes(year, method))
    st.caption(f"{compared:,} facilities had enough data to compare in {year}. "
               f"'Rebound' means {year - 1} was more than 10% away from {year - 2}, "
               f"and {year} is back within 10% of {year - 2}: the previous year "
               f"was the unusual one.")
    if not top:
        st.info("No facilities match these settings.")
        return
    table = change_rows(top, other_ids)
    st.dataframe(table, hide_index=True, width="stretch")
    rebounds = (table["Rebound?"] == "yes").sum()
    st.write(f"**{rebounds} of {len(table)}** facilities in this list are rebounds. "
             f"Switch between the two methods to see how the list changes.")


def facility_tab(ds):
    st.subheader("Look up one facility")
    text = st.text_input("Facility name contains", "Scherer")
    matches = ds.search(text)
    if not matches:
        st.info("No facility name contains that text.")
        return
    fid = st.selectbox("Choose a facility", [m.facility_id for m in matches],
                       format_func=lambda i: f"{ds.get(i).name} ({ds.get(i).state}, id {i})")
    f = ds.get(fid)
    st.write(f"**Sector:** {f.sector}  |  **Years reported:** "
             f"{len(f.records)} of {len(ds.years())}")

    years = f.reported_years()
    gases = pd.DataFrame({GAS_LABELS[g]: [f.records[y].gas(g) for y in years]
                          for g in GASES}, index=[str(y) for y in years])
    st.area_chart(gases, y_label="Metric tons CO2e")

    yoy = dict(ds.facility_history(f.facility_id, "yoy"))
    base = dict(ds.facility_history(f.facility_id, "baseline"))
    rows = []
    for y in ds.years():
        total = f.total(y)
        rows.append({"Year": y,
                     "Total (t)": "not reported" if total is None else f"{total:,.0f}",
                     "Year-over-year": fmt_pct(yoy[y].pct_change) if yoy[y] else "",
                     "vs. 3-year baseline": fmt_pct(base[y].pct_change) if base[y] else "",
                     "Rebound?": "yes" if yoy[y] and is_rebound(yoy[y]) else ""})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    st.caption("A blank change means a year needed for the comparison was not reported.")


def sector_tab(ds):
    st.subheader("How did each sector change?")
    c1, c2, c3 = st.columns(3)
    method = c1.radio("Compare with", METHODS, index=1,
                      format_func=METHOD_LABELS.get, key="s_method")
    year = c2.selectbox("Year", list(range(2023, FIRST_YEAR[method] - 1, -1)),
                        key="s_year")
    min_n = c3.slider("Hide sectors with fewer facilities than", 1, 100, 20,
                      key="s_min")
    rows = [r for r in ds.sector_summary(year, method) if r["facilities"] >= min_n]
    if not rows:
        st.info("No sector has that many facilities.")
        return
    table = pd.DataFrame(rows)
    chart = table.set_index("sector")["net_change_t"] / 1e6
    st.bar_chart(chart, y_label="Net change (million t CO2e)", horizontal=True)
    table["net_change_t"] = table["net_change_t"].round()
    table["median_pct_change"] = table["median_pct_change"].map(fmt_pct)
    table.columns = ["Sector", "Facilities", "Net change (t)", "Median change",
                     "Increased", "Decreased"]
    st.dataframe(table, hide_index=True, width="stretch")
    st.caption("Combined sectors such as 'Other,Waste' are their own group.")


def main():
    st.set_page_config(page_title="Emission changes", layout="wide")
    st.title("Unusual changes in U.S. facility emissions, 2010-2023")
    st.caption("Source: EPA Greenhouse Gas Reporting Program, direct emitters.")
    if not (PROCESSED / "emissions.csv").exists():
        st.error("Clean data not found. Run `python -m emissions.build` first.")
        st.stop()
    ds = load_dataset()
    tab1, tab2, tab3 = st.tabs(["Biggest changes", "Facility lookup",
                                "Sector comparison"])
    with tab1:
        rankings_tab(ds)
    with tab2:
        facility_tab(ds)
    with tab3:
        sector_tab(ds)


main()
