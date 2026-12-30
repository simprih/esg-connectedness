# Tests of the interrupted bootstrap runs: saved draws are reused only with the same settings and the same data.

source("R/var_bootstrap.R")

error_message <- function(expr) tryCatch({ expr; NA_character_ }, error = conditionMessage)
file <- tempfile(fileext = ".rds")
settings <- list(data = c("a1", "b2"), kappa1 = 0.99, block = 10, seed = 20261202)

cat("a. A new run starts empty\n")
stopifnot(identical(load_draws(file, settings), list(settings = settings)))

cat("b. The same settings resume the saved draws\n")
saved <- list(settings = settings, stats = matrix(1:4, 2), seconds = c(1, 1))
saveRDS(saved, file)
stopifnot(identical(load_draws(file, settings), saved))

cat("c. Any other setting, or other data, is refused and named\n")
refused <- function(changes) error_message(load_draws(file, modifyList(settings, changes)))
stopifnot(grepl("(seed)", refused(list(seed = 1)), fixed = TRUE),
          grepl("(block, seed)", refused(list(block = 20, seed = 1)), fixed = TRUE),
          grepl("(data)", refused(list(data = c("a1", "b3"))), fixed = TRUE))

cat("d. A file saved without its settings is refused\n")
saveRDS(list(stats = matrix(1:4, 2)), file)
stopifnot(grepl("(data, kappa1, block, seed)", error_message(load_draws(file, settings)), fixed = TRUE))

cat("e. Parallel draws equal sequential draws, and a failed draw stops the run\n")
draw <- function(b) { set.seed(b); rnorm(3) }
failing_draw <- function(b) if (b == 3) stop("failed on purpose") else b
failure <- suppressWarnings(error_message(parallel_map(1:4, failing_draw, 2)))
stopifnot(identical(parallel_map(1:8, draw, 4), lapply(1:8, draw)), grepl("failed on purpose", failure))
cat("All tests passed\n")
