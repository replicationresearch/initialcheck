# Translation of inputs/007/01_code/03_models.do (Stata 18) into R.
# Stata is not available on this computer. Working directory: staged author root (inputs/007):
# "$data" = 00_data, "$posted" = 02_posted (written by the port of 01_dataprep_significance.do),
# "$tables" = 03_tables, "$figures" = 04_figures.
#
# Differences between Stata and this translation:
# - OLS computed directly; collinear columns omitted as `regress` does (LINPACK QR with limited pivoting).
# - vce(robust) = HC1, df = N-K; cluster(ID) = CR1 with G/(G-1)*(N-1)/(N-K), df = G-1.
# - `margins, by(x) atmeans`: covariates fixed at their means within each by-group of the estimation
#   sample (gradient = column means of the model matrix in that group); delta-method SEs; CIs use t(df_r).
#   `margins ..., at(a=.. b=..)` without atmeans (lines 692-694): listed covariates fixed, the others
#   averaged over the group's observations, which for a linear model equals evaluating at their means.
# - `egen pctile(), p()` uses Stata's default percentile definition = R quantile(type = 2).
# - `egen std()` = (x - mean)/sd with sd on n-1 over the non-missing observations in memory.
# - `etable ... export(.docx)` is replaced by CSV coefficient tables (03_tables/TableS*.csv);
#   `coefplot` figures are drawn with base R as PNG (same file names as the original).
# - Value labels are dropped; stored codes are used.

suppressPackageStartupMessages(library(haven))
data_dir <- "00_data"; posted <- "02_posted"; tables <- "03_tables"; figures <- "04_figures"
for (d in c(posted, tables, figures)) dir.create(d, showWarnings = FALSE, recursive = TRUE)

rd <- function(path) as.data.frame(haven::zap_labels(haven::read_dta(path)))
fac <- function(x, base = NULL) {
  lv <- sort(unique(x[!is.na(x)])); if (!is.null(base)) lv <- c(base, setdiff(lv, base)); factor(x, levels = lv)
}
fit_reg <- function(formula, data, vce = c("robust", "cluster"), cluster_var = "ID") {
  vce <- match.arg(vce); vars <- all.vars(formula); if (vce == "cluster") vars <- union(vars, cluster_var)
  d <- data[stats::complete.cases(data[, vars, drop = FALSE]), , drop = FALSE]
  for (v in names(d)) if (is.factor(d[[v]])) d[[v]] <- factor(as.character(d[[v]]), levels = levels(d[[v]]))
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
  list(b = b, V = V, df = df, N = N, K = K, G = G, r2 = r2, r2a = 1 - (1 - r2) * (N - 1) / (N - K),
       data = d, keep = keep, formula = formula)
}
xrow <- function(fit, nd) {
  tt <- delete.response(terms(fit$formula))
  model.matrix(tt, model.frame(tt, nd, na.action = na.pass))[, fit$keep, drop = FALSE]
}
lin <- function(fit, L) { L <- as.numeric(L); est <- sum(L * fit$b); se <- sqrt(drop(t(L) %*% fit$V %*% L))
  c(estimate = est, se = se, p = 2 * pt(-abs(est / se), fit$df)) }
setf <- function(nd, var, val) { nd[[var]] <- factor(rep(as.character(val), nrow(nd)), levels = levels(nd[[var]])); nd }
coef_tab <- function(fit, model) {
  se <- sqrt(diag(fit$V)); t <- fit$b / se
  data.frame(model = model, term = names(fit$b), estimate = fit$b, se = se, t = t,
             p = 2 * pt(-abs(t), fit$df), N = fit$N, r2 = fit$r2, row.names = NULL)
}
margins_by <- function(fit, byvar, setvals = list()) {
  out <- NULL
  for (lv in levels(fit$data[[byvar]])) {
    nd <- fit$data[as.character(fit$data[[byvar]]) == lv, , drop = FALSE]
    if (nrow(nd) == 0) next
    for (v in names(setvals)) nd <- setf(nd, v, setvals[[v]])
    r <- lin(fit, colMeans(xrow(fit, nd))); tc <- qt(0.975, fit$df)
    out <- rbind(out, data.frame(level = lv, margin = r[["estimate"]], se = r[["se"]], p = r[["p"]],
                                 ci_lo = r[["estimate"]] - tc * r[["se"]], ci_hi = r[["estimate"]] + tc * r[["se"]]))
  }
  out
}
show <- function(title, x) { cat("\n", title, "\n", sep = ""); print(x, row.names = FALSE, digits = 6) }
pct2 <- function(x, p) unname(quantile(x, p / 100, type = 2, na.rm = TRUE))
stdz <- function(x) (x - mean(x, na.rm = TRUE)) / sd(x, na.rm = TRUE)
terciles <- function(x) { p33 <- pct2(x, 33); p66 <- pct2(x, 66); cat("p33 =", p33, " p66 =", p66, "\n")
  ifelse(x <= p33, 1, ifelse(x > p33 & x <= p66, 2, ifelse(x > p66, 3, NA))) }

prep_fe <- function(d, recode_dropout = FALSE) {
  dd <- d$fe_applicant_dropout; if (recode_dropout) dd <- ifelse(dd == 0, 2, ifelse(dd == 1, 3, dd))
  d$drop <- fac(dd); d$fem <- fac(d$fe_applicant_female); d$mig <- fac(d$fe_applicant_migration)
  d$field <- fac(d$occupational_field); d$wave_f <- fac(d$wave); d
}
prep_fs <- function(d) {
  d$edu <- fac(d$fs_applicant_education, 2); d$fem <- fac(d$fs_applicant_female)
  d$ach <- fac(d$fs_achievement, 2); d$ses <- fac(d$fs_ses, 2); d$field <- fac(d$occupational_field, 1)
  d$mig <- fac(d$fs_applicant_migration); d$wave_f <- fac(d$wave); d
}
plot_margins <- function(mlist, labels, file, xlab, xticks) {
  png(file, width = 1600, height = 1100, res = 200); par(mar = c(5, 5, 2, 12), xpd = FALSE)
  cols <- c("darkorange3", "turquoise4"); xs <- seq_along(xticks)
  plot(NA, xlim = c(0.7, length(xticks) + 0.3), ylim = c(0.4, 0.7), xaxt = "n", xlab = xlab,
       ylab = "Predicted Probability of Invitation")
  axis(1, at = xs, labels = xticks)
  for (i in seq_along(mlist)) {
    m <- mlist[[i]]; x <- match(m$level, names(xticks))
    lines(x, m$margin, col = cols[i], lty = i); points(x, m$margin, col = cols[i], pch = 14 + i)
    arrows(x, m$ci_lo, x, m$ci_hi, angle = 90, code = 3, length = 0.04, col = cols[i])
  }
  par(xpd = TRUE); legend("right", inset = -0.45, legend = labels, col = cols, pch = 15:16, lty = 1:2, bty = "n")
  dev.off()
}
plot_coefs <- function(fits, terms, labels, file, ylab) {
  png(file, width = 1600, height = 1100, res = 200); par(mar = c(3, 5, 2, 2))
  est <- mapply(function(f, t) f$b[[t]], fits, terms); se <- mapply(function(f, t) sqrt(f$V[t, t]), fits, terms)
  tc <- mapply(function(f) qt(0.975, f$df), fits)
  x <- seq_along(fits)
  plot(x, est, ylim = range(c(est - tc * se, est + tc * se, 0)), xlim = c(0.5, length(fits) + 0.5),
       xaxt = "n", xlab = "", ylab = ylab, pch = c(15, 18, 17, 16), col = c("darkorange3", rep("turquoise4", 3)))
  arrows(x, est - tc * se, x, est + tc * se, angle = 90, code = 3, length = 0.04, col = c("darkorange3", rep("turquoise4", 3)))
  abline(h = 0); legend("bottom", legend = labels, pch = c(15, 18, 17, 16), col = c("darkorange3", rep("turquoise4", 3)), bty = "n", cex = 0.7, ncol = 2)
  dev.off()
}

fe_raw <- rd(file.path(data_dir, "validation_fe.dta"))
fs_raw <- rd(file.path(data_dir, "validation_fs.dta"))
f_fe_w   <- callback_strict ~ drop + fem + mig + field + wave_f
f_fs_w   <- invitation_dich ~ edu + fem + ach + ses + field + mig + wave_f

# ---- H1 ethnic background (lines 39-107) --------------------------------------------------------
main_fe <- fit_reg(f_fe_w, prep_fe(fe_raw), "robust")
m_fe_mig <- margins_by(main_fe, "mig"); show("main_fe margins by migration (atmeans)", m_fe_mig)
main_fs <- fit_reg(f_fs_w, prep_fs(fs_raw), "cluster")
m_fs_mig <- margins_by(main_fs, "mig"); show("main_fs margins by migration (atmeans)", m_fs_mig)
plot_margins(list(m_fe_mig, m_fs_mig), c("Field experiment", "Factorial survey"),
             file.path(figures, "Figure3_ethnicity.png"), "Applicant Ethnic Background",
             c("0" = "German Name", "1" = "Turkish Name"))

# ---- H1 dropout (lines 118-187); note: the authors omit i.wave in both models here ---------------
fe_do <- fit_reg(callback_strict ~ drop + fem + mig + field, prep_fe(fe_raw, TRUE), "robust")
m_fe_do <- margins_by(fe_do, "drop"); show("FE margins by dropout (no wave)", m_fe_do)
fs_do <- fit_reg(invitation_dich ~ edu + fem + ach + ses + field + mig, prep_fs(fs_raw), "cluster")
m_fs_do <- margins_by(fs_do, "edu"); show("FS margins over education (no wave)", m_fs_do)
plot_margins(list(m_fe_do, m_fs_do), c("Field experiment", "Factorial survey"),
             file.path(figures, "Figure3_dropout.png"), "Applicant Education",
             c("1" = "Intermediate HS diploma", "2" = "Abitur", "3" = "Abitur + Some college"))

# ---- Table S7 (line 194) -------------------------------------------------------------------------
tS7 <- rbind(coef_tab(main_fe, "main_fe"), coef_tab(main_fs, "main_fs"))
write.csv(tS7, file.path(tables, "TableS7.csv"), row.names = FALSE); show("Table S7", tS7)

# ---- Pooled significance test (lines 205-222) ----------------------------------------------------
pool <- rd(file.path(posted, "validation_significance_test.dta"))
pool$edu <- fac(pool$applicant_education, 2); pool$exp <- fac(pool$experiment); pool$mig <- fac(pool$applicant_migration)
pool$fem <- fac(pool$applicant_female); pool$field <- fac(pool$occupational_field); pool$wave_f <- fac(pool$wave)
main_sig <- fit_reg(invitation ~ edu * exp + mig * exp + fem * exp + field * exp + wave_f * exp, pool, "cluster")
tS7s <- coef_tab(main_sig, "main_sig")
write.csv(tS7s, file.path(tables, "TableS7_significance.csv"), row.names = FALSE); show("Table S7 significance", tS7s)

# ---- Helper for the tercile analyses (H2/H3) -----------------------------------------------------
tercile_models <- function(d, levelvar, formula, byvar, setvals = NULL, margins = TRUE) {
  fits <- list(); mg <- list()
  for (x in 1:3) {
    fits[[x]] <- fit_reg(formula, d[!is.na(d[[levelvar]]) & d[[levelvar]] == x, ], "cluster")
    if (margins) { mg[[x]] <- if (is.null(setvals)) margins_by(fits[[x]], byvar) else margins_by(fits[[x]], byvar, setvals)
                   show(paste0("margins, group ", x), mg[[x]]) }
  }
  list(fits = fits, margins = mg)
}
prep_restd <- function(var) {               # drop if var==. ; egen var = std(var_old)
  d <- fs_raw[!is.na(fs_raw[[var]]), ]
  d[[var]] <- stdz(d[[var]]); d
}

# ---- H2 social desirability, ethnic background (lines 236-334) -----------------------------------
fe_main_w <- fit_reg(f_fe_w, prep_fe(fe_raw), "robust")
dsd <- prep_restd("socdesire_std"); dsd$level <- terciles(dsd$socdesire_std); dsd <- prep_fs(dsd)
sd_mig <- tercile_models(dsd, "level", f_fs_w, "mig")
tS8 <- rbind(coef_tab(fe_main_w, "main_fe"), do.call(rbind, lapply(1:3, function(x) coef_tab(sd_mig$fits[[x]], paste0("socdesire_fs_", x)))))
write.csv(tS8, file.path(tables, "TableS8.csv"), row.names = FALSE); show("Table S8", tS8)
plot_coefs(c(list(fe_main_w), sd_mig$fits), rep("mig1", 4),
           c("Field experiment", "FS low soc. desirability", "FS intermediate soc. desirability", "FS high soc. desirability"),
           file.path(figures, "Figure4.png"), "Effect of Ethnic Background")

# ---- H2 social desirability, dropout (lines 344-433) ---------------------------------------------
fe_main_do <- fit_reg(f_fe_w, prep_fe(fe_raw, TRUE), "robust")
sd_do <- tercile_models(dsd, "level", f_fs_w, "edu")
plot_coefs(c(list(fe_main_do), sd_do$fits), c("drop3", rep("edu3", 3)),
           c("Field experiment", "FS low soc. desirability", "FS intermediate soc. desirability", "FS high soc. desirability"),
           file.path(figures, "FigureS1.png"), "Effect of HE non-completion")

# ---- H3 time use, ethnic background (lines 448-538) ----------------------------------------------
dtu <- fs_raw[!is.na(fs_raw$time_use), ]; dtu$level <- terciles(dtu$time_use); dtu <- prep_fs(dtu)
tu_mig <- tercile_models(dtu, "level", f_fs_w, "mig")
tS9 <- rbind(coef_tab(fe_main_w, "main_fe"), do.call(rbind, lapply(1:3, function(x) coef_tab(tu_mig$fits[[x]], paste0("effort_fs_", x)))))
write.csv(tS9, file.path(tables, "TableS9.csv"), row.names = FALSE); show("Table S9", tS9)
plot_coefs(c(list(fe_main_w), tu_mig$fits), rep("mig1", 4),
           c("Field experiment", "FS low response time", "FS intermediate response time", "FS high response time"),
           file.path(figures, "Figure5.png"), "Effect of Ethnic Background")

# ---- H3 time use, dropout (lines 549-624; no margins in the original) ----------------------------
tu_do <- tercile_models(dtu, "level", f_fs_w, "edu", margins = FALSE)
plot_coefs(c(list(fe_main_do), tu_do$fits), c("drop3", rep("edu3", 3)),
           c("Field experiment", "FS low response time", "FS intermediate response time", "FS high response time"),
           file.path(figures, "FigureS2.png"), "Effect of HE Non-completion")

# ---- H3 survey attitudes, ethnic background (lines 636-733) --------------------------------------
dsa <- prep_restd("survatt_std"); dsa$level <- terciles(dsa$survatt_std); dsa <- prep_fs(dsa)
sa_mig <- tercile_models(dsa, "level", f_fs_w, "mig",
                         setvals = list(edu = 2, fem = 0, ach = 2, ses = 2, field = 1))
tS10 <- rbind(coef_tab(fe_main_w, "main_fe"), do.call(rbind, lapply(1:3, function(x) coef_tab(sa_mig$fits[[x]], paste0("survatt_fs_", x)))))
write.csv(tS10, file.path(tables, "TableS10.csv"), row.names = FALSE); show("Table S10", tS10)
plot_coefs(c(list(fe_main_w), sa_mig$fits), rep("mig1", 4),
           c("Field experiment", "FS low value survey", "FS intermediate value survey", "FS high value survey"),
           file.path(figures, "Figure6.png"), "Effect of Ethnic Background")

# ---- H3 survey attitudes, dropout (lines 741-833) ------------------------------------------------
sa_do <- tercile_models(dsa, "level", f_fs_w, "edu")
plot_coefs(c(list(fe_main_do), sa_do$fits), c("drop3", rep("edu3", 3)),
           c("Field experiment", "FS low value survey", "FS intermediate value survey", "FS high value survey"),
           file.path(figures, "FigureS3.png"), "Effect of HE Non-completion")
