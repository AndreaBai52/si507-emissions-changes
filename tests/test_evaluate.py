"""The rebound check used as evidence in SPEC.md and shown in the app."""

from emissions.changes import yoy_change
from emissions.evaluate import is_rebound
from helpers import make_facility


def rebound(totals, year):
    return is_rebound(yoy_change(make_facility(1, totals), year))


def test_one_year_dip_then_recovery_is_a_rebound():
    assert rebound({2019: 100.0, 2020: 50.0, 2021: 100.0}, 2021)


def test_one_year_spike_then_recovery_is_a_rebound():
    assert rebound({2019: 100.0, 2020: 200.0, 2021: 105.0}, 2021)


def test_flat_emissions_are_not_a_rebound():
    # This was a real bug: flat years used to be marked as rebounds.
    assert not rebound({2019: 100.0, 2020: 101.0, 2021: 99.0}, 2021)


def test_lasting_change_is_not_a_rebound():
    assert not rebound({2019: 100.0, 2020: 50.0, 2021: 48.0}, 2021)


def test_steady_trend_is_not_a_rebound():
    assert not rebound({2019: 100.0, 2020: 80.0, 2021: 60.0}, 2021)


def test_missing_years_are_not_a_rebound():
    assert not rebound({2020: 50.0, 2021: 100.0}, 2021)


def test_all_zero_is_not_a_rebound():
    assert not rebound({2019: 0.0, 2020: 0.0, 2021: 0.0}, 2021)
