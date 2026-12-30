"""Project-wide parameters: paths, raw file formats and asset names."""

import os
from pathlib import Path

# Paths
ROOT = Path(__file__).resolve().parents[1]
# ESG_SYNTHETIC=1 runs everything on the simulated data of python/00, in separate folders and with fewer random draws
SYNTHETIC = os.environ.get("ESG_SYNTHETIC") == "1"
SYNTHETIC_DIR = ROOT / "data" / "synthetic"
DATA_DIR = SYNTHETIC_DIR if SYNTHETIC else ROOT / "data"
OUTPUT_DIR = ROOT / "output" / "synthetic" if SYNTHETIC else ROOT / "output"
RAW_DIR = DATA_DIR / "raw"  # read-only
PROCESSED_DIR = DATA_DIR / "processed"
BLOOMBERG_FILE = RAW_DIR / "bloomberg_daily.xlsx"
DAILY_PRICES_FILE = "daily_prices_{level}.csv"  # written by 01, read by 02
WEEKLY_RETURNS_FILE = "weekly_returns_{level}.csv"
WEEKLY_LOG_RV_FILE = "weekly_log_rv_{level}.csv"
TABLES_DIR = OUTPUT_DIR / "tables"
TABLE1_STATS_FILE = "table1_stats_{level}.csv"  # every statistic and p-value, unrounded
TABLE1_FILE = "table1_{level}.csv"  # paper layout, with significance stars
DY_STATIC_TABLE_FILE = "dy_static_table_{level}.csv"  # written by R/04
LAUNCH_DATES_FILE = ROOT / "config" / "esg_launch_dates.csv"
CRISIS_FILE = ROOT / "config" / "crisis_periods.csv"
CRISIS_COUNTS_FILE = "crisis_week_counts.csv"
CRISIS_WEEKS_FILE = "crisis_weeks.csv"  # written by 06, read by the R scripts of Block 3
FIGURES_DIR = OUTPUT_DIR / "figures"
TVP_MEASURES_FILE = "tvp_measures_{level}_{spec}.csv"  # written by R/09
TVP_DELTA_CRISIS_FILE = "tvp_delta_crisis_calm_{level}_{spec}.csv"
TVP_FIGURES = ("tvp_tci", "tvp_from_ex_twin", "tvp_delta")  # saved as {name}_{level}_{spec}.png and .pdf
CRISIS_TEST_SUMMARY_FILE = "crisis_test_summary_{level}_{spec}.csv"
CRISIS_TEST_PAIRS_FILE = "crisis_test_pairs_{level}_{spec}.csv"
CRISIS_TEST_FIGURE = "crisis_shift_test"  # saved as {name}_{level}_{spec}.png and .pdf
ESG_GAP_FULL_PERIOD_FILE = "esg_gap_full_period_{level}_{spec}.csv"
TVP_SPEC_SUMMARY_FILE = "tvp_spec_summary_{level}.csv"
BOOTSTRAP_TWINS_FILE = "bootstrap_twins_{level}.csv"  # written by R/05
BOOTSTRAP_THETA_FILE = "bootstrap_theta_{level}.csv"  # written by R/05 in data/processed
STATIC_BREAKDOWN_FILE = "static_gap_breakdown_{level}.csv"
STATIC_EQUALITY_FILE = "static_gap_equality_{level}.csv"
STATIC_SOURCES_FILE = "static_gap_sources_{level}.csv"
INDEX_DISTANCE_FILE = "index_distance_{level}.csv"
ROLLING_MEASURES_FILE = "rolling_measures_{level}_w{window}.csv"  # written by R/13
ROLLING_SUMMARY_FILE = "rolling_summary_{level}.csv"
TEST_B_RESULTS_FILE = "test_b_results_{level}_B{draws}.csv"  # written by R/12
TEST_B_CRISIS_MEANS_FILE = "test_b_crisis_means_{level}_B{draws}.csv"  # written by R/12 in data/processed
TEST_B_PATHS_FILE = "test_b_gap_paths_{level}_B{draws}.csv"  # written by R/12
SENS_GRID_FILE = "tvp_sensitivity_{level}.csv"  # written by R/21
SENS_PATHS_FILE = "tvp_sensitivity_paths_{level}.csv"  # written by R/21 in data/processed
SENS_TESTS_FILE = "tvp_sensitivity_tests_{level}.csv"
SENS_CHOICE_FILE = "tvp_sensitivity_choice_{level}.csv"
CALIB_SUMMARY_FILE = "tvp_autocorrelation_{level}.csv"  # written by R/23
CALIB_ACF_FILE = "tvp_autocorrelation_acf_{level}.csv"
DYNAMIC_ROBUSTNESS_FILE = "dynamic_gap_robustness_{level}.csv"
CRISIS_LEVEL_FILE = "crisis_gap_level_{level}.csv"
CRISIS_LEVEL_SUMMARY_FILE = "crisis_gap_level_summary_{level}.csv"
CRISIS_LEVEL_POWER_FILE = "crisis_gap_level_power_{level}.csv"
CRISIS_BY_PERIOD_FILE = "crisis_gap_by_period_{level}.csv"
POWER_SUMMARY_FILE = "power_summary_{level}.csv"
POWER_CURVES_FILE = "power_curves_{level}.csv"
DCC_STD_RESIDUALS_FILE = "dcc_std_residuals_{level}.csv"  # written by R/16
DCC_MEASURES_FILE = "dcc_measures_{level}_{spec}.csv"  # written by R/16
DCC_TEST_SUMMARY_FILE = "dcc_test_summary_{level}.csv"
DCC_TEST_PAIRS_FILE = "dcc_test_pairs_{level}.csv"
DCC_TEST_SECONDARY_FILE = "dcc_test_secondary_{level}.csv"
DCC_FULL_PERIOD_FILE = "dcc_full_period_{level}.csv"
DCC_LONG_RUN_FILE = "dcc_long_run_gap_{level}.csv"
DCC_TEST_B_DRAWS_FILE = "dcc_test_b_draws_{level}.csv"  # in data/processed, written by R/28
DCC_TEST_B_FILE = "dcc_test_b_{level}.csv"
DCC_TEST_B_CONTROL_FILE = "dcc_test_b_control_{level}.csv"
DCC_FIGURE = "dcc_delta"  # saved as {name}_{level}.png and .pdf

# MSCI exports: 6 metadata rows above the header, dates stored as text ("Sep 1, 2010")
MSCI_HEADER_ROW = 6
MSCI_DATE_FORMAT = "%b %d, %Y"
MSCI_LOTS = ("esg", "parents")
MSCI_N_CHUNKS = 4  # the MSCI site only allows short daily downloads

# Bloomberg BDH export: Excel serial dates, one block of 3 columns per asset (date, price, empty)
EXCEL_ORIGIN = "1899-12-30"
BLOOMBERG_BLOCK_WIDTH = 3

LEVELS = ("price", "net")  # price = main analysis, net = robustness

# Weeks run Friday to Thursday and are labelled by their Thursday close
WEEK_RULE = "W-THU"
DAYS_PER_WEEK = 5
WEEKS_PER_YEAR = 52

# Table 1: descriptive statistics
RETURNS_SCALE = 100  # returns shown in percent
ADF_MAX_LAG = 20  # Schwert (1989) rule, 12 * (T / 100)^(1/4) with T = 840 weeks
ERS_LAGS = 4  # as in ConnectednessApproach::SummaryStatistics
PORTMANTEAU_LAG = 20  # Q(20) and Q2(20), as in Antonakakis et al. (2020)
SIGNIF_LEVELS = (0.01, 0.05, 0.10)  # ***, **, *
TABLE_DIGITS = 3

# Block 3: the TVP-VAR prior is trained on the first weeks, which are then excluded from every measure
TVP_PRIOR_WEEKS = 104
DESCRIPTION_ONLY_CRISES = ("euro_debt",)  # falls inside the prior training period
# Dynamic specifications (names as in R/00_setup.R): the first is the main one, the others are robustness checks
TVP_SPECS = {"lag1": "TVP-VAR(1)", "lag2": "TVP-VAR(2)", "lag1_package": "TVP-VAR(1), package demeaning"}
TVP_MAIN_SPEC = "lag1"
TVP_LAUNCH_SPEC = "lag1_launch"  # main model estimated without back-tested ESG data, prior included
TVP_MAIN_SETTINGS = {"nlag": 1, "kappa1": 0.99, "kappa2": 0.96}  # as in R/00_setup.R
SENS_VALIDATION_WEEKS = 368  # as sens_validation_weeks in R/00_setup.R: the later weeks are never used to choose a model
CRISIS_WINDOW_MAIN = "short"
CRISIS_WINDOW_ROBUST = "long"

# Crisis-calm tests (Block 3): circular calendar shift (main) and Newey-West regression
TEST_ALPHA = 0.05  # two-sided
SHIFT_MIN_WEEKS = 26  # sensitivity: drop shifts shorter than this, which nearly overlap the true crises
NW_FIXED_LAGS = 52

# Secondary analysis (Block 3): mean gap over the whole period, circular block bootstrap on the weekly gap
GAP_BLOCK_LENGTHS = (52, 104)  # first = main, second = sensitivity
GAP_BOOT_DRAWS = 9999
GAP_BOOT_SEED = 20261106
STATIC_BLOCK_LENGTH = 10  # main block length of the Block 2 bootstrap

# Robustness (Block 3): rolling-window DY-2012, window lengths in weeks as in R/00_setup.R, the first is the main one
ROLLING_WINDOWS = (156, 104, 208)

# Power of the calendar-shift test: effects added to the average gap in crisis weeks, in percentage points
POWER_TARGET = 0.80
POWER_MAX_EFFECT = 2
POWER_EFFECT_STEP = 0.01
TEST_B_DRAWS = 19 if SYNTHETIC else 999  # as test_b_draws in R/00_setup.R

# Block 4: correlation measures (names as in R/16), the first is the main one, the others are robustness checks
DCC_SPECS = {"dcc": "DCC", "dcc_ar1": "DCC, AR(1) mean", "rolling": "Rolling correlation, 52 weeks"}
DCC_MAIN_SPEC = "dcc"
DCC_LONG_RUN_BLOCKS = (10, 52)  # weeks; the first is the main one, as in the Block 2 bootstrap
DCC_SECONDARY = {"delta_equity": "8 other equity indices", "delta_other": "7 other assets", "link": "ESG-parent correlation"}

# Synthetic data (python/00). Every number below is chosen by hand, none is estimated on the licensed data.
# Weekly log realized volatility follows a VAR(1) whose shocks have a factor structure, with one covariance matrix in calm
# weeks and one in crisis weeks: the true ESG minus parent gaps are therefore known
SYNTHETIC_SEED = 20261230
SYNTHETIC_FIRST_DAY, SYNTHETIC_LAST_DAY = "2010-09-01", "2026-10-13"
SYNTHETIC_CHUNKS = {"2010-2014": ("2010", "2014"), "2015-2019": ("2015", "2019"), "2020-2024": ("2020", "2024"),
                    "2025-14102026": ("2025", "2026")}  # one MSCI file per period, as in the real exports
SYNTHETIC_HORIZON = 10  # as forecast_horizon in R/00_setup.R
SYNTHETIC_OWN_LAG = 0.55  # effect of a series on itself one week later
SYNTHETIC_EQUITY_LAG = 0.015  # effect of an equity index on each index of another region one week later
SYNTHETIC_CRISIS_SCALE = 1.5  # standard deviation of the shocks in crisis weeks, relative to calm weeks
SYNTHETIC_CRISIS_SHIFT = 0.10  # added to the constant of every series in crisis weeks
# Share of the shock variance of an equity index due to the factor common to all assets, to all equities and to its region
SYNTHETIC_EQUITY_SHARES = {"calm": {"world": 0.10, "equity": 0.35, "region": 0.50},
                           "crisis": {"world": 0.15, "equity": 0.45, "region": 0.35}}
SYNTHETIC_OTHER_WORLD_SHARE = {"calm": 0.10, "crisis": 0.15}  # the seven other assets
# Injected ESG advantage: part of the world and equity shares removed from each ESG index and given to its own shocks
SYNTHETIC_ESG_CUT = {"calm": {"usa": 0.07, "europe": 0.07, "japan": 0.07, "em": 0.13, "pxj": 0.13},
                     "crisis": {"usa": 0.14, "europe": 0.14, "japan": 0.14, "em": 0.26, "pxj": 0.26}}
SYNTHETIC_SHOCK_SD = 0.35  # standard deviation of the weekly shocks in calm weeks
SYNTHETIC_TWIN_CORRELATION = 0.99  # daily returns of an ESG index and its parent
# Average weekly volatility, in percent
SYNTHETIC_VOLATILITY = {"usa": 2.0, "europe": 2.4, "japan": 2.3, "em": 2.2, "pxj": 2.2, "brent": 4.5, "gold": 2.0,
                        "copper": 3.0, "natural_gas": 7.0, "us_treasuries": 0.6, "euro_govt_bonds": 0.5, "dxy": 0.9}
SYNTHETIC_START_LEVEL = {"brent": 75, "gold": 1250, "copper": 350, "natural_gas": 8, "us_treasuries": 1500,
                         "euro_govt_bonds": 180, "dxy": 82}  # first price; 1000 for the equity indices
SYNTHETIC_DIVIDEND_YIELD = 0.02  # annual, the difference between the net and the price levels
SYNTHETIC_VAR_FILE = "true_var.csv"
SYNTHETIC_GAPS_FILE = "true_gaps.csv"
SYNTHETIC_LOG_RV_FILE = "true_log_rv.csv"

TWINS = {"usa_esg": "usa", "europe_esg": "europe", "japan_esg": "japan", "em_esg": "em", "pxj_esg": "pxj"}
PAIR_LABELS = {"usa": "USA", "europe": "Europe", "japan": "Japan", "em": "Emerging Markets", "pxj": "Pacific ex Japan"}
# Asset table of the paper: labels, in its order
ASSET_LABELS = {"usa": "USA", "usa_esg": "USA ESG", "europe": "EUR", "europe_esg": "EUR ESG", "japan": "JPN",
                "japan_esg": "JPN ESG", "em": "EM", "em_esg": "EM ESG", "pxj": "PXJ", "pxj_esg": "PXJ ESG",
                "brent": "BRENT", "natural_gas": "GAS", "copper": "COPPER", "gold": "GOLD",
                "us_treasuries": "UST", "euro_govt_bonds": "EGB", "dxy": "DXY"}
CRISIS_LABELS = {"euro_debt": "Euro debt", "china": "China", "covid": "COVID-19", "ukraine": "Ukraine", "tariffs": "Tariffs"}

# Figure colors: blue is the main series (or the parent), orange the first comparison (or the ESG index). Red and black are for
# further series. Everything else is a neutral grey
COLORS = {"parent": "#174BD7", "parent_light": "#8FAAF0", "esg": "#E66500",
          "red": "#D62728", "ink": "#000000", "ink_secondary": "#404040", "muted": "#6E6E6E", "grid": "#E6E6E6",
          "baseline": "#BFBFBF", "crisis": "#E9E9E9"}

# Paper figures (python/26): printed size in inches, so that LaTeX inserts them without scaling. Widths and sizes in points
FIGURE_WIDTH = 6.3
FIGURE_HALF_WIDTH = 3.1
FIGURE_FONT_SIZE = 8
FIGURE_FONTS = ["Arial", "Liberation Sans", "DejaVu Sans"]  # the first one installed
FIGURE_LINE = 0.9  # data
FIGURE_THIN_LINE = 0.6  # axes and reference lines
FIGURE_GRID_LINE = 0.5
FIGURE_MARKER = 2.6  # observations along a curve
FIGURE_ESTIMATE = 3.6  # isolated point estimates

# Rename by name, never by position: column order differs between MSCI lots
MSCI_COLUMNS = {
    "USA Standard (Large+Mid Cap)": "usa",
    "EUROPE Standard (Large+Mid Cap)": "europe",
    "JAPAN Standard (Large+Mid Cap)": "japan",
    "EM (EMERGING MARKETS) Standard (Large+Mid Cap)": "em",
    "PACIFIC ex JAPAN Standard (Large+Mid Cap)": "pxj",
    # MSCI Selection = former MSCI ESG Leaders
    "MSCI USA Selection Index Standard (Large+Mid Cap)": "usa_esg",
    "MSCI Europe Selection Index Standard (Large+Mid Cap)": "europe_esg",
    "MSCI Japan Selection Index Standard (Large+Mid Cap)": "japan_esg",
    "MSCI EM (Emerging Markets) Selection Index Standard (Large+Mid Cap)": "em_esg",
    "MSCI Pacific ex Japan Selection Index Standard (Large+Mid Cap)": "pxj_esg",
}

BLOOMBERG_RENAME = {"Brent": "brent"}

ASSET_ORDER = [
    "usa", "usa_esg", "europe", "europe_esg", "japan", "japan_esg",
    "em", "em_esg", "pxj", "pxj_esg",
    "brent", "gold", "copper", "natural_gas",
    "us_treasuries", "euro_govt_bonds", "dxy",
]
