# Project-wide parameters for the R scripts, sourced from the project root.

# ESG_SYNTHETIC=1 runs everything on the simulated data of python/00, in separate folders and with fewer random draws
synthetic <- Sys.getenv("ESG_SYNTHETIC") == "1"

# Paths
synthetic_dir <- file.path("data", "synthetic")
processed_dir <- if (synthetic) file.path(synthetic_dir, "processed") else file.path("data", "processed")
tables_dir <- if (synthetic) file.path("output", "synthetic", "tables") else file.path("output", "tables")

# Inputs written by python/02_build_weekly_series.py
weekly_returns_file <- "weekly_returns_%s.csv"
weekly_log_rv_file <- "weekly_log_rv_%s.csv"
index_levels <- c("price", "net")  # price = main analysis, net = robustness
main_level <- "price"

# MSCI back-tests an index before its launch. The sample without back-tested data starts one week after the last launch, so
# that no return uses a price from before it
launch_dates_file <- file.path("config", "esg_launch_dates.csv")
first_live_week <- max(as.Date(read.csv(launch_dates_file)$launch_date)) + 7

twins <- c(usa_esg = "usa", europe_esg = "europe", japan_esg = "japan", em_esg = "em", pxj_esg = "pxj")

# Block 2: BIC picks 1 lag but leaves autocorrelated residuals; 4 is the smallest order without
var_lag <- 4
var_max_lag <- 4
resid_lb_lag <- 20
resid_lb_level <- 0.05
forecast_horizon <- 10
robust_lags <- 1:4
robust_horizons <- c(5, 10, 20)

# Block 2: moving block bootstrap, the first block length is the main one
block_lengths <- c(10, 5, 20)
n_boot <- if (synthetic) 199 else 1999  # alpha * (B + 1) is an integer at 1%, 5% and 10%
ci_level <- 0.95
bootstrap_seed <- 20261018
bootstrap_cores <- 4

# Block 3: TVP-VAR with a time-varying constant; the prior weeks are dropped from every measure
tvp_kappa1 <- 0.99
tvp_kappa2 <- 0.96
tvp_prior_weeks <- 104
tvp_lags <- c(1, 2, 4)  # candidate orders, compared in R/08
# Dynamic specifications: the first is the main one, the others are robustness checks
tvp_specs <- list(
  lag1 = list(nlag = 1, mode = "tv_constant"),
  lag2 = list(nlag = 2, mode = "tv_constant"),
  lag1_package = list(nlag = 1, mode = "package")
)
# Estimated for the lag choice only: no connectedness measure and no test uses it
tvp_lag_choice_specs <- list(lag4 = list(nlag = 4, mode = "tv_constant"))
# Main model estimated again without back-tested ESG data, prior included
tvp_launch_specs <- list(lag1_launch = list(nlag = 1, mode = "tv_constant", start = first_live_week))
tvp_lb_lags <- c(4, 10)
tvp_cores <- 4  # refits run in parallel in R/08 and R/12
crisis_weeks_file <- "crisis_weeks.csv"  # written by python/06_count_crisis_weeks.py
crisis_window_main <- "short"
description_only_crises <- "euro_debt"
spike_sd <- 2  # a weekly rise in log RV above 2 standard deviations is a volatility spike
spike_horizon <- 4  # weeks after a spike

# Block 3, test B: crisis-calm gap under constant parameters (static VAR(4) of Block 2 as the null model)
test_b_draws <- if (synthetic) 19 else 999  # alpha * (B + 1) is an integer at 1%, 5% and 10%
test_b_burn_in <- 100
test_b_block <- 10  # moving blocks of residuals, as in the Block 2 bootstrap
test_b_seed <- 20261202
test_b_checkpoint_every <- 50

# Block 3, sensitivity: every combination of forgetting factors and lags. The first weeks after the prior serve to choose
# a combination, the others only to judge it
sens_kappa1 <- c(0.97, 0.98, 0.99, 0.995)
sens_kappa2 <- c(0.94, 0.96, 0.98)
sens_validation_weeks <- 368  # half of the 736 weeks after the prior, up to 19 September 2019

# Block 3, forecast error autocorrelation: simulated data with constant parameters and errors free of autocorrelation
calib_draws <- if (synthetic) c("1" = 4, "2" = 4, "4" = 4) else c("1" = 199, "2" = 199, "4" = 99)  # by lag order
calib_acf_lags <- 10
calib_seed <- 20261230

# Block 3, robustness: rolling-window DY-2012, each window dated by its last week; the first length is the main one
rolling_lag <- 1
rolling_windows <- c(156, 104, 208)

# Synthetic data with a known ESG minus parent gap, simulated many times: can the models find it?
recovery_draws <- 99
recovery_seed <- 20261231
recovery_max_bias <- 0.25  # percentage points
synthetic_var_file <- "true_var.csv"  # in data/synthetic, written by python/00
synthetic_gaps_file <- "true_gaps.csv"
synthetic_log_rv_file <- "true_log_rv.csv"
recovery_file <- "known_gap_recovery.csv"

# Outputs
var_lag_selection_file <- "var_lag_selection_%s.csv"
dy_static_table_file <- "dy_static_table_%s.csv"
dy_static_twins_file <- "dy_static_twins_%s.csv"
dy_static_robustness_file <- "dy_static_robustness_%s.csv"
bootstrap_twins_file <- "bootstrap_twins_%s.csv"
bootstrap_cross_shares_file <- "bootstrap_cross_shares_%s.csv"
bootstrap_theta_file <- "bootstrap_theta_%s.csv"  # in data/processed, read by python/20
tvp_fit_file <- "tvp_var_fit_%s_%s.rds"  # level, specification
tvp_diag_summary_file <- "tvp_diag_summary_%s.csv"
tvp_diag_equations_file <- "tvp_diag_equations_%s.csv"
tvp_diag_unstable_file <- "tvp_diag_unstable_%s.csv"
tvp_error_convention_file <- "tvp_error_convention_%s.csv"
tvp_lag_choice_file <- "tvp_lag_choice_%s.csv"
tvp_lag_choice_equations_file <- "tvp_lag_choice_equations_%s.csv"
tvp_bias_package_file <- "tvp_bias_package_%s.csv"
tvp_bias_split_file <- "tvp_bias_split_%s.csv"
tvp_measures_file <- "tvp_measures_%s_%s.csv"
test_b_checkpoint_file <- "test_b_draws_%s_B%d.rds"  # in data/processed, to resume an interrupted run
test_b_results_file <- "test_b_results_%s_B%d.csv"
test_b_crisis_means_file <- "test_b_crisis_means_%s_B%d.csv"  # in data/processed, read by python/25
test_b_paths_file <- "test_b_gap_paths_%s_B%d.csv"  # in data/processed, read by python/18
sens_grid_file <- "tvp_sensitivity_%s.csv"
sens_paths_file <- "tvp_sensitivity_paths_%s.csv"  # in data/processed, read by python/22
calib_summary_file <- "tvp_autocorrelation_%s.csv"
calib_acf_file <- "tvp_autocorrelation_acf_%s.csv"
calib_draws_file <- "tvp_autocorrelation_draws_%s.csv"
rolling_measures_file <- "rolling_measures_%s_w%d.csv"  # level, window length

# Block 4: DCC(1,1) with constant-mean GARCH(1,1) margins on weekly returns, Gaussian quasi-maximum likelihood
dcc_returns_scale <- 100  # returns in percent: raw log returns give variances too small for the optimizer
dcc_check_starts <- list(c(0.05, 0.90), c(0.01, 0.80), c(0.02, 0.97))  # (a, b) starting points of the convergence check
dcc_check_tolerance <- 1e-3
# The likelihood is flat in b when correlations barely move, and the default precision of optim() is then too low
dcc_check_control <- list(reltol = 1e-12, maxit = 2000)
dcc_lb_lags <- c(10, 20)
dcc_cc_lags <- c(1, 5, 10)  # lags of the Engle-Sheppard constant correlation test
dcc_cc_permutations <- if (synthetic) 19 else 999
dcc_seed <- 20261229
dcc_cores <- 4
dcc_fit_file <- "dcc_fit_%s.rds"
dcc_garch_params_file <- "dcc_garch_params_%s.csv"
dcc_corr_params_file <- "dcc_corr_params_%s.csv"
dcc_diag_residuals_file <- "dcc_diag_residuals_%s.csv"
dcc_diag_cc_test_file <- "dcc_diag_cc_test_%s.csv"
dcc_diag_summary_file <- "dcc_diag_summary_%s.csv"

# Block 4: diversification gap; the main measure comes from the DCC of R/15, the others are robustness checks
dcc_ar1_fit_file <- "dcc_fit_ar1_%s.rds"
dcc_rolling_window <- 52
dcc_std_residuals_file <- "dcc_std_residuals_%s.csv"  # GARCH residuals of the main fit, for the bootstrap of Python 17
dcc_measures_file <- "dcc_measures_%s_%s.csv"  # level, specification (dcc, dcc_ar1, rolling)

# Block 4, test B: samples simulated from the estimated DCC, blocks and burn-in as in Block 3; the second set has no ESG
# minus parent gap in crisis weeks
dcc_test_b_draws <- if (synthetic) c(dcc = 19, no_crisis_gap = 9) else c(dcc = 999, no_crisis_gap = 199)
dcc_test_b_seed <- 20261230
dcc_test_b_draws_file <- "dcc_test_b_draws_%s.csv"  # in data/processed, read by python/29
