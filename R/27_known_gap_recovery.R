# Validation on simulated data: do the static VAR and the TVP-VAR find an ESG minus parent gap known in advance, and does
# the calendar-shift test see a gap that widens in crises? Uses the parameters written by python/00, not the real data.
# Two scenarios: "constant" keeps the calm parameters in every week, "crisis" switches to the crisis ones in crisis weeks.

source("R/00_setup.R")
source("R/tvp_var.R")
source("R/var_bootstrap.R")

# A number of draws given on the command line overrides recovery_draws (short test runs)
args <- commandArgs(trailingOnly = TRUE)
draws <- if (length(args) > 0) as.integer(args[1]) else recovery_draws

truth <- read.csv(file.path(synthetic_dir, synthetic_var_file), check.names = FALSE)
gaps <- read.csv(file.path(synthetic_dir, synthetic_gaps_file), row.names = "pair")
calendar <- read.csv(file.path(synthetic_dir, synthetic_log_rv_file), check.names = FALSE)
assets <- setdiff(names(truth), c("matrix", "asset"))
block <- function(name) {
  m <- as.matrix(truth[truth$matrix == name, assets])
  rownames(m) <- truth$asset[truth$matrix == name]
  m
}
coef <- block("coef")
constant <- block("constant")
sigma <- list(calm = block("calm"), crisis = block("crisis"))
roots <- lapply(sigma, function(s) t(chol(s)))
regimes <- list(constant = rep("calm", nrow(calendar)), crisis = ifelse(calendar$crisis == "True", "crisis", "calm"))
dates <- as.Date(calendar$date)

# The two languages compute the true gaps separately
series <- c("mean", unname(twins))
for (r in names(sigma)) {
  one_week <- list(B_t = array(coef, c(dim(coef), 1)),
                   Q_t = array(sigma[[r]], c(dim(sigma[[r]]), 1), list(assets, assets, NULL)))
  if (max(abs(tvp_gaps(one_week, 1, forecast_horizon)[, series] - gaps[series, r])) > 1e-8) {
    stop("the true gaps of R and Python differ")
  }
}

# Same weeks as the real sample: the partial weeks at both ends are dropped
full_weeks <- 2:(length(dates) - 1)
kept <- (tvp_prior_weeks + 1):length(full_weeks)
labels <- read.csv(file.path(processed_dir, crisis_weeks_file))
labels <- labels[labels$window == crisis_window_main, ]
period <- labels$period[match(as.character(dates[full_weeks][kept]), labels$date)]
tested <- !period %in% description_only_crises
crisis <- period[tested] != "calm"

simulate <- function(regime) {
  y <- matrix(0, length(dates), length(assets), dimnames = list(NULL, assets))
  previous <- solve(diag(length(assets)) - coef, constant["calm", ])
  for (t in seq_along(dates)) {
    previous <- constant[regime[t], ] + coef %*% previous + roots[[regime[t]]] %*% rnorm(length(assets))
    y[t, ] <- previous
  }
  y[full_weeks, ]
}

# Same test as python/11: share of the circular shifts of the crisis calendar with a difference as large as the true one
shift_p_value <- function(delta) {
  n <- length(delta)
  d <- vapply(seq_len(n) - 1, function(k) {
    shifted <- crisis[(seq_len(n) - 1 - k) %% n + 1]
    mean(delta[shifted]) - mean(delta[!shifted])
  }, numeric(1))
  mean(abs(d) >= abs(d[1]) - 1e-12)
}

one_draw <- function(scenario, b) {
  set.seed(recovery_seed + b)
  y <- simulate(regimes[[scenario]])
  static <- fit_var(y, var_lag)
  one_week <- list(B_t = array(static$phi, c(dim(static$phi), 1)),
                   Q_t = array(static$sigma, c(dim(static$sigma), 1), list(assets, assets, NULL)))
  main <- tvp_specs[[1]]
  fit <- tvp_var(zoo(y, dates[full_weeks]), main$nlag, tvp_kappa1, tvp_kappa2, tvp_prior_weeks, main$mode)
  path <- tvp_gaps(fit, kept, forecast_horizon)[tested, series]
  c(static = tvp_gaps(one_week, 1, forecast_horizon)[, series], tvp = colMeans(path),
    D = colMeans(path[crisis, ]) - colMeans(path[!crisis, ]), p_shift = shift_p_value(path[, "mean"]))
}

runs <- expand.grid(draw = seq_len(draws), scenario = names(regimes), stringsAsFactors = FALSE)
results <- do.call(rbind, parallel_map(seq_len(nrow(runs)), function(i) one_draw(runs$scenario[i], runs$draw[i]), tvp_cores))

# With crisis weeks, the static VAR mixes two regimes and a level shift: it has no exact true value, so it gets none
share <- mean(crisis)
expected <- list(
  constant = c(gaps[series, "calm"], gaps[series, "calm"], 0 * gaps[series, "calm"]),
  crisis = c(NA * gaps[series, "calm"], (1 - share) * gaps[series, "calm"] + share * gaps[series, "crisis"],
             gaps[series, "difference"])
)
measures <- c("static VAR(4), mean gap", "TVP-VAR(1), mean gap", "TVP-VAR(1), crisis minus calm")
summary <- do.call(rbind, lapply(names(regimes), function(scenario) {
  r <- results[runs$scenario == scenario, ]
  estimates <- r[, colnames(r) != "p_shift"]
  data.frame(scenario = scenario, measure = rep(measures, each = length(series)), series = series,
             true = expected[[scenario]], estimate = colMeans(estimates), sd = apply(estimates, 2, sd),
             shift_test_rejections = mean(r[, "p_shift"] <= 1 - ci_level), draws = draws, row.names = NULL)
}))
summary$bias <- summary$estimate - summary$true
summary$bias_se <- summary$sd / sqrt(draws)

# Uncertainty left by the number of samples: share of the true value found (Student interval) and rejection rate (exact
# binomial interval)
with_uncertainty <- function(s) {
  true <- ifelse(s$true == 0, NA, s$true)
  margin <- qt((1 + ci_level) / 2, s$draws - 1) * s$bias_se / abs(true)
  rate <- mapply(function(hits, n) binom.test(hits, n, conf.level = ci_level)$conf.int,
                 round(s$shift_test_rejections * s$draws), s$draws)
  cbind(s, found = s$estimate / true, found_low = s$estimate / true - margin, found_high = s$estimate / true + margin,
        rejections_low = rate[1, ], rejections_high = rate[2, ])
}
summary <- with_uncertainty(summary)

dir.create(tables_dir, recursive = TRUE, showWarnings = FALSE)
write.csv(summary, file.path(tables_dir, recovery_file), row.names = FALSE)

cat(sprintf("%d simulated samples of %d weeks per scenario, %d of the %d tested weeks in a crisis\n\n", draws,
            length(full_weeks), sum(crisis), length(crisis)))
print(format(summary[summary$series == "mean", c("scenario", "measure", "true", "estimate", "sd", "bias", "bias_se")],
             digits = 3), row.names = FALSE)
main <- function(scenario, k) summary[summary$scenario == scenario & summary$measure == measures[k] & summary$series == "mean", ]
effect <- rbind(main("constant", 3), main("crisis", 3))
cat(sprintf("\nCalendar-shift test, samples %s a crisis effect: rejects in %.0f%% [%.0f; %.0f]", c("without", "with"),
            100 * effect$shift_test_rejections, 100 * effect$rejections_low, 100 * effect$rejections_high), sep = "")
cat(sprintf("\nShare of the crisis effect that the TVP-VAR finds: %.0f%% [%.0f; %.0f]\n",
            100 * effect$found[2], 100 * effect$found_low[2], 100 * effect$found_high[2]))
# Two standard errors are allowed for the short runs, where the average itself is uncertain
known <- rbind(main("constant", 1), main("constant", 2))
cat(sprintf("Known constant gap, %s: bias %+.2f (standard error %.2f), limit %.2f\n", known$measure, known$bias, known$bias_se,
            recovery_max_bias), sep = "")
if (any(abs(known$bias) - 2 * known$bias_se >= recovery_max_bias)) stop("the known gap is not found")
