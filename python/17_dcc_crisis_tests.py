"""Crisis-calm tests on the ESG minus parent correlation gap of the DCC, with secondary measures and robustness checks."""

import importlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests

import config

tests = importlib.import_module("11_crisis_calm_tests")  # a module name cannot start with a digit in an import statement
C = config.COLORS
LEVEL = "price"
PAIRS = list(config.TWINS.values())


def read_inputs(spec):
    """Weekly measures and crisis labels on the 735 weeks of Block 3."""
    measures = pd.read_csv(config.TABLES_DIR / config.DCC_MEASURES_FILE.format(level=LEVEL, spec=spec),
                           index_col="date", parse_dates=True)
    weeks = pd.read_csv(config.PROCESSED_DIR / config.CRISIS_WEEKS_FILE, parse_dates=["date"])
    periods = weeks.pivot(index="date", columns="window", values="period")
    periods = periods[~periods[config.CRISIS_WINDOW_MAIN].isin(config.DESCRIPTION_ONLY_CRISES)]
    measures = measures.loc[periods.index]
    if measures.isna().any().any() or periods.isna().any().any():
        raise ValueError("missing measure or crisis label")
    return measures, periods


def test_row(series, crisis):
    """Crisis and calm means, calendar-shift and Newey-West tests, and the detectable effect."""
    row, d = tests.run_tests(series, crisis)
    return {"crisis_mean": series[crisis == 1].mean(), "calm_mean": series[crisis == 0].mean(), **row,
            "abs_threshold": tests.detectable_effect(d)["abs_threshold"]}


def add_holm(table, is_pair, cols):
    for col in cols:
        table.loc[is_pair, f"{col}_holm"] = multipletests(table.loc[is_pair, col], method="holm")[1]
    return table


def full_period(measures):
    """Secondary analysis: mean gap over all weeks, Newey-West and circular block bootstrap as in Block 3."""
    n = len(measures)
    rng = np.random.default_rng(config.GAP_BOOT_SEED)
    samples = {b: tests.block_indices(n, b, config.GAP_BOOT_DRAWS, rng) for b in config.GAP_BLOCK_LENGTHS}
    rows = []
    for name in ["mean"] + PAIRS:
        delta = measures[f"delta_{name}"].to_numpy()
        nw = sm.OLS(delta, np.ones(n)).fit(cov_type="HAC", cov_kwds={"maxlags": config.NW_FIXED_LAGS})
        row = {"series": name, "mean": delta.mean(), "sd": delta.std(ddof=1), "share_negative": (delta < 0).mean(),
               "p_nw_52": nw.pvalues[0]}
        for block, idx in samples.items():
            row |= {f"{k}_block{block}": v for k, v in tests.bootstrap_mean(delta, idx).items()}
        rows.append(row)
    table = pd.DataFrame(rows)
    return add_holm(table, table.series != "mean", ["p_nw_52"] + [f"p_block{b}" for b in config.GAP_BLOCK_LENGTHS])


def correlation_gaps(z, columns):
    """ESG minus parent average correlation with the 15 other assets, for each pair and their average."""
    r = np.corrcoef(z, rowvar=False)
    gaps = []
    for esg, parent in config.TWINS.items():
        e, p = columns.index(esg), columns.index(parent)
        others = [i for i in range(len(columns)) if i not in (e, p)]
        gaps.append(r[e, others].mean() - r[p, others].mean())
    return np.array([np.mean(gaps), *gaps])


def long_run_gap(weeks):
    """Correlation gap over the whole period, resampling blocks of weeks of the GARCH residuals.

    The intervals of full_period() take the smooth DCC path as given and ignore the sampling error of its long-run
    level; here the correlations are re-estimated on each sample."""
    z = pd.read_csv(config.PROCESSED_DIR / config.DCC_STD_RESIDUALS_FILE.format(level=LEVEL), index_col="date",
                    parse_dates=True).loc[weeks]
    columns, values = list(z.columns), z.to_numpy()
    observed = correlation_gaps(values, columns)
    rng = np.random.default_rng(config.GAP_BOOT_SEED)
    a = config.TEST_ALPHA
    tables = []
    for block in config.DCC_LONG_RUN_BLOCKS:
        idx = tests.block_indices(len(values), block, config.GAP_BOOT_DRAWS, rng)
        draws = np.array([correlation_gaps(values[i], columns) for i in idx])
        tail = np.minimum((draws <= 0).sum(axis=0), (draws >= 0).sum(axis=0))
        table = pd.DataFrame({"block": block, "series": ["mean"] + PAIRS, "gap": observed,
                              "ci_low": np.quantile(draws, a / 2, axis=0), "ci_high": np.quantile(draws, 1 - a / 2, axis=0),
                              "sd": draws.std(axis=0, ddof=1), "p": np.minimum(1, 2 * (1 + tail) / (len(draws) + 1))})
        tables.append(add_holm(table, table.series != "mean", ["p"]))
    return pd.concat(tables)


def plot_gap(measures, periods):
    fig, ax = plt.subplots(figsize=(7, 3))
    labels = periods[config.CRISIS_WINDOW_MAIN]
    for crisis in tests.TESTED:
        weeks = labels.index[labels == crisis]
        ax.axvspan(weeks[0] - pd.Timedelta(days=7), weeks[-1], color=C["crisis"], lw=0)
        ax.text(weeks[0] + (weeks[-1] - weeks[0]) / 2, 1.01, config.CRISIS_LABELS[crisis], ha="center", va="bottom",
                fontsize=7, color=C["ink_secondary"], transform=ax.get_xaxis_transform())
    ax.axhline(0, color=C["baseline"], lw=0.8)
    ax.plot(measures.index, measures["delta_mean"], color=C["esg"], lw=1.2)
    ax.grid(axis="y", color=C["grid"], lw=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(C["baseline"])
    ax.tick_params(colors=C["ink_secondary"], labelsize=8, length=3)
    ax.set_ylabel("Correlation gap, ESG minus parent", fontsize=8, color=C["ink_secondary"])
    config.FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(config.FIGURES_DIR / f"{config.DCC_FIGURE}_{LEVEL}.{ext}", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main():
    inputs = {spec: read_inputs(spec) for spec in config.DCC_SPECS}
    measures, periods = inputs[config.DCC_MAIN_SPEC]
    main_period = periods[config.CRISIS_WINDOW_MAIN]
    crisis = tests.crisis_indicator(main_period)

    # Main test, then each crisis removed in turn, long windows, and the two other correlation measures
    delta = measures["delta_mean"].to_numpy()
    cases = [("Main: average of 5 pairs, short windows", delta, crisis)]
    cases += [(f"Without {config.CRISIS_LABELS[c]}", delta, tests.crisis_indicator(main_period, dropped=c)) for c in tests.TESTED]
    cases += [("Long windows", delta, tests.crisis_indicator(periods[config.CRISIS_WINDOW_ROBUST]))]
    cases += [(config.DCC_SPECS[s], m["delta_mean"].to_numpy(), crisis) for s, (m, _) in inputs.items() if s != config.DCC_MAIN_SPEC]
    summary = pd.DataFrame([{"test": name, "full_period_mean": s.mean(), **test_row(s, cal)} for name, s, cal in cases])

    pairs = pd.DataFrame([{"specification": spec, "series": p, **test_row(m[f"delta_{p}"].to_numpy(), crisis)}
                          for spec, (m, _) in inputs.items() for p in PAIRS])
    pairs = pd.concat([add_holm(g.copy(), g.index, ["p_A"]) for _, g in pairs.groupby("specification", sort=False)])

    secondary = pd.DataFrame([{"specification": spec, "measure": label, "series": p, "full_period_mean": m[f"{key}_{p}"].mean(),
                               **test_row(m[f"{key}_{p}"].to_numpy(), crisis)}
                              for spec, (m, _) in inputs.items() for key, label in config.DCC_SECONDARY.items()
                              for p in ["mean"] + PAIRS])
    full = pd.concat([full_period(m).assign(specification=spec) for spec, (m, _) in inputs.items()])

    long_run = long_run_gap(measures.index)

    for template, table in {config.DCC_TEST_SUMMARY_FILE: summary, config.DCC_TEST_PAIRS_FILE: pairs,
                            config.DCC_TEST_SECONDARY_FILE: secondary, config.DCC_FULL_PERIOD_FILE: full,
                            config.DCC_LONG_RUN_FILE: long_run}.items():
        table.to_csv(config.TABLES_DIR / template.format(level=LEVEL), index=False)
    plot_gap(measures, periods)

    shown = ["crisis_mean", "calm_mean", "D", "p_A", "p_A_no_short_shifts", "p_nw_auto", "p_nw_52", "abs_threshold"]
    print(f"{len(delta)} weeks, {int(crisis.sum())} crisis, {int((crisis == 0).sum())} calm\n")
    print(summary[["test", "full_period_mean"] + shown].round(5).to_string(index=False))
    print("\n" + pairs[["specification", "series"] + shown + ["p_A_holm"]].round(5).to_string(index=False))
    print("\n" + secondary[["specification", "measure", "series", "full_period_mean"] + shown].round(5).to_string(index=False))
    print("\nSECONDARY ANALYSIS: mean gap over the whole period")
    print(full.round(5).to_string(index=False))
    print("\nLong-run gap with estimation error")
    print(long_run.round(5).to_string(index=False))
    for spec, (m, _) in inputs.items():
        print(spec, "correlation with the main gap:", round(np.corrcoef(m["delta_mean"], measures["delta_mean"])[0, 1], 3))


if __name__ == "__main__":
    main()
