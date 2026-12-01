"""Change detection: year-over-year vs. 3-year baseline."""

import pytest

from emissions.changes import (all_changes, baseline_change, compute_change,
                               yoy_change)
from emissions.facility import AnnualEmissions, Facility
from emissions.ranking import top_k_heap
from helpers import make_facility


def test_yoy_compares_with_previous_year():
    f = make_facility(1, {2015: 100.0, 2016: 150.0})
    c = yoy_change(f, 2016)
    assert c.baseline == 100.0
    assert c.abs_change == 50.0
    assert c.pct_change == pytest.approx(50.0)


def test_baseline_is_mean_of_previous_three_years():
    f = make_facility(1, {2013: 90.0, 2014: 100.0, 2015: 110.0, 2016: 200.0})
    c = baseline_change(f, 2016)
    assert c.baseline == pytest.approx(100.0)
    assert c.abs_change == pytest.approx(100.0)


def test_baseline_ignores_years_older_than_three():
    f = make_facility(1, {2012: 10_000.0, 2013: 100.0, 2014: 100.0,
                          2015: 100.0, 2016: 100.0})
    assert baseline_change(f, 2016).abs_change == pytest.approx(0.0)


def test_yoy_is_none_when_previous_year_missing():
    f = make_facility(1, {2014: 100.0, 2016: 150.0})
    assert yoy_change(f, 2016) is None


def test_baseline_is_strict_about_missing_years():
    # 2014 is missing, so the 3-year baseline for 2016 cannot be computed.
    f = make_facility(1, {2013: 100.0, 2015: 100.0, 2016: 150.0})
    assert baseline_change(f, 2016) is None


def test_current_year_missing_gives_none():
    f = make_facility(1, {2013: 1.0, 2014: 1.0, 2015: 1.0})
    assert baseline_change(f, 2016) is None
    assert yoy_change(f, 2016) is None


def test_percent_change_undefined_when_baseline_is_zero():
    f = make_facility(1, {2015: 0.0, 2016: 500.0})
    c = yoy_change(f, 2016)
    assert c.abs_change == 500.0
    assert c.pct_change is None


def test_gas_changes_add_up_and_name_the_driver():
    f = Facility(1, "A", "MI", "Chemicals")
    f.add(AnnualEmissions(2015, 100.0, co2=80.0, ch4=20.0))
    f.add(AnnualEmissions(2016, 70.0, co2=70.0))
    c = yoy_change(f, 2016)
    assert sum(c.gas_changes.values()) == pytest.approx(c.abs_change)
    assert c.gas_changes["ch4"] == pytest.approx(-20.0)
    assert c.driver_gas() == "ch4"  # CH4 fell by 20, CO2 by only 10


def test_unknown_method_raises():
    with pytest.raises(ValueError):
        compute_change(make_facility(1, {2015: 1.0, 2016: 1.0}), 2016, "median")


def test_all_changes_skips_facilities_without_data():
    a = make_facility(1, {2015: 1.0, 2016: 2.0})
    b = make_facility(2, {2016: 2.0})
    assert [c.facility.facility_id for c in all_changes([a, b], 2016, "yoy")] == [1]


def test_baseline_does_not_flag_a_rebound_but_yoy_does():
    """The reason for the main design decision, as a test.

    `blip` dips for one year (2015) and returns to normal in 2016.
    `real` has a genuine, lasting increase in 2016.
    Year-over-year ranks the rebound as the biggest change in 2016.
    The 3-year baseline ranks the real increase first.
    """
    blip = make_facility(1, {2012: 100.0, 2013: 100.0, 2014: 100.0,
                             2015: 40.0, 2016: 100.0})
    real = make_facility(2, {2012: 100.0, 2013: 100.0, 2014: 100.0,
                             2015: 100.0, 2016: 150.0})
    facilities = [blip, real]

    yoy_top = top_k_heap(all_changes(facilities, 2016, "yoy"), 1, "percent")
    base_top = top_k_heap(all_changes(facilities, 2016, "baseline"), 1, "percent")

    assert yoy_top[0].facility is blip   # +150%: a false alarm
    assert base_top[0].facility is real  # +50% vs. a rebound of only +25%
