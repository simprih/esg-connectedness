# Block 3: sensitivity of the TVP-VAR to its two forgetting factors and to the lag order. A combination may only be chosen
# on the validation weeks; the evaluation weeks judge it afterwards. The main model does not depend on this grid.

source("R/00_setup.R")
source("R/tvp_var.R")
source("R/var_bootstrap.R")

df <- read.csv(file.path(processed_dir, sprintf(weekly_log_rv_file, main_level)), check.names = FALSE)
x <- zoo(as.matrix(df[, -1]), as.Date(df$date))
kept <- (tvp_prior_weeks + 1):nrow(x)
periods <- list(all = kept, validation = kept[seq_len(sens_validation_weeks)],
                evaluation = kept[-seq_len(sens_validation_weeks)])

# Forecast accuracy and Ljung-Box rejections over some weeks; mode of the errors as in R/07 and R/08
accuracy <- function(fit, weeks, scores) {
  rejected <- colSums(ljung_box(standardized_errors(fit, weeks), tvp_lb_lags) < resid_lb_level)
  c(mse = mean(fit$errors[weeks, ]^2), log_score = mean(scores[as.character(weeks)]),
    setNames(rejected, paste0("rejected_q", tvp_lb_lags)))
}

run <- function(i) {
  g <- grid[i, ]
  fit <- tvp_var(x, g$nlag, g$kappa1, g$kappa2, tvp_prior_weeks)
  scores <- setNames(sapply(kept, function(t) log_score(fit, t)), kept)
  theta <- sapply(kept, function(t) gfevd(fit$B_t[, , t], fit$Q_t[, , t], forecast_horizon), simplify = "array")
  dimnames(theta)[[3]] <- as.character(index(x)[kept])
  measures <- connectedness_table(theta)
  list(
    row = c(unstable_training = sum(fit$unstable[-kept]), unstable_after = sum(fit$unstable[kept]),
            unlist(lapply(periods, function(w) accuracy(fit, w, scores)))),
    path = data.frame(g, date = measures$date, log_score = scores, tci = measures$tci, delta_mean = measures$delta_mean,
                      row.names = NULL)
  )
}

grid <- expand.grid(kappa2 = sens_kappa2, kappa1 = sens_kappa1, nlag = tvp_lags)[, 3:1]
# The slowest runs (most lags) start first, so that the four workers finish together
order_runs <- rev(seq_len(nrow(grid)))
out <- vector("list", nrow(grid))
out[order_runs] <- parallel_map(order_runs, run, tvp_cores, balance = TRUE)

dir.create(tables_dir, recursive = TRUE, showWarnings = FALSE)
table <- cbind(grid, do.call(rbind, lapply(out, function(o) as.data.frame(t(o$row)))))
write.csv(table, file.path(tables_dir, sprintf(sens_grid_file, main_level)), row.names = FALSE)
write.csv(do.call(rbind, lapply(out, `[[`, "path")), file.path(processed_dir, sprintf(sens_paths_file, main_level)),
          row.names = FALSE)

cat(sprintf("validation: %s to %s | evaluation: %s to %s\n\n", index(x)[periods$validation[1]],
            index(x)[tail(periods$validation, 1)], index(x)[periods$evaluation[1]], index(x)[tail(periods$evaluation, 1)]))
print(format(table[, c("nlag", "kappa1", "kappa2", "unstable_after", "validation.log_score", "evaluation.log_score",
                       "validation.mse", "evaluation.mse", "all.rejected_q10")], digits = 4), row.names = FALSE)
