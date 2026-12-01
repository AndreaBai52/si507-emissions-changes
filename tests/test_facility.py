"""Invariants of AnnualEmissions and Facility (see their docstrings)."""

import pytest

from emissions.facility import AnnualEmissions, Facility
from helpers import make_facility


def test_valid_record_keeps_gas_values():
    r = AnnualEmissions(2015, 100.0, co2=70, ch4=20, n2o=5, fluorinated=5)
    assert r.gas("ch4") == 20
    assert r.gas_sum() == 100


@pytest.mark.parametrize("year", [2009, 2024])
def test_year_outside_range_is_rejected(year):
    with pytest.raises(ValueError):
        AnnualEmissions(year, 10.0, co2=10.0)


def test_negative_value_is_rejected():
    with pytest.raises(ValueError):
        AnnualEmissions(2015, -5.0, co2=-5.0)


def test_gases_must_add_up_to_total():
    with pytest.raises(ValueError):
        AnnualEmissions(2015, 100.0, co2=50.0)


def test_small_rounding_difference_is_allowed():
    AnnualEmissions(2015, 100.0, co2=99.5)  # within the 1-ton tolerance


def test_unknown_gas_name_raises():
    with pytest.raises(KeyError):
        AnnualEmissions(2015, 1.0, co2=1.0).gas("ozone")


def test_missing_year_is_none_not_zero():
    f = make_facility(1, {2015: 100.0, 2017: 120.0})
    assert f.total(2016) is None
    assert f.total(2015) == 100.0
    assert f.reported_years() == [2015, 2017]


def test_zero_emissions_is_different_from_missing():
    f = make_facility(1, {2015: 0.0})
    assert f.total(2015) == 0.0
    assert f.total(2016) is None


def test_duplicate_year_is_rejected():
    f = Facility(1, "A", "MI", "Waste")
    f.add(AnnualEmissions(2015, 1.0, co2=1.0))
    with pytest.raises(ValueError):
        f.add(AnnualEmissions(2015, 2.0, co2=2.0))


def test_has_years():
    f = make_facility(1, {2015: 1.0, 2016: 1.0})
    assert f.has_years([2015, 2016])
    assert not f.has_years([2015, 2016, 2017])
