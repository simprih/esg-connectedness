# Block 3, test B: crisis-calm gap and full-period gap of the main TVP-VAR, under constant parameters.

source("R/00_setup.R")
source("R/tvp_var.R")
source("R/var_bootstrap.R")

# A number of draws given on the command line overrides test_b_draws (short test runs)
args <- commandArgs(trailingOnly = TRUE)
draws <- if (length(args) > 0) as.integer(args[1]) else test_b_draws
main_spec <- names(tvp_specs)[1]

df <- read.csv(file.path(processed_dir, sprintf(weekly_log_rv_file, main_level)), check.names = FALSE)
x <- as.matrix(df[, -1])
dates <- as.Date(df$date)
n <- nrow(x)
kept <- (tvp_prior_weeks + 1):n

labels <- read.csv(file.path(processed_dir, crisis_weeks_file))
labels <- labels[labels$window == crisis_window_main, ]
period <- labels$period[match(as.character(dates[kept]), labels$date)]
stopifnot(!anyNA(period))
tested <- !period %in% description_only_crises
crisis <- period[tested] != "calm"

esg <- names(twins)
parent <- unname(twins)

# Weekly ESG minus parent gaps (five pairs and their average), with the same measures as R/09
tvp_gaps <- function(fit) {
  t(sapply(kept, function(t) {
    theta <- gfevd(fit$B_t[, , t], fit$Q_t[, , t], forecast_horizon)
    from_ex_twin <- function(i, twin) 100 - diag(theta)[i] - theta[cbind(i, twin)]
    gap <- from_ex_twin(esg, parent) - from_ex_twin(parent, esg)
    c(setNames(gap, parent), mean = mean(gap))
  }))
}

# Crisis-calm difference D and full-period mean of each gap series, on the tested weeks
gap_stats <- function(gaps) {
  g <- gaps[tested, , drop = FALSE]
  c(setNames(colMeans(g[crisis, ]) - colMeans(g[!crisis, ]), paste0("D.", colnames(g))),
    setNames(colMeans(g), paste0("mean.", colnames(g))))
}

observed_fit <- readRDS(file.path(processed_dir, sprintf(tvp_fit_file, main_level, main_spec)))
observed_gaps <- tvp_gaps(observed_fit)
reference <- read.csv(file.path(tables_dir, sprintf(tvp_measures_file, main_level, main_spec)))
if (max(abs(observed_gaps - as.matrix(reference[, paste0("delta_", colnames(observed_gaps))]))) > 1e-8) {
  stop("fast gaps differ from the measures of R/09")
}
observed <- gap_stats(observed_gaps)

# Null model: the static VAR of Block 2, with constant parameters, simulated after a burn-in
null_var <- fit_var(x, var_lag)
one_draw <- function(b) {
  set.seed(test_b_seed + b)
  u <- mbb_residuals(null_var$resid, test_b_block, n + test_b_burn_in - var_lag)
  y <- simulate_var(null_var, x[seq_len(var_lag), , drop = FALSE], u)[-seq_len(test_b_burn_in), ]
  colnames(y) <- colnames(x)
  spec <- tvp_specs[[main_spec]]
  fit <- tvp_var(zoo(y, dates), spec$nlag, tvp_kappa1, tvp_kappa2, tvp_prior_weeks, mode = spec$mode)
  gap_stats(tvp_gaps(fit))
}

checkpoint <- file.path(processed_dir, sprintf(test_b_checkpoint_file, main_level, draws))
results <- if (file.exists(checkpoint)) readRDS(checkpoint) else list(stats = NULL, seconds = numeric())
done <- if (is.null(results$stats)) 0 else nrow(results$stats)
for (b in setdiff(seq_len(draws), seq_len(done))) {
  t0 <- Sys.time()
  results$stats <- rbind(results$stats, one_draw(b))
  results$seconds <- c(results$seconds, as.numeric(difftime(Sys.time(), t0, units = "secs")))
  if (b %% test_b_checkpoint_every == 0 || b == draws) saveRDS(results, checkpoint)
}

stats <- results$stats
series <- c("mean", parent)
d_null <- stats[, paste0("D.", series), drop = FALSE]
m_null <- stats[, paste0("mean.", series), drop = FALSE]
d_obs <- observed[paste0("D.", series)]
m_obs <- observed[paste0("mean.", series)]
b <- nrow(stats)

# D* is not centered on 0 under the null (fixed crisis dates): two-sided percentile test; |D*| >= |D| for information
above <- colSums(sweep(d_null, 2, d_obs, ">="))
below <- colSums(sweep(d_null, 2, d_obs, "<="))
p_percentile <- pmin(1, 2 * pmin(1 + above, 1 + below) / (b + 1))
p_abs <- (1 + colSums(sweep(abs(d_null), 2, abs(d_obs), ">="))) / (b + 1)

# Full-period mean: observed gap +/- z x sd of the simulated gaps, which carries the estimation uncertainty
z <- qnorm(1 - (1 - ci_level) / 2)
m_sd <- apply(m_null, 2, sd)
p_mean <- 2 * pnorm(-abs(m_obs / m_sd))

# Holm adjustment across the five pairs; the average of the pairs keeps its own p-value
is_pair <- series != "mean"
holm_pairs <- function(p) replace(rep(NA_real_, length(p)), which(is_pair), p.adjust(p[is_pair], method = "holm"))

summary <- data.frame(
  series = series, D = d_obs,
  p_test_b = p_percentile, p_test_b_holm = holm_pairs(p_percentile), p_test_b_abs = p_abs,
  D_null_mean = colMeans(d_null), D_null_sd = apply(d_null, 2, sd),
  full_period_mean = m_obs, full_period_ci_low = m_obs - z * m_sd, full_period_ci_high = m_obs + z * m_sd,
  full_period_p = p_mean, full_period_p_holm = holm_pairs(p_mean),
  full_period_null_mean = colMeans(m_null), full_period_null_sd = m_sd,
  draws = b, row.names = NULL
)
dir.create(tables_dir, recursive = TRUE, showWarnings = FALSE)
write.csv(summary, file.path(tables_dir, sprintf(test_b_results_file, main_level, draws)), row.names = FALSE)

cat(sprintf("%d draws, %.1f s per draw on average (%.1f to %.1f); estimated time for %d draws: %.0f min\n",
            nrow(stats), mean(results$seconds), min(results$seconds), max(results$seconds),
            test_b_draws, test_b_draws * mean(results$seconds) / 60))
print(format(summary, digits = 3), row.names = FALSE)
