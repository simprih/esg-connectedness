"""Crisis-calm test for every combination of forgetting factors and lags, and out-of-sample check of the one chosen on the
validation weeks. The main model stays the one fixed before these results."""

import importlib

import numpy as np
import pandas as pd
import statsmodels.api as sm

import config

tests = importlib.import_module("11_crisis_calm_tests")  # a module name cannot start with a digit in an import statement
LEVEL = "price"
KEYS = ["nlag", "kappa1", "kappa2"]


def add_tests(grid, paths):
    """Mean TCI, mean gap and calendar-shift test of each combination, on the tested weeks of the main model."""
    _, periods = tests.read_inputs(config.TVP_MAIN_SPEC)
    crisis = tests.crisis_indicator(periods[config.CRISIS_WINDOW_MAIN])
    rows = []
    for combination, path in paths.groupby(KEYS):
        path = path.set_index("date")
        gap = path.delta_mean.reindex(periods.index).to_numpy()
        d, p, _ = tests.shift_test(gap, crisis)
        rows.append({**dict(zip(KEYS, combination)), "tci_mean": path.tci.mean(), "delta_mean": gap.mean(), "D": d[0],
                     "p_A": p, "critical_value": tests.critical_value(d)})
    return grid.merge(pd.DataFrame(rows), on=KEYS, validate="one_to_one")


def score_difference(paths, first, second, weeks):
    """Mean weekly log score of one combination minus another over some weeks, with a Newey-West test (Diebold-Mariano)."""
    scores = paths.set_index(KEYS + ["date"]).log_score
    difference = (scores.loc[first] - scores.loc[second]).loc[weeks].to_numpy()
    lags = int(4 * (len(difference) / 100) ** (2 / 9))
    fit = sm.OLS(difference, np.ones(len(difference))).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    return {"score_difference": fit.params[0], "se": fit.bse[0], "p_value": fit.pvalues[0], "lags": lags}


def main():
    grid = pd.read_csv(config.TABLES_DIR / config.SENS_GRID_FILE.format(level=LEVEL))
    paths = pd.read_csv(config.PROCESSED_DIR / config.SENS_PATHS_FILE.format(level=LEVEL), parse_dates=["date"])
    table = add_tests(grid, paths)

    main_model = tuple(config.TVP_MAIN_SETTINGS[k] for k in KEYS)
    best = {"validation log score": table["validation.log_score"].idxmax(), "validation MSE": table["validation.mse"].idxmin()}
    chosen = {criterion: tuple(table.loc[row, KEYS]) for criterion, row in best.items()}
    dates = paths.date.drop_duplicates().sort_values()
    evaluation = dates[config.SENS_VALIDATION_WEEKS:]
    indexed = table.set_index(KEYS)
    rows = []
    for criterion, combination in {"main model": main_model, **chosen}.items():
        row = {"choice": criterion, **dict(zip(KEYS, combination)), **indexed.loc[combination].to_dict()}
        if combination != main_model:
            row |= score_difference(paths, combination, main_model, evaluation)
        rows.append(row)
    choice = pd.DataFrame(rows)

    table["is_main"] = [tuple(k) == main_model for k in table[KEYS].to_numpy()]
    table.to_csv(config.TABLES_DIR / config.SENS_TESTS_FILE.format(level=LEVEL), index=False)
    choice.to_csv(config.TABLES_DIR / config.SENS_CHOICE_FILE.format(level=LEVEL), index=False)

    low, high = pd.read_csv(config.TABLES_DIR / config.TEST_B_RESULTS_FILE.format(level=LEVEL, draws=config.TEST_B_DRAWS),
                            index_col="series").loc["mean", ["full_period_ci_low", "full_period_ci_high"]]
    inside = table.delta_mean.between(low, high)
    print(f"validation {dates.iloc[0].date()} to {dates.iloc[config.SENS_VALIDATION_WEEKS - 1].date()}, "
          f"evaluation {evaluation.iloc[0].date()} to {evaluation.iloc[-1].date()}\n")
    columns = KEYS + ["unstable_after", "all.rejected_q10", "validation.log_score", "evaluation.log_score", "tci_mean",
                      "delta_mean", "D", "p_A", "critical_value"]
    print(table[columns].round(3).to_string(index=False))
    print(f"\nmean gap: {table.delta_mean.min():.2f} to {table.delta_mean.max():.2f}, negative in {(table.delta_mean < 0).sum()} "
          f"of {len(table)}, inside [{low:.2f}; {high:.2f}] in {inside.sum()}; D: {table.D.min():.2f} to {table.D.max():.2f}; "
          f"shift test rejects in {(table.p_A <= config.TEST_ALPHA).sum()}\n")
    print(choice.round(3).T.to_string(header=False))


if __name__ == "__main__":
    main()
