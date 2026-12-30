"""Synthetic data (python/00), and the data scripts (python/01 and 02) run on them."""

import numpy as np
import pandas as pd
import pytest

import config


@pytest.fixture(scope="module")
def synthetic(script, tmp_path_factory):
    """Raw files written in a temporary folder, then daily prices and weekly series built from them."""
    folder = tmp_path_factory.mktemp("synthetic")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(config, "SYNTHETIC", True)
        patch.setattr(config, "SYNTHETIC_DIR", folder)
        patch.setattr(config, "RAW_DIR", folder / "raw")
        patch.setattr(config, "PROCESSED_DIR", folder / "processed")
        patch.setattr(config, "BLOOMBERG_FILE", folder / "raw" / "bloomberg_daily.xlsx")
        for name in ("00_generate_synthetic_data", "01_build_daily_prices", "02_build_weekly_series"):
            script(name).main()
    return folder


def test_sample_has_the_size_of_the_real_one(synthetic):
    prices = pd.read_csv(synthetic / "processed" / "daily_prices_price.csv", index_col="date")
    weekly = pd.read_csv(synthetic / "processed" / "weekly_log_rv_price.csv", index_col="date")
    assert prices.shape == (4205, 17)
    assert weekly.shape == (840, 17)
    assert list(prices.columns) == config.ASSET_ORDER


def test_pipeline_finds_the_simulated_volatility(synthetic):
    """From the raw files to the weekly series, nothing is lost: the measured log volatility is the simulated one."""
    measured = pd.read_csv(synthetic / "processed" / "weekly_log_rv_price.csv", index_col="date")
    true = pd.read_csv(synthetic / config.SYNTHETIC_LOG_RV_FILE, index_col="date").loc[measured.index, measured.columns]
    np.testing.assert_allclose(measured, true, atol=1e-5)


def test_esg_indices_follow_their_parent(synthetic):
    returns = pd.read_csv(synthetic / "processed" / "weekly_returns_price.csv", index_col="date")
    assert min(returns[esg].corr(returns[parent]) for esg, parent in config.TWINS.items()) > 0.9


def test_known_gap(script):
    """Without the injected advantage every gap is zero; with it, all gaps are negative and wider in crises."""
    module = script("00_generate_synthetic_data")
    coef = module.lag_matrix()
    theta = module.gfevd(coef, module.shock_covariance("calm"), config.SYNTHETIC_HORIZON)
    np.testing.assert_allclose(theta.sum(axis=1), 100)
    calm, crisis = (module.esg_gaps(coef, module.shock_covariance(r)) for r in module.REGIMES)
    assert (crisis < calm).all() and (calm < 0).all()
    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(config.SYNTHETIC_ESG_CUT, "calm", dict.fromkeys(config.TWINS.values(), 0))
        np.testing.assert_allclose(module.esg_gaps(coef, module.shock_covariance("calm")), 0, atol=1e-10)


def test_real_folders_are_never_written(script):
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(config, "SYNTHETIC", False)
        with pytest.raises(SystemExit):
            script("00_generate_synthetic_data").main()
