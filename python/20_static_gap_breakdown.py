"""Static ESG minus parent gap: other normalization, differences between regions, sources, sample without back-tested data.

Every statistic is computed on the decompositions saved by R/05, so all share the draws of the Block 2 bootstrap."""

import numpy as np
import pandas as pd
from statsmodels.stats.multitest import multipletests

import config

LEVEL = "price"
ESG, PARENTS = list(config.TWINS), list(config.TWINS.values())
INDICES = ESG + PARENTS
OTHER_ASSETS = [a for a in config.ASSET_ORDER if a not in INDICES]
N_PAIRS = len(PARENTS)


def read_draws():
    """Shares received by the ten indices, draw x receiver x source, by sample and block length; draw 0 is the estimate."""
    wide = pd.read_csv(config.PROCESSED_DIR / config.BOOTSTRAP_THETA_FILE.format(level=LEVEL))
    columns = [f"{i}.{j}" for i in INDICES for j in config.ASSET_ORDER]
    return {key: group.sort_values("draw")[columns].to_numpy().reshape(-1, len(INDICES), len(config.ASSET_ORDER))
            for key, group in wide.groupby(["sample", "block_length"], sort=False)}


def pair_gaps(theta):
    """ESG minus parent gap of each pair (columns) in every draw, in total and by source, and with rows renormalized."""
    source = {a: k for k, a in enumerate(config.ASSET_ORDER)}
    receiver = np.arange(len(INDICES))
    twin = [source[a] for a in PARENTS + ESG]
    others = theta.copy()
    others[:, receiver, [source[a] for a in INDICES]] = 0
    others[:, receiver, twin] = 0

    def gap(received):
        return received[:, :N_PAIRS] - received[:, N_PAIRS:]

    from_ex_twin = others.sum(axis=2)
    gaps = {"gap": gap(from_ex_twin), "gap_renormalized": gap(100 * from_ex_twin / (100 - theta[:, receiver, twin])),
            "from_equity": gap(others[:, :, [source[a] for a in INDICES]].sum(axis=2)),
            "from_other_assets": gap(others[:, :, [source[a] for a in OTHER_ASSETS]].sum(axis=2))}
    by_source = {config.PAIR_LABELS[p]: gap(others[:, :, [source[p], source[e]]].sum(axis=2)) for e, p in config.TWINS.items()}
    by_source |= {config.ASSET_LABELS[a]: gap(others[:, :, source[a]]) for a in OTHER_ASSETS}
    return gaps, by_source


def summarize(draws):
    """Percentile interval and two-sided p-value of a zero statistic, as in R/05; row 0 of draws is the estimate."""
    estimate, boot = draws[0], draws[1:]
    low, high = np.quantile(boot, [config.TEST_ALPHA / 2, 1 - config.TEST_ALPHA / 2], axis=0)
    tail = np.minimum((boot <= 0).sum(axis=0), (boot >= 0).sum(axis=0))
    return pd.DataFrame({"estimate": estimate, "ci_low": low, "ci_high": high, "boot_sd": boot.std(axis=0, ddof=1),
                         "p_value": np.minimum(1, 2 * (1 + tail) / (len(boot) + 1))})


def pair_table(draws):
    """Five pairs with a Holm correction, then their average, which is a single test."""
    table = summarize(np.column_stack([draws, draws.mean(axis=1)]))
    table.insert(0, "pair", PARENTS + ["mean"])
    table["p_holm"] = np.append(multipletests(table.p_value[:-1], method="holm")[1], np.nan)
    return table


def region_averages(draws):
    """Averages over some pairs only. The group without EM and Pacific ex Japan was chosen after seeing the results."""
    kept = {"without em, pxj": ["em", "pxj"]} | {f"without {p}": [p] for p in PARENTS}
    averages = {name: draws[:, [p not in dropped for p in PARENTS]].mean(axis=1) for name, dropped in kept.items()}
    table = summarize(np.column_stack(list(averages.values())))
    table.insert(0, "pair", list(averages))
    return table


def equality_test(draws):
    """Wald test that the five gaps are equal; its null distribution comes from the draws centered on the estimate."""
    contrasts = draws[:, 1:] - draws[:, :1]
    inverse = np.linalg.inv(np.cov(contrasts[1:], rowvar=False))

    def wald(c):
        return np.einsum("...i,ij,...j", c, inverse, c)

    observed, null = wald(contrasts[0]), wald(contrasts[1:] - contrasts[0])
    return {"wald": observed, "p_value": (1 + (null >= observed).sum()) / (len(null) + 1),
            "critical_value": np.quantile(null, 1 - config.TEST_ALPHA)}


def index_distance():
    """How far each ESG index moves from its parent, on weekly returns and on weekly log realized volatility."""
    returns = pd.read_csv(config.PROCESSED_DIR / config.WEEKLY_RETURNS_FILE.format(level=LEVEL), index_col="date")
    log_rv = pd.read_csv(config.PROCESSED_DIR / config.WEEKLY_LOG_RV_FILE.format(level=LEVEL), index_col="date")
    return pd.DataFrame([{
        "pair": p, "tracking_error": 100 * (returns[e] - returns[p]).std() * np.sqrt(config.WEEKS_PER_YEAR),
        "beta": returns[e].cov(returns[p]) / returns[p].var(), "return_correlation": returns[e].corr(returns[p]),
        "log_rv_correlation": log_rv[e].corr(log_rv[p])} for e, p in config.TWINS.items()])


def main():
    gap_rows, equality_rows, source_rows = [], [], []
    for (sample, block), theta in read_draws().items():
        gaps, by_source = pair_gaps(theta)
        tables = [pair_table(d).assign(measure=m) for m, d in gaps.items()]
        tables.append(region_averages(gaps["gap"]).assign(measure="gap"))
        gap_rows += [t.assign(sample=sample, block_length=block) for t in tables]
        equality_rows += [{"sample": sample, "block_length": block, "measure": m, **equality_test(gaps[m])}
                          for m in ("gap", "gap_renormalized")]
        source_rows += [pair_table(d).drop(columns=["p_value", "p_holm"]).assign(source=s, sample=sample, block_length=block)
                        for s, d in by_source.items()]

    first = ["sample", "block_length", "measure", "pair"]
    breakdown = pd.concat(gap_rows, ignore_index=True)
    breakdown = breakdown[first + [c for c in breakdown if c not in first]]
    equality = pd.DataFrame(equality_rows)
    first = ["sample", "block_length", "source", "pair"]
    sources = pd.concat(source_rows, ignore_index=True)
    sources = sources[first + [c for c in sources if c not in first]]
    distance = index_distance()

    static = pd.read_csv(config.TABLES_DIR / config.BOOTSTRAP_TWINS_FILE.format(level=LEVEL))
    ours = breakdown[(breakdown["sample"] == "full") & (breakdown.measure == "gap") & ~breakdown.pair.str.startswith("without")]
    check = static.merge(ours, on=["block_length", "pair"], suffixes=("", "_here"))
    if len(check) != len(static) or max(np.abs(check[a] - check[b]).max() for a, b in
                                        [("gap", "estimate"), ("ci_low", "ci_low_here"), ("p_value", "p_value_here")]) > 1e-6:
        raise ValueError("the saved draws do not give back the table of R/05: run it again")

    outputs = {config.STATIC_BREAKDOWN_FILE: breakdown, config.STATIC_EQUALITY_FILE: equality,
               config.STATIC_SOURCES_FILE: sources, config.INDEX_DISTANCE_FILE: distance}
    for template, table in outputs.items():
        table.to_csv(config.TABLES_DIR / template.format(level=LEVEL), index=False)

    for sample in breakdown["sample"].unique():
        main_rows = breakdown[(breakdown["sample"] == sample) & (breakdown.block_length == config.STATIC_BLOCK_LENGTH)]
        print(f"\n===== Sample: {sample}, blocks of {config.STATIC_BLOCK_LENGTH} weeks =====")
        print(main_rows.drop(columns=["sample", "block_length"]).round(3).to_string(index=False))
    print("\n===== Are the five gaps equal? =====")
    print(equality.round(3).to_string(index=False))
    print("\n===== Gap by source, full sample (descriptive) =====")
    main_sources = sources[(sources["sample"] == "full") & (sources.block_length == config.STATIC_BLOCK_LENGTH)]
    print(main_sources.pivot(index="source", columns="pair", values="estimate")[PARENTS + ["mean"]].round(2)
          .reindex(main_sources.source.unique()).to_string())
    print("\n===== Distance between each ESG index and its parent =====")
    print(distance.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
