"""Crisis-calm test on the TVP-VAR gap with the renormalized FROM, and without the back-tested weeks of the ESG indices."""

import importlib

import pandas as pd

import config

tests = importlib.import_module("11_crisis_calm_tests")  # a module name cannot start with a digit in an import statement
LEVEL = "price"
SERIES = {"mean": "Average of the five pairs", **{p: config.PAIR_LABELS[p] for p in config.TWINS.values()}}


def renormalized_gaps(measures):
    """Weekly gaps when FROM ex-twin is a share of what the twin leaves, 100 minus its contribution."""
    def received(index):
        return 100 * measures[f"from_ex_twin_{index}"] / (100 - measures[f"twin_{index}"])

    gaps = pd.DataFrame({f"delta_{p}": received(e) - received(p) for e, p in config.TWINS.items()})
    return gaps.assign(delta_mean=gaps.mean(axis=1))


def test_rows(case, gaps, periods):
    """Mean gap and crisis-calm tests of the average gap and of each pair; one case is one model, measure and sample."""
    crisis = tests.crisis_indicator(periods[config.CRISIS_WINDOW_MAIN])
    rows = []
    for name, label in SERIES.items():
        gap = gaps[f"delta_{name}"].to_numpy()
        row, d = tests.run_tests(gap, crisis)
        rows.append({"case": case, "series": label, "weeks": len(gap), "crisis_weeks": row["crisis_weeks"],
                     "delta_mean": gap.mean(), "D": row["D"], "p_A": row["p_A"], "critical_value": tests.critical_value(d),
                     "p_nw_52": row["p_nw_52"]})
    return rows


def main():
    last_launch = pd.read_csv(config.LAUNCH_DATES_FILE, parse_dates=["launch_date"]).launch_date.max()
    rows = []
    for spec, label in config.TVP_SPECS.items():
        measures, periods = tests.read_inputs(spec)
        rows += test_rows(label, measures, periods)
        rows += test_rows(f"{label}, renormalized", renormalized_gaps(measures), periods)
        if spec == config.TVP_MAIN_SPEC:
            live = measures.index >= last_launch + pd.Timedelta(weeks=1)  # no return from a price before the launch
            rows += test_rows(f"{label}, weeks since the last launch", measures[live], periods[live])
    measures, periods = tests.read_inputs(config.TVP_LAUNCH_SPEC)
    rows += test_rows(f"{config.TVP_SPECS[config.TVP_MAIN_SPEC]}, estimated since the last launch", measures, periods)

    table = pd.DataFrame(rows)
    table.to_csv(config.TABLES_DIR / config.DYNAMIC_ROBUSTNESS_FILE.format(level=LEVEL), index=False)
    print(f"Last launch of an ESG index: {last_launch.date()}\n")
    print(table[table.series == SERIES["mean"]].drop(columns="series").round(3).to_string(index=False))
    print("\nBy pair, mean gap")
    print(table.pivot(index="case", columns="series", values="delta_mean")[list(SERIES.values())]
          .reindex(table.case.unique()).round(2).to_string())


if __name__ == "__main__":
    main()
