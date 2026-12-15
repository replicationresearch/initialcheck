# verify_234.R - Sections 2 (Table 1), 3 (Figure 1), 4 (Figure 2) of
# Schimke, Annen & Hochmuth (2026) "Too Soon to Dismiss? ..." reanalysis.
# Reimplementation of reanalysis.do Sections 2-4 in R (Stata not available).
# Usage: Rscript verify_234.R <data_dir> <out_dir>
suppressMessages({library(haven); library(jsonlite)})

args <- commandArgs(trailingOnly=TRUE)
data_dir <- if (length(args) >= 1) args[1] else "."
out_dir  <- if (length(args) >= 2) args[2] else "."

fe <- as.data.frame(zap_labels(read_dta(file.path(data_dir, "validation_fe.dta"))))
fs <- as.data.frame(zap_labels(read_dta(file.path(data_dir, "validation_fs.dta"))))

# ---------- helpers ----------
hc1_vcov <- function(model){
  X <- model.matrix(model); u <- residuals(model)
  N <- nrow(X); K <- ncol(X)
  meat <- crossprod(X * u, X * u)
  XtXinv <- solve(crossprod(X))
  V <- XtXinv %*% meat %*% XtXinv
  V * (N/(N-K))
}
cluster_vcov <- function(model, cluster){
  X <- model.matrix(model); u <- residuals(model)
  cl <- factor(cluster); G <- nlevels(cl)
  N <- nrow(X); K <- ncol(X)
  meat <- matrix(0, K, K)
  for (g in levels(cl)) {
    idx <- which(cl == g)
    Xg <- X[idx, , drop=FALSE]; ug <- u[idx]
    s <- colSums(Xg * ug)
    meat <- meat + tcrossprod(s)
  }
  XtXinv <- solve(crossprod(X))
  V <- XtXinv %*% meat %*% XtXinv
  V * (G/(G-1)) * ((N-1)/(N-K))
}
# Wald test of a single linear combination (named vector R) = 0, using vcov.
wald_comb <- function(beta, V, R, df_r){
  Rm <- matrix(R, nrow=1)
  colnames(Rm) <- names(beta)
  stat <- as.numeric(t(Rm %*% beta) %*% solve(Rm %*% V %*% t(Rm)) %*% (Rm %*% beta))
  p <- pf(stat, 1, df_r, lower.tail=FALSE)
  c(F=stat, p=p)
}
# Predicted value at the means of all covariates except focal columns overridden.
pred_at_means <- function(X, means, beta, override){
  x <- means
  for (nm in names(override)) x[nm] <- override[[nm]]
  as.numeric(x %*% beta)
}

res <- list()

# ============================================================================
# Section 2: Table 1
# ============================================================================
# FE data + similar marker; applicant_dropout recoded 0->2, 1->3
fe$applicant_dropout <- ifelse(fe$fe_applicant_dropout==0, 2, 3)
fe$similar <- as.numeric(fe$ID %in% unique(fs$ID))
fe$d_f <- factor(fe$applicant_dropout, levels=c(2,3))   # base 2
fe$s_f <- factor(fe$similar, levels=c(0,1))             # base 0
fe$fem_f <- factor(fe$fe_applicant_female, levels=c(0,1))
fe$mig_f <- factor(fe$fe_applicant_migration, levels=c(0,1))
fe$fld_f <- factor(fe$occupational_field, levels=c(1,2,3,4))
fe$wave_f <- factor(fe$wave, levels=c(1,2))

# ---- Model A: applicant_dropout ## similar (rows 1-2) ----
mA <- lm(callback_strict ~ d_f*s_f + fem_f + mig_f + fld_f + wave_f, data=fe)
VA <- hc1_vcov(mA)
XA <- model.matrix(mA)
meansA <- colMeans(XA)
# means within each by-group (applicant_dropout level) of the non-focal covariates
m2 <- colMeans(XA[fe$applicant_dropout==2, , drop=FALSE])
m3 <- colMeans(XA[fe$applicant_dropout==3, , drop=FALSE])

# helper to build override vector for a given (dropout, similar) target
mkA <- function(drop, sim){
  ov <- meansA
  ov["d_f3"] <- as.numeric(drop==3)
  ov["s_f1"] <- sim
  ov["d_f3:s_f1"] <- as.numeric(drop==3)*sim
  ov
}
# Columns for fem_f, mig_f, fld_f, wave_f stay at their by-group means.
# Determine which by-group means to use based on 'drop'.
ov_pp <- function(drop, sim, means_grp){
  ov <- means_grp
  ov["d_f3"] <- as.numeric(drop==3)
  ov["s_f1"] <- sim
  ov["d_f3:s_f1"] <- as.numeric(drop==3)*sim
  ov
}
bA <- coef(mA)
# rows 1-2
t1 <- matrix(NA, 4, 7)
# dropout rows: group means by dropout level
for (lvl in c(2,3)) {
  r <- if (lvl==2) 1 else 2
  grp <- if (lvl==2) m2 else m3
  pp_o <- as.numeric(ov_pp(lvl,0,grp) %*% bA)
  pp_b <- as.numeric(ov_pp(lvl,1,grp) %*% bA)
  delta <- pp_o - pp_b
  # Wald test PP_o == PP_b: R = row (pp_o - pp_b) in terms of betas
  # pp_o - pp_b = -(b_s_f1) - (drop==3)*(b_d_f3:s_f1)
  R <- setNames(rep(0, length(bA)), names(bA))
  R["s_f1"] <- -1
  if (lvl==3) R["d_f3:s_f1"] <- -1
  w <- wald_comb(bA, VA, R, nrow(XA)-ncol(XA))
  se_o <- sqrt(as.numeric(t(ov_pp(lvl,0,grp)) %*% VA %*% ov_pp(lvl,0,grp)))
  se_b <- sqrt(as.numeric(t(ov_pp(lvl,1,grp)) %*% VA %*% ov_pp(lvl,1,grp)))
  t1[r,1] <- pp_o; t1[r,2] <- se_o
  t1[r,3] <- pp_b; t1[r,4] <- se_b
  t1[r,5] <- delta; t1[r,6] <- w["F"]; t1[r,7] <- w["p"]
}
cat("=== Section 2 rows 1-2 (dropout), raw ===\n")
print(t1[1:2,])

# ---- Model B: fe_applicant_migration ## similar (rows 3-4) ----
mB <- lm(callback_strict ~ d_f + fem_f + mig_f*s_f + fld_f + wave_f, data=fe)
VB <- hc1_vcov(mB)
XB <- model.matrix(mB)
bB <- coef(mB)
mig0 <- colMeans(XB[fe$fe_applicant_migration==0, , drop=FALSE])
mig1 <- colMeans(XB[fe$fe_applicant_migration==1, , drop=FALSE])
ov_ppB <- function(mig, sim, means_grp){
  ov <- means_grp
  ov["mig_f1"] <- mig
  ov["s_f1"] <- sim
  ov["mig_f1:s_f1"] <- mig*sim
  ov
}
for (mig in c(0,1)) {
  r <- if (mig==0) 3 else 4
  grp <- if (mig==0) mig0 else mig1
  pp_o <- as.numeric(ov_ppB(mig,0,grp) %*% bB)
  pp_b <- as.numeric(ov_ppB(mig,1,grp) %*% bB)
  delta <- pp_o - pp_b
  R <- setNames(rep(0, length(bB)), names(bB))
  R["s_f1"] <- -1
  if (mig==1) R["mig_f1:s_f1"] <- -1
  w <- wald_comb(bB, VB, R, nrow(XB)-ncol(XB))
  se_o <- sqrt(as.numeric(t(ov_ppB(mig,0,grp)) %*% VB %*% ov_ppB(mig,0,grp)))
  se_b <- sqrt(as.numeric(t(ov_ppB(mig,1,grp)) %*% VB %*% ov_ppB(mig,1,grp)))
  t1[r,1] <- pp_o; t1[r,2] <- se_o; t1[r,3] <- pp_b; t1[r,4] <- se_b; t1[r,5] <- delta; t1[r,6] <- w["F"]; t1[r,7] <- w["p"]
}
cat("=== Section 2 Table 1 ===\n")
rownames(t1) <- c("Abitur_only","Abitur_college","German_name","Turkish_name")
colnames(t1) <- c("PP_o","SE_o","PP_b","SE_b","Delta","Wald","p")
print(round(t1,3))

res$table1 <- list(
  Abitur_only=list(PP_o=t1[1,1], PP_b=t1[1,3], Delta=t1[1,5], Wald=t1[1,6], p=t1[1,7]),
  Abitur_college=list(PP_o=t1[2,1], PP_b=t1[2,3], Delta=t1[2,5], Wald=t1[2,6], p=t1[2,7]),
  German_name=list(PP_o=t1[3,1], PP_b=t1[3,3], Delta=t1[3,5], Wald=t1[3,6], p=t1[3,7]),
  Turkish_name=list(PP_o=t1[4,1], PP_b=t1[4,3], Delta=t1[4,5], Wald=t1[4,6], p=t1[4,7]))

writeLines(toJSON(res$table1, auto_unbox=TRUE, digits=8), file.path(out_dir, "table1.json"))
cat("Wrote table1.json\n")



