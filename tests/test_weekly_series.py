"""Weekly returns and realized volatility (python/02)."""

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def daily_returns():
    """Three full Friday-to-Thursday weeks of daily log returns for two assets."""
    days = pd.bdate_range("2024-01-05", "2024-01-25")
    values = np.random.default_rng(1).normal(0, 0.01, (len(days), 2))
    return pd.DataFrame(values, index=days, columns=["a", "b"])


def test_weekly_returns(script, daily_returns):
    weekly = script("02_build_weekly_series").weekly_returns(daily_returns)
    assert list(weekly.index) == list(pd.to_datetime(["2024-01-11", "2024-01-18", "2024-01-25"]))
    # A weekly log return is the log price change from one Thursday to the next
    prices = np.exp(daily_returns.cumsum())
    thursdays = prices.loc[weekly.index]
    np.testing.assert_allclose(weekly.iloc[1:], np.log(thursdays / thursdays.shift()).iloc[1:])
    np.testing.assert_allclose(weekly.iloc[0], np.log(thursdays.iloc[0]))


def test_realized_volatility(script):
    days = pd.bdate_range("2024-01-05", "2024-01-11")
    returns = pd.DataFrame({"a": [0.03, 0.0, -0.04, 0.0, 0.0]}, index=days)
    log_rv = script("02_build_weekly_series").weekly_log_rv(returns)
    assert np.exp(log_rv.loc["2024-01-11", "a"]) == pytest.approx(0.05)


def test_incomplete_week_inside_the_sample_is_refused(script, daily_returns):
    with pytest.raises(ValueError, match="incomplete weeks"):
        script("02_build_weekly_series").full_weeks(daily_returns.drop(pd.Timestamp("2024-01-16")))


def test_partial_weeks_at_the_edges_are_dropped(script, daily_returns):
    full = script("02_build_weekly_series").full_weeks(daily_returns.iloc[2:-1])
    assert full.tolist() == [False, True, False]


def test_zero_volatility_is_refused(script):
    module = script("02_build_weekly_series")
    days = pd.bdate_range("2024-01-05", "2024-01-11")
    with np.errstate(divide="ignore"):
        log_rv = module.weekly_log_rv(pd.DataFrame({"a": np.zeros(5)}, index=days))
    with pytest.raises(ValueError, match="infinite"):
        module.check_weekly(log_rv, "log_rv")
