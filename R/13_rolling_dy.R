# Block 3, robustness: rolling-window DY-2012 connectedness (VAR with a constant), one window per week.

source("R/00_setup.R")
source("R/var_bootstrap.R")
suppressPackageStartupMessages({
  library(ConnectednessApproach)
  library(zoo)
})

df <- read.csv(file.path(processed_dir, sprintf(weekly_log_rv_file, main_level)), check.names = FALSE)
x <- as.matrix(df[, -1])
dates <- as.Date(df$date)

# GFEVD of every window, dated by its last week so that no window uses information after its date
rolling_theta <- function(w) {
  ends <- w:nrow(x)
  theta <- sapply(ends, function(t) {
    fit <- fit_var(x[(t - w + 1):t, , drop = FALSE], rolling_lag)
    gfevd(fit$phi, fit$sigma, forecast_horizon)
  }, simplify = "array")
  dimnames(theta)[[3]] <- as.character(dates[ends])
  theta
}

# The fast GFEVD must match ConnectednessApproach on a single window
check_window <- function(theta, w, t) {
  window <- (t - w + 1):t
  reference <- suppressMessages(ConnectednessApproach(zoo(x[window, ], dates[window]), nlag = rolling_lag,
                                                      nfore = forecast_horizon, model = "VAR"))
  max(abs(theta[, , t - w + 1] - 100 * reference$CT[, , 1]))
}

dir.create(tables_dir, recursive = TRUE, showWarnings = FALSE)
for (w in rolling_windows) {
  theta <- rolling_theta(w)
  gap <- max(check_window(theta, w, w), check_window(theta, w, nrow(x)))
  if (gap > 1e-8) stop("fast GFEVD differs from ConnectednessApproach")
  measures <- connectedness_table(theta)
  write.csv(measures, file.path(tables_dir, sprintf(rolling_measures_file, main_level, w)), row.names = FALSE)
  cat(sprintf("window %d weeks: %d windows, %s to %s | mean TCI %.1f | max gap to package %.1e\n",
              w, nrow(measures), measures$date[1], measures$date[nrow(measures)], mean(measures$tci), gap))
}
