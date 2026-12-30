"""Is the ESG minus parent gap different from zero in crisis weeks? Test of its level, not of its change (see 11).

Main test: the constant-parameter simulations of R/12, centered, which carry the estimation uncertainty of the TVP-VAR.
Newey-West and centered calendar shifts are complements, and their size is measured on the same simulations.
The average gap in each crisis is descriptive: most crises are too short for a test of their own."""

import importlib

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import norm
from statsmodels.stats.multitest import multipletests

import config

tests = importlib.import_module("11_crisis_calm_tests")  # a module name cannot start with a digit in an import statement
LEVEL = "price"
SERIES = ["mean", *config.TWINS.values()]
EFFECTS = np.arange(0, config.POWER_MAX_EFFECT + config.POWER_EFFECT_STEP / 2, config.POWER_EFFECT_STEP)


def crisis_mean(gap, crisis):
    return gap[crisis == 1].mean(axis=0)


def simulated_test(observed, draws):
    """Two-sided p-value of a zero mean and 95% interval, from the simulated crisis means centered on their average."""
    centered = draws - draws.mean()
    p = (1 + (np.abs(centered) >= abs(observed)).sum()) / (len(draws) + 1)
    low, high = np.quantile(centered, [config.TEST_ALPHA / 2, 1 - config.TEST_ALPHA / 2])
    return {"p_simulated": p, "ci_low": observed - high, "ci_high": observed - low,
            "critical_value": np.quantile(np.abs(centered), 1 - config.TEST_ALPHA)}


def newey_west_p(gap, crisis):
    """P-value of a zero crisis mean in the regression of the gap (one column per series) on a crisis and a calm dummy."""
    score = crisis[:, None] * (gap - crisis_mean(gap, crisis))
    lags = np.arange(1, config.NW_FIXED_LAGS + 1)
    variance = (score ** 2).sum(axis=0) + 2 * sum((1 - j / (config.NW_FIXED_LAGS + 1)) * (score[j:] * score[:-j]).sum(axis=0)
                                                  for j in lags)
    return 2 * norm.sf(np.abs(crisis_mean(gap, crisis)) / (np.sqrt(variance) / crisis.sum()))


def shift_p(gap, crisis):
    """Share of shifted calendars whose mean gap is as far from the full-period mean as the crisis mean is from zero."""
    n = len(gap)
    shifted = np.array([np.roll(crisis, k) for k in range(1, n)]) / crisis.sum()
    spread = np.abs(shifted @ gap - gap.mean(axis=0))
    return (1 + (spread >= np.abs(crisis_mean(gap, crisis)) - 1e-12).sum(axis=0)) / n


def complement_tests(gap, crisis):
    gap = np.asarray(gap, dtype=float).reshape(len(crisis), -1)
    return newey_west_p(gap, crisis), shift_p(gap, crisis)


def power(draws, full_period_gap):
    """Smallest crisis gap detected with the target power, and power if the crisis gap were the full-period one."""
    centered = draws - draws.mean()
    threshold = np.quantile(np.abs(centered), 1 - config.TEST_ALPHA)
    curve = np.array([(np.abs(np.add.outer([-e, e], centered)) >= threshold).mean() for e in EFFECTS])
    return pd.DataFrame({"effect": EFFECTS, "power": curve}), {
        "critical_value": threshold, "mde": EFFECTS[(curve >= config.POWER_TARGET).argmax()],
        "power_at_full_period_gap": np.interp(abs(full_period_gap), EFFECTS, curve)}


def gap_by_period(measures, periods):
    """Average gap of each series in every crisis and in calm weeks, for each crisis window."""
    gaps = measures[[f"delta_{name}" for name in SERIES]].set_axis(SERIES, axis=1)
    tables = []
    for window in periods:
        groups = gaps.groupby(periods[window].to_numpy())
        tables.append(groups.mean().assign(window=window, weeks=groups.size()).rename_axis("period").reset_index())
    return pd.concat(tables)[["window", "period", "weeks", *SERIES]]


def main():
    simulated = {"draws": config.TEST_B_DRAWS, "level": LEVEL}
    crisis_means = pd.read_csv(config.PROCESSED_DIR / config.TEST_B_CRISIS_MEANS_FILE.format(**simulated))
    paths = pd.read_csv(config.PROCESSED_DIR / config.TEST_B_PATHS_FILE.format(**simulated), index_col="date").to_numpy()

    rows = []
    for spec, label in config.TVP_SPECS.items():
        measures, periods = tests.read_inputs(spec)
        for window in (config.CRISIS_WINDOW_MAIN, config.CRISIS_WINDOW_ROBUST):
            crisis = tests.crisis_indicator(periods[window])
            is_main = spec == config.TVP_MAIN_SPEC and window == config.CRISIS_WINDOW_MAIN
            for name in SERIES if is_main else ["mean"]:
                gap = measures[f"delta_{name}"].to_numpy()
                nw, shift = complement_tests(gap, crisis)
                row = {"specification": label, "window": window, "series": name, "crisis_weeks": int(crisis.sum()),
                       "crisis_gap": crisis_mean(gap, crisis), "calm_gap": gap[crisis == 0].mean(),
                       "p_nw_52": nw[0], "p_shift": shift[0]}
                # The simulations only exist for the main model; the stored paths give any calendar for the average gap
                if is_main:
                    row |= simulated_test(row["crisis_gap"], crisis_means[name].to_numpy())
                elif spec == config.TVP_MAIN_SPEC:
                    row |= simulated_test(row["crisis_gap"], crisis_mean(paths, crisis))
                rows.append(row)
        if spec == config.TVP_MAIN_SPEC:
            main_crisis = tests.crisis_indicator(periods[config.CRISIS_WINDOW_MAIN])
            main_gap = measures["delta_mean"].to_numpy()
            by_period = gap_by_period(measures, periods)
    table = pd.DataFrame(rows)
    pairs = table.series != "mean"
    for column in ("p_simulated", "p_nw_52", "p_shift"):
        table.loc[pairs, f"{column}_holm"] = multipletests(table.loc[pairs, column], method="holm")[1]

    # The stored crisis means and paths must agree, and the fast Newey-West must match statsmodels
    if np.abs(crisis_mean(paths, main_crisis) - crisis_means["mean"]).max() > 1e-5:
        raise ValueError("the crisis means and the paths of R/12 differ: run it again")
    dummies = np.column_stack([main_crisis, 1 - main_crisis])
    reference = sm.OLS(main_gap, dummies).fit(cov_type="HAC", cov_kwds={"maxlags": config.NW_FIXED_LAGS}).pvalues[0]
    if abs(reference - table.p_nw_52[0]) > 1e-10:
        raise ValueError("the fast Newey-West p-value differs from statsmodels")

    curve, summary = power(crisis_means["mean"].to_numpy(), main_gap.mean())
    # Size of the complements: the crisis mean of each path is tested against its true value, the average of the draws
    nw, shift = complement_tests(paths - crisis_means["mean"].mean(), main_crisis)
    summary |= {"size_nw_52": (nw <= config.TEST_ALPHA).mean(), "size_shift": (shift <= config.TEST_ALPHA).mean(),
                "simulated_mean": crisis_means["mean"].mean(), "simulated_sd": crisis_means["mean"].std()}
    table.to_csv(config.TABLES_DIR / config.CRISIS_LEVEL_FILE.format(level=LEVEL), index=False)
    by_period.to_csv(config.TABLES_DIR / config.CRISIS_BY_PERIOD_FILE.format(level=LEVEL), index=False)
    curve.to_csv(config.TABLES_DIR / config.CRISIS_LEVEL_POWER_FILE.format(level=LEVEL), index=False)
    pd.DataFrame([summary]).to_csv(config.TABLES_DIR / config.CRISIS_LEVEL_SUMMARY_FILE.format(level=LEVEL), index=False)

    print("H0: the mean gap in crisis weeks is zero\n")
    print(table.round(3).to_string(index=False))
    print("\nAverage gap per crisis (descriptive)\n" + by_period.round(3).to_string(index=False))
    print("\n" + pd.Series(summary).round(3).to_string())


if __name__ == "__main__":
    main()
