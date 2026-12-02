"""Robustness: crisis-calm tests and full-period gap with rolling-window DY connectedness, on the weeks shared with the
main TVP-VAR."""

import importlib

import numpy as np
import pandas as pd
import statsmodels.api as sm

import config

tests = importlib.import_module("11_crisis_calm_tests")  # a module name cannot start with a digit in an import statement
LEVEL = "price"


def window_row(window, tvp, periods):
    """Tests on the average gap of one window length, next to the TVP-VAR on the same weeks."""
    rolling = pd.read_csv(config.TABLES_DIR / config.ROLLING_MEASURES_FILE.format(level=LEVEL, window=window),
                          index_col="date", parse_dates=True)
    # TVP-VAR weeks start after the prior and exclude description-only crisis weeks
    weeks = tvp.index.intersection(rolling.index)
    delta = rolling.loc[weeks, "delta_mean"].to_numpy()
    tvp_delta = tvp.loc[weeks, "delta_mean"].to_numpy()
    crisis = tests.crisis_indicator(periods.loc[weeks, config.CRISIS_WINDOW_MAIN])
    row, _ = tests.run_tests(delta, crisis)
    tvp_row, _ = tests.run_tests(tvp_delta, crisis)
    nw = sm.OLS(delta, np.ones(len(delta))).fit(cov_type="HAC", cov_kwds={"maxlags": config.NW_FIXED_LAGS})
    return {"window": window, "first_week": weeks[0].date(), "weeks": len(weeks),
            "crisis_weeks": row["crisis_weeks"], "tci_mean": rolling.loc[weeks, "tci"].mean(),
            "delta_mean": delta.mean(), "p_delta_mean_nw_52": nw.pvalues[0],
            "D": row["D"], "p_A": row["p_A"], "p_nw_52": row["p_nw_52"],
            "corr_delta_tvp": np.corrcoef(delta, tvp_delta)[0, 1],
            "tvp_tci_mean": tvp.loc[weeks, "tci"].mean(), "tvp_delta_mean": tvp_delta.mean(),
            "tvp_D": tvp_row["D"], "tvp_p_A": tvp_row["p_A"], "tvp_p_nw_52": tvp_row["p_nw_52"]}


def main():
    tvp, periods = tests.read_inputs(config.TVP_MAIN_SPEC)
    table = pd.DataFrame([window_row(w, tvp, periods) for w in sorted(config.ROLLING_WINDOWS)])
    config.TABLES_DIR.mkdir(parents=True, exist_ok=True)
    table.to_csv(config.TABLES_DIR / config.ROLLING_SUMMARY_FILE.format(level=LEVEL), index=False)
    print(f"Rolling DY-2012, VAR(1), H = 10 (main window: {config.ROLLING_WINDOWS[0]} weeks); "
          f"average of the five pairs, short crisis windows\n")
    print(table.round(4).T.to_string(header=False))


if __name__ == "__main__":
    main()
