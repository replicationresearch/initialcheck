#!/usr/bin/env Rscript
# Reusable R verification script for R2 Submission 030 (Keintzel & Wiegand, Stage 1 Registered Report)
# Audits the authors' power_pilot.zip scripts (sim.R, error_handling.R, power_simulation.R, powerPlot.R),
# runs the authors' exact (50, 20) power pilot with set.seed(666), extends to (50, 50) and (30, 10),
# verifies the Cholesky parameterization, checks singularity/convergence under lme4, and compares
# simulated GAM power against exact analytical power for the no-RS minimal DGM.
#
# Usage:
#   Rscript verify_030_power.R <path/to/power_pilot_dir> [output_json_path]

args <- commandArgs(trailingOnly = TRUE)
if (length(args) < 1) {
  stop("Usage: Rscript verify_030_power.R <path/to/power_pilot_dir> [output_json_path]")
}
pilot_dir <- normalizePath(args[1], mustWork = TRUE)
out_json <- if (length(args) >= 2) args[2] else file.path(dirname(pilot_dir), "verification_results_r.json")

suppressPackageStartupMessages({
  library(lme4)
  library(mgcv)
})

# Locate functions/ inside pilot_dir (handles either power_pilot/ or power_pilot/power_pilot/)
fn_dir <- file.path(pilot_dir, "functions")
if (!dir.exists(fn_dir)) {
  fn_dir <- file.path(pilot_dir, "power_pilot", "functions")
}
if (!dir.exists(fn_dir)) {
  stop("Could not locate functions/ directory inside ", pilot_dir)
}

source(file.path(fn_dir, "error_handling.R"))
source(file.path(fn_dir, "sim.R"))

# 1. Analytical power for balanced crossed within-subject & within-item DGM with RS SD = 0
# Y_{c,s,i} = beta0 + S_{0,s} + I_{0,i} + beta1 * X_c + eps_{c,s,i}, X_c in {-0.5, +0.5}
# Because X_c is balanced within every (s, i) pair, S_0 and I_0 cancel in the slope estimator:
# Var(beta1_hat) = 2 * sigma^2 / (Ns * Ni), df_resid = 2*Ns*Ni - Ns - Ni (Satterthwaite/exact ANOVA df = Ns*Ni - 1 for paired diffs)
analytical_power <- function(Ns, Ni, beta1, sigma = 300, alpha = 0.05) {
  se <- sigma * sqrt(2 / (Ns * Ni))
  ncp <- abs(beta1) / se
  z_crit <- qnorm(1 - alpha / 2)
  pwr_z <- pnorm(ncp - z_crit) + pnorm(-ncp - z_crit)
  # Exact two-sided t-test on paired within-(s,i) differences (df = Ns*Ni - 1) and LMM residual df
  df_pair <- Ns * Ni - 1
  t_crit <- qt(1 - alpha / 2, df = df_pair)
  pwr_t <- pt(-t_crit, df = df_pair, ncp = ncp) + (1 - pt(t_crit, df = df_pair, ncp = ncp))
  list(se = se, z_ncp = ncp, power_wald_lrt = pwr_z, power_t_paired = pwr_t)
}

# 2. Check Cholesky parameterization against compare_theta_cholesky()
chol_check_rs40 <- compare_theta_cholesky(sig = 300, sigRSI = 100, sigRSS = 40, sigRII = 100, sigRIS = 40, rho = 0.6)
chol_max_diff <- max(abs(chol_check_rs40$in_sim - chol_check_rs40$chol_decomp))

# 3. Run authors' exact power_pilot grid search for a given (Ns, Ni, beta_min, beta_max, n_sim, seed)
run_grid <- function(Ns, Ni, beta_min, beta_max, n_sim = 1000L, seed = 666L, eval_betas = c(25)) {
  t0 <- proc.time()[["elapsed"]]
  dat <- mkdata(Ns, Ni)
  set.seed(seed)
  dat$y <- unlist(simdat(dat, c(2000, 0), sig = 300, sigRSI = 100, sigRSS = 0, sigRII = 100, sigRIS = 0, rho = 0.6))
  models <- fitModels(dat)
  beta_vec <- seq(beta_min, beta_max, length.out = n_sim)

  chi2_mat <- matrix(NA_real_, nrow = n_sim, ncol = 5)
  colnames(chi2_mat) <- c("m1", "m2", "m3", "m4", "m5")
  sing_mat <- matrix(FALSE, nrow = n_sim, ncol = 5)
  warn_mat <- matrix(FALSE, nrow = n_sim, ncol = 5)
  err_mat  <- matrix(FALSE, nrow = n_sim, ncol = 5)
  colnames(sing_mat) <- colnames(warn_mat) <- colnames(err_mat) <- colnames(chi2_mat)

  for (k in seq_len(n_sim)) {
    resp <- simdat(dat, c(2000, beta_vec[k]), sig = 300, sigRSI = 100, sigRSS = 0, sigRII = 100, sigRIS = 0, rho = 0.6)
    mods <- updateModels(models, resp)
    for (j in 1:5) {
      mj <- mods$mods[[j]]
      m0j <- mods$mods0[[j]]
      if (!is.null(mj$result) && !is.null(m0j$result)) {
        chi2_mat[k, j] <- deviance(m0j$result) - deviance(mj$result)
        sing_mat[k, j] <- isSingular(mj$result)
      }
      warn_mat[k, j] <- length(mj$warnings) > 0
      err_mat[k, j]  <- length(mj$errors) > 0
    }
  }

  pwr_mat <- chi2_mat > qchisq(0.95, 1)
  gam_m5 <- gam(pwr_mat[, 5] ~ s(beta_vec), family = binomial())
  gam_m1 <- gam(pwr_mat[, 1] ~ s(beta_vec), family = binomial())
  logistic <- function(x) exp(x) / (1 + exp(x))

  pred_m5 <- predict(gam_m5, newdata = data.frame(beta_vec = beta_vec), se.fit = TRUE)
  p5_vec <- logistic(pred_m5$fit)
  pred_m1 <- predict(gam_m1, newdata = data.frame(beta_vec = beta_vec), se.fit = TRUE)
  p1_vec <- logistic(pred_m1$fit)

  eval_out <- list()
  for (b in eval_betas) {
    if (b >= beta_min && b <= beta_max) {
      pm5 <- predict(gam_m5, newdata = data.frame(beta_vec = b), se.fit = TRUE)
      pm1 <- predict(gam_m1, newdata = data.frame(beta_vec = b), se.fit = TRUE)
      an <- analytical_power(Ns, Ni, b)
      eval_out[[as.character(b)]] <- list(
        beta = b,
        gam_m5_power = as.numeric(logistic(pm5$fit)),
        gam_m5_ci95 = as.numeric(c(logistic(pm5$fit - 1.96 * pm5$se.fit), logistic(pm5$fit + 1.96 * pm5$se.fit))),
        gam_m1_power = as.numeric(logistic(pm1$fit)),
        gam_m1_ci95 = as.numeric(c(logistic(pm1$fit - 1.96 * pm1$se.fit), logistic(pm1$fit + 1.96 * pm1$se.fit))),
        analytical_wald_lrt = an$power_wald_lrt,
        analytical_t_paired = an$power_t_paired,
        analytical_se = an$se
      )
    }
  }

  idx80_m5 <- which.min(abs(p5_vec - 0.80))
  beta80_m5 <- if (min(p5_vec) <= 0.80 && max(p5_vec) >= 0.80) beta_vec[idx80_m5] else NA_real_
  idx80_m1 <- which.min(abs(p1_vec - 0.80))
  beta80_m1 <- if (min(p1_vec) <= 0.80 && max(p1_vec) >= 0.80) beta_vec[idx80_m1] else NA_real_

  elapsed <- proc.time()[["elapsed"]] - t0
  list(
    Ns = Ns, Ni = Ni, n_sim = n_sim, seed = seed,
    beta_range = c(beta_min, beta_max),
    elapsed_sec = round(elapsed, 2),
    beta_for_80pct_m5 = beta80_m5,
    beta_for_80pct_m1 = beta80_m1,
    evaluations = eval_out,
    singular_rate = as.list(colMeans(sing_mat, na.rm = TRUE)),
    warning_rate  = as.list(colMeans(warn_mat, na.rm = TRUE)),
    error_rate    = as.list(colMeans(err_mat, na.rm = TRUE)),
    all5_no_warning_rate = mean(rowSums(warn_mat) == 0 & rowSums(err_mat) == 0)
  )
}

cat("Running authors' exact (50, 20) power pilot (n_sim=1000, seed=666)...\n")
res_50_20 <- run_grid(50, 20, 20, 50, n_sim = 1000L, seed = 666L, eval_betas = c(25, 37))
cat("Running (50, 50) power check (n_sim=400, seed=666)...\n")
res_50_50 <- run_grid(50, 50, 15, 35, n_sim = 400L, seed = 666L, eval_betas = c(25))
cat("Running (30, 10) power check (n_sim=600, seed=666)...\n")
res_30_10 <- run_grid(30, 10, 20, 80, n_sim = 600L, seed = 666L, eval_betas = c(25, 65))

# Analytical table for all 5 distinct Table 1 power cells
table1_cells <- list(
  list(scenario = "minimal/maximal - baseline Ns (50,20,25)", Ns = 50, Ni = 20, beta1 = 25, reported_power = 0.49),
  list(scenario = "minimal - larger beta1 (50,20,37)",        Ns = 50, Ni = 20, beta1 = 37, reported_power = 0.80),
  list(scenario = "minimal/maximal - larger Ns (50,50,25)",   Ns = 50, Ni = 50, beta1 = 25, reported_power = 0.86),
  list(scenario = "maximal - small Ns (30,10,25)",            Ns = 30, Ni = 10, beta1 = 25, reported_power = 0.17),
  list(scenario = "maximal - larger beta1 (30,10,65)",        Ns = 30, Ni = 10, beta1 = 65, reported_power = 0.80)
)
for (idx in seq_along(table1_cells)) {
  c0 <- table1_cells[[idx]]
  an <- analytical_power(c0$Ns, c0$Ni, c0$beta1)
  # Exact beta needed for 80% analytical power (Wald/LRT)
  beta_80_exact <- an$se * (qnorm(0.975) + qnorm(0.80))
  table1_cells[[idx]]$analytical_se <- an$se
  table1_cells[[idx]]$analytical_power_lrt <- an$power_wald_lrt
  table1_cells[[idx]]$analytical_power_t <- an$power_t_paired
  table1_cells[[idx]]$diff_reported_vs_exact <- c0$reported_power - an$power_wald_lrt
  table1_cells[[idx]]$exact_beta_for_80pct <- beta_80_exact
}

# Minimal JSON serializer (base R, zero extra package deps)
to_json <- function(x) {
  if (is.null(x)) return("null")
  if (is.logical(x) && length(x) == 1) return(if (is.na(x)) "null" else if (x) "true" else "false")
  if (is.numeric(x) && length(x) == 1) {
    if (is.na(x) || is.nan(x) || is.infinite(x)) return("null")
    return(sprintf("%.8g", x))
  }
  if (is.character(x) && length(x) == 1) {
    s <- gsub("\\\\", "\\\\\\\\", x)
    s <- gsub("\"", "\\\\\"", s)
    s <- gsub("\n", "\\\\n", s)
    return(paste0("\"", s, "\""))
  }
  if (is.list(x)) {
    nms <- names(x)
    if (!is.null(nms) && all(nzchar(nms))) {
      kv <- vapply(seq_along(x), function(i) paste0(to_json(nms[i]), ": ", to_json(x[[i]])), "")
      return(paste0("{", paste(kv, collapse = ", "), "}"))
    } else {
      vals <- vapply(x, to_json, "")
      return(paste0("[", paste(vals, collapse = ", "), "]"))
    }
  }
  if (length(x) > 1) {
    vals <- vapply(as.list(x), to_json, "")
    return(paste0("[", paste(vals, collapse = ", "), "]"))
  }
  "null"
}

payload <- list(
  r_version = R.version.string,
  lme4_version = as.character(packageVersion("lme4")),
  mgcv_version = as.character(packageVersion("mgcv")),
  cholesky_max_abs_diff = chol_max_diff,
  table1_analytical = table1_cells,
  grid_50_20_exact_authors = res_50_20,
  grid_50_50 = res_50_50,
  grid_30_10 = res_30_10
)

dir.create(dirname(out_json), recursive = TRUE, showWarnings = FALSE)
writeLines(to_json(payload), out_json, useBytes = TRUE)
cat("Wrote R verification JSON:", out_json, "\n")
cat("Summary (50,20) exact authors' pilot:\n")
cat(sprintf("  beta=25: GAM m5=%.4f (95%% CI [%.4f, %.4f]), m1=%.4f, analytical=%.4f\n",
            res_50_20$evaluations[["25"]]$gam_m5_power,
            res_50_20$evaluations[["25"]]$gam_m5_ci95[1],
            res_50_20$evaluations[["25"]]$gam_m5_ci95[2],
            res_50_20$evaluations[["25"]]$gam_m1_power,
            res_50_20$evaluations[["25"]]$analytical_wald_lrt))
cat(sprintf("  beta=37: GAM m5=%.4f, analytical=%.4f; beta_for_80pct_m5=%.2f\n",
            res_50_20$evaluations[["37"]]$gam_m5_power,
            res_50_20$evaluations[["37"]]$analytical_wald_lrt,
            res_50_20$beta_for_80pct_m5))
cat(sprintf("  m1 singular rate=%.3f, warning rate=%.3f; all5_no_warning_rate=%.3f\n",
            res_50_20$singular_rate$m1, res_50_20$warning_rate$m1, res_50_20$all5_no_warning_rate))
