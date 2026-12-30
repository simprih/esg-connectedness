# Block 3: how large the autocorrelation left in the TVP-VAR forecast errors is, how much of it appears in simulated data
# whose shocks have none, and what it does to the ESG minus parent gap.

source("R/00_setup.R")
source("R/tvp_var.R")
source("R/var_bootstrap.R")

df <- read.csv(file.path(processed_dir, sprintf(weekly_log_rv_file, main_level)), check.names = FALSE)
x <- as.matrix(df[, -1])
dates <- as.Date(df$date)
n <- nrow(x)
kept <- (tvp_prior_weeks + 1):n

# Average autocorrelation of the standardized errors over the 17 equations, average over the equations of the sum of their
# squared autocorrelations (a size, not a share of variance) and number of Ljung-Box rejections
error_stats <- function(fit) {
  z <- standardized_errors(fit, kept)
  rho <- apply(z, 2, function(e) acf(e, lag.max = calib_acf_lags, plot = FALSE)$acf[-1])
  rejected <- colSums(ljung_box(z, tvp_lb_lags) < resid_lb_level)
  c(setNames(rejected, paste0("rejected_q", tvp_lb_lags)), mean_sum_squared_acf = mean(colSums(rho^2)),
    setNames(rowMeans(rho), paste0("acf", seq_len(calib_acf_lags))))
}

mean_gap <- function(fit) mean(tvp_gaps(fit, kept, forecast_horizon)[, "mean"])

estimate <- function(y, p) tvp_var(zoo(y, dates), p, tvp_kappa1, tvp_kappa2, tvp_prior_weeks)

# Two data generating processes with constant parameters: a VAR(1) with independent shocks, where one lag is enough, and
# the VAR(4) of Block 2 with blocks of residuals, as in test B, where it is not
iid_residuals <- function(u, n_out) scale(u, scale = FALSE)[sample.int(nrow(u), n_out, replace = TRUE), , drop = FALSE]
processes <- list(
  var1 = list(fit = fit_var(x, 1), p = 1, shocks = iid_residuals),
  var4 = list(fit = fit_var(x, var_lag), p = var_lag, shocks = function(u, n_out) mbb_residuals(u, test_b_block, n_out))
)

# Gap of the process itself, to compare with the average of the estimates
true_gap <- sapply(processes, function(g) {
  one_week <- list(B_t = array(g$fit$phi, c(dim(g$fit$phi), 1)),
                   Q_t = array(g$fit$sigma, c(dim(g$fit$sigma), 1), list(colnames(x), colnames(x), NULL)))
  tvp_gaps(one_week, 1, forecast_horizon)[, "mean"]
})
names(true_gap) <- names(processes)

simulate <- function(process, b) {
  g <- processes[[process]]
  set.seed(calib_seed + b)
  y <- simulate_var(g$fit, x[seq_len(g$p), , drop = FALSE], g$shocks(g$fit$resid, n + test_b_burn_in - g$p))
  y <- y[-seq_len(test_b_burn_in), ]
  colnames(y) <- colnames(x)
  y
}

runs <- rbind(
  data.frame(process = "var1", nlag = 1, draw = seq_len(calib_draws[["1"]])),
  do.call(rbind, lapply(tvp_lags, function(p) data.frame(process = "var4", nlag = p, draw = seq_len(calib_draws[[as.character(p)]]))))
)
runs <- runs[order(-runs$nlag), ]
draws <- parallel_map(seq_len(nrow(runs)), function(i) {
  fit <- estimate(simulate(runs$process[i], runs$draw[i]), runs$nlag[i])
  c(error_stats(fit), gap = mean_gap(fit), unstable = sum(fit$unstable[kept]))
}, tvp_cores, balance = TRUE)
draws <- cbind(runs, do.call(rbind, draws))

observed <- do.call(rbind, lapply(tvp_lags, function(p) {
  fit <- readRDS(file.path(processed_dir, sprintf(tvp_fit_file, main_level, paste0("lag", p))))
  data.frame(process = "observed", nlag = p, t(c(error_stats(fit), gap = mean_gap(fit))))
}))

stats <- c(paste0("rejected_q", tvp_lb_lags), "mean_sum_squared_acf", "gap")
groups <- split(draws, paste(draws$process, draws$nlag))
summary <- do.call(rbind, lapply(groups, function(d) {
  tail_level <- (1 - ci_level) / 2
  range <- unlist(lapply(stats, function(s) setNames(c(mean(d[[s]]), quantile(d[[s]], c(tail_level, 1 - tail_level))),
                                                     paste0(s, c("", "_low", "_high")))))
  data.frame(process = d$process[1], nlag = d$nlag[1], draws = nrow(d), t(range), true_gap = true_gap[[d$process[1]]])
}))
observed_rows <- data.frame(observed[, c("process", "nlag", stats)])
summary <- merge(summary, observed_rows, all = TRUE)[, c("process", "nlag", names(summary)[-(1:2)])]

acf_columns <- paste0("acf", seq_len(calib_acf_lags))
long <- rbind(observed[, c("process", "nlag", acf_columns)],
              do.call(rbind, lapply(groups, function(d) data.frame(process = d$process[1], nlag = d$nlag[1],
                                                                   t(colMeans(d[, acf_columns]))))))
dir.create(tables_dir, recursive = TRUE, showWarnings = FALSE)
write.csv(summary, file.path(tables_dir, sprintf(calib_summary_file, main_level)), row.names = FALSE)
write.csv(long, file.path(tables_dir, sprintf(calib_acf_file, main_level)), row.names = FALSE)
write.csv(draws, file.path(tables_dir, sprintf(calib_draws_file, main_level)), row.names = FALSE)

cat(sprintf("%d weeks, Ljung-Box rejections at %.0f%% out of %d equations; simulated: average and %.0f%% range\n\n",
            length(kept), 100 * resid_lb_level, ncol(x), 100 * ci_level))
print(format(summary, digits = 3), row.names = FALSE)
cat("\nAverage autocorrelation of the standardized errors, lags 1 to", calib_acf_lags, "\n")
print(format(long, digits = 2), row.names = FALSE)
