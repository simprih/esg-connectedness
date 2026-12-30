"""Critical value and power of the calendar-shift test for each dynamic specification, average of the five pairs.

An effect of known size is added to the weekly gap in crisis weeks and the whole test is run again. The effect is added to
the estimated gap: a true change in spillovers, smoothed by the filter, would be harder to detect."""

import importlib

import numpy as np
import pandas as pd

import config

tests = importlib.import_module("11_crisis_calm_tests")  # a module name cannot start with a digit in an import statement
LEVEL = "price"
MAIN = config.TVP_SPECS[config.TVP_MAIN_SPEC]
SIMULATED = f"{MAIN}, simulated paths"
EFFECTS = np.arange(0, config.POWER_MAX_EFFECT + config.POWER_EFFECT_STEP / 2, config.POWER_EFFECT_STEP)


def dynamic_gaps():
    """Average gap and crisis calendar of the three TVP-VAR and the three rolling windows, on their tested weeks."""
    gaps = {}
    for spec, label in config.TVP_SPECS.items():
        measures, periods = tests.read_inputs(spec)
        gaps[label] = (measures["delta_mean"], periods)
    main_weeks = gaps[MAIN][0].index
    for window in sorted(config.ROLLING_WINDOWS):
        rolling = pd.read_csv(config.TABLES_DIR / config.ROLLING_MEASURES_FILE.format(level=LEVEL, window=window),
                              index_col="date", parse_dates=True)
        weeks = main_weeks.intersection(rolling.index)
        gaps[f"Rolling VAR(1), {window} weeks"] = (rolling.loc[weeks, "delta_mean"], gaps[MAIN][1].loc[weeks])
    return {label: (gap.to_numpy(), tests.crisis_indicator(periods[config.CRISIS_WINDOW_MAIN]))
            for label, (gap, periods) in gaps.items()}


def shift_weights(crisis):
    """Matrix whose row k turns a weekly series into D(k), its crisis minus calm mean with the calendar shifted by k."""
    shifted = np.array([np.roll(crisis, k) for k in range(len(crisis))])
    return shifted / crisis.sum() - (1 - shifted) / (1 - crisis).sum()


def rejection_rate(d, overlap, effect):
    """Share of the rows of d where the shift test rejects once the effect is added to the crisis weeks.

    Column 0 of d is the true calendar and column m the calendar shifted by m weeks. Shifted calendars still contain some
    of the crisis weeks (overlap), so the effect also widens the reference distribution of the test."""
    shifted = np.abs(d + effect * overlap)
    p = (shifted >= shifted[:, :1] - 1e-12).mean(axis=1)
    return (p <= config.TEST_ALPHA).mean()


def power_curve(d, overlap):
    """Rejection rate for every effect of the grid, with each sign and on average."""
    curve = pd.DataFrame({"effect": EFFECTS, "negative": [rejection_rate(d, overlap, -e) for e in EFFECTS],
                          "positive": [rejection_rate(d, overlap, e) for e in EFFECTS]})
    curve["power"] = (curve.negative + curve.positive) / 2
    return curve


def smallest_effect(power):
    """First effect of the grid detected with the target power."""
    reached = power >= config.POWER_TARGET
    return EFFECTS[reached.to_numpy().argmax()] if reached.any() else np.nan


def analyse(label, gap, crisis):
    """Critical value, power curve and minimum detectable effect of one specification, on its observed path."""
    d, p, _ = tests.shift_test(gap, crisis)
    overlap, _, _ = tests.shift_test(crisis, crisis)
    n = len(gap)
    # The crises are placed at every possible date in turn: row s holds the shifts seen from position s
    from_position = d[(np.arange(n)[:, None] + np.arange(n)) % n]
    curve = power_curve(from_position, overlap)
    threshold = tests.critical_value(d)
    # Usual shortcut, for comparison: the reference distribution is kept as it is without any effect
    fixed = pd.Series([(np.abs(np.add.outer([-e, e], d)) > threshold).mean() for e in EFFECTS])
    row = {"specification": label, "weeks": n, "crisis_weeks": int(crisis.sum()), "delta_mean": gap.mean(), "D": d[0],
           "p_A": p, "critical_value": threshold, "size": curve.power[0], "mde": smallest_effect(curve.power),
           "mde_negative": smallest_effect(curve.negative), "mde_positive": smallest_effect(curve.positive),
           "mde_fixed_reference": smallest_effect(fixed),
           "power_at_delta_mean": np.interp(abs(gap.mean()), EFFECTS, curve.power)}
    return row, curve.assign(specification=label, fixed_reference=fixed)


def analyse_simulated(crisis, delta_mean):
    """Size and power on the paths of test B: constant parameters, model estimated again, true crisis calendar."""
    paths = pd.read_csv(config.PROCESSED_DIR / config.TEST_B_PATHS_FILE.format(level=LEVEL, draws=config.TEST_B_DRAWS),
                        index_col="date")
    weights = shift_weights(crisis)
    curve = power_curve((weights @ paths.to_numpy()).T, weights @ crisis)
    row = {"specification": SIMULATED, "weeks": len(paths), "crisis_weeks": int(crisis.sum()),
           "size": curve.power[0], "mde": smallest_effect(curve.power),
           "mde_negative": smallest_effect(curve.negative), "mde_positive": smallest_effect(curve.positive),
           "power_at_delta_mean": np.interp(abs(delta_mean), EFFECTS, curve.power)}
    return row, curve.assign(specification=SIMULATED)


def main():
    gaps = dynamic_gaps()
    results = [analyse(label, gap, crisis) for label, (gap, crisis) in gaps.items()]
    results.append(analyse_simulated(gaps[MAIN][1], gaps[MAIN][0].mean()))
    summary = pd.DataFrame([row for row, _ in results])
    curves = pd.concat([curve for _, curve in results])
    config.TABLES_DIR.mkdir(parents=True, exist_ok=True)
    summary.to_csv(config.TABLES_DIR / config.POWER_SUMMARY_FILE.format(level=LEVEL), index=False)
    curves.to_csv(config.TABLES_DIR / config.POWER_CURVES_FILE.format(level=LEVEL), index=False)
    print(f"Calendar-shift test at {config.TEST_ALPHA:.0%}, effects in pp, target power {config.POWER_TARGET:.0%}\n")
    print(summary.round(3).T.to_string(header=False))


if __name__ == "__main__":
    main()
