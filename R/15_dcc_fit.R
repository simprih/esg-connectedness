# Block 4: DCC-GARCH estimates on weekly returns, with convergence and residual diagnostics.

source("R/00_setup.R")
suppressPackageStartupMessages(library(rmgarch))

df <- read.csv(file.path(processed_dir, sprintf(weekly_returns_file, main_level)), check.names = FALSE)
dates <- as.Date(df$date)
x <- xts::xts(as.matrix(df[, -1]) * dcc_returns_scale, dates)
assets <- colnames(x)
n <- nrow(x)
k <- ncol(x)
stopifnot(!anyNA(x), all(c(names(twins), twins) %in% assets))

margin <- ugarchspec(
  variance.model = list(model = "sGARCH", garchOrder = c(1, 1)),
  mean.model = list(armaOrder = c(0, 0), include.mean = TRUE),
  distribution.model = "norm"
)
spec <- dccspec(multispec(replicate(k, margin)), dccOrder = c(1, 1), distribution = "mvnorm")

fit_dcc <- function(eval_se) {
  t0 <- Sys.time()
  fit <- dccfit(spec, x, fit.control = list(eval.se = eval_se))
  list(fit = fit, seconds = as.numeric(difftime(Sys.time(), t0, units = "secs")))
}

# The duration without standard errors is the one that matters for a bootstrap
main <- fit_dcc(TRUE)
no_se <- fit_dcc(FALSE)
fit <- main$fit
saveRDS(fit, file.path(processed_dir, sprintf(dcc_fit_file, main_level)))

# 1. Parameters with robust standard errors
coefs <- fit@mfit$matcoef
garch_params <- do.call(rbind, lapply(assets, function(a) {
  rows <- coefs[paste0("[", a, "].", c("mu", "omega", "alpha1", "beta1")), ]
  data.frame(asset = a, mu = rows[1, 1], mu_se = rows[1, 2], omega = rows[2, 1], omega_se = rows[2, 2],
             alpha = rows[3, 1], alpha_se = rows[3, 2], beta = rows[4, 1], beta_se = rows[4, 2],
             persistence = rows[3, 1] + rows[4, 1])
}))
joint <- coefs[c("[Joint]dcca1", "[Joint]dccb1"), ]
corr_params <- data.frame(parameter = c("a", "b", "a_plus_b"), estimate = c(joint[, 1], sum(joint[, 1])),
                          se = c(joint[, 2], NA), row.names = NULL)

# 2. Convergence and conditioning of the correlation matrices
z <- as.matrix(residuals(fit)) / as.matrix(sigma(fit))
r_t <- rcor(fit)
eigen_min <- apply(r_t, 3, function(r) min(eigen(r, symmetric = TRUE, only.values = TRUE)$values))

# Our own correlation likelihood, maximized from distant starting points, must give back the package's (a, b)
correlation_nll <- function(p) {
  if (min(p) < 0 || sum(p) >= 1) return(1e10)
  q_bar <- cov(z)
  q <- q_bar
  value <- 0
  for (t in seq_len(n)) {
    if (t > 1) q <- (1 - sum(p)) * q_bar + p[1] * tcrossprod(z[t - 1, ]) + p[2] * q
    root <- chol(cov2cor(q))
    value <- value + sum(log(diag(root))) + 0.5 * (sum(backsolve(root, z[t, ], transpose = TRUE)^2) - sum(z[t, ]^2))
  }
  value
}
restarts <- parallel::mclapply(dcc_check_starts, function(start) {
  optim(start, correlation_nll, control = dcc_check_control)
}, mc.cores = length(dcc_check_starts))
restart_gap <- max(abs(sapply(restarts, `[[`, "par") - joint[, 1]))
stopifnot(restart_gap < dcc_check_tolerance)

# 3. Ljung-Box tests on the GARCH residuals, their squares, and the cross-products left after the DCC
lb_p <- function(e, h) Box.test(e, lag = h, type = "Ljung-Box")$p.value
diag_residuals <- data.frame(asset = assets)
for (h in dcc_lb_lags) {
  diag_residuals[[paste0("lb", h, "_p")]] <- apply(z, 2, lb_p, h = h)
  diag_residuals[[paste0("lb", h, "_sq_p")]] <- apply(z^2, 2, lb_p, h = h)
}

inverse_root <- function(r) {
  e <- eigen(r, symmetric = TRUE)
  e$vectors %*% (t(e$vectors) / sqrt(e$values))
}
pairs <- which(upper.tri(diag(k)), arr.ind = TRUE)
u <- t(sapply(seq_len(n), function(t) inverse_root(r_t[, , t]) %*% z[t, ]))
cross <- u[, pairs[, 1]] * u[, pairs[, 2]]
cross_rejected <- sapply(dcc_lb_lags, function(h) mean(apply(cross, 2, lb_p, h = h) < resid_lb_level))

# 4. Engle-Sheppard (2001) test, written out because rmgarch::DCCtest() neither decorrelates the residuals nor
# scales by the error variance. All products of a week share its shock, so the chi-squared p-value is
# completed by a permutation of the weeks, which are exchangeable under constant correlation.
cc_statistic <- function(products, lags) {
  rows <- (lags + 1):nrow(products)
  y <- as.vector(products[rows, ])
  regressors <- cbind(1, sapply(seq_len(lags), function(l) as.vector(products[rows - l, ])))
  xtx <- crossprod(regressors)
  delta <- solve(xtx, crossprod(regressors, y))
  explained <- drop(t(delta) %*% xtx %*% delta)
  explained / ((sum(y^2) - explained) / (length(y) - lags - 1))
}
v <- z %*% inverse_root(cor(z))
products <- v[, pairs[, 1]] * v[, pairs[, 2]]
set.seed(dcc_seed)
cc_test <- do.call(rbind, lapply(dcc_cc_lags, function(lags) {
  stat <- cc_statistic(products, lags)
  orders <- replicate(dcc_cc_permutations, sample(n), simplify = FALSE)
  permuted <- unlist(parallel::mclapply(orders, function(o) cc_statistic(products[o, ], lags), mc.cores = dcc_cores))
  data.frame(lags = lags, statistic = stat, df = lags + 1, p_chi2 = pchisq(stat, lags + 1, lower.tail = FALSE),
             p_permutation = (1 + sum(permuted >= stat)) / (dcc_cc_permutations + 1))
}))

summary_table <- data.frame(
  weeks = n, first_week = dates[1], last_week = dates[n], loglik = likelihood(fit),
  convergence = fit@mfit$convergence, restart_gap = restart_gap,
  loglik_gain_over_constant = correlation_nll(c(0, 0)) - correlation_nll(joint[, 1]),
  max_persistence = max(garch_params$persistence), min_eigenvalue = min(eigen_min),
  min_eigenvalue_week = dates[which.min(eigen_min)], median_min_eigenvalue = median(eigen_min),
  cross_rejected_share_q10 = cross_rejected[1], cross_rejected_share_q20 = cross_rejected[2],
  seconds = main$seconds, seconds_no_se = no_se$seconds, row.names = NULL
)

dir.create(tables_dir, recursive = TRUE, showWarnings = FALSE)
write_table <- function(table, file) write.csv(table, file.path(tables_dir, sprintf(file, main_level)), row.names = FALSE)
write_table(garch_params, dcc_garch_params_file)
write_table(corr_params, dcc_corr_params_file)
write_table(diag_residuals, dcc_diag_residuals_file)
write_table(cc_test, dcc_diag_cc_test_file)
write_table(summary_table, dcc_diag_summary_file)

print(garch_params, row.names = FALSE, digits = 3)
print(corr_params, row.names = FALSE, digits = 4)
print(diag_residuals, row.names = FALSE, digits = 3)
cat("\nRejections at", resid_lb_level, "\n")
print(colSums(diag_residuals[, -1] < resid_lb_level))
print(cc_test, row.names = FALSE, digits = 4)
print(t(summary_table), quote = FALSE)
