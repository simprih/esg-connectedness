# Block 3: weekly connectedness for each TVP-VAR specification, with the twin-adjusted FROM and the ESG minus parent gap.

source("R/00_setup.R")
source("R/var_bootstrap.R")
suppressPackageStartupMessages(library(ConnectednessApproach))

index <- c(names(twins), unname(twins))

static <- read.csv(file.path(tables_dir, sprintf(dy_static_robustness_file, main_level)))
static_at <- function(p) static[static$lag == p & static$horizon == forecast_horizon, ]

# Measures of one specification over the weeks after the prior, with controls
spec_measures <- function(spec) {
  fit <- readRDS(file.path(processed_dir, sprintf(tvp_fit_file, main_level, spec)))
  kept <- (tvp_prior_weeks + 1):dim(fit$Q_t)[3]

  # Same generalized, row-normalized decomposition as Block 2, week by week
  ct <- suppressMessages(TimeConnectedness(Phi = fit$B_t[, , kept, drop = FALSE], Sigma = fit$Q_t[, , kept, drop = FALSE],
                                           nfore = forecast_horizon))
  theta <- 100 * ct$CT
  measures <- connectedness_table(theta)
  write.csv(measures, file.path(tables_dir, sprintf(tvp_measures_file, main_level, spec)), row.names = FALSE)

  cols <- function(prefix) as.matrix(measures[paste0(prefix, index)])
  from <- cols("from_")
  dates <- measures$date
  cat(sprintf("\n=== %s: %d weeks, %s to %s\n", spec, length(dates), dates[1], dates[length(dates)]))
  cat(sprintf("max |row sum - 100| over all weeks: %.1e\n", max(abs(apply(theta, 3, rowSums) - 100))))
  cat(sprintf("max |TWIN + FROM ex-twin - FROM|: %.1e\n", max(abs(cols("twin_") + cols("from_ex_twin_") - from))))
  cat(sprintf("max |TCI - package TCI|: %.1e | max |FROM - package FROM|: %.1e\n",
              max(abs(measures$tci - ct$TCI)), max(abs(from - ct$FROM[, index]))))
  comparison <- data.frame(
    measure = c("TCI", paste0("FROM ", index)),
    tvp_mean = c(mean(measures$tci), colMeans(from)),
    static_var1 = c(static_at(1)$tci[1], static_at(1)$from[match(index, static_at(1)$asset)]),
    static_var4 = c(static_at(var_lag)$tci[1], static_at(var_lag)$from[match(index, static_at(var_lag)$asset)]),
    row.names = NULL
  )
  cat("Time average vs static Block 2 values (H = 10)\n")
  print(format(comparison, digits = 4), row.names = FALSE)
}

dir.create(tables_dir, recursive = TRUE, showWarnings = FALSE)
for (spec in names(c(tvp_specs, tvp_launch_specs))) spec_measures(spec)
