# Block 4: average correlation of each ESG index and of its parent with the rest of the system, week by week.

source("R/00_setup.R")
suppressPackageStartupMessages(library(rmgarch))

df <- read.csv(file.path(processed_dir, sprintf(weekly_returns_file, main_level)), check.names = FALSE)
dates <- as.Date(df$date)
x <- xts::xts(as.matrix(df[, -1]) * dcc_returns_scale, dates)
assets <- colnames(x)
n <- nrow(x)
esg <- names(twins)
parent <- unname(twins)
equities <- c(esg, parent)

# Robustness: AR(1) mean for the 17 assets, everything else as in R/15
fit_ar1 <- function() {
  margin <- ugarchspec(
    variance.model = list(model = "sGARCH", garchOrder = c(1, 1)),
    mean.model = list(armaOrder = c(1, 0), include.mean = TRUE),
    distribution.model = "norm"
  )
  spec <- dccspec(multispec(replicate(ncol(x), margin)), dccOrder = c(1, 1), distribution = "mvnorm")
  dccfit(spec, x, fit.control = list(eval.se = FALSE))
}

correlations <- function(fit) {
  r <- rcor(fit)
  dimnames(r) <- list(assets, assets, NULL)
  r
}

# Window ending in week t, dated by its last week as in R/13
rolling_correlations <- function(window) {
  weeks <- window:n
  r <- vapply(weeks, function(t) cor(x[(t - window + 1):t, ]), matrix(0, ncol(x), ncol(x)))
  dimnames(r) <- list(assets, assets, NULL)
  list(r = r, dates = dates[weeks])
}

# The twin is left out of both averages, so that an ESG index and its parent face the same 15 assets
measures <- function(r, weeks) {
  table <- data.frame(date = weeks)
  groups <- list(delta = assets, delta_equity = equities, delta_other = setdiff(assets, equities))
  for (g in names(groups)) {
    for (k in seq_along(esg)) {
      others <- setdiff(groups[[g]], c(esg[k], parent[k]))
      rho_esg <- colMeans(r[others, esg[k], ])
      rho_parent <- colMeans(r[others, parent[k], ])
      if (g == "delta") {
        table[[paste0("rho_", esg[k])]] <- rho_esg
        table[[paste0("rho_", parent[k])]] <- rho_parent
      }
      table[[paste0(g, "_", parent[k])]] <- rho_esg - rho_parent
    }
    table[[paste0(g, "_mean")]] <- rowMeans(table[paste0(g, "_", parent)])
  }
  for (k in seq_along(esg)) table[[paste0("link_", parent[k])]] <- r[esg[k], parent[k], ]
  table$link_mean <- rowMeans(table[paste0("link_", parent)])
  table
}

ar1 <- fit_ar1()
stopifnot(ar1@mfit$convergence == 0)
saveRDS(ar1, file.path(processed_dir, sprintf(dcc_ar1_fit_file, main_level)))
main <- readRDS(file.path(processed_dir, sprintf(dcc_fit_file, main_level)))
z_main <- as.matrix(residuals(main)) / as.matrix(sigma(main))
colnames(z_main) <- assets
write.csv(data.frame(date = dates, z_main), file.path(processed_dir, sprintf(dcc_std_residuals_file, main_level)), row.names = FALSE)
rolling <- rolling_correlations(dcc_rolling_window)

tables <- list(dcc = measures(correlations(main), dates), dcc_ar1 = measures(correlations(ar1), dates),
               rolling = measures(rolling$r, rolling$dates))
dir.create(tables_dir, recursive = TRUE, showWarnings = FALSE)
for (spec in names(tables)) {
  stopifnot(!anyNA(tables[[spec]]))
  write.csv(tables[[spec]], file.path(tables_dir, sprintf(dcc_measures_file, main_level, spec)), row.names = FALSE)
}

z <- as.matrix(residuals(ar1)) / as.matrix(sigma(ar1))
rejected <- sapply(dcc_lb_lags, function(h) sum(apply(z, 2, function(e) Box.test(e, h, "Ljung-Box")$p.value) < resid_lb_level))
cat(sprintf("AR(1): a = %.4f, b = %.4f; %d and %d of %d assets with autocorrelated residuals at %d and %d lags\n",
            coef(ar1)["[Joint]dcca1"], coef(ar1)["[Joint]dccb1"], rejected[1], rejected[2], ncol(x), dcc_lb_lags[1], dcc_lb_lags[2]))
