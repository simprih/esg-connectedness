# VAR tools shared by several scripts: OLS fit, generalized FEVD, connectedness measures, moving blocks of residuals,
# simulation, long runs in parallel that can be resumed.

# OLS estimate of a VAR(p) with a constant; phi = [Phi_1 ... Phi_p] (K x Kp)
fit_var <- function(y, p) {
  n <- nrow(y)
  lags <- do.call(cbind, lapply(seq_len(p), function(i) y[(p + 1 - i):(n - i), , drop = FALSE]))
  X <- cbind(1, lags)
  Y <- y[(p + 1):n, , drop = FALSE]
  coef <- qr.coef(qr(X), Y)
  resid <- Y - X %*% coef
  list(const = coef[1, ], phi = t(coef[-1, , drop = FALSE]), resid = resid, sigma = crossprod(resid) / nrow(resid))
}

# Normalized generalized FEVD in percent (Pesaran and Shin, 1998), MA terms 0 to h - 1
gfevd <- function(phi, sigma, h) {
  K <- nrow(sigma)
  p <- ncol(phi) / K
  A <- vector("list", h)
  A[[1]] <- diag(K)
  for (s in seq_len(h - 1)) {
    A[[s + 1]] <- matrix(0, K, K)
    for (i in seq_len(min(s, p))) A[[s + 1]] <- A[[s + 1]] + phi[, (i - 1) * K + 1:K] %*% A[[s + 1 - i]]
  }
  num <- Reduce(`+`, lapply(A, function(a) (a %*% sigma)^2))
  den <- Reduce(`+`, lapply(A, function(a) rowSums((a %*% sigma) * a)))
  theta <- sweep(num, 2, diag(sigma), "/") / den
  theta <- 100 * theta / rowSums(theta)
  dimnames(theta) <- dimnames(sigma)
  theta
}

# Connectedness measures from dated GFEVD tables in percent (K x K x T): TCI, FROM, the twin's share, FROM ex-twin
# and the ESG minus parent gap of each pair
connectedness_table <- function(theta) {
  esg <- names(twins)
  parent <- unname(twins)
  index <- c(esg, parent)
  twin <- c(parent, esg)
  own <- t(apply(theta, 3, diag))
  from <- 100 - own[, index]
  twin_share <- sapply(seq_along(index), function(j) theta[index[j], twin[j], ])
  colnames(twin_share) <- index
  from_ex_twin <- from - twin_share
  delta <- from_ex_twin[, esg] - from_ex_twin[, parent]
  colnames(delta) <- parent
  data.frame(
    date = dimnames(theta)[[3]], tci = rowMeans(100 - own),
    setNames(as.data.frame(from), paste0("from_", index)),
    setNames(as.data.frame(twin_share), paste0("twin_", index)),
    setNames(as.data.frame(from_ex_twin), paste0("from_ex_twin_", index)),
    setNames(as.data.frame(twin_share / from), paste0("twin_ratio_", index)),
    setNames(as.data.frame(delta), paste0("delta_", parent)),
    delta_mean = rowMeans(delta), row.names = NULL, check.names = FALSE
  )
}

# Weekly ESG minus parent gaps of a TVP-VAR fit (five pairs and their average), same definition as above but without the
# other measures: fast enough for the bootstrap
tvp_gaps <- function(fit, weeks, h) {
  esg <- names(twins)
  parent <- unname(twins)
  t(sapply(weeks, function(t) {
    theta <- gfevd(fit$B_t[, , t], fit$Q_t[, , t], h)
    from_ex_twin <- function(i, twin) 100 - diag(theta)[i] - theta[cbind(i, twin)]
    gap <- from_ex_twin(esg, parent) - from_ex_twin(parent, esg)
    c(setNames(gap, parent), mean = mean(gap))
  }))
}

# Moving blocks of residuals, centered by position within the block so that bootstrap innovations have mean zero
mbb_residuals <- function(u, l, n_out = nrow(u)) {
  n <- nrow(u)
  starts <- sample.int(n - l + 1, ceiling(n_out / l), replace = TRUE)
  idx <- as.vector(outer(0:(l - 1), starts, "+"))[seq_len(n_out)]
  centers <- t(sapply(seq_len(l), function(s) colMeans(u[s:(n - l + s), , drop = FALSE])))
  u[idx, , drop = FALSE] - centers[rep_len(seq_len(l), n_out), , drop = FALSE]
}

# Forked workers (one core on Windows, which has none); a failed worker must stop the script instead of leaving an error
# object among the results
parallel_map <- function(x, f, cores, balance = FALSE) {
  out <- parallel::mclapply(x, f, mc.cores = if (.Platform$OS.type == "windows") 1 else cores, mc.preschedule = !balance)
  failed <- vapply(out, function(r) is.null(r) || inherits(r, "try-error"), logical(1))
  if (any(failed)) stop("a parallel run failed: ", format(out[[which(failed)[1]]]))
  out
}

# Saved draws of an interrupted run, or an empty list for a new run; draws made with other settings are refused
load_draws <- function(file, settings) {
  if (!file.exists(file)) return(list(settings = settings))
  saved <- readRDS(file)
  same <- vapply(names(settings), function(k) identical(saved$settings[[k]], settings[[k]]), logical(1))
  if (!all(same)) {
    stop(file, " was made with other settings (", paste(names(settings)[!same], collapse = ", "),
         "): delete or rename it to start again")
  }
  saved
}

# Recursive design: rebuild the series from the observed initial values and the estimated VAR
simulate_var <- function(fit, y0, u) {
  p <- nrow(y0)
  y <- rbind(y0, matrix(0, nrow(u), ncol(u)))
  for (t in p + seq_len(nrow(u))) {
    lagged <- as.vector(t(y[(t - 1):(t - p), , drop = FALSE]))
    y[t, ] <- fit$const + fit$phi %*% lagged + u[t - p, ]
  }
  y
}
