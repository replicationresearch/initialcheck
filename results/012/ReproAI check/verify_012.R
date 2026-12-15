#!/usr/bin/env Rscript
# verify_012.R -- Independent re-implementation / live-run verification for R2
# Initial Check 012 (Aggarwal, Zhang & Bartlett: "Debunking decreases mistaken
# causal inferences: A direct replication of Irving et al. (2022)", Replication
# Research, 2, 10.17879/replicationresearch-2026-10085).
#
# What it does:
#   1. Live run of the authors' primary Bayesian one-sided t-tests
#      (BayesFactor::ttestBF, medium r=0.707 half-Cauchy prior, one-sided
#      nullInterval) on the shipped Aggarwal_clean.csv, reproducing the Bayes
#      factor, the median delta and 95% HDI (describe_posterior, seed
#      28092026, 1e5 posterior samples), the mean difference/HDI and the
#      probability of superiority (effectsize::p_superiority).
#   2. Reproduces the original-study (Irving et al.) values the authors compare
#      against, from the shipped Irving_data.csv.
#   3. Loads the shipped brms logistic-regression model objects (informed priors:
#      Logistic_model2 = causal, Logistic_model4 = correlational) and extracts the
#      fixed-effect means + 95% HDI, the odds ratios and the per-group predicted
#      probabilities (emmeans), to verify the numbers reported in the manuscript.
#   4. Reproduces the inter-rater agreement (94%, 47/50) and Cohen's Kappa from
#      coding_agreement.csv exactly as the manuscript code does.
#   5. Independent frequentist cross-checks (Welch t-test, Cohen's d) in the same
#      language, so the Bayesian numbers are not taken on faith.
#
# Usage:
#   Rscript verify_012.R --analysis "<path to the OSF 'Analysis' folder>"
#                         [--out verification_results_r.json]
#
# The 'Analysis' folder is the one downloaded from https://osf.io/jpxbu/
# (it contains Data/, Models/, Plots/, 'Reproducibility and Replication Report.Qmd',
#  'Aggarwal Manuscript.Rmd').
# Requires: BayesFactor, bayestestR, effectsize, dplyr, readr, psych, brms, emmeans.

suppressMessages({
  library(BayesFactor)
  library(bayestestR)
  library(effectsize)
  library(dplyr)
  library(readr)
  library(psych)
  library(jsonlite)
  library(emmeans)
})

args <- commandArgs(trailingOnly = TRUE)
getarg <- function(name, default = NULL) {
  i <- which(args == name)
  if (length(i) == 0) return(default)
  args[i + 1]
}
ana <- getarg("--analysis")
out  <- getarg("--out", "verification_results_r.json")
if (is.null(ana)) stop("--analysis <path to OSF Analysis folder> is required")

data_dir <- file.path(ana, "Data")
models_dir <- file.path(ana, "Models")

res <- list(
  script = "verify_012.R",
  package = "Aggarwal et al. (2026) R2 012 - OSF jpxbu",
  audit_date = "2026-12-15",
  engine = "live R 4.6.1 run + independent reimplementation",
  analysis_folder = basename(normalizePath(ana))
)

# --------------------------------------------------------------------------- #
# 1. Descriptive statistics (shipped clean data)
# --------------------------------------------------------------------------- #
clean <- read_csv(file.path(data_dir, "Aggarwal_clean.csv"), show_col_types = FALSE)
dvs <- c("total_causal_harsh", "total_correlational_harsh",
         "total_causal_lenient", "total_correlational_lenient")
desc <- lapply(dvs, function(dv) {
  clean %>% group_by(condition) %>%
    summarise(n = n(), mean = round(mean(.data[[dv]]), 3), sd = round(sd(.data[[dv]]), 3), .groups = "drop")
})
names(desc) <- dvs
res$descriptives <- desc
res$sample <- list(
  n = nrow(clean),
  correction = sum(clean$condition == "Correction"),
  no_correction = sum(clean$condition == "No Correction"),
  age_mean = round(mean(clean$age), 2), age_sd = round(sd(clean$age), 2),
  gender = as.list(table(clean$gender)),
  mean_TSS = round(mean(clean$mean_TSS), 3), mean_TSS_sd = round(sd(clean$mean_TSS), 3)
)

# --------------------------------------------------------------------------- #
# 2. Primary Bayesian one-sided t-tests (authors' code, live)
# --------------------------------------------------------------------------- #
run_ttest <- function(dv, data, nullInterval, seed = 28092026,
                      levels = c("No Correction", "Correction")) {
  data$condition <- factor(data$condition, levels = levels)
  f <- as.formula(paste(dv, "~ condition"))
  bf <- ttestBF(formula = f, data = data, nullInterval = nullInterval)
  set.seed(seed)
  samp <- posterior(bf[1], iterations = 1e5)
  post <- describe_posterior(samp)
  delta <- post[post$Parameter == "delta", ]
  # mean difference (mu) and its HDI
  mu <- post[post$Parameter == "mu", ]
  list(
    BF10 = round(exp(as.numeric(bf[1]@bayesFactor$bf)), 2),
    delta_median = round(delta$Median, 3),
    delta_HDI = c(round(delta$CI_low, 3), round(delta$CI_high, 3)),
    mu_median = round(mu$Median, 3),
    mu_HDI = c(round(mu$CI_low, 3), round(mu$CI_high, 3))
  )
}

res$primary <- list(
  causal_harsh = run_ttest("total_causal_harsh", clean, c(0, Inf)),
  correlational_harsh = run_ttest("total_correlational_harsh", clean, c(-Inf, 0))
)

# probability of superiority (effectsize)
c_ps <- clean; c_ps$condition <- factor(c_ps$condition, levels = c("No Correction", "Correction"))
r_ps <- clean; r_ps$condition <- factor(r_ps$condition, levels = c("Correction", "No Correction"))
res$primary$causal_PS <- as.list(p_superiority(x = c_ps$total_causal_harsh, y = c_ps$condition,
                                               alternative = "two.sided"))
res$primary$correlational_PS <- as.list(p_superiority(x = r_ps$total_correlational_harsh, y = r_ps$condition,
                                                      alternative = "two.sided"))

# --------------------------------------------------------------------------- #
# 3. Original (Irving et al.) reproduction from Irving_data.csv
# --------------------------------------------------------------------------- #
irving <- read_csv(file.path(data_dir, "Irving_data.csv"), show_col_types = FALSE)
irving$Condition <- factor(irving$Condition, levels = c(0, 1))
irv <- list(
  causal_descriptives = irving %>% group_by(Condition) %>%
    summarise(n = n(), mean = round(mean(DV1_SUM), 3), sd = round(sd(DV1_SUM), 3), .groups = "drop"),
  correl_descriptives = irving %>% group_by(Condition) %>%
    summarise(n = n(), mean = round(mean(DV2_SUM), 3), sd = round(sd(DV2_SUM), 3), .groups = "drop")
)
irv$causal_bf <- run_ttest("DV1_SUM", irving %>% rename(condition = Condition), c(0, Inf), levels = c("0", "1"))
irv$correl_bf <- run_ttest("DV2_SUM", irving %>% rename(condition = Condition), c(-Inf, 0), levels = c("0", "1"))
irv$causal_PS <- as.list(p_superiority(x = irving$DV1_SUM, y = irving$Condition, alternative = "two.sided"))
# flip group order for correlational PS (correction should be higher)
irving2 <- irving; irving2$Condition <- factor(irving2$Condition, levels = c(1, 0))
irv$correl_PS <- as.list(p_superiority(x = irving2$DV2_SUM, y = irving2$Condition, alternative = "two.sided"))
res$irving <- irv

# --------------------------------------------------------------------------- #
# 4. Shipped brms logistic models (informed priors) - load and report
# --------------------------------------------------------------------------- #
suppressMessages(library(brms))
extract_logistic <- function(model_file, coefficient, labels = c("No Correction", "Correction")) {
  m <- readRDS(model_file)
  post <- describe_posterior(m, centrality = "mean")
  fx <- post[post$Parameter %in% c("b_Intercept", paste0("b_condition", coefficient)), ]
  # odds ratio from the condition coefficient (reciprocal when negative)
  b <- fx[fx$Parameter == paste0("b_condition", coefficient), ]
  or_lo <- exp(b$CI_high); or_hi <- exp(b$CI_low)   # reciprocal: 1/exp(b) bounds swap
  if (b$Mean < 0) {
    or_mean <- exp(-b$Mean); or_lo <- exp(-b$CI_high); or_hi <- exp(-b$CI_low)
  } else {
    or_mean <- exp(b$Mean); or_lo <- exp(b$CI_low); or_hi <- exp(b$CI_high)
  }
  # predicted probabilities per group
  est <- as.data.frame(emmeans(m, specs = "condition"))
  prob <- est %>% mutate(prob = plogis(emmean),
                         lo = plogis(lower.HPD), hi = plogis(upper.HPD))
  list(
    fixed = fx %>% select(Parameter, Mean, CI_low, CI_high) %>%
      mutate(across(c(Mean, CI_low, CI_high), ~ round(.x, 3))),
    OR = c(mean = round(or_mean, 2), lo = round(or_lo, 2), hi = round(or_hi, 2)),
    predicted_prob = prob %>% select(condition, prob, lo, hi) %>%
      mutate(across(c(prob, lo, hi), ~ round(.x, 3)))
  )
}
res$brms <- list(
  causal_informed = extract_logistic(file.path(models_dir, "Logistic_model2.rds"), "Correction"),
  correl_informed = extract_logistic(file.path(models_dir, "Logistic_model4.rds"), "Correction")
)

# --------------------------------------------------------------------------- #
# 5. Inter-rater agreement (as the manuscript code computes it)
# --------------------------------------------------------------------------- #
agreement <- read_csv(file.path(data_dir, "coding_agreement.csv"), show_col_types = FALSE) %>%
  filter(to_sample == "Sample me")
n_agree <- sum(agreement$James_agreement == agreement$Keyi_agreement)
kap <- cohen.kappa(x = cbind(agreement$James_agreement, agreement$Keyi_agreement))
res$coding_agreement <- list(
  n_sampled = nrow(agreement),
  n_agree = n_agree,
  pct = round(100 * n_agree / nrow(agreement), 1),
  cohen_kappa = round(kap$kappa, 3),
  note = "Kappa computed on the two 'agreement-with-final' indicator columns exactly as the manuscript code does (cohen.kappa(cbind(James_agreement, Keyi_agreement)))"
)

# --------------------------------------------------------------------------- #
# 6. Independent frequentist cross-checks (Welch t-test, Cohen's d)
# --------------------------------------------------------------------------- #
welch <- function(dv) {
  x <- clean[[dv]]; grp <- clean$condition
  t <- t.test(x ~ grp)
  d <- cohens_d(x ~ grp, pooled_sd = FALSE)
  c(t = round(unname(t$statistic), 3), df = round(unname(t$parameter), 2),
    p = round(t$p.value, 4), mean_diff = round(unname(diff(t$estimate)), 3),
    d_welch = round(unname(d$Cohens_d), 3))
}
res$frequentist_crosscheck <- list(causal_harsh = welch("total_causal_harsh"),
                                   correlational_harsh = welch("total_correlational_harsh"))

# --------------------------------------------------------------------------- #
writeLines(jsonlite::toJSON(res, pretty = TRUE, auto_unbox = TRUE), out)
cat("wrote", out, "\n")
cat("PRIMARY causal: BF =", res$primary$causal_harsh$BF10,
    " delta =", res$primary$causal_harsh$delta_median,
    " HDI =", paste(res$primary$causal_harsh$delta_HDI, collapse = ","), "\n")
cat("PRIMARY correl: BF =", res$primary$correlational_harsh$BF10,
    " delta =", res$primary$correlational_harsh$delta_median,
    " HDI =", paste(res$primary$correlational_harsh$delta_HDI, collapse = ","), "\n")
cat("IRVING causal: BF =", res$irving$causal_bf$BF10,
    " delta =", res$irving$causal_bf$delta_median,
    " HDI =", paste(res$irving$causal_bf$delta_HDI, collapse = ","), "\n")
cat("IRVING correl: BF =", res$irving$correl_bf$BF10,
    " delta =", res$irving$correl_bf$delta_median,
    " HDI =", paste(res$irving$correl_bf$delta_HDI, collapse = ","), "\n")
cat("KAPPA:", res$coding_agreement$cohen_kappa, " agreement:",
    res$coding_agreement$n_agree, "/", res$coding_agreement$n_sampled, "\n")
cat("BRMS causal OR:", paste(res$brms$causal_informed$OR, collapse = "/"),
    " prob:", paste(res$brms$causal_informed$predicted_prob$prob, collapse = ","), "\n")
cat("BRMS correl OR:", paste(res$brms$correl_informed$OR, collapse = "/"),
    " prob:", paste(res$brms$correl_informed$predicted_prob$prob, collapse = ","), "\n")
