"""Calendar-shift test, Newey-West regression and block bootstrap (python/11), power calculation (python/18)."""

import numpy as np
import pytest


@pytest.fixture
def gap_and_calendar():
    """A persistent weekly gap and a crisis calendar of two episodes."""
    rng = np.random.default_rng(2)
    gap = np.empty(200)
    gap[0] = 0
    for t in range(1, 200):
        gap[t] = 0.9 * gap[t - 1] + rng.normal()
    crisis = np.zeros(200)
    crisis[20:45] = crisis[120:140] = 1
    return gap, crisis


def test_gap_by_hand(script):
    assert script("11_crisis_calm_tests").gap(np.array([1.0, 2, 3, 10]), np.array([1.0, 1, 0, np.nan])) == -1.5


def test_shift_invariance(script, gap_and_calendar):
    """Moving the gap and the calendar together changes neither D nor its p-value."""
    shift_test = script("11_crisis_calm_tests").shift_test
    gap, crisis = gap_and_calendar
    d, p, p_far = shift_test(gap, crisis)
    moved, p_moved, p_far_moved = shift_test(np.roll(gap, 37), np.roll(crisis, 37))
    np.testing.assert_allclose(moved, d, atol=1e-12)
    assert (p_moved, p_far_moved) == (p, p_far)


def test_shift_p_value_by_hand(script):
    """One crisis week out of five, on the largest value: only the true calendar is that extreme."""
    d, p, _ = script("11_crisis_calm_tests").shift_test(np.array([5.0, 0, 0, 0, 0]), np.array([1.0, 0, 0, 0, 0]))
    np.testing.assert_allclose(d, [5, -1.25, -1.25, -1.25, -1.25])
    assert p == 1 / 5


def test_removed_crisis_has_no_influence(script, gap_and_calendar):
    """The values of the weeks of a removed crisis enter neither D nor the shifted calendars."""
    shift_test = script("11_crisis_calm_tests").shift_test
    gap, crisis = gap_and_calendar
    crisis[20:45] = np.nan
    d, p, p_far = shift_test(gap, crisis)
    changed = gap.copy()
    changed[20:45] = 1000
    d_changed, p_changed, p_far_changed = shift_test(changed, crisis)
    np.testing.assert_array_equal(d_changed, d)
    assert len(d) == 175
    assert (p_changed, p_far_changed) == (p, p_far)


def test_ols_gap_identity(script, gap_and_calendar):
    """The slope on the crisis dummy equals D, also when the weeks of a crisis are removed."""
    module = script("11_crisis_calm_tests")
    gap, crisis = gap_and_calendar
    dropped = crisis.copy()
    dropped[20:45] = np.nan
    for calendar in (crisis, dropped):
        assert module.newey_west(gap, calendar, 10)["b"] == pytest.approx(module.gap(gap, calendar))


def test_bootstrap_reproducibility(script, gap_and_calendar):
    module = script("11_crisis_calm_tests")
    gap, _ = gap_and_calendar

    def draw(seed):
        return module.bootstrap_mean(gap, module.block_indices(len(gap), 20, 199, np.random.default_rng(seed)))

    assert draw(3) == draw(3)
    assert draw(3) != draw(4)


def test_blocks_are_consecutive_and_wrap_around(script):
    idx = script("11_crisis_calm_tests").block_indices(50, 10, 20, np.random.default_rng(5))
    assert idx.shape == (20, 50)
    steps = np.diff(idx.reshape(20, 5, 10), axis=2) % 50
    assert (steps == 1).all()


def test_power_uses_the_same_statistic(script, gap_and_calendar):
    """The matrix form of D(k) used for the power gives the values of the test itself."""
    gap, crisis = gap_and_calendar
    d, _, _ = script("11_crisis_calm_tests").shift_test(gap, crisis)
    np.testing.assert_allclose(script("18_power_analysis").shift_weights(crisis) @ gap, d, atol=1e-12)
