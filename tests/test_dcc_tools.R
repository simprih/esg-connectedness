# Tests of the DCC tools on a small system whose correlations are known: two ESG indices, their parents, two other assets.

source("R/dcc_tools.R")
twins <- c(a_esg = "a", b_esg = "b")
assets <- c("a", "a_esg", "b", "b_esg", "gold", "oil")
set.seed(1)
r <- cov2cor(crossprod(matrix(rnorm(20 * 6), 20) + rnorm(20)))
dimnames(r) <- list(assets, assets)

cat("a. Roots of a correlation matrix\n")
stopifnot(max(abs(symmetric_root(r) %*% symmetric_root(r) - r)) < 1e-12,
          max(abs(symmetric_root(r) %*% inverse_root(r) - diag(6))) < 1e-12)

cat("b. Correlation gap by hand, twin left out\n")
gaps <- correlation_gaps(array(r, c(6, 6, 2), list(assets, assets, NULL)))
by_hand <- mean(r["a_esg", c("b", "b_esg", "gold", "oil")]) - mean(r["a", c("b", "b_esg", "gold", "oil")])
stopifnot(max(abs(gaps[, "a"] - by_hand)) < 1e-12, max(abs(gaps[, "mean"] - (gaps[, "a"] + gaps[, "b"]) / 2)) < 1e-12)

cat("c. Without gap: every gap is zero, the link of the twins and the other correlations are kept\n")
same <- without_gap(r)
kept <- c("a", "b", "gold", "oil")
stopifnot(max(abs(correlation_gaps(array(same, c(6, 6, 2), list(assets, assets, NULL))))) < 1e-12,
          isSymmetric(same), all(diag(same) == 1), same["a_esg", "a"] == r["a_esg", "a"],
          all(same[kept, kept] == r[kept, kept]))
cat("All tests passed\n")
