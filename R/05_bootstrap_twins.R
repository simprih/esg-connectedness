# Block 2: residual-based moving block bootstrap of the twin-adjusted FROM gap (ESG minus parent). The decomposition of
# every draw is saved for python/20, on the full sample and on the sample without back-tested ESG data.

source("R/00_setup.R")
source("R/var_bootstrap.R")
suppressPackageStartupMessages({
  library(ConnectednessApproach)
  library(zoo)
})

# Twin measures per pair and averaged over pairs, flattened as "measure.pair"
twin_stats <- function(theta) {
  esg <- names(twins)
  parent <- unname(twins)
  from_ex_twin <- function(i, twin) 100 - theta[cbind(i, i)] - theta[cbind(i, twin)]
  m <- list(
    from_esg = from_ex_twin(esg, parent),
    from_parent = from_ex_twin(parent, esg),
    esg_from_parent = theta[cbind(esg, parent)],
    parent_from_esg = theta[cbind(parent, esg)]
  )
  m$gap <- m$from_esg - m$from_parent
  m$lead <- m$esg_from_parent - m$parent_from_esg
  unlist(lapply(m, function(v) c(setNames(v, parent), mean = mean(v))))
}

# Percentile interval, and two-sided p-value of H0: statistic = 0 (smallest level whose interval excludes 0)
summarize_draws <- function(estimate, draws) {
  alpha <- 1 - ci_level
  below <- colSums(draws <= 0)
  above <- colSums(draws >= 0)
  out <- data.frame(
    stat = names(estimate), estimate = estimate, boot_mean = colMeans(draws), boot_sd = apply(draws, 2, sd),
    ci_low = apply(draws, 2, quantile, alpha / 2), ci_high = apply(draws, 2, quantile, 1 - alpha / 2),
    p_value = pmin(1, 2 * (1 + pmin(below, above)) / (nrow(draws) + 1)), row.names = NULL
  )
  out$bias <- out$boot_mean - out$estimate
  parts <- do.call(rbind, strsplit(out$stat, ".", fixed = TRUE))
  cbind(measure = parts[, 1], pair = parts[, 2], out[, -1])
}

# Holm adjustment across the five pairs; the average row is a single test and keeps its own p-value
holm <- function(p, pair) ifelse(pair == "mean", NA, p.adjust(ifelse(pair == "mean", NA, p), method = "holm"))

df <- read.csv(file.path(processed_dir, sprintf(weekly_log_rv_file, main_level)), check.names = FALSE)
x <- as.matrix(df[, -1])
stopifnot(all(c(names(twins), twins) %in% colnames(x)))

index <- c(names(twins), unname(twins))
dates <- as.Date(df$date)
samples <- list(full = rep(TRUE, nrow(x)), since_launch = dates >= first_live_week)

# Shares received by the ten equity indices (rows: draws, columns: receiver and source); the first row is the estimate
theta_draws <- function(weeks, l) {
  y <- x[weeks, , drop = FALSE]
  fit <- fit_var(y, var_lag)
  y0 <- y[seq_len(var_lag), , drop = FALSE]
  theta_hat <- gfevd(fit$phi, fit$sigma, forecast_horizon)
  reference <- suppressMessages(ConnectednessApproach(zoo(y, dates[weeks]), nlag = var_lag, nfore = forecast_horizon,
                                                      model = "VAR"))
  if (max(abs(theta_hat - 100 * reference$CT[, , 1])) > 1e-8) stop("fast GFEVD differs from ConnectednessApproach")
  set.seed(bootstrap_seed)
  draws <- t(replicate(n_boot, {
    fit_star <- fit_var(simulate_var(fit, y0, mbb_residuals(fit$resid, l)), var_lag)
    as.vector(gfevd(fit_star$phi, fit_star$sigma, forecast_horizon)[index, ])
  }))
  rbind(as.vector(theta_hat[index, ]), draws)
}

runs <- expand.grid(block_length = block_lengths, sample = names(samples), stringsAsFactors = FALSE)
theta <- parallel_map(seq_len(nrow(runs)), function(i) theta_draws(samples[[runs$sample[i]]], runs$block_length[i]),
                      bootstrap_cores)

wide <- do.call(rbind, lapply(seq_len(nrow(runs)), function(i) {
  data.frame(sample = runs$sample[i], block_length = runs$block_length[i], draw = 0:n_boot, round(theta[[i]], 8))
}))
names(wide)[-(1:3)] <- outer(index, colnames(x), paste, sep = ".")
write.csv(wide, file.path(processed_dir, sprintf(bootstrap_theta_file, main_level)), row.names = FALSE)

# Tables of the full sample
twins_out <- list()
cross_out <- list()
for (l in block_lengths) {
  shares <- theta[[which(runs$sample == "full" & runs$block_length == l)]]
  stats <- t(apply(shares, 1, function(v) twin_stats(matrix(v, length(index), dimnames = list(index, colnames(x))))))
  s <- summarize_draws(stats[1, ], stats[-1, ])
  pick <- function(m) s[s$measure == m, ]

  gap <- pick("gap")
  twins_out[[length(twins_out) + 1]] <- data.frame(
    block_length = l, pair = gap$pair,
    from_ex_twin_esg = pick("from_esg")$estimate, from_ex_twin_parent = pick("from_parent")$estimate,
    gap[, c("estimate", "ci_low", "ci_high", "boot_sd", "bias", "p_value")],
    p_holm = holm(gap$p_value, gap$pair), row.names = NULL
  )

  lead <- pick("lead")
  cross_out[[length(cross_out) + 1]] <- data.frame(
    block_length = l, pair = lead$pair,
    esg_from_parent = pick("esg_from_parent")$estimate,
    esg_from_parent_ci_low = pick("esg_from_parent")$ci_low, esg_from_parent_ci_high = pick("esg_from_parent")$ci_high,
    parent_from_esg = pick("parent_from_esg")$estimate,
    parent_from_esg_ci_low = pick("parent_from_esg")$ci_low, parent_from_esg_ci_high = pick("parent_from_esg")$ci_high,
    lead = lead$estimate, lead_ci_low = lead$ci_low, lead_ci_high = lead$ci_high,
    lead_p_value = lead$p_value, lead_p_holm = holm(lead$p_value, lead$pair), row.names = NULL
  )
}

twins_table <- do.call(rbind, twins_out)
names(twins_table)[names(twins_table) == "estimate"] <- "gap"
dir.create(tables_dir, recursive = TRUE, showWarnings = FALSE)
write.csv(twins_table, file.path(tables_dir, sprintf(bootstrap_twins_file, main_level)), row.names = FALSE)
write.csv(do.call(rbind, cross_out), file.path(tables_dir, sprintf(bootstrap_cross_shares_file, main_level)),
          row.names = FALSE)

main <- twins_table[twins_table$block_length == block_lengths[1], ]
cat(sprintf("VAR(%d), H = %d, B = %d, blocks of %d weeks: ESG minus parent FROM ex-twin\n",
            var_lag, forecast_horizon, n_boot, block_lengths[1]))
print(format(main[, c("pair", "gap", "ci_low", "ci_high", "p_value", "p_holm")], digits = 3), row.names = FALSE)
