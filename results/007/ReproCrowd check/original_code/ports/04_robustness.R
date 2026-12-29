# Translation of inputs/007/01_code/04_robustness.do (Stata 18) into R.
# Stata is not available on this computer. Working directory: staged author root (inputs/007):
# "$data" = 00_data, "$tables" = 03_tables.
#
# Differences between Stata and this translation:
# - OLS computed directly; collinear columns omitted as `regress` does.
# - regress vce(robust) = HC1 (df = N-K); regress cluster(ID) = CR1, G/(G-1)*(N-1)/(N-K), df = G-1.
# - logit (lines 373-386): ML fit with glm(binomial); vce(robust) = sandwich with N/(N-1),
#   cluster(ID) = cluster sandwich with G/(G-1) only (Stata's ML small-sample factors); z tests.
# - mixed ... || ID: (lines 403-405): Stata's default estimator is ML, so lme4::lmer(REML = FALSE);
#   z tests on the fixed effects as Stata reports them.
# - `margins, by(x) atmeans`: covariate means within each by-group (delta method, t(df_r)).
# - `etable ... export(.docx)` replaced by CSV coefficient tables (03_tables/TableS11-S19.csv).
# - `merge 1:m ID using validation_fs, keepusing(invitation_dich vignette_nr)` (line 307): FE rows
#   repeated for each matching FS vignette; unmatched rows have missing invitation_dich and are removed
#   by `keep if invitation_dich!=.`, as in Stata.
# - Value labels are dropped; stored codes are used.

suppressPackageStartupMessages(library(haven))
data_dir <- "00_data"; tables <- "03_tables"
dir.create(tables, showWarnings = FALSE, recursive = TRUE)

rd <- function(path) as.data.frame(haven::zap_labels(haven::read_dta(path)))
fac <- function(x, base = NULL) {
  lv <- sort(unique(x[!is.na(x)])); if (!is.null(base)) lv <- c(base, setdiff(lv, base)); factor(x, levels = lv)
}
fit_reg <- function(formula, data, vce = c("robust", "cluster"), cluster_var = "ID") {
  vce <- match.arg(vce); vars <- all.vars(formula); if (vce == "cluster") vars <- union(vars, cluster_var)
  d <- data[stats::complete.cases(data[, vars, drop = FALSE]), , drop = FALSE]
  mf <- model.frame(formula, d, na.action = na.fail, drop.unused.levels = FALSE)
  y <- as.numeric(model.response(mf)); Xfull <- model.matrix(formula, mf)
  q <- qr(Xfull, tol = 1e-7); keep <- colnames(Xfull)[sort(q$pivot[seq_len(q$rank)])]
  X <- Xfull[, keep, drop = FALSE]; N <- nrow(X); K <- ncol(X)
  XtXi <- solve(crossprod(X)); b <- drop(XtXi %*% crossprod(X, y)); names(b) <- keep
  e <- drop(y - X %*% b)
  if (vce == "robust") { V <- XtXi %*% crossprod(X * e) %*% XtXi * N / (N - K); df <- N - K; G <- NA }
  else { S <- rowsum(X * e, d[[cluster_var]]); G <- nrow(S)
         V <- XtXi %*% crossprod(S) %*% XtXi * (G / (G - 1)) * ((N - 1) / (N - K)); df <- G - 1 }
  dimnames(V) <- list(keep, keep)
  r2 <- 1 - sum(e^2) / sum((y - mean(y))^2)
  list(b = b, V = V, df = df, N = N, K = K, G = G, r2 = r2, data = d, keep = keep, formula = formula, dist = "t")
}
fit_logit <- function(formula, data, vce = c("robust", "cluster"), cluster_var = "ID") {
  vce <- match.arg(vce); vars <- all.vars(formula); if (vce == "cluster") vars <- union(vars, cluster_var)
  d <- data[stats::complete.cases(data[, vars, drop = FALSE]), , drop = FALSE]
  g <- glm(formula, family = binomial(), data = d, control = glm.control(epsilon = 1e-12, maxit = 100))
  keep <- names(coef(g))[!is.na(coef(g))]
  X <- model.matrix(g)[, keep, drop = FALSE]; b <- coef(g)[keep]; N <- nrow(X)
  Binv <- summary(g)$cov.unscaled
  s <- X * (g$y - fitted(g))
  if (vce == "robust") { M <- crossprod(s) * N / (N - 1); G <- NA }
  else { S <- rowsum(s, d[[cluster_var]]); G <- nrow(S); M <- crossprod(S) * G / (G - 1) }
  V <- Binv %*% M %*% Binv; dimnames(V) <- list(keep, keep)
  list(b = b, V = V, df = Inf, N = N, G = G, r2 = NA, dist = "z")
}
xrow <- function(fit, nd) {
  tt <- delete.response(terms(fit$formula))
  model.matrix(tt, model.frame(tt, nd, na.action = na.pass))[, fit$keep, drop = FALSE]
}
lin <- function(fit, L) { L <- as.numeric(L); est <- sum(L * fit$b); se <- sqrt(drop(t(L) %*% fit$V %*% L))
  c(estimate = est, se = se, p = 2 * pt(-abs(est / se), fit$df)) }
coef_tab <- function(fit, model) {
  se <- sqrt(diag(fit$V)); t <- fit$b / se
  data.frame(model = model, term = names(fit$b), estimate = fit$b, se = se, stat = t,
             p = 2 * pt(-abs(t), fit$df), N = fit$N, row.names = NULL)
}
margins_by <- function(fit, byvar) {
  out <- NULL
  for (lv in levels(fit$data[[byvar]])) {
    nd <- fit$data[as.character(fit$data[[byvar]]) == lv, , drop = FALSE]; if (nrow(nd) == 0) next
    r <- lin(fit, colMeans(xrow(fit, nd)))
    out <- rbind(out, data.frame(level = lv, margin = r[["estimate"]], se = r[["se"]], p = r[["p"]]))
  }
  out
}
show <- function(title, x) { cat("\n", title, "\n", sep = ""); print(x, row.names = FALSE, digits = 6) }
save_tab <- function(name, ...) { tb <- rbind(...); write.csv(tb, file.path(tables, paste0(name, ".csv")), row.names = FALSE); show(name, tb) }
prep_fe <- function(d) {
  d$drop <- fac(d$fe_applicant_dropout); d$fem <- fac(d$fe_applicant_female); d$mig <- fac(d$fe_applicant_migration)
  d$field <- fac(d$occupational_field); d$wave_f <- fac(d$wave); d
}
prep_fs <- function(d) {
  d$edu <- fac(d$fs_applicant_education, 2); d$fem <- fac(d$fs_applicant_female)
  d$ach <- fac(d$fs_achievement, 2); d$ses <- fac(d$fs_ses, 2); d$field <- fac(d$occupational_field, 1)
  d$mig <- fac(d$fs_applicant_migration); d$wave_f <- fac(d$wave); d
}

fe_raw <- rd(file.path(data_dir, "validation_fe.dta"))
fs_raw <- rd(file.path(data_dir, "validation_fs.dta"))
fe <- prep_fe(fe_raw); fs <- prep_fs(fs_raw)
rhs_fs <- "edu + fem + ach + ses + field + mig + wave_f"
f_fe  <- callback_strict ~ drop + fem + mig + field + wave_f
f_fsd <- as.formula(paste("invitation_dich ~", rhs_fs))

# ---- RC1 (lines 34-75): first vignette only, DV invperc ------------------------------------------
main_fs_perc <- fit_reg(as.formula(paste("invperc ~", rhs_fs)), fs, "cluster")
show("main_fs_perc margins by migration", margins_by(main_fs_perc, "mig"))
firstvig_fs <- fit_reg(as.formula(paste("invperc ~", rhs_fs)), prep_fs(fs_raw[!is.na(fs_raw$vignette_nr) & fs_raw$vignette_nr == 1, ]), "cluster")
show("firstvig_fs margins by migration", margins_by(firstvig_fs, "mig"))
save_tab("TableS11", coef_tab(main_fs_perc, "main_fs_perc"), coef_tab(firstvig_fs, "firstvig_fs"))

# ---- RC2 (lines 85-113): respondents who decide on their own ------------------------------------
main_fe <- fit_reg(f_fe, fe, "robust")
recr <- fit_reg(f_fsd, prep_fs(fs_raw[!is.na(fs_raw$recruiter_responsible) & fs_raw$recruiter_responsible == 1, ]), "cluster")
save_tab("TableS12", coef_tab(main_fe, "main_fe"), coef_tab(recr, "recruiter_respo_fs"))

# ---- RC3 (lines 119-154): applicants found realistic (type_applicants 3 or 4) -------------------
typ <- fit_reg(f_fsd, prep_fs(fs_raw[!is.na(fs_raw$type_applicants) & fs_raw$type_applicants %in% c(3, 4), ]), "cluster")
save_tab("TableS13", coef_tab(main_fe, "main_fe"), coef_tab(typ, "type_applicants_fs"))

# ---- RC4 (lines 163-207): intermediate SES and achievement only ---------------------------------
main_fs <- fit_reg(f_fsd, fs, "cluster")
show("main_fs margins by migration", margins_by(main_fs, "mig"))
sesach <- fit_reg(invitation_dich ~ edu + fem + field + mig + wave_f,
                  prep_fs(fs_raw[!is.na(fs_raw$fs_ses) & fs_raw$fs_ses == 2 & !is.na(fs_raw$fs_achievement) & fs_raw$fs_achievement == 2, ]), "cluster")
show("sesachieve_fs margins by migration", margins_by(sesach, "mig"))
save_tab("TableS14", coef_tab(main_fs, "main_fs"), coef_tab(sesach, "sesachieve_fs"))

# ---- RC5 (lines 218-292): other codings of the DVs ----------------------------------------------
fe_loose  <- fit_reg(callback_loose ~ drop + fem + mig + field + wave_f, fe, "robust")
fe_notest <- fit_reg(callback_notest ~ drop + fem + mig + field + wave_f, fe, "robust")
save_tab("TableS15", coef_tab(main_fe, "main_fe_strict"), coef_tab(fe_loose, "main_fe_loose"), coef_tab(fe_notest, "main_fe_notest"))
fs$invperc_cut <- ifelse(!is.na(fs$invperc) & fs$invperc == 100, 1, ifelse(!is.na(fs$invperc) & fs$invperc < 100, 0, NA))
fs_cut <- fit_reg(as.formula(paste("invperc_cut ~", rhs_fs)), fs, "cluster")
save_tab("TableS16", coef_tab(main_fs, "main_fs_dich"), coef_tab(main_fs_perc, "main_fs_perc"), coef_tab(fs_cut, "main_fs_dich_cut"))

# ---- RC6 (lines 303-355): FE restricted to FS respondents (merge 1:m, first vignette) ----------
mg <- merge(fe_raw, fs_raw[, c("ID", "invitation_dich", "vignette_nr")], by = "ID", all = TRUE)
mg <- mg[!is.na(mg$invitation_dich), ]
mg <- mg[!is.na(mg$vignette_nr) & mg$vignette_nr == 1, ]
fe_rc6 <- fit_reg(f_fe, prep_fe(mg), "robust")
show("RC6 FE margins by migration", margins_by(fe_rc6, "mig"))
save_tab("TableS17", coef_tab(fe_rc6, "main_fe"), coef_tab(main_fs, "main_fs"))

# ---- RC7 logit (lines 367-393) -------------------------------------------------------------------
fe_logit <- fit_logit(f_fe, fe, "robust")
fs_logit <- fit_logit(f_fsd, fs, "cluster")
save_tab("TableS18", coef_tab(fe_logit, "main_fe_logit"), coef_tab(fs_logit, "main_fs_logit"))

# ---- RC7 random effects (lines 399-417): mixed ... || ID: (ML) -----------------------------------
if (!requireNamespace("lme4", quietly = TRUE)) stop("Package lme4 is required for the mixed model (Table S19).")
fsm <- fs[stats::complete.cases(fs[, c("invitation_dich", all.vars(f_fsd), "ID")]), ]
mm <- lme4::lmer(as.formula(paste("invitation_dich ~", rhs_fs, "+ (1 | ID)")), data = fsm, REML = FALSE)
fx <- lme4::fixef(mm); vx <- as.matrix(vcov(mm))
mixed_tab <- data.frame(model = "main_fs_mixed", term = names(fx), estimate = fx, se = sqrt(diag(vx)),
                        stat = fx / sqrt(diag(vx)), p = 2 * pnorm(-abs(fx / sqrt(diag(vx)))), N = nrow(fsm), row.names = NULL)
vc <- as.data.frame(lme4::VarCorr(mm))
show("mixed variance components (sd)", vc)
save_tab("TableS19", coef_tab(main_fs, "main_fs"), mixed_tab)
