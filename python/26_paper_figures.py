"""Figures of the paper: vector PDF at their printed size, without titles (the captions are in LaTeX)."""

import importlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.dates import YearLocator
from matplotlib.patches import Rectangle
from matplotlib.ticker import MultipleLocator, NullLocator

import config

# A module name cannot start with a digit in an import statement
counting = importlib.import_module("06_count_crisis_weeks")
describe = importlib.import_module("10_describe_tvp_connectedness")
tests = importlib.import_module("11_crisis_calm_tests")
power = importlib.import_module("18_power_analysis")

C = config.COLORS
LEVEL = "price"
ASSETS = list(config.ASSET_LABELS)
PAIRS = list(config.TWINS.values())
PAIR_NAMES = [config.PAIR_LABELS[p] for p in PAIRS]
BLUES = LinearSegmentedColormap.from_list("blues", ["white", C["parent"]])
DIVERGING = LinearSegmentedColormap.from_list("diverging", [C["red"], "white", C["parent"]])

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": config.FIGURE_FONTS, "font.size": config.FIGURE_FONT_SIZE,
    "axes.labelsize": config.FIGURE_FONT_SIZE, "xtick.labelsize": config.FIGURE_FONT_SIZE,
    "ytick.labelsize": config.FIGURE_FONT_SIZE, "legend.fontsize": config.FIGURE_FONT_SIZE, "legend.frameon": True,
    "legend.edgecolor": C["baseline"], "legend.framealpha": 1, "legend.fancybox": True,
    "patch.linewidth": config.FIGURE_GRID_LINE,
    "text.color": C["ink"], "axes.labelcolor": C["ink"], "xtick.color": C["ink"], "ytick.color": C["ink"],
    "axes.edgecolor": C["ink"],
    "axes.linewidth": config.FIGURE_THIN_LINE, "xtick.major.width": config.FIGURE_THIN_LINE,
    "ytick.major.width": config.FIGURE_THIN_LINE, "xtick.major.size": 3, "ytick.major.size": 3,
    "xtick.minor.width": config.FIGURE_GRID_LINE, "xtick.minor.size": 2, "lines.linewidth": config.FIGURE_LINE,
    "lines.markersize": config.FIGURE_MARKER,
    "axes.axisbelow": True, "grid.color": C["grid"], "grid.linewidth": config.FIGURE_GRID_LINE, "pdf.fonttype": 42,
})


def read(template, folder=config.TABLES_DIR, **keys):
    """One output of the pipeline; the weekly ones are indexed by date."""
    table = pd.read_csv(folder / template.format(level=LEVEL, **keys))
    return table.assign(date=pd.to_datetime(table.date)).set_index("date") if "date" in table else table


def tested_weeks():
    """Crisis or calm label of the weeks used in the crisis-calm tests."""
    return tests.read_inputs(config.TVP_MAIN_SPEC)[1][config.CRISIS_WINDOW_MAIN]


def figure(height, width=config.FIGURE_WIDTH, **kwargs):
    return plt.subplots(figsize=(width, height), layout="constrained", **kwargs)


def save(fig, name):
    config.FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(config.FIGURES_DIR / f"{name}.{ext}", dpi=200, facecolor="white")
    plt.close(fig)
    print(f"figure: {config.FIGURES_DIR.relative_to(config.ROOT)}/{name}.pdf (+ .png)")


def plain(value, digits):
    """Rounded value with a true minus sign and no negative zero."""
    return f"{round(value, digits) + 0:.{digits}f}".replace("-", "−")


def signed(value, digits=2):
    return f"{value:+.{digits}f}".replace("-", "−")


def shade_crises(ax, weeks, labels=True):
    """Short crisis windows behind the data, with the weekly classification of the tests."""
    crises = pd.read_csv(config.CRISIS_FILE, parse_dates=["start", "end"])
    flags, _ = counting.crisis_flags(weeks, crises[crises.window == config.CRISIS_WINDOW_MAIN])
    period = counting.week_labels(flags, config.CRISIS_WINDOW_MAIN).set_index("date")["period"]
    for name, start, end in describe.crisis_spans(period):
        ax.axvspan(start, end, color=C["crisis"], lw=0, zorder=0)
        # After the training weeks, a single week of the euro-area crisis is left: no room for its name
        if labels and end - start > pd.Timedelta(weeks=2):
            ax.text(start + (end - start) / 2, 1.01, config.CRISIS_LABELS[name], ha="center", va="bottom",
                    transform=ax.get_xaxis_transform())
    ax.margins(x=0.015)
    ax.xaxis.set_minor_locator(YearLocator())
    ax.grid()


def beside(ax, y, text, points=6, **kwargs):
    """Text at a fixed distance to the right of the axes."""
    ax.annotate(text, (1, y), xycoords=ax.get_yaxis_transform(), xytext=(points, 0), textcoords="offset points",
                va="center_baseline", annotation_clip=False, **kwargs)


def panel_letter(ax, letter):
    ax.text(0, 1.01, f"({letter})", ha="left", va="bottom", transform=ax.transAxes)


def zero_line(draw):
    """Reference line at zero; draw is ax.axhline or ax.axvline."""
    draw(0, color=C["ink"], lw=config.FIGURE_THIN_LINE, zorder=1.5)  # above the bands, below the data


def interval(ax, y, estimate, low, high, average=False):
    """Point estimate with its confidence interval; the average is a black diamond."""
    ax.errorbar(estimate, y, xerr=[[estimate - low], [high - estimate]], fmt="D" if average else "o",
                ms=config.FIGURE_ESTIMATE, color=C["ink"] if average else C["parent"], elinewidth=config.FIGURE_LINE,
                capsize=2, capthick=config.FIGURE_LINE)


def same_pair(i, j):
    """Whether rows i and j of the asset table are a parent and its ESG index: the pairs come first in the table."""
    return i // 2 == j // 2 and max(i, j) < 2 * len(PAIRS)


def draw_matrix(ax, text, colors):
    """Grid of colored cells with their values, white on dark cells; the two members of a pair are framed."""
    for (i, j), label in np.ndenumerate(text):
        rgb = np.array(to_rgb(colors[i, j]))
        luminance = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4) @ [0.2126, 0.7152, 0.0722]
        ax.add_patch(Rectangle((j, i), 1, 1, facecolor=rgb, edgecolor="white", lw=0.8))
        ax.text(j + 0.5, i + 0.5, label, ha="center", va="center_baseline", color="white" if luminance < 0.18 else C["ink"])
    for i in range(0, 2 * len(PAIRS), 2):
        ax.add_patch(Rectangle((i, i), 2, 2, fill=False, edgecolor=C["ink"], lw=1))
    ax.set(xlim=(0, text.shape[1]), ylim=(text.shape[0], 0), aspect="equal")
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0)


def fig_correlations():
    returns = read(config.WEEKLY_RETURNS_FILE, config.PROCESSED_DIR)[ASSETS].corr().to_numpy()
    volatility = read(config.WEEKLY_LOG_RV_FILE, config.PROCESSED_DIR)[ASSETS].corr().to_numpy()
    values = np.tril(returns, -1) + np.triu(volatility, 1)
    n = len(ASSETS)
    # Within a pair, two decimals would round some correlations to 1
    text = np.array([["" if i == j else plain(values[i, j], 3 if same_pair(i, j) else 2) for j in range(n)]
                     for i in range(n)], dtype=object)
    colors = np.array([[C["crisis"] if i == j else matplotlib.colors.to_hex(DIVERGING((values[i, j] + 1) / 2))
                        for j in range(n)] for i in range(n)], dtype=object)
    fig, ax = figure(6.35)
    draw_matrix(ax, text, colors)
    labels = list(config.ASSET_LABELS.values())
    ax.set_xticks(np.arange(n) + 0.5, labels, rotation=90)
    ax.set_yticks(np.arange(n) + 0.5, labels)
    ax.set_xlabel("Lower triangle: weekly returns", loc="left", color=C["ink"])
    ax.text(1, 1.012, "Upper triangle: weekly log realised volatility", ha="right", va="bottom", transform=ax.transAxes)
    save(fig, "fig_correlations")


def fig_pairs_overview():
    volatility = 100 * np.exp(read(config.WEEKLY_LOG_RV_FILE, config.PROCESSED_DIR))
    returns = 100 * read(config.WEEKLY_RETURNS_FILE, config.PROCESSED_DIR)
    fig, (top, bottom) = figure(4.6, nrows=2, height_ratios=[1.35, 1])
    shade_crises(top, volatility.index)
    top.plot(volatility[PAIRS].mean(axis=1), color=C["parent"], lw=1.1, label="Parent indices")
    top.plot(volatility[list(config.TWINS)].mean(axis=1), color=C["esg"], lw=0.5, label="ESG indices")
    top.set(yscale="log", ylabel="Weekly realised volatility (%)", yticks=[1, 2, 5, 10], yticklabels=["1", "2", "5", "10"])
    top.yaxis.set_minor_locator(NullLocator())
    top.set_ylim(0.38, 14)
    top.legend(loc="lower left", ncol=2)
    panel_letter(top, "a")
    stats = []
    for esg, parent in config.TWINS.items():
        low, q1, med, q3, high = np.percentile(returns[esg] - returns[parent], [1, 25, 50, 75, 99])
        stats.append({"whislo": low, "q1": q1, "med": med, "q3": q3, "whishi": high, "label": config.PAIR_LABELS[parent]})
    line = {"color": C["ink"], "lw": config.FIGURE_THIN_LINE}
    bottom.bxp(stats, orientation="horizontal", widths=0.45, showfliers=False, patch_artist=True, whiskerprops=line,
               capprops=line, medianprops={"color": C["ink"], "lw": config.FIGURE_LINE},
               boxprops={"facecolor": C["parent_light"], "edgecolor": C["ink"], "lw": config.FIGURE_THIN_LINE})
    zero_line(bottom.axvline)
    bottom.invert_yaxis()
    bottom.grid(axis="x")
    bottom.tick_params(axis="y", length=0)
    bottom.set_xlabel("Weekly return of the ESG index minus its parent (pp)")
    panel_letter(bottom, "b")
    save(fig, "fig_pairs_overview")


def static_table():
    """Static GFEVD in percent, receivers in rows, with the FROM column and the TO and NET rows."""
    return read(config.DY_STATIC_TABLE_FILE).set_index("asset")


def fig_decomposition():
    theta = static_table()
    twin_of = {**config.TWINS, **{p: e for e, p in config.TWINS.items()}}
    equity = [*config.TWINS, *PAIRS]
    others = [a for a in ASSETS if a not in equity]
    shares = pd.DataFrame({a: {"Own share": theta.loc[a, a], "Twin index": theta.loc[a, twin_of[a]],
                               "8 other equity indices": theta.loc[a, [e for e in equity if e not in (a, twin_of[a])]].sum(),
                               "7 other assets": theta.loc[a, others].sum()} for a in equity}).T
    rows = [(config.ASSET_LABELS[a], shares.loc[a]) for parent in PAIRS for a in (parent, twin_of[parent])]
    rows += [("Average parent", shares.loc[PAIRS].mean()), ("Average ESG", shares.loc[list(config.TWINS)].mean())]
    y = [i + 0.45 * (i // 2) for i in range(len(rows))]
    fig, ax = figure(4.2)
    left = np.zeros(len(rows))
    for part, color in zip(shares.columns, [C["grid"], C["baseline"], C["parent"], C["parent_light"]]):
        width = np.array([values[part] for _, values in rows])
        ax.barh(y, width, left=left, height=0.82, color=color, edgecolor="white", lw=0.8, label=part)
        for yi, start, w in zip(y, left, width):
            ax.text(start + w / 2, yi, f"{w:.1f}", ha="center", va="center_baseline",
                    color="white" if color == C["parent"] else C["ink"])
        left += width
    for yi, (_, values) in zip(y, rows):
        beside(ax, yi, f"{values.iloc[2:].sum():.2f}")
    beside(ax, -1.05, "FROM\nexcl. twin")
    ax.set_yticks(y, [label for label, _ in rows])
    ax.set(xlim=(0, 100), ylim=(y[-1] + 0.6, -0.6), xlabel="Share of the forecast error variance (%)")
    ax.tick_params(axis="y", length=0)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.01), borderaxespad=0, ncol=4, handlelength=1, handleheight=1,
              columnspacing=1.4)
    save(fig, "fig_decomposition")


def fig_static_forest():
    gaps = read(config.BOOTSTRAP_TWINS_FILE)
    gaps = gaps[gaps.block_length == config.STATIC_BLOCK_LENGTH].set_index("pair")
    rows = PAIRS + ["mean"]
    y = np.array([0, 1, 2, 3, 4, 5.4])
    fig, ax = figure(2.3)
    zero_line(ax.axvline)
    for yi, name in zip(y, rows):
        g = gaps.loc[name]
        average = name == "mean"
        interval(ax, yi, g.gap, g.ci_low, g.ci_high, average)
        beside(ax, yi, f"{signed(g.gap)}  [{signed(g.ci_low)}; {signed(g.ci_high)}]")
        # A single test for the average: nothing to adjust
        beside(ax, yi, f"{g.p_value:.3f} (raw)" if average else f"{g.p_holm:.3f}", points=96)
    beside(ax, -1, "Gap [95% interval]")
    beside(ax, -1, "Holm p-value", points=96)
    ax.axhline(4.7, color=C["baseline"], lw=config.FIGURE_THIN_LINE)
    ax.set_yticks(y, PAIR_NAMES + ["Average"])
    ax.set(ylim=(6, -0.6), xlabel="FROM excluding the twin, ESG minus parent (pp)")
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x")
    save(fig, "fig_static_forest")


def fig_connectedness_matrix():
    table = static_table()
    theta = table.loc[ASSETS, ASSETS].to_numpy()
    n = len(ASSETS)
    twin = np.array([[i != j and same_pair(i, j) for j in range(n)] for i in range(n)])
    # The scale stops at the largest share outside the pairs, otherwise the twins hide every other link
    top = theta[~twin & ~np.eye(n, dtype=bool)].max()
    text = np.full((n + 2, n + 1), "", dtype=object)
    colors = np.full((n + 2, n + 1), "#ffffff", dtype=object)
    for i, j in np.ndindex(n, n):
        text[i, j] = plain(theta[i, j], 1)
        colors[i, j] = C["baseline"] if i == j else matplotlib.colors.to_hex(BLUES(min(theta[i, j] / top, 1.0)))
    text[:n, n] = [plain(v, 1) for v in table.loc[ASSETS, "from"]]
    text[n, :n] = [plain(v, 1) for v in table.loc["to", ASSETS]]
    text[n + 1, :n] = [plain(v, 1) for v in table.loc["net", ASSETS]]
    fig, ax = figure(6.55)
    draw_matrix(ax, text, colors)
    ax.plot([0, n], [n, n], color=C["ink"], lw=0.8)
    ax.plot([n, n], [0, n], color=C["ink"], lw=0.8)
    labels = list(config.ASSET_LABELS.values())
    ax.set_xticks(np.arange(n + 1) + 0.5, labels + ["FROM"], rotation=90)
    ax.set_yticks(np.arange(n + 2) + 0.5, labels + ["TO", "NET"])
    ax.xaxis.tick_top()
    ax.xaxis.set_label_position("top")
    ax.set_xlabel("Source of the shock", color=C["ink"])
    ax.set_ylabel("Receiver", color=C["ink"])
    save(fig, "fig_connectedness_matrix")


def fig_tci_gap():
    measures = read(config.TVP_MEASURES_FILE, spec=config.TVP_MAIN_SPEC)
    fig, (top, bottom) = figure(3.9, nrows=2, sharex=True)
    shade_crises(top, measures.index)
    shade_crises(bottom, measures.index, labels=False)
    top.plot(measures.tci, color=C["parent"])
    top.set_ylabel("Total connectedness (%)")
    zero_line(bottom.axhline)
    bottom.plot(measures.delta_mean, color=C["parent"])
    bottom.set_ylabel("ESG minus parent (pp)")
    fig.align_ylabels()
    panel_letter(top, "a")
    panel_letter(bottom, "b")
    save(fig, "fig_tci_gap")


def fig_crisis_calm():
    table = read(config.TVP_DELTA_CRISIS_FILE, spec=config.TVP_MAIN_SPEC)
    y = np.array([0, 1, 2, 3, 4, 5.3])
    fig, ax = figure(2.8, config.FIGURE_HALF_WIDTH)
    zero_line(ax.axvline)
    ax.hlines(y, table.calm, table.crisis, color=C["baseline"], lw=1.2)
    ax.plot(table.calm, y, "o", ms=config.FIGURE_ESTIMATE, color="white", markeredgecolor=C["ink"], markeredgewidth=0.8,
            label="Calm weeks")
    ax.plot(table.crisis, y, "o", ms=config.FIGURE_ESTIMATE, color=C["parent"], label="Crisis weeks")
    ax.axhline(4.65, color=C["baseline"], lw=config.FIGURE_THIN_LINE)
    ax.set_yticks(y, PAIR_NAMES + ["Average"])
    ax.set(ylim=(5.8, -0.6), xlabel="Mean ESG–parent gap (pp)")
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x")
    ax.legend(loc="upper left", handletextpad=0.2)
    # Same height above the frame as the labels of fig_shift_distribution, printed beside this figure
    ax.set_title(" ", fontsize=config.FIGURE_FONT_SIZE, pad=2.7)
    save(fig, "fig_crisis_calm")


def fig_shift_distribution():
    gap, crisis = power.dynamic_gaps()[power.MAIN]
    d, _, _ = tests.shift_test(gap, crisis)
    threshold = tests.critical_value(d)
    fig, ax = figure(2.8, config.FIGURE_HALF_WIDTH)
    ax.hist(d, bins=40, color=C["parent_light"], edgecolor=C["parent"], linewidth=0.4)
    for x in (-threshold, threshold):
        ax.axvline(x, color=C["ink"], lw=config.FIGURE_THIN_LINE, dashes=(5, 3))
        ax.text(x, 1.01, signed(x), ha="center", va="bottom", transform=ax.get_xaxis_transform())
    ax.axvline(d[0], color=C["red"], lw=1.1)
    ax.text(d[0], 1.01, f"D = {signed(d[0])}", ha="center", va="bottom", transform=ax.get_xaxis_transform())
    ax.grid()
    ax.set(xlabel="D(s), shifted calendars (pp)", ylabel="Number of shifts")
    save(fig, "fig_shift_distribution")


def fig_power():
    """Rejection rate of the calendar-shift test against the size of the effect added to the crisis weeks."""
    curves = read(config.POWER_CURVES_FILE)
    summary = read(config.POWER_SUMMARY_FILE).set_index("specification")
    fig, ax = figure(2.9)
    styles = {power.MAIN: (C["parent"], "Estimated gap, crises placed at every date"),
              power.SIMULATED: (C["esg"], f"{config.TEST_B_DRAWS} samples with constant parameters")}
    for name, (color, label) in styles.items():
        curve = curves[curves.specification == name]
        ax.plot(curve.effect, 100 * curve.power, color=color, label=label)
    for level, text in ((100 * config.TEST_ALPHA, "5% level"), (100 * config.POWER_TARGET, "80% power")):
        ax.axhline(level, color=C["ink"], lw=config.FIGURE_THIN_LINE, dashes=(5, 3))
        ax.annotate(text, (1.49, level), xytext=(0, 3), textcoords="offset points", ha="right")
    main = curves[curves.specification == power.MAIN]
    right, left = {"xytext": (8, -3), "va": "top"}, {"xytext": (-7, 4), "ha": "right"}
    points = [(abs(summary.D[power.MAIN]), " (observed D)", right),
              (abs(summary.delta_mean[power.MAIN]), " (mean gap)", right),
              (summary.mde[power.MAIN], "", left)]
    for x, meaning, side in points:
        y = 100 * np.interp(x, main.effect, main.power)
        ax.plot(x, y, "o", ms=config.FIGURE_ESTIMATE, color=C["parent"])
        ax.annotate(f"{x:.2f} pp{meaning}: {y:.0f}%", (x, y), textcoords="offset points", **side)
    ax.set(xlim=(0, 1.5), ylim=(0, 102), xlabel="Change in the gap added to the crisis weeks, in absolute value (pp)",
           ylabel="Rejections at the 5% level (%)")
    ax.grid()
    ax.legend(loc="lower right", bbox_to_anchor=(0.995, 0.14))
    save(fig, "fig_power")


def fig_dcc_gap():
    gap = read(config.DCC_MEASURES_FILE, spec=config.DCC_MAIN_SPEC).delta_mean.loc[tested_weeks().index]
    fig, ax = figure(2.3)
    shade_crises(ax, gap.index)
    zero_line(ax.axhline)
    ax.plot(gap, color=C["parent"])
    ax.set_ylabel("ESG minus parent correlation")
    save(fig, "fig_dcc_gap")


def fig_pair_gaps():
    measures = read(config.TVP_MEASURES_FILE, spec=config.TVP_MAIN_SPEC)
    panels = list(zip([f"delta_{p}" for p in PAIRS] + ["delta_mean"], PAIR_NAMES + ["Average of the five pairs"]))
    fig, axes = figure(5.2, nrows=3, ncols=2, sharex=True, sharey=True)
    for ax, (column, label) in zip(axes.flat, panels):
        shade_crises(ax, measures.index, labels=False)
        zero_line(ax.axhline)
        ax.plot(measures[column], color=C["parent"], lw=0.8)
        ax.text(0, 1.01, label, va="bottom", transform=ax.transAxes)
    for ax in axes[:, 0]:
        ax.set_ylabel("ESG minus parent (pp)")
    save(fig, "fig_pair_gaps")


def fig_tvp_rolling():
    tvp = read(config.TVP_MEASURES_FILE, spec=config.TVP_MAIN_SPEC).delta_mean
    fig, axes = figure(4.6, nrows=len(config.ROLLING_WINDOWS), sharex=True, sharey=True)
    for i, (ax, window, letter) in enumerate(zip(axes, sorted(config.ROLLING_WINDOWS), "abc")):
        rolling = read(config.ROLLING_MEASURES_FILE, window=window).delta_mean
        shade_crises(ax, tvp.index, labels=i == 0)
        zero_line(ax.axhline)
        ax.plot(tvp, color=C["parent"], lw=0.7, label="TVP-VAR(1)")
        ax.plot(rolling[rolling.index >= tvp.index[0]], color=C["esg"], lw=1.1, label="Rolling VAR(1)")
        ax.text(0, 1.01, f"({letter}) {window}-week windows", va="bottom", transform=ax.transAxes)
    axes[1].set_ylabel("ESG minus parent, average of the five pairs (pp)")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper right", ncol=2)
    save(fig, "fig_tvp_rolling")


def fig_specifications():
    """Full-period gap and crisis-calm difference; each specification has its own critical value."""
    summary = read(config.POWER_SUMMARY_FILE).set_index("specification").drop(index=power.SIMULATED)
    static = read(config.BOOTSTRAP_TWINS_FILE)
    static = static[(static.block_length == config.STATIC_BLOCK_LENGTH) & (static.pair == "mean")].iloc[0]
    test_b = read(config.TEST_B_RESULTS_FILE, draws=config.TEST_B_DRAWS).set_index("series").loc["mean"]
    names = ["Static VAR(4)", *summary.index.str.replace("package demeaning", "demeaned series")]
    y = np.arange(len(names))
    fig, (left, right) = figure(2.7, ncols=2, sharey=True, width_ratios=[1, 1.25])
    interval(left, 0, static.gap, static.ci_low, static.ci_high)
    interval(left, 1, summary.delta_mean.iloc[0], test_b.full_period_ci_low, test_b.full_period_ci_high)
    left.plot(summary.delta_mean.iloc[1:], y[2:], "o", ms=config.FIGURE_ESTIMATE, color=C["parent"])
    left.set_xlabel("Mean gap over the whole period (pp)")
    right.barh(y[1:], 2 * summary.critical_value, left=-summary.critical_value, height=0.6, color=C["grid"])
    right.set_xlim(1.08 * summary.critical_value.max() * np.array([-1, 1]))
    right.plot(summary.D, y[1:], "o", ms=config.FIGURE_ESTIMATE, color=C["parent"])
    for yi, p in zip(y[1:], summary.p_A):
        beside(right, yi, f"p = {p:.3f}")
    right.text(0, 0, "one estimate for the whole period", ha="center", va="center_baseline",
               bbox={"facecolor": "white", "edgecolor": "none", "pad": 2})
    right.set_xlabel("D, crisis minus calm (pp)")
    left.set_yticks(y, names)
    left.set_ylim(len(names) - 0.4, -0.6)
    for ax, letter in ((left, "a"), (right, "b")):
        zero_line(ax.axvline)
        ax.grid(axis="x")
        ax.tick_params(axis="y", length=0)
        panel_letter(ax, letter)
    save(fig, "fig_specifications")


def fig_gap_sources():
    """Static gap of each pair, split by the origin of the volatility received."""
    breakdown = read(config.STATIC_BREAKDOWN_FILE)
    breakdown = breakdown[(breakdown["sample"] == "full") & (breakdown.block_length == config.STATIC_BLOCK_LENGTH)]
    y = np.array([0, 1, 2, 3, 4, 5.4])
    fig, axes = figure(2.6, ncols=2, sharex=True, sharey=True)
    panels = (("from_equity", "From the 8 other equity indices (pp)"), ("from_other_assets", "From the 7 other assets (pp)"))
    for ax, letter, (measure, label) in zip(axes, "ab", panels):
        gaps = breakdown[breakdown.measure == measure].set_index("pair").loc[PAIRS + ["mean"]]
        for yi, (name, g) in zip(y, gaps.iterrows()):
            average = name == "mean"
            interval(ax, yi, g.estimate, g.ci_low, g.ci_high, average)
            beside(ax, yi, signed(g.estimate))
        zero_line(ax.axvline)
        ax.axhline(4.7, color=C["baseline"], lw=config.FIGURE_THIN_LINE)
        ax.set_xlabel(label)
        ax.set_ylim(6, -0.6)
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="x")
        panel_letter(ax, letter)
    axes[0].set_yticks(y, PAIR_NAMES + ["Average"])
    save(fig, "fig_gap_sources")


def fig_error_autocorrelation():
    """Average autocorrelation of the standardized forecast errors, in the estimated models and in simulated data."""
    acf = read(config.CALIB_ACF_FILE).set_index(["process", "nlag"])
    lags = np.arange(1, acf.shape[1] + 1)
    band = 1.96 / np.sqrt(len(read(config.TVP_MEASURES_FILE, spec=config.TVP_MAIN_SPEC)))
    fig, (left, right) = figure(2.6, ncols=2, sharey=True)
    # One color per series over the two panels; the markers keep them apart in black and white
    lines = {left: [(("observed", 1), C["parent"], "-o", "Estimated"), (("var4", 1), C["esg"], "-s", "Simulated, 4 true lags"),
                    (("var1", 1), C["muted"], "-^", "Simulated, 1 true lag")],
             right: [(("observed", 1), C["parent"], "-o", "1 lag"), (("observed", 2), C["red"], "-s", "2 lags"),
                     (("observed", 4), C["ink"], "-^", "4 lags")]}
    for (ax, series), letter in zip(lines.items(), "ab"):
        ax.axhspan(-band, band, color=C["crisis"], lw=0, zorder=0)
        zero_line(ax.axhline)
        for key, color, style, label in series:
            ax.plot(lags, acf.loc[key], style, color=color, label=label)
        ax.legend(loc="lower right", handlelength=2, labelspacing=0.3, borderaxespad=0.6)
        ax.set_xticks(lags)
        ax.set_xlabel("Lag (weeks)")
        ax.grid()
        panel_letter(ax, letter)
    left.yaxis.set_major_locator(MultipleLocator(0.05))
    left.set_ylabel("Average autocorrelation")
    save(fig, "fig_error_autocorrelation")


def fig_sensitivity():
    """Mean gap for the 36 combinations of forgetting factors and lags."""
    table = read(config.SENS_TESTS_FILE)
    test_b = read(config.TEST_B_RESULTS_FILE, draws=config.TEST_B_DRAWS).set_index("series").loc["mean"]
    kappa1, kappa2 = sorted(table.kappa1.unique()), sorted(table.kappa2.unique())
    # Blue for the value of the main model
    styles = dict(zip(kappa2, ((C["esg"], "s"), (C["parent"], "o"), (C["ink"], "^"))))
    fig, axes = figure(2.6, ncols=3, sharex=True, sharey=True)
    for ax, nlag, letter in zip(axes, sorted(table.nlag.unique()), "abc"):
        ax.axvspan(test_b.full_period_ci_low, test_b.full_period_ci_high, color=C["crisis"], lw=0, zorder=0)
        zero_line(ax.axvline)
        for row in table[table.nlag == nlag].itertuples():
            y = kappa1.index(row.kappa1) + 0.22 * (kappa2.index(row.kappa2) - 1)
            stable = row.unstable_after == 0
            color, marker = styles[row.kappa2]
            ax.plot(row.delta_mean, y, marker, ms=3.2, color=color, markerfacecolor=color if stable else "white",
                    markeredgewidth=0.8)
            if row.is_main:
                ax.plot(row.delta_mean, y, "o", ms=8, color=C["ink"], markerfacecolor="none", markeredgewidth=0.8)
        ax.set_xlabel(f"Mean gap, {nlag} lag{'s' if nlag > 1 else ''} (pp)")
        ax.grid()
        panel_letter(ax, letter)
    axes[0].set_yticks(range(len(kappa1)), [f"{k:g}" for k in kappa1])
    axes[0].set_ylim(len(kappa1) - 0.5, -0.5)
    axes[0].set_ylabel("Coefficient forgetting factor")
    handles = [plt.Line2D([], [], marker=marker, ls="", ms=3.2, color=color, label=f"{k:g}")
               for k, (color, marker) in styles.items()]
    handles.append(plt.Line2D([], [], marker="o", ls="", ms=3.2, color=C["muted"], markerfacecolor="white",
                              markeredgewidth=0.8, label="some unstable weeks"))
    handles.append(plt.Line2D([], [], marker="o", ls="", ms=8, color=C["ink"], markerfacecolor="none",
                              markeredgewidth=0.8, label="main model"))
    fig.legend(handles=handles, title="Covariance forgetting factor", loc="outside upper left", ncol=5, handletextpad=0.2,
               alignment="left")
    save(fig, "fig_sensitivity")


def main():
    for draw in (fig_correlations, fig_pairs_overview, fig_decomposition, fig_static_forest, fig_connectedness_matrix,
                 fig_tci_gap, fig_crisis_calm, fig_shift_distribution, fig_power, fig_dcc_gap, fig_pair_gaps,
                 fig_tvp_rolling, fig_specifications, fig_gap_sources, fig_error_autocorrelation, fig_sensitivity):
        draw()


if __name__ == "__main__":
    main()
