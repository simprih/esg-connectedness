"""Percentile test, rejection rates and control of the DCC bootstrap (python/29)."""

import numpy as np
import pandas as pd
import pytest


def test_percentile_p_by_hand(script):
    percentile_p = script("29_dcc_bootstrap_tests").percentile_p
    draws = np.arange(1.0, 20)  # 19 draws: the smallest two-sided p-value is 2 / 20
    assert percentile_p(100, draws) == pytest.approx(0.1)
    assert percentile_p(-100, draws) == pytest.approx(0.1)
    assert percentile_p(10, draws) == 1


def test_control_on_known_samples(script):
    """A crisis gap reduced by a quarter is seen as such; far from zero, the level test rejects in every sample."""
    rng = np.random.default_rng(1)
    noise = rng.normal(0, 0.1, 999)
    null = pd.DataFrame({"crisis.mean": -4 + noise - noise.mean(), "D.mean": noise})
    no_gap = pd.DataFrame({"crisis.mean": np.full(50, -3.0), "D.mean": np.full(50, 1.0)})
    row = script("29_dcc_bootstrap_tests").control(null, no_gap)
    assert row["share_seen"] == pytest.approx(0.25)
    assert (row["level_rejections"], row["change_rejections"]) == (1, 1)
    assert row["level_low"] < 1 == row["level_high"]
