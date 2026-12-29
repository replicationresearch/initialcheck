# Translation of inputs/007/01_code/reanalysis.do (Stata 17) into R.
# Stata is not available on this computer. The working directory is the staged author root
# (inputs/007), so "$data" = 00_data, "$posted" = 02_posted, "$tables" = 03_tables,
# "$figures" = 04_figures, "$logs" = 05_logs (original lines 33-41 use workingDir "..", i.e. the
# do-file was run from 01_code).
#
# General differences between Stata and this translation:
# - OLS is computed directly (QR / normal equations). Collinear columns are omitted as Stata's
#   `regress` omits them: the LINPACK QR with limited pivoting moves a linearly dependent column
#   behind the columns it depends on, so the later term is dropped (e.g. 1.applicant_education#1.experiment,
#   because education level 1 only occurs in the FS).
# - vce(robust)  = HC1: (X'X)^-1 X'diag(e^2)X (X'X)^-1 * N/(N-K); tests use t/F with df = N-K.
# - cluster(ID)  = Stata CR1: (X'X)^-1 (sum_g X_g'e_g e_g'X_g) (X'X)^-1 * G/(G-1) * (N-1)/(N-K);
#   tests use t/F with df = G-1 (e(df_r) of regress with clusters).
# - `margins ..., post` after regress keeps e(df_r); `test`/`lincom` on posted margins therefore use
#   F(1, df_r) / t(df_r), as here. (If the Stata margins used the normal distribution instead, the
#   p-values would differ only in later decimals because df_r is large.)
# - Factor coding follows Stata: i.x uses the lowest code as base, b2.x uses code 2 as base.
# - Rows with a missing value in any model variable are excluded (listwise, as regress does).
# - Value labels are dropped (zap_labels); calculations use the stored codes as Stata does.
# - Excel output (putexcel, Table1.xlsx) is written as CSV (03_tables/Table1.csv); the figures are
#   drawn with base R graphics as PNG instead of Stata's marginsplot JPG.
# - Additional CSV files with the displayed estimates are written for extraction; they contain
#   only values the do-file estimates, displays or stores.

suppressPackageStartupMessages(library(haven))

data_dir <- "00_data"; posted <- "02_posted"; tables <- "03_tables"; figures <- "04_figures"; logs <- "05_logs"
for (d in c(posted, tables, figures, logs)) dir.create(d, showWarnings = FALSE, recursive = TRUE)

rd <- function(path) {
  d <- as.data.frame(haven::zap_labels(haven::read_dta(path)))
  for (v in names(d)) { attr(d[[v]], "label") <- NULL; attr(d[[v]], "format.stata") <- NULL }
  d
}
fac <- function(x, base = NULL) {
  lv <- sort(unique(x[!is.na(x)]))
  if (!is.null(base)) lv <- c(base, setdiff(lv, base))
  factor(x, levels = lv)
}

# ---- OLS with Stata-type VCE -------------------------------------------------------------------
fit_reg <- function(formula, data, vce = c("robust", "cluster"), cluster_var = "ID") {
  vce <- match.arg(vce)
  vars <- all.vars(formula)
  if (vce == "cluster") vars <- union(vars, cluster_var)
  d <- data[stats::complete.cases(data[, vars, drop = FALSE]), , drop = FALSE]
  mf <- model.frame(formula, d, na.action = na.fail, drop.unused.levels = FALSE)
  y <- as.numeric(model.response(mf))
  Xfull <- model.matrix(formula, mf)
  q <- qr(Xfull, tol = 1e-7)
  keep <- colnames(Xfull)[sort(q$pivot[seq_len(q$rank)])]
  X <- Xfull[, keep, drop = FALSE]
  N <- nrow(X); K <- ncol(X)
  XtXi <- solve(crossprod(X))
  b <- drop(XtXi %*% crossprod(X, y)); names(b) <- keep
  e <- drop(y - X %*% b)
  if (vce == "robust") {
    V <- XtXi %*% crossprod(X * e) %*% XtXi * N / (N - K)
    df <- N - K; G <- NA
  } else {
    S <- rowsum(X * e, d[[cluster_var]])
    G <- nrow(S)
    V <- XtXi %*% crossprod(S) %*% XtXi * (G / (G - 1)) * ((N - 1) / (N - K))
    df <- G - 1
  }
  dimnames(V) <- list(keep, keep)
  r2  <- 1 - sum(e^2) / sum((y - mean(y))^2)
  r2a <- 1 - (1 - r2) * (N - 1) / (N - K)
  # Model F: Wald test that all non-constant coefficients are zero (F = W/q, df = (q, df_r))
  idx <- which(keep != "(Intercept)")
  ev <- eigen(V[idx, idx, drop = FALSE], symmetric = TRUE)
  pos <- ev$values > max(ev$values) * 1e-12
  W <- sum((drop(crossprod(ev$vectors[, pos, drop = FALSE], b[idx])))^2 / ev$values[pos])
  qm <- sum(pos)
  Fm <- W / qm
  list(b = b, V = V, df = df, N = N, K = K, G = G, r2 = r2, r2a = r2a, F = Fm, df_m = qm,
       pF = pf(Fm, qm, df, lower.tail = FALSE), data = d, keep = keep, formula = formula)
}
# model-matrix rows (restricted to the estimated columns) for new data
xrow <- function(fit, nd) {
  tt <- delete.response(terms(fit$formula))
  X <- model.matrix(tt, model.frame(tt, nd, na.action = na.pass))
  X[, fit$keep, drop = FALSE]
}
lin <- function(fit, L) {   # lincom / test of L'b = 0
  L <- as.numeric(L)
  est <- sum(L * fit$b); se <- sqrt(drop(t(L) %*% fit$V %*% L))
  tt <- est / se
  c(estimate = est, se = se, stat = tt^2, df = fit$df, p = 2 * pt(-abs(tt), fit$df))
}
coef_tab <- function(fit) {
  se <- sqrt(diag(fit$V)); t <- fit$b / se
  data.frame(term = names(fit$b), estimate = fit$b, se = se, t = t, df = fit$df,
             p = 2 * pt(-abs(t), fit$df), row.names = NULL)
}
setf <- function(nd, var, val) { nd[[var]] <- factor(rep(as.character(val), nrow(nd)), levels = levels(nd[[var]])); nd }
model_info <- list()
add_info <- function(name, fit) {
  model_info[[name]] <<- data.frame(label = name, N = fit$N, K = fit$K, clusters = fit$G, df_r = fit$df,
                                    F = fit$F, df_m = fit$df_m, p_F = fit$pF, r2 = fit$r2, r2_a = fit$r2a)
}
print_coefs <- function(title, fit) {
  cat("\n", title, "\n", sep = "")
  cat(sprintf("Number of obs = %d, clusters = %s, F(%d, %d) = %.4f, Prob > F = %.4g, R-squared = %.4f, Adj R-squared = %.4f\n",
              fit$N, ifelse(is.na(fit$G), "-", fit$G), fit$df_m, fit$df, fit$F, fit$pF, fit$r2, fit$r2a))
  print(coef_tab(fit), digits = 6, row.names = FALSE)
}

sink(file.path(logs, "replik.log"), split = TRUE)

# ================================================================================================
# Section 0 (original lines 49-87): pooled data set (only if it does not exist yet) and the
# list of employers who participated in both experiments
# ================================================================================================
pooled_path <- file.path(posted, "validation_significance_test.dta")
if (!file.exists(pooled_path)) {
  fe0 <- rd(file.path(data_dir, "validation_fe.dta"))
  fe0 <- fe0[, c("ID", "callback_strict", "fe_applicant_female", "fe_applicant_migration",
                 "fe_applicant_dropout", "occupational_field", "wave")]
  names(fe0)[2:4] <- c("invitation", "applicant_female", "applicant_migration")
  fe0$applicant_education <- ifelse(!is.na(fe0$fe_applicant_dropout) & fe0$fe_applicant_dropout == 0, 2,
                              ifelse(!is.na(fe0$fe_applicant_dropout) & fe0$fe_applicant_dropout == 1, 3,
                                     fe0$fe_applicant_dropout))
  fe0$experiment <- 0
  haven::write_dta(fe0, file.path(posted, "validation_fe_significance.dta"))
  fs0 <- rd(file.path(data_dir, "validation_fs.dta"))
  fs0 <- fs0[, c("ID", "vignette_nr", "fs_applicant_education", "fs_applicant_migration",
                 "fs_applicant_female", "fs_ses", "fs_achievement", "occupational_field",
                 "invitation_dich", "wave")]
  names(fs0)[names(fs0) == "fs_applicant_female"]    <- "applicant_female"
  names(fs0)[names(fs0) == "fs_applicant_migration"] <- "applicant_migration"
  names(fs0)[names(fs0) == "fs_applicant_education"] <- "applicant_education"
  names(fs0)[names(fs0) == "invitation_dich"]        <- "invitation"
  fs0$experiment <- 1
  allv <- union(names(fs0), names(fe0))
  for (v in setdiff(allv, names(fs0))) fs0[[v]] <- NA_real_
  for (v in setdiff(allv, names(fe0))) fe0[[v]] <- NA_real_
  p0 <- rbind(fs0[, allv], fe0[, allv]); p0 <- p0[order(p0$ID, p0$experiment), ]
  haven::write_dta(p0, pooled_path)
}

fe_raw <- rd(file.path(data_dir, "validation_fe.dta"))
fs_raw <- rd(file.path(data_dir, "validation_fs.dta"))

# use validation_fs, keep ID, duplicates drop, gen similar = 1, count
similar_ids <- unique(fs_raw$ID)
n_similar <- length(similar_ids)
cat(sprintf("\nEmployers who participated in both experiments (count after duplicates drop): %d\n", n_similar))

# ================================================================================================
# Section 1 (original lines 100-219): restricted-sample test of the FE-FS difference
# ================================================================================================
fe <- fe_raw
fe$similar <- as.integer(fe$ID %in% similar_ids)    # merge 1:1 ID, keep(master match); replace similar=0 if mi()
fe$drop  <- fac(fe$fe_applicant_dropout); fe$fem <- fac(fe$fe_applicant_female)
fe$mig   <- fac(fe$fe_applicant_migration); fe$field <- fac(fe$occupational_field); fe$wave_f <- fac(fe$wave)
f_fe <- callback_strict ~ drop + fem + mig + field + wave_f

# FE, full sample (lines 105-107), vce(robust)
fit_fe_full <- fit_reg(f_fe, fe, "robust")
print_coefs("FE, full sample: regress callback_strict i.fe_applicant_dropout i.fe_applicant_female i.fe_applicant_migration i.occupational_field i.wave, vce(robust)", fit_fe_full)
add_info("fe_full", fit_fe_full)
# FE restricted to employers in the FS (lines 110-113)
fit_fe_restr <- fit_reg(f_fe, fe[fe$similar == 1, ], "robust")
print_coefs("FE, restricted sample (similar==1)", fit_fe_restr)
add_info("fe_restricted", fit_fe_restr)

# FS (lines 116-120), cluster(ID)
fs <- fs_raw
fs$edu <- fac(fs$fs_applicant_education, 2); fs$fem <- fac(fs$fs_applicant_female)
fs$ach <- fac(fs$fs_achievement, 2); fs$ses <- fac(fs$fs_ses, 2); fs$field <- fac(fs$occupational_field, 1)
fs$mig <- fac(fs$fs_applicant_migration); fs$wave_f <- fac(fs$wave)
fit_fs <- fit_reg(invitation_dich ~ edu + fem + ach + ses + field + mig + wave_f, fs, "cluster")
print_coefs("FS: regress invitation_dich b2.fs_applicant_education i.fs_applicant_female b2.fs_achievement b2.fs_ses b1.occupational_field i.fs_applicant_migration i.wave, cluster(ID)", fit_fs)
add_info("fs", fit_fs)

ct_fe_full <- coef_tab(fit_fe_full); ct_fe_restr <- coef_tab(fit_fe_restr); ct_fs <- coef_tab(fit_fs)
write.csv(ct_fe_full,  file.path(tables, "coef_fe_full.csv"), row.names = FALSE)
write.csv(ct_fe_restr, file.path(tables, "coef_fe_restricted.csv"), row.names = FALSE)
write.csv(ct_fs,       file.path(tables, "coef_fs.csv"), row.names = FALSE)

fe_full  <- fit_fe_full$b["drop1"]; fe_restr <- fit_fe_restr$b["drop1"]; fs_all <- fit_fs$b["edu3"]
cat(sprintf("\nPublished drop-out estimates:\n  FE full sample:       %6.3f\n  FE restricted sample: %6.3f\n  FS:                   %6.3f\n",
            fe_full, fe_restr, fs_all))

res <- list()
addres <- function(name, v) res[[name]] <<- data.frame(label = name, estimate = v[["estimate"]], se = v[["se"]],
                                                       stat = v[["stat"]], df = v[["df"]], p = v[["p"]])
cf <- function(fit, term) {
  stopifnot(term %in% names(fit$b))
  L <- setNames(rep(0, length(fit$b)), names(fit$b)); L[term] <- 1; lin(fit, L)
}
stopifnot("edu3" %in% names(fit_fs$b), "drop1" %in% names(fit_fe_full$b))
addres("fe_full_dropout",  cf(fit_fe_full, "drop1"))
addres("fe_full_turkish",  cf(fit_fe_full, "mig1"))
addres("fe_restr_dropout", cf(fit_fe_restr, "drop1"))
addres("fs_dropout",       cf(fit_fs, "edu3"))

# Pooled test (lines 138-192)
pool <- rd(pooled_path)
pool$similar <- as.integer(pool$ID %in% similar_ids)
pool$ses_fs <- ifelse(pool$experiment == 1, pool$fs_ses, 2)        # cond(experiment==1, fs_ses, 2)
pool$ach_fs <- ifelse(pool$experiment == 1, pool$fs_achievement, 2)
mk_pool <- function(p) {
  p$edu <- fac(p$applicant_education, 2); p$exp <- fac(p$experiment)
  p$mig <- fac(p$applicant_migration); p$fem <- fac(p$applicant_female)
  p$field <- fac(p$occupational_field); p$wave_f <- fac(p$wave)
  p$ses <- fac(p$ses_fs, 2); p$ach <- fac(p$ach_fs, 2)
  p
}
f_pool <- invitation ~ edu * exp + mig * exp + fem * exp + field * exp + wave_f * exp + ses + ach

# (a) restricted sample
fit_restr <- fit_reg(f_pool, mk_pool(pool[pool$similar == 1, ]), "cluster")
print_coefs("Pooled model, restricted sample (similar==1), cluster(ID)", fit_restr)
add_info("pooled_restricted", fit_restr)
stopifnot(all(c("edu3", "edu3:exp1") %in% names(fit_restr$b)))
L_fe <- setNames(rep(0, length(fit_restr$b)), names(fit_restr$b)); L_fe["edu3"] <- 1
L_fs <- L_fe; L_fs["edu3:exp1"] <- 1
L_d  <- L_fs - L_fe
addres("restr_FE_dropout", lin(fit_restr, L_fe))
addres("restr_FS_dropout", lin(fit_restr, L_fs))
addres("restr_diff_FS_minus_FE", lin(fit_restr, L_d))
r_restr <- lin(fit_restr, L_d)
cat("\nlincom FE (restricted):\n"); print(lin(fit_restr, L_fe))
cat("lincom FS (restricted):\n"); print(lin(fit_restr, L_fs))
cat("lincom FS-FE (restricted) / test = 0:\n"); print(r_restr)

# (b) full sample
fit_full <- fit_reg(f_pool, mk_pool(pool), "cluster")
print_coefs("Pooled model, full sample, cluster(ID)", fit_full)
add_info("pooled_full", fit_full)
stopifnot("edu3:exp1" %in% names(fit_full$b))
L_d_full <- setNames(rep(0, length(fit_full$b)), names(fit_full$b)); L_d_full["edu3:exp1"] <- 1
r_full <- lin(fit_full, L_d_full)
addres("full_diff_FS_minus_FE", r_full)
cat("lincom FS-FE (full) / test = 0:\n"); print(r_full)

reduction <- (abs(r_full[["estimate"]]) - abs(r_restr[["estimate"]])) / abs(r_full[["estimate"]])
res[["reduction_pct"]] <- data.frame(label = "reduction_pct", estimate = 100 * reduction, se = NA, stat = NA, df = NA, p = NA)
cat(sprintf("\nRestricted-sample test:\n  FE-FS discrepancy, full sample:       %6.3f  (Wald test: F(1, %d) = %5.2f, p = %5.3f)\n  FE-FS discrepancy, restricted sample: %6.3f  (Wald test: F(1, %d) = %5.2f, p = %5.3f)\n  Reduction of the discrepancy: %6.1f%%\n",
            abs(r_full[["estimate"]]), r_full[["df"]], r_full[["stat"]], r_full[["p"]],
            abs(r_restr[["estimate"]]), r_restr[["df"]], r_restr[["stat"]], r_restr[["p"]], 100 * reduction))

# Sensitivity check (lines 211-219): without the FS-only covariates
f_pool_s <- invitation ~ edu * exp + mig * exp + fem * exp + field * exp + wave_f * exp
fit_sens <- fit_reg(f_pool_s, mk_pool(pool[pool$similar == 1, ]), "cluster")
add_info("pooled_restricted_sensitivity", fit_sens)
stopifnot("edu3:exp1" %in% names(fit_sens$b))
L_s <- setNames(rep(0, length(fit_sens$b)), names(fit_sens$b)); L_s["edu3:exp1"] <- 1
addres("sens_restr_diff_FS_minus_FE", lin(fit_sens, L_s))
cat("Sensitivity check, lincom/test FS-FE:\n"); print(lin(fit_sens, L_s))

# ================================================================================================
# Section 2 (original lines 226-300): Table 1 and footnote 3
# ================================================================================================
fe2 <- fe_raw
fe2$applicant_dropout <- ifelse(fe2$fe_applicant_dropout == 0, 2, ifelse(fe2$fe_applicant_dropout == 1, 3, fe2$fe_applicant_dropout))
fe2$similar <- as.integer(fe2$ID %in% similar_ids)
cat("\ntab similar:\n"); print(table(fe2$similar))
fe2$drop <- fac(fe2$applicant_dropout); fe2$sim <- fac(fe2$similar)
fe2$fem <- fac(fe2$fe_applicant_female); fe2$mig <- fac(fe2$fe_applicant_migration)
fe2$field <- fac(fe2$occupational_field); fe2$wave_f <- fac(fe2$wave)

# margins, by(g) at(similar=(0 1)) atmeans: the covariates are fixed at their means. With by()/over()
# Stata computes these means within each by-group of the estimation sample; the gradient vector is
# therefore the column mean of the model matrix over the by-group's observations, with `similar`
# set to the at() value (interaction columns rebuilt accordingly).
grad_at <- function(fit, byvar, level, simval) {
  nd <- fit$data[as.character(fit$data[[byvar]]) == as.character(level), , drop = FALSE]
  nd <- setf(nd, "sim", simval)
  colMeans(xrow(fit, nd))
}
T1 <- matrix(NA_real_, 4, 7, dimnames = list(c("Abitur_only", "Abitur_college", "German_name", "Turkish_name"),
                                             c("PP_o", "SE_o", "PP_b", "SE_b", "Delta_o_b", "Wald", "p")))
fill_rows <- function(fit, byvar, levels, rows) {
  g <- list()
  for (i in seq_along(levels)) {
    g0 <- grad_at(fit, byvar, levels[i], 0); g1 <- grad_at(fit, byvar, levels[i], 1)
    a <- lin(fit, g0); bb <- lin(fit, g1); d <- lin(fit, g0 - g1)
    T1[rows[i], ] <<- c(a[["estimate"]], a[["se"]], bb[["estimate"]], bb[["se"]], d[["estimate"]], d[["stat"]], d[["p"]])
    g[[as.character(levels[i])]] <- list(o = g0, b = g1)
  }
  g
}
fit_t1a <- fit_reg(callback_strict ~ drop * sim + fem + mig + field + wave_f, fe2, "robust")
print_coefs("Table 1 education model: regress callback_strict i.applicant_dropout##i.similar ..., vce(robust)", fit_t1a)
add_info("table1_education", fit_t1a)
ga <- fill_rows(fit_t1a, "drop", c(2, 3), c("Abitur_only", "Abitur_college"))
fn3 <- list()
addfn <- function(name, v) fn3[[name]] <<- data.frame(label = name, estimate = v[["estimate"]], se = v[["se"]], stat = v[["stat"]], df = v[["df"]], p = v[["p"]])
addfn("edu_contrast_o",  lin(fit_t1a, ga[["3"]]$o - ga[["2"]]$o))
addfn("edu_contrast_b",  lin(fit_t1a, ga[["3"]]$b - ga[["2"]]$b))
addfn("edu_contrast_b_minus_o", lin(fit_t1a, (ga[["3"]]$b - ga[["2"]]$b) - (ga[["3"]]$o - ga[["2"]]$o)))

fit_t1b <- fit_reg(callback_strict ~ drop + fem + mig * sim + field + wave_f, fe2, "robust")
print_coefs("Table 1 ethnicity model: regress callback_strict ... i.fe_applicant_migration##i.similar ..., vce(robust)", fit_t1b)
add_info("table1_ethnicity", fit_t1b)
gb <- fill_rows(fit_t1b, "mig", c(0, 1), c("German_name", "Turkish_name"))
addfn("eth_contrast_o",  lin(fit_t1b, gb[["1"]]$o - gb[["0"]]$o))
addfn("eth_contrast_b",  lin(fit_t1b, gb[["1"]]$b - gb[["0"]]$b))
addfn("eth_contrast_b_minus_o", lin(fit_t1b, (gb[["1"]]$b - gb[["0"]]$b) - (gb[["1"]]$o - gb[["0"]]$o)))

cat("\nTable 1. Estimated invitation probabilities in the FE depending on the selected sample\n(o) = employers who participated only in the FE, (b) = employers who participated in both experiments\n")
print(round(T1, 3))
cat("\nFootnote 3 contrasts:\n"); print(do.call(rbind, fn3), row.names = FALSE)
write.csv(data.frame(label = rownames(T1), T1, row.names = NULL), file.path(tables, "Table1.csv"), row.names = FALSE)
write.csv(do.call(rbind, fn3), file.path(tables, "footnote3.csv"), row.names = FALSE)

# ================================================================================================
# Section 3 (original lines 306-388): effect heterogeneity by occupational field (Figures 1 and 2)
# ================================================================================================
fields <- c("1" = "Electronics", "2" = "Laboratory", "3" = "Administration", "4" = "Media")
pool_all <- mk_pool(pool)

# margins, dydx(focal) by(experiment) at(occupational_field=(1(1)4)) atmeans post, then
# test FE == FS per field. The focal variable interacts only with occupational_field and
# experiment, so the marginal effect is a linear combination of coefficients that does not depend
# on the values at which the other covariates are held.
field_effects <- function(fit, focal, lv1, lv0) {
  base <- fit$data[1, , drop = FALSE]
  out <- NULL
  for (k in names(fields)) {
    Ls <- list()
    for (e in c("0", "1")) {
      nd <- setf(setf(base, "field", k), "exp", e)
      Ls[[e]] <- drop(xrow(fit, setf(nd, focal, lv1)) - xrow(fit, setf(nd, focal, lv0)))
    }
    a <- lin(fit, Ls[["0"]]); b <- lin(fit, Ls[["1"]]); w <- lin(fit, Ls[["0"]] - Ls[["1"]])
    tc <- qt(0.975, fit$df)
    out <- rbind(out, data.frame(label = fields[[k]],
      FE_est = a[["estimate"]], FE_se = a[["se"]], FE_p = a[["p"]], FE_ci_lo = a[["estimate"]] - tc * a[["se"]], FE_ci_hi = a[["estimate"]] + tc * a[["se"]],
      FS_est = b[["estimate"]], FS_se = b[["se"]], FS_p = b[["p"]], FS_ci_lo = b[["estimate"]] - tc * b[["se"]], FS_ci_hi = b[["estimate"]] + tc * b[["se"]],
      wald_F = w[["stat"]], wald_df_r = w[["df"]], wald_p = w[["p"]]))
  }
  out
}
plot_fx <- function(tab, file, xlab) {
  png(file, width = 2400, height = 1000, res = 200)
  op <- par(mfrow = c(1, 2), mar = c(5, 9, 3, 5))
  for (ex in c("FE", "FS")) {
    est <- tab[[paste0(ex, "_est")]]; lo <- tab[[paste0(ex, "_ci_lo")]]; hi <- tab[[paste0(ex, "_ci_hi")]]
    plot(est, 1:4, xlim = c(-0.45, 0.45), ylim = c(0.5, 4.5), pch = 19, yaxt = "n", xaxt = "n",
         xlab = "", ylab = "", main = ex)
    axis(1, at = c(-.3, -.1, .1, .3), labels = c("-30%", "-10%", "10%", "30%"))
    axis(2, at = 1:4, labels = tab$label, las = 1)
    abline(v = seq(-.3, .3, .2), col = "grey85"); abline(v = 0, lty = 2)
    arrows(lo, 1:4, hi, 1:4, angle = 90, code = 3, length = 0.04)
    points(est, 1:4, pch = 19)
    mtext(sprintf("p=%5.3f", tab$wald_p), side = 4, at = 1:4, las = 1, line = 0.3, cex = 0.8)
  }
  mtext(xlab, side = 1, outer = TRUE, line = -1, cex = 0.8)
  par(op); dev.off()
}

# Figure 1 - Drop-out (lines 314-349)
f_fig1 <- invitation ~ edu * field * exp + mig * exp + fem * exp + wave_f * exp
fit_fig1 <- fit_reg(f_fig1, pool_all, "cluster")
print_coefs("Figure 1 model: b2.applicant_education##i.occupational_field##i.experiment ..., cluster(ID)", fit_fig1)
add_info("figure1", fit_fig1)
cat(sprintf("\nModel fit, Figure 1 (footnote 5): F(%d, %d) = %4.2f, p = %6.4f, R2 = %5.3f, adjusted R2 = %5.3f, N = %d\n",
            fit_fig1$df_m, fit_fig1$df, fit_fig1$F, fit_fig1$pF, fit_fig1$r2, fit_fig1$r2a, fit_fig1$N))
fig1 <- field_effects(fit_fig1, "edu", "3", "2")
cat("\nFigure 1 effects (dydx 3.applicant_education):\n"); print(fig1, row.names = FALSE)
write.csv(fig1, file.path(tables, "figure1_effects.csv"), row.names = FALSE)
plot_fx(fig1, file.path(figures, "replik_education.png"),
        "Predicted difference in the invitation probability of applicants with 'Abitur + some college' against 'Abitur only'")

# Figure 2 - Migration background (lines 354-388)
f_fig2 <- invitation ~ edu * exp + mig * field * exp + fem * exp + wave_f * exp
fit_fig2 <- fit_reg(f_fig2, pool_all, "cluster")
print_coefs("Figure 2 model: i.applicant_migration##i.occupational_field##i.experiment ..., cluster(ID)", fit_fig2)
add_info("figure2", fit_fig2)
cat(sprintf("\nModel fit, Figure 2: F(%d, %d) = %4.2f, p = %6.4f, R2 = %5.3f, adjusted R2 = %5.3f, N = %d\n",
            fit_fig2$df_m, fit_fig2$df, fit_fig2$F, fit_fig2$pF, fit_fig2$r2, fit_fig2$r2a, fit_fig2$N))
fig2 <- field_effects(fit_fig2, "mig", "1", "0")
cat("\nFigure 2 effects (dydx applicant_migration):\n"); print(fig2, row.names = FALSE)
write.csv(fig2, file.path(tables, "figure2_effects.csv"), row.names = FALSE)
plot_fx(fig2, file.path(figures, "replik_migration.png"),
        "Predicted difference in the invitation probability of applicants with 'Turkish name' against 'German name'")

# ---- Collected results for extraction (not part of the original output) -----------------------
write.csv(do.call(rbind, res), file.path(tables, "section1_results.csv"), row.names = FALSE)
write.csv(do.call(rbind, model_info), file.path(tables, "model_info.csv"), row.names = FALSE)
counts <- data.frame(label = c("fe_rows", "fs_rows", "fs_nonmissing_invitation", "fs_employers",
                               "table1_n_p_below_05", "fig2_FE_n_negative", "fig2_FE_n_positive",
                               "fig2_wald_n_p_below_05"),
                     value = c(nrow(fe_raw), nrow(fs_raw), sum(!is.na(fs_raw$invitation_dich)), n_similar,
                               sum(T1[, "p"] < 0.05), sum(fig2$FE_est < 0), sum(fig2$FE_est > 0),
                               sum(fig2$wald_p < 0.05)))
write.csv(counts, file.path(tables, "counts.csv"), row.names = FALSE)
print(counts, row.names = FALSE)

sink()
