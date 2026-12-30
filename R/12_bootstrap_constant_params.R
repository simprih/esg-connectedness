# Block 3, test B: crisis-calm gap and full-period gap of the main TVP-VAR, under constant parameters.

source("R/00_setup.R")
source("R/tvp_var.R")
source("R/var_bootstrap.R")

# A number of draws given on the command line overrides test_b_draws (short test runs)
args <- commandArgs(trailingOnly = TRUE)
draws <- if (length(args) > 0) as.integer(args[1]) else test_b_draws
main_spec <- names(tvp_specs)[1]
input_files <- file.path(processed_dir, c(sprintf(weekly_log_rv_file, main_level), crisis_weeks_file))

df <- read.csv(input_files[1], check.names = FALSE)
x <- as.matrix(df[, -1])
dates <- as.Date(df$date)
n <- nrow(x)
kept <- (tvp_prior_weeks + 1):n

labels <- read.csv(input_files[2])
labels <- labels[labels$window == crisis_window_main, ]
period <- labels$period[match(as.character(dates[kept]), labels$date)]
stopifnot(!anyNA(period))
tested <- !period %in% description_only_crises
crisis <- period[tested] != "calm"

fit_main <- function(y) {
  tvp_var(zoo(y, dates), tvp_specs[[main_spec]]$nlag, tvp_kappa1, tvp_kappa2, tvp_prior_weeks, tvp_specs[[main_spec]]$mode)
}

# Crisis-calm difference D and full-period mean of each gap series, on the tested weeks
gap_stats <- function(gaps) {
  g <- gaps[tested, , drop = FALSE]
  c(setNames(colMeans(g[crisis, ]) - colMeans(g[!crisis, ]), paste0("D.", colnames(g))),
    setNames(colMeans(g), paste0("mean.", colnames(g))))
}

# Estimated again here, so that the observed statistics and the draws always share the same parameters
observed_gaps <- tvp_gaps(fit_main(x), kept, forecast_horizon)
reference <- read.csv(file.path(tables_dir, sprintf(tvp_measures_file, main_level, main_spec)))
if (max(abs(observed_gaps - as.matrix(reference[, paste0("delta_", colnames(observed_gaps))]))) > 1e-8) {
  stop("the observed gaps differ from the measures of R/09: run R/07 and R/09 again")
}
observed <- gap_stats(observed_gaps)

# Null model: the static VAR of Block 2, with constant parameters, simulated after a burn-in
null_var <- fit_var(x, var_lag)
one_draw <- function(b) {
  t0 <- Sys.time()
  set.seed(test_b_seed + b)
  u <- mbb_residuals(null_var$resid, test_b_block, n + test_b_burn_in - var_lag)
  y <- simulate_var(null_var, x[seq_len(var_lag), , drop = FALSE], u)[-seq_len(test_b_burn_in), ]
  colnames(y) <- colnames(x)
  fit <- fit_main(y)
  gaps <- tvp_gaps(fit, kept, forecast_horizon)
  list(stats = gap_stats(gaps), path = unname(gaps[tested, "mean"]),
       unstable = c(training = sum(fit$unstable[-kept]), after = sum(fit$unstable[kept])),
       seconds = as.numeric(difftime(Sys.time(), t0, units = "secs")))
}

# Everything a draw depends on, saved with the draws: a run is resumed only with the same settings and the same data
settings <- list(
  data = unname(tools::md5sum(input_files)), null_lag = var_lag, model = tvp_specs[[main_spec]], horizon = forecast_horizon,
  kappa1 = tvp_kappa1, kappa2 = tvp_kappa2, prior_weeks = tvp_prior_weeks, burn_in = test_b_burn_in, block = test_b_block,
  seed = test_b_seed, crisis_window = crisis_window_main, untested_crises = description_only_crises, twins = twins
)
checkpoint <- file.path(processed_dir, sprintf(test_b_checkpoint_file, main_level, draws))
results <- load_draws(checkpoint, settings)
todo <- setdiff(seq_len(draws), seq_along(results$seconds))
for (batch in split(todo, ceiling(todo / test_b_checkpoint_every))) {
  out <- parallel_map(batch, one_draw, tvp_cores)
  for (part in c("stats", "path", "unstable")) results[[part]] <- rbind(results[[part]], t(sapply(out, `[[`, part)))
  results$seconds <- c(results$seconds, sapply(out, `[[`, "seconds"))
  saveRDS(results, checkpoint)
}

stats <- results$stats
series <- c("mean", unname(twins))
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
# Average gap of every draw, one column per draw: python/18 measures the size and the power of the calendar-shift test on them
paths <- data.frame(date = dates[kept][tested], round(t(results$path), 6))
write.csv(paths, file.path(processed_dir, sprintf(test_b_paths_file, main_level, draws)), row.names = FALSE)
# Mean gap in crisis weeks of every draw, from its full-period mean and its crisis minus calm difference, for python/25
crisis_means <- m_null + d_null * mean(!crisis)
colnames(crisis_means) <- series
write.csv(crisis_means, file.path(processed_dir, sprintf(test_b_crisis_means_file, main_level, draws)), row.names = FALSE)

cat(sprintf("%d draws, %.1f s per draw on average (%.1f to %.1f); estimated time for %d draws on %d cores: %.0f min\n",
            nrow(stats), mean(results$seconds), min(results$seconds), max(results$seconds),
            test_b_draws, tvp_cores, test_b_draws * mean(results$seconds) / tvp_cores / 60))
cat(sprintf("draws with an unstable week: %d in the training weeks, %d after them\n\n",
            sum(results$unstable[, "training"] > 0), sum(results$unstable[, "after"] > 0)))
print(format(summary, digits = 3), row.names = FALSE)
