"""Tests on the ESG minus parent correlation gap with the DCC-GARCH estimated again on simulated returns (R/28).

They carry the estimation uncertainty of the whole model, unlike the tests of 17. The samples without a true gap in crisis
weeks show how often the DCC still finds one: the test of the crisis level means something only if this is rare."""

import importlib

import numpy as np
import pandas as pd
from scipy.stats import binomtest, norm
from statsmodels.stats.multitest import multipletests

import config

tests = importlib.import_module("11_crisis_calm_tests")  # a module name cannot start with a digit in an import statement
dcc = importlib.import_module("17_dcc_crisis_tests")
level_test = importlib.import_module("25_crisis_gap_level")
LEVEL = "price"
SERIES = ["mean", *config.TWINS.values()]


def percentile_p(observed, draws):
    """Two-sided p-value from the ranks of the observed value among the draws, which need not be centered on zero."""
    tail = min((draws >= observed).sum(), (draws <= observed).sum())
    return min(1.0, 2 * (1 + tail) / (len(draws) + 1))


def series_tests(gap, crisis, draws, name):
    """Crisis minus calm difference, crisis level and full-period mean of one gap against its simulated values."""
    change, full = tests.gap(gap, crisis), gap.mean()
    crisis_gap = level_test.crisis_mean(gap, crisis)
    level = level_test.simulated_test(crisis_gap, draws[f"crisis.{name}"].to_numpy())
    null_change = draws[f"D.{name}"].to_numpy()
    sd = draws[f"full.{name}"].std()
    margin = norm.ppf(1 - config.TEST_ALPHA / 2) * sd
    return {"series": name, "D": change, "p_change": percentile_p(change, null_change), "D_null_mean": null_change.mean(),
            "D_null_sd": null_change.std(ddof=1), "crisis_gap": crisis_gap, "p_crisis": level["p_simulated"],
            "crisis_ci_low": level["ci_low"], "crisis_ci_high": level["ci_high"], "full_period_gap": full,
            "p_full": 2 * norm.sf(abs(full) / sd), "full_ci_low": full - margin, "full_ci_high": full + margin}


def rejection_rate(p_values):
    rejected = (np.asarray(p_values) <= config.TEST_ALPHA).sum()
    low, high = binomtest(int(rejected), len(p_values)).proportion_ci(1 - config.TEST_ALPHA, "exact")
    return rejected / len(p_values), low, high


def control(null, no_gap):
    """Both tests on the samples without a gap in crisis weeks, and the share of its disappearance that the DCC sees."""
    level_p = [level_test.simulated_test(m, null["crisis.mean"].to_numpy())["p_simulated"] for m in no_gap["crisis.mean"]]
    change_p = [percentile_p(d, null["D.mean"].to_numpy()) for d in no_gap["D.mean"]]
    row = {"samples": len(no_gap), "crisis_gap_with": null["crisis.mean"].mean(),
           "crisis_gap_without": no_gap["crisis.mean"].mean()}
    row["share_seen"] = 1 - row["crisis_gap_without"] / row["crisis_gap_with"]
    for test, p in (("level", level_p), ("change", change_p)):
        row |= dict(zip((f"{test}_rejections", f"{test}_low", f"{test}_high"), rejection_rate(p)))
    return row


def main():
    draws = pd.read_csv(config.PROCESSED_DIR / config.DCC_TEST_B_DRAWS_FILE.format(level=LEVEL))
    failed = int((draws.converged == 0).sum())
    draws = draws[draws.converged == 1]
    null, no_gap = draws[draws.process == "dcc"], draws[draws.process == "no_crisis_gap"]
    measures, periods = dcc.read_inputs(config.DCC_MAIN_SPEC)
    crisis = tests.crisis_indicator(periods[config.CRISIS_WINDOW_MAIN])

    table = pd.DataFrame([series_tests(measures[f"delta_{name}"].to_numpy(), crisis, null, name) for name in SERIES])
    pairs = table.series != "mean"
    for column in ("p_change", "p_crisis", "p_full"):
        table.loc[pairs, f"{column}_holm"] = multipletests(table.loc[pairs, column], method="holm")[1]
    checks = control(null, no_gap)
    table.to_csv(config.TABLES_DIR / config.DCC_TEST_B_FILE.format(level=LEVEL), index=False)
    pd.DataFrame([checks]).to_csv(config.TABLES_DIR / config.DCC_TEST_B_CONTROL_FILE.format(level=LEVEL), index=False)

    print(f"{len(null)} samples of the estimated DCC, {len(no_gap)} without a gap in crisis weeks, {failed} failed\n")
    print(table.set_index("series").T.round(5).to_string())
    print("\nSamples whose true gap is zero in crisis weeks\n" + pd.Series(checks).round(5).to_string())


if __name__ == "__main__":
    main()
