"""Project-wide parameters: paths, raw file formats and asset names."""

from pathlib import Path

# Paths
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"  # read-only
PROCESSED_DIR = ROOT / "data" / "processed"
BLOOMBERG_FILE = RAW_DIR / "bloomberg_daily.xlsx"
DAILY_PRICES_FILE = "daily_prices_{level}.csv"  # written by 01, read by 02
WEEKLY_RETURNS_FILE = "weekly_returns_{level}.csv"
WEEKLY_LOG_RV_FILE = "weekly_log_rv_{level}.csv"
TABLES_DIR = ROOT / "output" / "tables"
TABLE1_STATS_FILE = "table1_stats_{level}.csv"  # every statistic and p-value, unrounded
TABLE1_FILE = "table1_{level}.csv"  # paper layout, with significance stars
CRISIS_FILE = ROOT / "config" / "crisis_periods.csv"
CRISIS_COUNTS_FILE = "crisis_week_counts.csv"
CRISIS_WEEKS_FILE = "crisis_weeks.csv"  # written by 06, read by the R scripts of Block 3
FIGURES_DIR = ROOT / "output" / "figures"
TVP_MEASURES_FILE = "tvp_measures_{level}_{spec}.csv"  # written by R/09
TVP_DELTA_CRISIS_FILE = "tvp_delta_crisis_calm_{level}_{spec}.csv"
TVP_FIGURES = ("tvp_tci", "tvp_from_ex_twin", "tvp_delta")  # saved as {name}_{level}_{spec}.png and .pdf
CRISIS_TEST_SUMMARY_FILE = "crisis_test_summary_{level}_{spec}.csv"
CRISIS_TEST_PAIRS_FILE = "crisis_test_pairs_{level}_{spec}.csv"
CRISIS_TEST_FIGURE = "crisis_shift_test"  # saved as {name}_{level}_{spec}.png and .pdf
CRISIS_TEST_DETECTABLE_FILE = "crisis_test_detectable_{level}_{spec}.csv"
ESG_GAP_FULL_PERIOD_FILE = "esg_gap_full_period_{level}_{spec}.csv"
TVP_SPEC_SUMMARY_FILE = "tvp_spec_summary_{level}.csv"
BOOTSTRAP_TWINS_FILE = "bootstrap_twins_{level}.csv"  # written by R/05
ROLLING_MEASURES_FILE = "rolling_measures_{level}_w{window}.csv"  # written by R/13
ROLLING_SUMMARY_FILE = "rolling_summary_{level}.csv"
DCC_STD_RESIDUALS_FILE = "dcc_std_residuals_{level}.csv"  # written by R/16
DCC_MEASURES_FILE = "dcc_measures_{level}_{spec}.csv"  # written by R/16
DCC_TEST_SUMMARY_FILE = "dcc_test_summary_{level}.csv"
DCC_TEST_PAIRS_FILE = "dcc_test_pairs_{level}.csv"
DCC_TEST_SECONDARY_FILE = "dcc_test_secondary_{level}.csv"
DCC_FULL_PERIOD_FILE = "dcc_full_period_{level}.csv"
DCC_LONG_RUN_FILE = "dcc_long_run_gap_{level}.csv"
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

# Block 4: correlation measures (names as in R/16), the first is the main one, the others are robustness checks
DCC_SPECS = {"dcc": "DCC", "dcc_ar1": "DCC, AR(1) mean", "rolling": "Rolling correlation, 52 weeks"}
DCC_MAIN_SPEC = "dcc"
DCC_LONG_RUN_BLOCKS = (10, 52)  # weeks; the first is the main one, as in the Block 2 bootstrap
DCC_SECONDARY = {"delta_equity": "8 other equity indices", "delta_other": "7 other assets", "link": "ESG-parent correlation"}

TWINS = {"usa_esg": "usa", "europe_esg": "europe", "japan_esg": "japan", "em_esg": "em", "pxj_esg": "pxj"}
PAIR_LABELS = {"usa": "USA", "europe": "Europe", "japan": "Japan", "em": "Emerging Markets", "pxj": "Pacific ex Japan"}
CRISIS_LABELS = {"euro_debt": "Euro debt", "china": "China", "covid": "COVID-19", "ukraine": "Ukraine", "tariffs": "Tariffs"}

# Figure colors: validated two-series categorical palette (parent, ESG) and neutral chart chrome
COLORS = {"parent": "#2a78d6", "esg": "#eb6834", "ink": "#0b0b0b", "ink_secondary": "#52514e",
          "muted": "#898781", "grid": "#e1e0d9", "baseline": "#c3c2b7", "crisis": "#ecebe6"}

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