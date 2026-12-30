# Block 4, test B: the DCC-GARCH estimated again on returns simulated from the estimated one, whose correlations move
# without any link to the crisis dates. A second set of samples has no ESG minus parent gap in crisis weeks: it shows
# whether the DCC, which pulls the correlations towards their average, would still find one. Tests in python/29.

source("R/00_setup.R")
source("R/dcc_tools.R")
source("R/var_bootstrap.R")

# A number of samples given on the command line overrides dcc_test_b_draws for both sets (short test runs)
args <- commandArgs(trailingOnly = TRUE)
if (length(args) > 0) dcc_test_b_draws[] <- as.integer(args[1])

df <- read.csv(file.path(processed_dir, sprintf(weekly_returns_file, main_level)), check.names = FALSE)
dates <- as.Date(df$date)
assets <- names(df)[-1]
n <- length(dates)
model <- dcc_model(length(assets))
fit <- readRDS(file.path(processed_dir, sprintf(dcc_fit_file, main_level)))

labels <- read.csv(file.path(processed_dir, crisis_weeks_file))
labels <- labels[labels$window == crisis_window_main, ]
period <- labels$period[match(as.character(dates), labels$date)]  # NA before the weeks of the crisis-calm tests
tested <- !is.na(period) & !period %in% description_only_crises
crisis <- tested & period != "calm"
no_gap <- list(dcc = rep(FALSE, n), no_crisis_gap = crisis)

# Crisis minus calm difference, crisis mean and full-period mean of each gap, on the tested weeks
gap_stats <- function(fit) {
  r <- rcor(fit)
  dimnames(r) <- list(assets, assets, NULL)
  gaps <- correlation_gaps(r)
  means <- list(D = colMeans(gaps[crisis, ]) - colMeans(gaps[tested & !crisis, ]), crisis = colMeans(gaps[crisis, ]),
                full = colMeans(gaps[tested, ]))
  list(gaps = gaps, stats = unlist(means))
}

observed <- gap_stats(fit)
reference <- read.csv(file.path(tables_dir, sprintf(dcc_measures_file, main_level, "dcc")))
if (max(abs(observed$gaps - as.matrix(reference[, paste0("delta_", colnames(observed$gaps))]))) > 1e-8) {
  stop("the observed gaps differ from the measures of R/16: run R/15 and R/16 again")
}

# Shocks of the DCC: residuals of each week without their correlation, scaled to an exact identity covariance
z <- as.matrix(residuals(fit)) / as.matrix(sigma(fit))
r_t <- rcor(fit)
shocks <- t(sapply(seq_len(n), function(t) inverse_root(r_t[, , t]) %*% z[t, ]))
shocks <- scale(shocks, scale = FALSE) %*% inverse_root(cov(shocks))
colnames(shocks) <- assets

one_draw <- function(process, b) {
  set.seed(dcc_test_b_seed + b)
  u <- mbb_residuals(shocks, test_b_block, n + test_b_burn_in)
  y <- simulate_dcc(fit, u, c(rep(FALSE, test_b_burn_in), no_gap[[process]]))[-seq_len(test_b_burn_in), ]
  again <- dccfit(model, xts::xts(y, dates), fit.control = list(eval.se = FALSE))
  if (!is(again, "DCCfit") || again@mfit$convergence != 0) return(c(converged = 0, a = NA, b = NA, NA * observed$stats))
  c(converged = 1, a = coef(again)[["[Joint]dcca1"]], b = coef(again)[["[Joint]dccb1"]], gap_stats(again)$stats)
}

runs <- do.call(rbind, lapply(names(no_gap), function(p) data.frame(process = p, draw = seq_len(dcc_test_b_draws[[p]]))))
start <- Sys.time()
draws <- parallel_map(seq_len(nrow(runs)), function(i) one_draw(runs$process[i], runs$draw[i]), dcc_cores, balance = TRUE)
draws <- cbind(runs, do.call(rbind, draws))
write.csv(draws, file.path(processed_dir, sprintf(dcc_test_b_draws_file, main_level)), row.names = FALSE)

cat(sprintf("%d samples in %.1f min, %d without convergence\n", nrow(draws),
            as.numeric(difftime(Sys.time(), start, units = "mins")), sum(draws$converged == 0)))
print(aggregate(cbind(a, b, D.mean, crisis.mean, full.mean) ~ process, draws, mean), row.names = FALSE, digits = 4)
