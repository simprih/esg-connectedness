"""Classification of the weeks (python/06) and the crisis calendar of the repository."""

import pandas as pd
import pytest

import config


def crises(*rows):
    table = pd.DataFrame(rows, columns=["crisis", "start", "end"])
    return table.assign(start=pd.to_datetime(table.start), end=pd.to_datetime(table.end))


@pytest.mark.parametrize("start, end, expected", [
    ("2024-01-11", "2024-01-11", True),  # the Thursday that closes the week
    ("2024-01-05", "2024-01-05", True),  # the Friday that opens it
    ("2024-01-04", "2024-01-04", False),  # the Thursday before
    ("2024-01-12", "2024-01-20", False),  # the Friday after
    ("2024-01-06", "2024-01-07", False),  # a weekend has no trading day
])
def test_week_boundaries(script, start, end, expected):
    is_crisis = script("06_count_crisis_weeks").is_crisis_week
    assert is_crisis(pd.Timestamp("2024-01-11"), pd.Timestamp(start), pd.Timestamp(end)) == expected


def test_crisis_overlap(script):
    weeks = pd.date_range("2024-01-11", periods=4, freq=config.WEEK_RULE)
    flags, n_overlapping = script("06_count_crisis_weeks").crisis_flags(
        weeks, crises(("old", "2024-01-08", "2024-01-23"), ("new", "2024-01-22", "2024-01-30")))
    # The third week belongs to both and goes to the crisis that starts
    assert n_overlapping == 1
    assert flags.old.tolist() == [True, True, False, False]
    assert flags.new.tolist() == [False, False, True, True]


def test_crisis_calendar():
    table = pd.read_csv(config.CRISIS_FILE, parse_dates=["start", "end"])
    assert (table.start < table.end).all()
    assert set(table.window) == {config.CRISIS_WINDOW_MAIN, config.CRISIS_WINDOW_ROBUST}
    assert set(table.crisis) == set(config.CRISIS_LABELS)
    assert not table.isna().any().any()
    assert not table.apply(lambda c: c.astype(str).str.contains("to be sourced")).any().any()
