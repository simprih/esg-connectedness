# Interdependencies and Risk Transmission Across Major ESG Indices

Do MSCI Selection indices (formerly ESG Leaders) receive fewer volatility shocks than their parent indices, and does this change during crises? We study 17 assets over 2010-2026: five MSCI regional indices, their ESG versions, and seven commodity, bond and currency series. Volatility spillovers are measured on weekly realized volatility with the Diebold-Yilmaz (2012) connectedness approach, in a static VAR and a TVP-VAR, and diversification with a DCC-GARCH.

```mermaid
flowchart LR
    A[MSCI + Bloomberg daily data] --> B[Weekly realized volatility] --> C[Static connectedness]
    C --> D[Dynamic connectedness and crisis tests] --> E[DCC-GARCH] -.-> F[Networks] -.-> G[Portfolios]
    classDef planned stroke-dasharray: 5 5
    class F,G planned
```

## Key findings (preliminary)

ESG indices receive slightly less volatility from the rest of the system than their parents. The difference is small, and we find no evidence that it changes in crises.

The gap is the share of shocks received from the 15 other assets, ESG index minus parent, averaged over the five regions (percentage points). A negative gap means that the ESG index receives less.

| Model | Mean gap | Crisis minus calm | p-value |
|---|---|---|---|
| Static VAR(4) | -0.83 | | |
| TVP-VAR(1), main model | -0.65 | +0.31 | 0.384 |
| TVP-VAR(2) | -0.62 | +0.21 | 0.478 |
| TVP-VAR(1), series demeaned over the full sample | -0.59 | +0.28 | 0.404 |
| Rolling VAR(1), 104 weeks | -0.77 | +0.13 | 0.612 |
| Rolling VAR(1), 156 weeks | -0.80 | +0.19 | 0.365 |
| Rolling VAR(1), 208 weeks | -0.77 | +0.06 | 0.592 |

- **Average gap.** The static gap has a 95% bootstrap interval of [-1.33, -0.34] (p = 0.002). It comes from the other equity indices, not from commodities, bonds or the dollar, and it is largest for Pacific ex Japan.
- **Change in crises.** The p-values come from circular shifts of the crisis calendar. "Not detected" does not mean "zero": the TVP-VAR smooths changes over time. On simulated data with a true change of -2.15 points in crises, it finds 29% of the change and the test detects it in 12% of the samples.
- **Level in crises.** In the 107 crisis weeks alone, the gap is -0.39 points and is not statistically different from zero (p = 0.32, 95% interval [-1.08, 0.45]).
- **Diversification.** With the DCC-GARCH, the average correlation of an ESG index with the other assets is 0.008 lower than that of its parent (p < 0.001), with no detected change in crises (p = 0.20, and 0.30 with the estimation error). This does not mean that the advantage holds in crises: on simulated data where it vanishes in crisis weeks, the DCC still shows 73% of it.

## Motivation

Investors often assume that ESG indices hold up better in crises and offer better diversification. The literature on ESG volatility spillovers gives mixed results. An ESG index and its parent share most of their constituents, so a direct comparison mostly measures their link with each other. We therefore separate the risk an index receives from its twin from the risk it receives from the rest of the system: other regions, commodities, bonds and the dollar.

## Methodology

- Static connectedness: VAR(4), generalized forecast error variance decomposition, H = 10 (Diebold and Yilmaz, 2012). Moving block bootstrap for the ESG minus parent gap.
- Dynamic connectedness: TVP-VAR (Antonakakis et al., 2020), with rolling-window Diebold-Yilmaz as a robustness check. Crisis and calm weeks are compared on crisis periods dated from events.
- Dynamic correlations: DCC-GARCH (Engle, 2002).
- Network structure (planned): minimum spanning tree and planar maximally filtered graph.
- Portfolio implications (planned): network-based allocation, compared with benchmark portfolios.

## Design choices

- Weekly data, Friday to Thursday: limits the effect of non-synchronous closing times across regions and avoids the Friday effect.
- Realized volatility from daily closes, since MSCI only provides closing levels.
- No look-ahead: the TVP-VAR prior is estimated on the first 104 weeks, which are then dropped from all measures.
- Crisis periods are fixed ex ante from dated events, before looking at any result. `config/crisis_periods.csv` gives the event and the source of each date.
- Inference by moving block bootstrap, calendar shifts and simulation rather than by visual inspection of the series.

## Technical contributions

- **TVP-VAR filter** (`R/tvp_var.R`). An adaptation of `ConnectednessApproach::TVPVAR` with a time-varying constant, following Primiceri (2005), because log volatility has a mean that moves over time. In its `package` mode it returns the same coefficients and covariances as the original (difference below 1e-14).
- **Memory.** The package stores two covariance matrices of the coefficients per week. With 17 series and 4 lags the state has 1,173 elements, which would take about 18 GB over 840 weeks. The filter keeps only the current matrix, about 11 MB.
- **Twin-adjusted FROM.** The share of shocks that an index receives from its twin is removed for both members of a pair, so that they are compared on the same 15 assets.
- **Tests under constant parameters** (`R/12`). The whole TVP-VAR is estimated again on 999 samples simulated from a VAR whose parameters never change. This shows how much of the crisis-calm difference the filter creates by itself.
- **Known answer** (`python/00`, `R/27`). On simulated data where the ESG advantage is set in advance, we measure how much of it the models find.

## Data

The data are licensed (MSCI, Bloomberg) and are not included in this repository.

| Series | Source |
|---|---|
| MSCI USA, Europe, Japan, Emerging Markets, Pacific ex Japan (Standard, Large+Mid Cap) | MSCI End of Day Index Data Search |
| The same five indices in their Selection (former ESG Leaders) version | MSCI End of Day Index Data Search |
| Brent crude oil, first-month futures | Bloomberg `CO1 Comdty` |
| Gold, spot | Bloomberg `XAU Curncy` |
| COMEX copper, first-month futures | Bloomberg `HG1 Comdty` |
| Dutch TTF natural gas, first-month futures, in USD | Bloomberg `TZT1 Comdty` |
| Bloomberg US Treasury Total Return Index | Bloomberg `LUATTRUU Index` |
| Bloomberg Euro-Aggregate Treasury Total Return Index, USD hedged | Bloomberg `H02004US Index` |
| US Dollar Index | Bloomberg `DXY Curncy` |

All series are daily closing levels in USD, from 1 September 2010. Place the raw files in `data/raw/`:

- 16 MSCI exports named `{lot}_{level}_{chunk}.xls`, with `lot` in `esg`, `parents`, `level` in `price`, `net`, and `chunk` in `2010-2014`, `2015-2019`, `2020-2024`, `2025-14102026`. Each file holds five indices.
- `bloomberg_daily.xlsx`: one sheet built with `BDH(ticker, "PX_LAST", ...)`, one block of three columns per asset (date, price, empty), asset names on the first row.

## Run without the licensed data

`python/00_generate_synthetic_data.py` simulates the 17 raw files in the same format, for the same dates. No parameter is estimated on the licensed data. Weekly log volatility follows a VAR(1) with volatility clustering, regional links, and larger and more common shocks in the crisis weeks. Each ESG index reacts less than its parent to the shocks common to all markets, so the true gap is known: -2.06 points in calm weeks and -4.21 in crisis weeks, on average.

```
python run_all.py --synthetic
```

This runs every script on the simulated data, with fewer random draws, in about ten minutes. It writes in `data/synthetic/` and `output/synthetic/`, never in the folders of the real data.

`R/27` estimates the models on 99 such samples per scenario. With a constant gap of -2.06, the static VAR finds -2.00 and the TVP-VAR -1.80. When the gap changes by -2.15 in crisis weeks, the TVP-VAR finds only 29% of the change, because it smooths it over the calm weeks. With 99 samples, the 95% interval is 23 to 35% for this share, and 6 to 20% for the rejection rate of 12%.

## Repository structure

```
run_all.py                              every script below, in order
config/crisis_periods.csv               crisis dates, events and sources
config/esg_launch_dates.csv             launch dates of the ESG indices (MSCI back-tests earlier data)
python/config.py, R/00_setup.R          paths and parameters
R/tvp_var.R                             TVP-VAR filter with a time-varying constant
R/dcc_tools.R                           DCC-GARCH model, correlation gap, simulated returns
R/var_bootstrap.R                       VAR, variance decomposition, block bootstrap, parallel and resumed runs

python/00_generate_synthetic_data.py    simulated raw files with a known ESG gap (synthetic run only)
python/01_build_daily_prices.py         raw MSCI and Bloomberg files to daily prices (17 assets)
python/02_build_weekly_series.py        weekly log returns and log realized volatility (Friday to Thursday)
python/03_descriptive_stats.py          descriptive statistics and unit-root tests (Table 1)

R/04_dy_static.R                        static Diebold-Yilmaz connectedness, lag selection, robustness
R/05_bootstrap_twins.R                  moving block bootstrap of the ESG minus parent gap

python/06_count_crisis_weeks.py         crisis and calm weeks per crisis window
R/07_tvp_var_fit.R                      TVP-VAR estimates with 1, 2 and 4 lags
R/08_tvp_var_diagnostics.R              lag choice, forecast errors, unstable weeks
R/09_tvp_connectedness.R                weekly connectedness and ESG minus parent gap
python/10_describe_tvp_connectedness.py descriptive tables and figures
python/11_crisis_calm_tests.py          calendar-shift and Newey-West tests
R/12_bootstrap_constant_params.R        crisis-calm test under constant parameters (999 simulated samples)
R/13_rolling_dy.R                       rolling-window connectedness
python/14_rolling_crisis_tests.py       crisis-calm tests on the rolling windows

R/15_dcc_fit.R                          DCC-GARCH estimates and diagnostics
R/16_dcc_diversification.R              correlation of each index with the rest of the system
python/17_dcc_crisis_tests.py           crisis-calm tests on the correlation gap

python/18_power_analysis.py             critical value and power of the calendar-shift test
python/20_static_gap_breakdown.py       renormalized measure, regions, sources of the gap, back-tested data
R/21_tvp_sensitivity.R                  36 combinations of forgetting factors and lags
python/22_tvp_sensitivity_tests.py      tests and out-of-sample comparison of the 36 combinations
R/23_tvp_error_autocorrelation.R        autocorrelation of the forecast errors, real and simulated data
python/24_dynamic_gap_robustness.py     dynamic gap with other measures and samples
python/25_crisis_gap_level.py           is the gap different from zero in crisis weeks?
python/26_paper_figures.py              figures of the paper
R/27_known_gap_recovery.R               do the models find a gap known in advance? (synthetic run only)
R/28_dcc_bootstrap.R                    DCC-GARCH estimated again on 999 simulated samples
python/29_dcc_bootstrap_tests.py        tests on the correlation gap with these samples
```

Scripts write to `data/processed/` and `output/`, which are not tracked.

## Tools

- Python (pandas, NumPy, SciPy, statsmodels, arch) for the data, descriptive statistics, tests and figures.
- R (ConnectednessApproach, vars, rmgarch) for connectedness and DCC-GARCH.

## How to run

Tested with Python 3.14 and R 4.6.1. Python:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

R, with the exact package versions of `renv.lock`:

```
Rscript -e 'install.packages("renv")'
Rscript -e 'renv::restore(library = .libPaths()[1], prompt = FALSE)'
```

`ConnectednessApproach` is installed from a fixed commit of its GitHub repository, because the filter is compared with this exact version.

Then, from the project root:

```
python run_all.py
```

`python run_all.py --from 11` starts at script 11, and `--only 11 18` runs these two scripts. The full run takes about one hour on 4 cores, most of it in the simulations of `R/12`, `R/21` and `R/23`. An interrupted `R/12` resumes where it stopped, and refuses saved draws made with other settings or other data.

## Tests

```
pip install -r requirements-dev.txt
pytest
Rscript tests/test_tvp_var.R
Rscript tests/test_bootstrap_resume.R
```

- Python: weekly returns and realized volatility, incomplete weeks, crisis overlaps, invariance of the calendar-shift test, OLS slope equal to the crisis-calm difference, reproducible bootstrap, raw files read without loss.
- R: same results as `ConnectednessApproach`, no use of future data, unstable weeks, resumed bootstrap.

GitHub Actions runs these tests, Ruff and a short version of `R/27` at each push.

## Status

- Static connectedness, dynamic connectedness, crisis-calm tests: done.
- DCC-GARCH: estimates and crisis-calm tests done, test under constant parameters to do.
- Networks, portfolios: planned.

The paper is in preparation.

## References

- Antonakakis, N., Chatziantoniou, I. and Gabauer, D. (2020). Refined measures of dynamic connectedness based on time-varying parameter vector autoregressions. Journal of Risk and Financial Management, 13(4), 84.
- Brüggemann, R., Jentsch, C. and Trenkler, C. (2016). Inference in VARs with conditional heteroskedasticity of unknown form. Journal of Econometrics, 191(1), 69-85.
- Diebold, F. X. and Yilmaz, K. (2012). Better to give than to receive: Predictive directional measurement of volatility spillovers. International Journal of Forecasting, 28(1), 57-66.
- Engle, R. F. (2002). Dynamic conditional correlation: A simple class of multivariate generalized autoregressive conditional heteroskedasticity models. Journal of Business and Economic Statistics, 20(3), 339-350.
- Mantegna, R. N. (1999). Hierarchical structure in financial markets. European Physical Journal B, 11, 193-197.
- Primiceri, G. E. (2005). Time varying structural vector autoregressions and monetary policy. Review of Economic Studies, 72(3), 821-852.
- Tumminello, M., Aste, T., Di Matteo, T. and Mantegna, R. N. (2005). A tool for filtering information in complex systems. PNAS, 102(30), 10421-10426.

## Author

Simon Prihnenko, ESILV, student researcher at the De Vinci Research Center.

Supervised by Dr. Duc-Thi Luu.
