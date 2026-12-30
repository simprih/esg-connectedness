# Block 3: TVP-VAR forecast accuracy by lag order, where the bias of the forecast errors comes from, and what the error
# convention after an unstable week changes.

source("R/00_setup.R")
source("R/tvp_var.R")
source("R/var_bootstrap.R")

df <- read.csv(file.path(processed_dir, sprintf(weekly_log_rv_file, main_level)), check.names = FALSE)
x <- zoo(as.matrix(df[, -1]), as.Date(df$date))
kept <- (tvp_prior_weeks + 1):nrow(x)
fits <- setNames(lapply(tvp_lags, function(p) readRDS(file.path(processed_dir, sprintf(tvp_fit_file, main_level, paste0("lag", p))))),
                 tvp_lags)

lb_rejections <- function(fit, weeks) unname(colSums(ljung_box(standardized_errors(fit, weeks), tvp_lb_lags) < resid_lb_level))

# 1. Forecast accuracy over the weeks after the prior training sample
mse <- sapply(fits, function(f) colMeans(f$errors[kept, ]^2))
lag_choice <- data.frame(
  nlag = tvp_lags, mse = colMeans(mse),
  log_score = sapply(fits, function(f) mean(sapply(kept, function(t) log_score(f, t)))), row.names = NULL
)
lag_choice_equations <- data.frame(asset = rownames(mse), setNames(as.data.frame(mse), paste0("mse_lag", tvp_lags)),
                                   row.names = NULL)

# 2a. Same bias diagnostics with the package's full-sample demeaning, one lag
bias_table <- function(fit, label) {
  e <- fit$errors[kept, ]
  rejected <- lb_rejections(fit, kept)
  data.frame(model = label, asset = colnames(e), mean_over_sd = colMeans(e) / apply(e, 2, sd),
             rejected_q4 = rejected[1], rejected_q10 = rejected[2], row.names = NULL)
}
package_fit <- tvp_var(x, 1, tvp_kappa1, tvp_kappa2, tvp_prior_weeks, mode = "package")
bias_package <- rbind(bias_table(fits[["1"]], "tv_constant_lag1"), bias_table(package_fit, "package_lag1"))

# 2b. Mean error in crisis and calm weeks, and in the weeks after a volatility spike, in units of the overall sd
labels <- read.csv(file.path(processed_dir, crisis_weeks_file))
labels <- labels[labels$window == crisis_window_main, ]
period <- labels$period[match(as.character(index(x)[kept]), labels$date)]
crisis <- !period %in% c("calm", description_only_crises)
calm <- period == "calm"

after_spike <- sapply(colnames(x), function(a) {
  rise <- diff(as.vector(x[, a]))[kept - 1]
  spikes <- kept[rise > spike_sd * sd(rise)]
  kept %in% unlist(lapply(spikes, function(s) s + seq_len(spike_horizon)))
})

bias_split <- do.call(rbind, lapply(names(fits), function(p) {
  e <- fits[[p]]$errors[kept, ]
  scale <- apply(e, 2, sd)
  data.frame(
    nlag = as.integer(p), asset = colnames(e),
    crisis = colMeans(e[crisis, ]) / scale, calm = colMeans(e[calm, ]) / scale,
    after_spike = sapply(colnames(e), function(a) mean(e[after_spike[, a], a])) / scale,
    other = sapply(colnames(e), function(a) mean(e[!after_spike[, a], a])) / scale,
    after_spike_weeks = colSums(after_spike), row.names = NULL
  )
}))

# 3. Error convention after an unstable week: rejected coefficients (main, as the package) or retained ones
all_specs <- c(tvp_specs, tvp_lag_choice_specs)
tested <- crisis | calm

# Accuracy, and average gap for the specifications that have one (the lag-choice fit has none)
fit_summary <- function(fit, spec) {
  gap <- if (spec %in% names(tvp_specs)) tvp_gaps(fit, kept, forecast_horizon)[, "mean"] else rep(NA_real_, length(kept))
  list(mse = mean(fit$errors[kept, ]^2), log_score = mean(sapply(kept, function(t) log_score(fit, t))),
       delta_mean = mean(gap[tested]), D = mean(gap[crisis]) - mean(gap[calm]), gap = gap[tested])
}

convention_row <- function(spec) {
  s <- all_specs[[spec]]
  fit <- readRDS(file.path(processed_dir, sprintf(tvp_fit_file, main_level, spec)))
  # Without any unstable week the two conventions give the same model
  retained <- if (fit$n_unstable == 0) fit else
    tvp_var(x, s$nlag, tvp_kappa1, tvp_kappa2, tvp_prior_weeks, s$mode, error_coefs = "retained")
  a <- fit_summary(fit, spec)
  b <- fit_summary(retained, spec)
  data.frame(
    specification = spec, unstable_training = sum(fit$unstable[-kept]), unstable_after = sum(fit$unstable[kept]),
    max_modulus_after = max(fit$modulus[kept]), mse = a$mse, mse_retained = b$mse,
    log_score = a$log_score, log_score_retained = b$log_score, delta_mean = a$delta_mean,
    delta_mean_retained = b$delta_mean, D = a$D, D_retained = b$D, max_gap_change = max(abs(a$gap - b$gap))
  )
}
convention <- do.call(rbind, parallel_map(names(all_specs), convention_row, tvp_cores))

dir.create(tables_dir, recursive = TRUE, showWarnings = FALSE)
write.csv(lag_choice, file.path(tables_dir, sprintf(tvp_lag_choice_file, main_level)), row.names = FALSE)
write.csv(lag_choice_equations, file.path(tables_dir, sprintf(tvp_lag_choice_equations_file, main_level)), row.names = FALSE)
write.csv(bias_package, file.path(tables_dir, sprintf(tvp_bias_package_file, main_level)), row.names = FALSE)
write.csv(bias_split, file.path(tables_dir, sprintf(tvp_bias_split_file, main_level)), row.names = FALSE)
write.csv(convention, file.path(tables_dir, sprintf(tvp_error_convention_file, main_level)), row.names = FALSE)

cat(sprintf("%d weeks after the prior: %d crisis weeks, %d calm weeks (%s windows)\n\n",
            length(kept), sum(crisis), sum(calm), crisis_window_main))
print(lag_choice, row.names = FALSE, digits = 4)
cat("\nForecast errors after an unstable week: rejected coefficients (main) and retained coefficients\n")
print(convention, row.names = FALSE, digits = 4)
