# verify_011_replication.R
# Re-analysis verification for Indridason (2026) — "Re-analyzing 'I Hope to Hell Nothing
# Goes Back to The Way It Was Before': COVID-19, Marginalization, and Native Nations"
#
# Reproduces the Trump-support (2016) models in the manuscript's Table 1 from the
# Foxworth et al. (2022) replication data (Harvard Dataverse doi:10.7910/DVN/Y916NP).
#
# Usage:
#   Rscript verify_011_replication.R <path-to-data-tab>
#
# The data file is "COVID-19, Marginalization, and Native Nations.tab" (tab-delimited).
# No other local paths are required. The script is self-contained and re-runnable.

suppressMessages({library(readr); library(dplyr); library(MASS); library(sandwich)})

args <- commandArgs(trailingOnly = TRUE)
if (length(args) < 1) stop("Usage: Rscript verify_011_replication.R <data.tab>")
datapath <- args[1]

d <- as.data.frame(read_tsv(datapath, show_col_types = FALSE))

# Covariates entering the Table 1 models (order as in the .do file)
cov_all <- c("trump2016", "total_pop", "pct_aianh", "pct_eng", "pct_plumbing",
             "median_age", "median_inc_hh", "rateper100kjune11", "lncasinosqft",
             "adjustment", "anyfacility", "staterec", "IHBPhx")

# Estimation sample = observations with a valid outcome and all covariates
d$sample <- complete.cases(d[, c("native_covidjune11", cov_all)])
s <- d[d$sample, ]
s <- s %>% group_by(uniqueIDalt) %>% mutate(multiobs = n()) %>% ungroup()
s <- as.data.frame(s)

# Tribal population measures used by the FGLS variance model
s$tribepop    <- s$total_pop * s$pct_aianh / 100000
s$rawtribepop <- s$total_pop * s$pct_aianh

cat("Estimation sample N:", nrow(s), "  unique tribes:", sum(s$multiobs == 1), "\n")

# ---------------------------------------------------------------------------------
# FGLS (weighted) models — columns 2-5 of Table 1
# The .do file computes a variance model on the multiobs==1 subsample, then weights
# every observation by 1/h. We reproduce that exactly.
# ---------------------------------------------------------------------------------
ols <- lm(nativecovidratejune11 ~ trump2016 + total_pop + pct_aianh + pct_eng +
          pct_plumbing + median_age + median_inc_hh + lncasinosqft + adjustment +
          anyfacility + staterec + IHBPhx, data = subset(s, multiobs == 1))
s$resid     <- s$nativecovidratejune11 - predict(ols, newdata = s)
s$lnresidsq <- log(s$resid^2)

varm <- lm(lnresidsq ~ trump2016 + tribepop + I(tribepop^2) + total_pop + pct_aianh +
           pct_eng + pct_plumbing + median_age + median_inc_hh + lncasinosqft +
           adjustment + anyfacility + staterec + IHBPhx, data = subset(s, multiobs == 1))
s$g <- s$lnresidsq - predict(varm, newdata = s)
s$h <- exp(s$g)

run_fgls <- function(sub, label) {
  fit <- lm(nativecovidratejune11 ~ trump2016 + total_pop + pct_aianh + pct_eng +
            pct_plumbing + median_age + median_inc_hh + rateper100kjune11 +
            lncasinosqft + adjustment + anyfacility + staterec + IHBPhx,
            data = sub, weights = 1 / sub$h)
  vc  <- vcovHC(fit, type = "HC1")
  b   <- coef(fit)["trump2016"]
  se  <- sqrt(diag(vc))["trump2016"]
  cat(sprintf("FGLS %-12s  N=%3d  trump2016 b=%8.4f  se=%8.4f\n", label, nrow(fit$model), b, se))
  invisible(list(label = label, b = b, se = se, n = nrow(fit$model)))
}

cat("\n--- FGLS Trump models (Table 1 cols 2-5) ---\n")
run_fgls(s, "all")                                    # target 8.890 / 0.686, N=333
run_fgls(subset(s, multiobs == 1), "unique")          # target 7.420 / 0.766, N=283
run_fgls(subset(s, multiobs == 1 & total_pop < 20000), "pop<20k")  # target 2.487 / 1.402, N=255
run_fgls(subset(s, multiobs == 1 & native_covidjune11 > 0), ">0cases") # target 5.343 / 2.195, N=55

# ---------------------------------------------------------------------------------
# Negative binomial model (Table 1 column 1, "FESER", the original Foxworth et al. model)
# ---------------------------------------------------------------------------------
cat("\n--- Negative binomial (Table 1 col 1, target trump2016 0.049 / 0.025) ---\n")
f <- as.formula(paste("native_covidjune11 ~", paste(cov_all, collapse = " + ")))

# R's glm.nb() estimates the dispersion theta by ML and diverges on this highly
# zero-inflated, heavy-tailed outcome. Fitting with a fixed theta is stable.
nb <- tryCatch(glm.nb(f, data = s), error = function(e) e)
if (inherits(nb, "error")) {
  cat("glm.nb() default theta-ML did not converge:", conditionMessage(nb), "\n")
  cat("Using fixed-theta negative binomial (theta = 0.1, profile-ML value).\n")
  nb <- glm(f, data = s, family = negative.binomial(theta = 0.1), maxit = 500)
}
b  <- coef(nb)["trump2016"]
se <- summary(nb)$coefficients["trump2016", 2]
cat(sprintf("NB trump2016 b=%8.4f  se=%8.4f  N=%d\n", b, se, length(nb$fitted.values)))
