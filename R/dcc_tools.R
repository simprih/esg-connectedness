# DCC-GARCH tools shared by R/15, R/16 and R/28: model, correlation gap of the ESG indices, simulated returns.

suppressPackageStartupMessages(library(rmgarch))

# DCC(1,1) with Gaussian GARCH(1,1) margins, for k assets; ar = 1 adds an AR(1) term to the constant mean
dcc_model <- function(k, ar = 0) {
  margin <- ugarchspec(
    variance.model = list(model = "sGARCH", garchOrder = c(1, 1)),
    mean.model = list(armaOrder = c(ar, 0), include.mean = TRUE),
    distribution.model = "norm"
  )
  dccspec(multispec(replicate(k, margin)), dccOrder = c(1, 1), distribution = "mvnorm")
}

# Symmetric roots, which do not depend on the order of the assets
symmetric_root <- function(r) {
  e <- eigen(r, symmetric = TRUE)
  e$vectors %*% (t(e$vectors) * sqrt(e$values))
}
inverse_root <- function(r) {
  e <- eigen(r, symmetric = TRUE)
  e$vectors %*% (t(e$vectors) / sqrt(e$values))
}

# Average correlation with the 15 other assets, ESG index minus parent, week by week (r: assets x assets x weeks)
correlation_gaps <- function(r) {
  gaps <- sapply(names(twins), function(esg) {
    others <- setdiff(dimnames(r)[[1]], c(esg, twins[[esg]]))
    colMeans(r[others, esg, ] - r[others, twins[[esg]], ])
  })
  colnames(gaps) <- twins
  cbind(mean = rowMeans(gaps), gaps)
}

# Correlation matrix in which each ESG index takes the correlations of its parent; only their own link is kept
without_gap <- function(r) {
  source <- replace(rownames(r), match(names(twins), rownames(r)), twins)
  same <- r[source, source]
  dimnames(same) <- dimnames(r)
  links <- rbind(cbind(names(twins), twins), cbind(twins, names(twins)))
  same[links] <- r[links]
  same
}

# Returns of a DCC-GARCH with the parameters of an estimated one; u holds shocks with an identity covariance, one row per
# week. In the weeks marked in no_gap, the ESG indices have the correlations of their parents
simulate_dcc <- function(fit, u, no_gap = rep(FALSE, nrow(u))) {
  joint <- coef(fit)[c("[Joint]dcca1", "[Joint]dccb1")]
  garch <- sapply(c("mu", "omega", "alpha1", "beta1"), function(p) coef(fit)[paste0("[", colnames(u), "].", p)])
  q_bar <- q <- matrix(fit@mfit$Qbar, ncol(u), dimnames = list(colnames(u), colnames(u)))
  h <- colMeans(as.matrix(sigma(fit))^2)
  y <- u
  for (t in seq_len(nrow(u))) {
    r <- cov2cor(q)
    if (no_gap[t]) r <- without_gap(r)
    z <- drop(symmetric_root(r) %*% u[t, ])
    e <- sqrt(h) * z
    y[t, ] <- garch[, "mu"] + e
    h <- garch[, "omega"] + garch[, "alpha1"] * e^2 + garch[, "beta1"] * h
    q <- (1 - sum(joint)) * q_bar + joint[1] * tcrossprod(z) + joint[2] * q
  }
  y
}
