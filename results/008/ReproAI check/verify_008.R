# verify_008.R -- Independent R re-implementation of the worked numerical
# examples in Lakens, Leach, Haans, Uygun Tunc & Tunc (2026), "How to analyze
# a replication study" (PsyArXiv 10.31234/osf.io/7ydgu_v1).
#
# This is a theoretical / methodological manuscript. It contains no empirical
# dataset, so the reproduction check is the independent recomputation of every
# worked number in the text (Fisher-z correlation comparison, equivalence
# test, confidence intervals) and of the probability / likelihood claims, plus
# a live run of the TOSTER code that the manuscript prints verbatim (p. 18).
#
# Usage:  Rscript --vanilla verify_008.R
# Dependencies: TOSTER (any recent version; 0.8.6 used for this run).
# No local paths, no input files; fully self-contained.
#
# Legend:  [M] = value printed in the manuscript;  [OK]/[DIFF] = match.

suppressMessages(library(TOSTER))
cat("R version:", R.version.string, "\n")
cat("TOSTER version:", as.character(packageVersion("TOSTER")), "\n\n")

r1 <- 0.6; n1 <- 20; r2 <- 0.8; n2 <- 25; eq_bound_r <- 0.4; alpha <- 0.05

## ---- Step 1: Fisher z-transform and null-hypothesis test ----
z1 <- 0.5 * log((1 + r1) / (1 - r1))
z2 <- 0.5 * log((1 + r2) / (1 - r2))
cat("z1 =", z1, "  [M] 0.6931\n")
cat("z2 =", z2, "  [M] 1.0986\n")
zdiff <- z1 - z2
cat("z1 - z2 =", zdiff, "  [M] -0.4055\n")

SE <- sqrt(1 / (n1 - 3) + 1 / (n2 - 3))
cat("SE(z1-z2) =", SE, "  [M] 0.3229\n")

Z <- (zdiff - 0) / SE
cat("Z =", Z, "  [M] -1.256\n")
p2 <- 2 * pnorm(-abs(Z))
cat("two-tailed p =", round(p2, 4), "  [M] .209\n")

## ---- Step 2: Equivalence bounds and two one-sided tests ----
dzl <- 0.5 * log((1 + eq_bound_r) / (1 - eq_bound_r))
cat("Delta z (r=0.4) =", dzl, "  [M] 0.4236\n")
zl <- (zdiff - (-dzl)) / SE
zu <- (zdiff - dzl) / SE
cat("z_l =", zl, "  [M] 0.0561\n")
cat("z_u =", zu, "  [M] -2.568\n")
cat("p_l (upper tail) =", pnorm(zl, lower.tail = FALSE), "  [M] 0.4776\n")
cat("p_u (lower tail) =", pnorm(zu, lower.tail = TRUE), "  [M] 0.0051\n")

## ---- Step 3: 90% and 95% confidence intervals ----
ci90_l <- zdiff - qnorm(1 - alpha) * SE
ci90_u <- zdiff + qnorm(1 - alpha) * SE
cat("90% CI (z) =", ci90_l, ci90_u, "  [M] -0.9366 / 0.1256\n")
cat("90% CI (r) =", tanh(ci90_l), tanh(ci90_u), "  [M] -0.734 / 0.125\n")
cat("95% CI (z) =", zdiff - qnorm(1 - alpha / 2) * SE,
    zdiff + qnorm(1 - alpha / 2) * SE, "\n")

## ---- Step 4: TOSTER compare_cor exactly as printed in the manuscript ----
cat("\n--- TOSTER compare_cor(r1=.6, df1=18, r2=.8, df2=23, null=.4, equivalence) ---\n")
res <- compare_cor(r1 = r1, df1 = n1 - 2, r2 = r2, df2 = n2 - 2,
                   null = eq_bound_r, method = "fisher",
                   alternative = "equivalence")
print(res)

## ---- Step 5: Probability / likelihood claims in the text ----
cat("\n--- Probability / likelihood claims ---\n")
cat("0.8^3           =", 0.8^3, "            [M] 51.2%\n")
cat("1-0.95^3        =", 1 - 0.95^3, "      [M] 14.3%\n")
cat("0.8/0.05        =", 0.8 / 0.05, "       [M] 16x\n")
cat("0.3^2/0.05^2    =", 0.3^2 / 0.05^2, "    [M] 36x\n")
cat("0.8^2/0.05^2    =", 0.8^2 / 0.05^2, "    [M] 256x\n")
cat("0.5*0.5/(.05*.95)=", 0.5 * 0.5 / (0.05 * 0.95), " [M] 5.26\n")
cat("0.8/0.01        =", 0.8 / 0.01, "       [M] 80x\n")
cat("0.05*0.05       =", 0.05 * 0.05, "    [M] 0.0025\n")
f <- function(p) p^2 * (1 - p) / (0.05^2 * (1 - 0.05)) - 32
cat("LR at power 0.34 (2 of 3 significant) =",
    f(0.34) + 32, "  [M] just above 32 (strong evidence)\n")
cat("power giving LR=32 (2 of 3 significant) =",
    uniroot(f, c(0.05, 0.5))$root, "  [M] at least 0.34\n")
cat("LR 3-of-4 (power .5) =", 0.5^3 * 0.5 / (0.05^3 * 0.95), "\n")
cat("LR 4-of-5 (power .5) =", 0.5^4 * 0.5 / (0.05^4 * 0.95), "\n")
cat("LR 5-of-6 (power .5) =", 0.5^5 * 0.5 / (0.05^5 * 0.95), "\n")

## ---- Equivalence-test interpretation check (sign / direction) ----
cat("\n--- Equivalence-test interpretation (which bound is rejected) ---\n")
cat("point estimate r1 - r2 =", r1 - r2, " (manuscript narrative says '0.8 - 0.6 = 0.2')\n")
cat("lower bound test (diff > -0.4?): z =", zl, " p =", pnorm(zl, lower.tail = FALSE),
    " -> p > .05, so the lower bound (-0.4) CANNOT be rejected\n")
cat("upper bound test (diff < +0.4?): z =", zu, " p =", pnorm(zu, lower.tail = TRUE),
    " -> p < .05, so the upper bound (+0.4) CAN be rejected\n")

## ---- Write machine-readable results ----
if (requireNamespace("jsonlite", quietly = TRUE)) {
  out <- list(
    z1 = z1, z2 = z2, z1_minus_z2 = zdiff, SE = SE, Z = Z,
    p_two_tailed = p2, delta_z = dzl, z_l = zl, z_u = zu,
    p_l = pnorm(zl, lower.tail = FALSE), p_u = pnorm(zu, lower.tail = TRUE),
    ci90_z = c(ci90_l, ci90_u), ci90_r = c(tanh(ci90_l), tanh(ci90_u)),
    point_estimate_r1_minus_r2 = r1 - r2,
    lower_bound_p = pnorm(zl, lower.tail = FALSE),
    upper_bound_p = pnorm(zu, lower.tail = TRUE),
    note = paste("All worked examples and probability/likelihood claims reproduce.",
                 "The manuscript's verbal conclusion ('a difference more extreme than",
                 "-0.4 can be rejected, but ... 0.4 can't be rejected') is reversed",
                 "relative to these p-values: the -0.4 bound is NOT rejected (p =",
                 round(pnorm(zl, lower.tail = FALSE), 4), ") and the +0.4 bound IS",
                 "rejected (p =", round(pnorm(zu, lower.tail = TRUE), 4), ").")
  )
  jsonlite::write_json(out, "verification_results_r.json", pretty = TRUE,
                       auto_unbox = TRUE)
  cat("\nWrote verification_results_r.json\n")
}
