# Block 3: TVP-VAR estimates on weekly log realized volatility, with one-step forecast error diagnostics.

source("R/00_setup.R")
source("R/tvp_var.R")

df <- read.csv(file.path(processed_dir, sprintf(weekly_log_rv_file, main_level)), check.names = FALSE)
x <- zoo(as.matrix(df[, -1]), as.Date(df$date))
stopifnot(!anyNA(x), all(c(names(twins), twins) %in% colnames(x)))
kept <- (tvp_prior_weeks + 1):nrow(x)

summary_rows <- list()
equation_rows <- list()
unstable_rows <- list()
fitted_specs <- c(tvp_specs, tvp_lag_choice_specs, tvp_launch_specs)
for (spec in names(fitted_specs)) {
  p <- fitted_specs[[spec]]$nlag
  start <- fitted_specs[[spec]]$start
  sample <- if (is.null(start)) x else window(x, start = start)
  t0 <- Sys.time()
  fit <- tvp_var(sample, p, tvp_kappa1, tvp_kappa2, tvp_prior_weeks, mode = fitted_specs[[spec]]$mode)
  seconds <- as.numeric(difftime(Sys.time(), t0, units = "secs"))
  saveRDS(fit, file.path(processed_dir, sprintf(tvp_fit_file, main_level, spec)))
  weeks <- which(fit$unstable)
  if (length(weeks) > 0) {
    unstable_rows[[spec]] <- data.frame(specification = spec, week = index(sample)[weeks], training = weeks <= tvp_prior_weeks)
  }
  # Error diagnostics serve the lag choice, on the full sample and with a time-varying constant
  if (fitted_specs[[spec]]$mode != "tv_constant" || !is.null(start)) next

  lb <- ljung_box(standardized_errors(fit, kept), tvp_lb_lags)
  e <- fit$errors[kept, ]
  equation_rows[[length(equation_rows) + 1]] <- data.frame(
    nlag = p, asset = colnames(x), mean_error = colMeans(e), sd_error = apply(e, 2, sd), lb, row.names = NULL
  )

  summary_rows[[length(summary_rows) + 1]] <- data.frame(
    nlag = p, unstable_weeks = sum(fit$unstable[kept]),
    rejected_q4 = sum(lb[, 1] < resid_lb_level), rejected_q10 = sum(lb[, 2] < resid_lb_level), seconds = round(seconds, 1)
  )
}

summary_table <- do.call(rbind, summary_rows)
equation_table <- do.call(rbind, equation_rows)
unstable_table <- if (length(unstable_rows) > 0) do.call(rbind, unstable_rows) else
  data.frame(specification = character(), week = as.Date(character()), training = logical())

dir.create(tables_dir, recursive = TRUE, showWarnings = FALSE)
write.csv(summary_table, file.path(tables_dir, sprintf(tvp_diag_summary_file, main_level)), row.names = FALSE)
write.csv(equation_table, file.path(tables_dir, sprintf(tvp_diag_equations_file, main_level)), row.names = FALSE)
write.csv(unstable_table, file.path(tables_dir, sprintf(tvp_diag_unstable_file, main_level)), row.names = FALSE)

cat(sprintf("%d weeks after the %d prior weeks: %s to %s\n\n", length(kept), tvp_prior_weeks,
            index(x)[kept[1]], index(x)[kept[length(kept)]]))
print(summary_table, row.names = FALSE)
