# Verbatim transcription of the R code printed in the manuscript
# "How to analyze a replication study" (Lakens, Leach, Haans, Uygun Tunc & Tunc;
# PsyArXiv 10.31234/osf.io/7ydgu_v1, p. 18), introduced as
# "The following code reproduces all steps above, with the TOSTER R package".
# Nothing below the separator line was changed. It is run unchanged in a fresh
# R session by verify_008.R (Step A) to test whether it executes as printed.
# Usage: Rscript --vanilla authors_code_from_manuscript.R
# ------------------------------------------------------------------------------
library(TOSTER)
r1 <- 0.6
n1 <- 20
r2 <- 0.8
n2 <- 25
eq_bound_r <- 0.4
alpha <- 0.05

Z_diff <- 0.5 * (log((1 + r1)/(1 - r1)) - log((1 + r2)/(1 - r2)))
SE <- sqrt(1/(n1-3) + 1/(n2-3))

compare_cor(
  r1 = r1,
  df1 = n1 - 2,
  r2 = r2,
  df2 = n2 - 2,
  null = eq_bound_r,
  method = "fisher",
  alternative = "equivalence"
)

ci90_l <- Z_diff - qnorm(1 - alpha) * se
ci90_u <- Z_diff + qnorm(1 - alpha) * se
ci95_l <- Z_diff - qnorm(1 - alpha/2) * se
ci95_u <- Z_diff + qnorm(1 - alpha/2) * se

ci90_r_l <- tanh(ci90_l)
ci90_r_u <- tanh(ci90_u)
