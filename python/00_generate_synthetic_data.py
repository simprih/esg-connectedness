"""Simulate raw MSCI and Bloomberg files with a known ESG minus parent gap, to run the project without licensed data."""

import importlib
import io

import numpy as np
import pandas as pd

import config

crisis_weeks = importlib.import_module("06_count_crisis_weeks")
ASSETS = config.ASSET_ORDER
PARENTS = list(config.TWINS.values())
REGION = {**{p: p for p in PARENTS}, **config.TWINS}  # equity index to its region
REGIMES = ("calm", "crisis")


def lag_matrix():
    """Weekly VAR(1) coefficients: persistence of each series, and spillovers between equity indices of two regions."""
    coef = np.diag(np.full(len(ASSETS), config.SYNTHETIC_OWN_LAG))
    for i, a in enumerate(ASSETS):
        for j, b in enumerate(ASSETS):
            if a in REGION and b in REGION and REGION[a] != REGION[b]:
                coef[i, j] = config.SYNTHETIC_EQUITY_LAG
    return coef


def shock_covariance(regime):
    """Covariance of the weekly shocks: an ESG index loads less than its parent on the world and equity factors."""
    shares, cut = config.SYNTHETIC_EQUITY_SHARES[regime], config.SYNTHETIC_ESG_CUT[regime]
    factors = ["world", "equity"] + PARENTS
    loadings = pd.DataFrame(0.0, index=ASSETS, columns=factors)
    for a in ASSETS:
        if a in REGION:
            kept = 1 - cut[REGION[a]] if a in config.TWINS else 1
            loadings.loc[a, ["world", "equity"]] = np.sqrt([shares["world"] * kept, shares["equity"] * kept])
            loadings.loc[a, REGION[a]] = np.sqrt(shares["region"])
        else:
            loadings.loc[a, "world"] = np.sqrt(config.SYNTHETIC_OTHER_WORLD_SHARE[regime])
    common = loadings.to_numpy() @ loadings.to_numpy().T
    correlation = common + np.diag(1 - np.diag(common))
    scale = config.SYNTHETIC_SHOCK_SD * (config.SYNTHETIC_CRISIS_SCALE if regime == "crisis" else 1)
    return scale ** 2 * correlation


def gfevd(coef, sigma, horizon):
    """Normalized generalized variance decomposition of a VAR(1), in percent; written apart from the R version."""
    powers = [np.linalg.matrix_power(coef, h) for h in range(horizon)]
    explained = sum((a @ sigma) ** 2 for a in powers) / np.diag(sigma)
    theta = explained / sum(np.diag(a @ sigma @ a.T) for a in powers)[:, None]
    return 100 * theta / theta.sum(axis=1, keepdims=True)


def esg_gaps(coef, sigma):
    """True ESG minus parent gap of each pair, and their average."""
    theta = pd.DataFrame(gfevd(coef, sigma, config.SYNTHETIC_HORIZON), index=ASSETS, columns=ASSETS)

    def from_ex_twin(index, twin):
        return 100 - theta.loc[index, index] - theta.loc[index, twin]

    gaps = {parent: from_ex_twin(esg, parent) - from_ex_twin(parent, esg) for esg, parent in config.TWINS.items()}
    return pd.Series({**gaps, "mean": np.mean(list(gaps.values()))})


def simulate_log_rv(crisis, coef, sigmas, constants, rng):
    """Weekly log realized volatility from the VAR(1), started at its calm mean."""
    roots = {r: np.linalg.cholesky(sigmas[r]) for r in REGIMES}
    y = np.empty((len(crisis), len(ASSETS)))
    previous = np.linalg.solve(np.eye(len(ASSETS)) - coef, constants["calm"])
    for t, in_crisis in enumerate(crisis):
        r = "crisis" if in_crisis else "calm"
        previous = y[t] = constants[r] + coef @ previous + roots[r] @ rng.standard_normal(len(ASSETS))
    return y


def daily_returns(days, weeks, log_rv, correlation, rng):
    """Five correlated daily returns per week, scaled so that their realized volatility is exactly the simulated one."""
    draws = rng.standard_normal((len(days), len(ASSETS))) @ np.linalg.cholesky(correlation).T
    week_of_day = weeks.get_indexer(days.to_series().dt.to_period("W-THU").dt.end_time.dt.normalize())
    norm = np.sqrt(pd.DataFrame(draws ** 2).groupby(week_of_day).transform("sum").to_numpy())
    return np.exp(log_rv[week_of_day]) * draws / norm


def return_correlation():
    """Correlation of the daily returns: the calm shocks, except that each ESG index is its parent plus a small noise."""
    base = [a for a in ASSETS if a not in config.TWINS]
    sigma = pd.DataFrame(shock_covariance("calm"), index=ASSETS, columns=ASSETS).loc[base, base] / config.SYNTHETIC_SHOCK_SD ** 2
    weights = pd.DataFrame(0.0, index=ASSETS, columns=base)
    for a in ASSETS:
        weights.loc[a, config.TWINS.get(a, a)] = config.SYNTHETIC_TWIN_CORRELATION if a in config.TWINS else 1
    correlation = (weights @ sigma @ weights.T).to_numpy(copy=True)
    np.fill_diagonal(correlation, 1)
    return correlation


def write_msci(prices, level):
    """Write the MSCI files as the website exports them: text cells, six lines above the header, a notice at the end."""
    names = {code: name for name, code in config.MSCI_COLUMNS.items()}
    lots = {"esg": list(config.TWINS), "parents": PARENTS}
    for lot, codes in lots.items():
        for chunk, (first, last) in config.SYNTHETIC_CHUNKS.items():
            part = prices.loc[first:last, codes]
            rows = [["Simulated data, not MSCI data"] + [None] * len(codes)]
            rows += [[None] * (len(codes) + 1) for _ in range(config.MSCI_HEADER_ROW - 1)]
            rows += [["Date"] + [names[c] for c in codes]]
            rows += [[f"{day:%b} {day.day}, {day.year}"] + [f"{v:,.6f}" for v in values]
                     for day, values in zip(part.index, part.to_numpy())]
            rows += [["Simulated data for tests only."] + [None] * len(codes)]
            # The real files have the .xls extension; pandas recognizes the format from the content
            buffer = io.BytesIO()
            pd.DataFrame(rows).to_excel(buffer, index=False, header=False, engine="openpyxl")
            (config.RAW_DIR / f"{lot}_{level}_{chunk}.xls").write_bytes(buffer.getvalue())


def write_bloomberg(prices):
    """Write the seven other assets as a BDH sheet: serial date, price and an empty column for each asset."""
    serial = (prices.index - pd.Timestamp(config.EXCEL_ORIGIN)).days
    codes = [a for a in ASSETS if a not in REGION]
    blocks = {}
    for code in codes:
        blocks[f"{code} date"] = [code, *serial]
        blocks[f"{code} price"] = [None, *prices[code]]
        blocks[f"{code} empty"] = [None] * (len(prices) + 1)
    pd.DataFrame(blocks).to_excel(config.BLOOMBERG_FILE, index=False, header=False, engine="openpyxl")


def main():
    if not config.SYNTHETIC:
        raise SystemExit("set ESG_SYNTHETIC=1: this script never writes in the folders of the real data")
    rng = np.random.default_rng(config.SYNTHETIC_SEED)
    days = pd.bdate_range(config.SYNTHETIC_FIRST_DAY, config.SYNTHETIC_LAST_DAY)
    weeks = pd.date_range(days[0], days[-1] + pd.Timedelta(days=6), freq=config.WEEK_RULE)

    crises = pd.read_csv(config.CRISIS_FILE, parse_dates=["start", "end"])
    flags, _ = crisis_weeks.crisis_flags(weeks, crises[crises.window == config.CRISIS_WINDOW_MAIN])
    crisis = flags.any(axis=1).to_numpy()

    coef = lag_matrix()
    if np.abs(np.linalg.eigvals(coef)).max() >= 1:
        raise ValueError("the simulated VAR is not stable")
    sigmas = {r: shock_covariance(r) for r in REGIMES}
    average = np.log([config.SYNTHETIC_VOLATILITY[REGION.get(a, a)] / 100 for a in ASSETS])
    calm = (np.eye(len(ASSETS)) - coef) @ average
    constants = {"calm": calm, "crisis": calm + config.SYNTHETIC_CRISIS_SHIFT}

    log_rv = simulate_log_rv(crisis, coef, sigmas, constants, rng)
    returns = daily_returns(days, weeks, log_rv, return_correlation(), rng)
    returns[0] = 0
    start = np.array([config.SYNTHETIC_START_LEVEL.get(a, 1000) for a in ASSETS])
    prices = pd.DataFrame(start * np.exp(returns.cumsum(axis=0)), index=days, columns=ASSETS)
    dividends = np.exp(config.SYNTHETIC_DIVIDEND_YIELD / 261 * np.arange(len(days)))

    config.RAW_DIR.mkdir(parents=True, exist_ok=True)
    write_msci(prices, "price")
    write_msci(prices.mul(dividends, axis=0), "net")
    write_bloomberg(prices)

    # The truth, to compare with the estimates: parameters, gaps and simulated series
    pooled = np.average([sigmas["calm"], sigmas["crisis"]], axis=0, weights=[(~crisis).sum(), crisis.sum()])
    parameters = [pd.DataFrame(m, columns=ASSETS).assign(matrix=name, asset=ASSETS)
                  for name, m in [("coef", coef), *sigmas.items()]]
    parameters.append(pd.DataFrame(constants.values(), columns=ASSETS).assign(matrix="constant", asset=REGIMES))
    pd.concat(parameters).to_csv(config.SYNTHETIC_DIR / config.SYNTHETIC_VAR_FILE, index=False)
    gaps = pd.DataFrame({r: esg_gaps(coef, sigmas[r]) for r in REGIMES})
    gaps["difference"] = gaps.crisis - gaps.calm
    gaps["pooled"] = esg_gaps(coef, pooled)
    gaps.rename_axis("pair").to_csv(config.SYNTHETIC_DIR / config.SYNTHETIC_GAPS_FILE)
    pd.DataFrame(log_rv, index=weeks, columns=ASSETS).assign(crisis=crisis).rename_axis("date").to_csv(
        config.SYNTHETIC_DIR / config.SYNTHETIC_LOG_RV_FILE)

    print(f"{len(days)} days, {len(weeks)} weeks of which {crisis.sum()} in a crisis; files in {config.RAW_DIR}")
    print("\nTrue ESG minus parent gap, in percentage points")
    print(gaps.round(2).to_string())


if __name__ == "__main__":
    main()
