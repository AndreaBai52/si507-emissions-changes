"""EmissionsDataset queries, plus checks on the real processed data."""

from pathlib import Path

import pandas as pd
import pytest

from emissions.build import clean_year
from emissions.dataset import EmissionsDataset
from emissions.ranking import top_k_sorted
from helpers import make_facility

PROCESSED = Path(__file__).resolve().parent.parent / "data" / "processed"


@pytest.fixture
def small():
    return EmissionsDataset([
        make_facility(1, {2015: 100.0, 2016: 200.0}, "Waste", "Big Landfill"),
        make_facility(2, {2015: 100.0, 2016: 10.0}, "Waste", "Small landfill"),
        make_facility(3, {2015: 50.0, 2016: 55.0}, "Other,Waste", "Mixed Site"),
        make_facility(4, {2016: 999.0}, "Metals", "New Mill"),
    ])


def test_duplicate_ids_are_rejected():
    with pytest.raises(ValueError):
        EmissionsDataset([make_facility(1, {}), make_facility(1, {})])


def test_get_by_id(small):
    assert small.get(3).name == "Mixed Site"
    assert small.get(42) is None


def test_combined_sector_is_its_own_group(small):
    assert sorted(small.by_sector) == ["Metals", "Other,Waste", "Waste"]
    assert [f.facility_id for f in small.by_sector["Waste"]] == [1, 2]


def test_search_is_case_insensitive(small):
    assert [f.facility_id for f in small.search("LANDFILL")] == [1, 2]
    assert small.search("   ") == []


def test_direction_filter(small):
    assert [c.facility.facility_id for c in small.top_changes(2016, "yoy", k=5,
            direction="increase")] == [1, 3]
    assert [c.facility.facility_id for c in small.top_changes(2016, "yoy", k=5,
            direction="decrease")] == [2]
    with pytest.raises(ValueError):
        small.top_changes(2016, "yoy", direction="up")


def test_sector_summary(small):
    rows = {r["sector"]: r for r in small.sector_summary(2016, "yoy")}
    assert rows["Waste"]["facilities"] == 2
    assert rows["Waste"]["net_change_t"] == pytest.approx(10.0)  # +100 - 90
    assert rows["Waste"]["increased"] == 1 and rows["Waste"]["decreased"] == 1
    assert "Metals" not in rows  # New Mill has no 2015 value


def test_facility_history_marks_years_without_a_change(small):
    history = dict(small.facility_history(1, "yoy"))
    assert history[2015] is None
    assert history[2016].abs_change == 100.0


def test_clean_year_handles_missing_columns_blanks_and_negatives():
    raw = pd.DataFrame({
        "Facility Id": [1, 2, 3],
        "Total reported direct emissions": [10.0, -5.0, 7.0],
        "CO2 emissions (non-biogenic)": [8.0, -5.0, None],
        "Methane (CH4) emissions": [2.0, 0.0, 3.0],
        "HFC emissions": [0.0, 0.0, 4.0],
        # no N2O column and no other fluorinated columns, like the 2010 file
    })
    clean, dropped = clean_year(raw, 2010)
    assert dropped == 1
    assert list(clean["facility_id"]) == [1, 3]
    row3 = clean.iloc[1]
    assert (row3["co2"], row3["n2o"], row3["fluorinated"]) == (0.0, 0.0, 4.0)


# ---------------------------------------------------------------------------
# Real data (skipped if data/processed has not been built)
# ---------------------------------------------------------------------------

needs_data = pytest.mark.skipif(not (PROCESSED / "emissions.csv").exists(),
                                reason="run `python -m emissions.build` first")


@pytest.fixture(scope="module")
def real():
    return EmissionsDataset.load(PROCESSED)


@needs_data
def test_real_data_loads_with_all_invariants(real):
    # Every AnnualEmissions checked its invariants while loading.
    assert len(real) == 8778
    assert real.years() == list(range(2010, 2024))


@needs_data
@pytest.mark.parametrize("year", [2014, 2020, 2023])
@pytest.mark.parametrize("method", ["yoy", "baseline"])
def test_real_data_heap_matches_sort(real, year, method):
    pool = real.changes(year, method)
    for metric in ("absolute", "percent"):
        heap_ids = [c.facility.facility_id
                    for c in real.top_changes(year, method, metric, 25)]
        sort_ids = [c.facility.facility_id for c in top_k_sorted(pool, 25, metric)]
        assert heap_ids == sort_ids
