# verify_007.R - ReproAI verification of Schimke, Annen & Hochmuth (2026),
# "Too Soon to Dismiss? A Reanalysis of Forster and Neugebauer (2024)..."
# Reimplementation of reanalysis.do in R (Stata not available).
# Usage: Rscript verify_007.R <data_dir> <out_dir>
# data_dir: folder with validation_fe.dta, validation_fs.dta
# out_dir:  folder for JSON results
suppressMessages({library(haven); library(jsonlite)})

args <- commandArgs(trailingOnly=TRUE)
data_dir <- if (length(args) >= 1) args[1] else "."
out_dir  <- if (length(args) >= 2) args[2] else "."

fe <- as.data.frame(zap_labels(read_dta(file.path(data_dir, "validation_fe.dta"))))
fs <- as.data.frame(zap_labels(read_dta(file.path(data_dir, "validation_fs.dta"))))

# ---------- pooled dataset (validation_significance_test.dta) ----------
fe2 <- data.frame(ID=fe$ID, invitation=fe$callback_strict,
  applicant_female=fe$fe_applicant_female, applicant_migration=fe$fe_applicant_migration,
  applicant_education=ifelse(fe$fe_applicant_dropout==0,2,3),
  occupational_field=fe$occupational_field, wave=fe$wave, experiment=0,
  fs_ses=NA, fs_achievement=NA, vignette_nr=NA)
fs2 <- data.frame(ID=fs$ID, invitation=as.numeric(fs$invitation_dich),
  applicant_female=fs$fs_applicant_female, applicant_migration=fs$fs_applicant_migration,
  applicant_education=fs$fs_applicant_education,
  occupational_field=fs$occupational_field, wave=fs$wave, experiment=1,
  fs_ses=fs$fs_ses, fs_achievement=fs$fs_achievement, vignette_nr=fs$vignette_nr)
p <- rbind(fe2, fs2)
p$ses_fs <- ifelse(p$experiment==1, p$fs_ses, 2)
p$ach_fs <- ifelse(p$experiment==1, p$fs_achievement, 2)
p$similar <- as.numeric(p$ID %in% unique(fs$ID))

# ---------- Stata-matching cluster-robust VCOV ----------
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
# Stata regress, vce(robust) = HC1
hc1_vcov <- function(model){
  X <- model.matrix(model); u <- residuals(model)
  N <- nrow(X); K <- ncol(X)
  meat <- crossprod(X * u, X * u)     # sum_i u_i^2 x_i x_i'
  XtXinv <- solve(crossprod(X))
  V <- XtXinv %*% meat %*% XtXinv
  V * (N/(N-K))
}
wald <- function(coefvec, vcovmat, names, R, df_r){
  # Wald test R'beta = 0 -> F = (Rb)'(RVR')^{-1}(Rb)/q
  q <- nrow(R)
  b <- coefvec[names]
  V <- vcovmat[names, names]
  Rv <- matrix(R, nrow=q)
  stat <- as.numeric(t(Rv %*% b) %*% solve(Rv %*% V %*% t(Rv)) %*% (Rv %*% b) / q)
  p <- pf(stat, q, df_r, lower.tail=FALSE)
  c(F=stat, df1=q, df2=df_r, p=p)
}

res <- list()

# ============ Section 1: FE full / restricted / FS, and pooled test ============
# FE, full sample (Table S7)
m_fe_full <- lm(callback_strict ~ factor(fe_applicant_dropout) + factor(fe_applicant_female)
  + factor(fe_applicant_migration) + factor(occupational_field) + factor(wave),
  data=fe)
vc_fe_full <- hc1_vcov(m_fe_full)
fe_full <- coef(m_fe_full)["factor(fe_applicant_dropout)1"]

# FE, restricted to employers who also participated in the FS
fe$similar <- as.numeric(fe$ID %in% unique(fs$ID))
fe_r <- subset(fe, fe$similar==1)
m_fe_restr <- lm(callback_strict ~ factor(fe_applicant_dropout) + factor(fe_applicant_female)
  + factor(fe_applicant_migration) + factor(occupational_field) + factor(wave),
  data=fe_r)
vc_fe_restr <- hc1_vcov(m_fe_restr)
fe_restr <- coef(m_fe_restr)["factor(fe_applicant_dropout)1"]

# FS (Tables S7/S17)  - reference levels per Stata b2/b1
fs$edu_f <- relevel(factor(fs$fs_applicant_education), ref=2)
fs$ach_f <- relevel(factor(fs$fs_achievement), ref=2)
fs$ses_f <- relevel(factor(fs$fs_ses), ref=2)
m_fs <- lm(invitation_dich ~ edu_f + factor(fs_applicant_female)
  + ach_f + ses_f + factor(occupational_field)
  + factor(fs_applicant_migration) + factor(wave), data=fs)
vc_fs <- cluster_vcov(m_fs, fs$ID)
# coefficient for education level 3 (dropout), base=2
fs_all <- coef(m_fs)["edu_f3"]

# Pooled restricted test
ps <- subset(p, p$similar==1)
# design matrix (Stata: b2.applicant_education##i.experiment + ...)
edu3 <- as.numeric(ps$applicant_education==3)
edu1 <- as.numeric(ps$applicant_education==1)
exp1 <- as.numeric(ps$experiment==1)
mig1 <- as.numeric(ps$applicant_migration==1)
fem1 <- as.numeric(ps$applicant_female==1)
f2 <- as.numeric(ps$occupational_field==2); f3 <- as.numeric(ps$occupational_field==3); f4 <- as.numeric(ps$occupational_field==4)
w2 <- as.numeric(ps$wave==2)
ses1 <- as.numeric(ps$ses_fs==1); ses3 <- as.numeric(ps$ses_fs==3)
ach1 <- as.numeric(ps$ach_fs==1); ach3 <- as.numeric(ps$ach_fs==3)
Xr <- cbind(1, edu3, edu1, exp1, edu3*exp1,
  mig1, mig1*exp1, fem1, fem1*exp1,
  f2, f3, f4, f2*exp1, f3*exp1, f4*exp1,
  w2, w2*exp1, ses1, ses3, ach1, ach3)
colnames(Xr) <- c("const","edu3","edu1","exp1","edu3xexp",
  "mig1","migxexp","fem1","femxexp","f2","f3","f4","f2xexp","f3xexp","f4xexp",
  "w2","w2xexp","ses1","ses3","ach1","ach3")
pool_r <- cbind(data.frame(y=ps$invitation), as.data.frame(Xr))
m_pool_r <- lm(y ~ . - 1, data=pool_r)
vc_pool_r <- cluster_vcov(m_pool_r, ps$ID)
# FE dropout effect (edu3, exp=0): coefficient edu3; FS: edu3 + edu3xexp; diff: edu3xexp
b <- coef(m_pool_r)
fe_eff <- b["edu3"]
fs_eff <- b["edu3"] + b["edu3xexp"]
diff_r <- b["edu3xexp"]
G <- length(unique(ps$ID))
Rmat <- matrix(0, 1, ncol(Xr)); colnames(Rmat) <- colnames(Xr); Rmat[1, "edu3xexp"] <- 1
w <- wald(b, vc_pool_r, names(b), Rmat, G-1)

# full sample pooled (b) identical model without restriction
build_X <- function(d){
  edu3 <- as.numeric(d$applicant_education==3)
  edu1 <- as.numeric(d$applicant_education==1)
  exp1 <- as.numeric(d$experiment==1)
  mig1 <- as.numeric(d$applicant_migration==1)
  fem1 <- as.numeric(d$applicant_female==1)
  f2 <- as.numeric(d$occupational_field==2); f3 <- as.numeric(d$occupational_field==3); f4 <- as.numeric(d$occupational_field==4)
  w2 <- as.numeric(d$wave==2)
  ses1 <- as.numeric(d$ses_fs==1); ses3 <- as.numeric(d$ses_fs==3)
  ach1 <- as.numeric(d$ach_fs==1); ach3 <- as.numeric(d$ach_fs==3)
  X <- cbind(1, edu3, edu1, exp1, edu3*exp1,
    mig1, mig1*exp1, fem1, fem1*exp1,
    f2, f3, f4, f2*exp1, f3*exp1, f4*exp1,
    w2, w2*exp1, ses1, ses3, ach1, ach3)
  colnames(X) <- c("const","edu3","edu1","exp1","edu3xexp",
    "mig1","migxexp","fem1","femxexp","f2","f3","f4","f2xexp","f3xexp","f4xexp",
    "w2","w2xexp","ses1","ses3","ach1","ach3")
  X
}
Xf <- build_X(p)
pool_f <- cbind(data.frame(y=p$invitation), as.data.frame(Xf))
m_pool_f <- lm(y ~ . - 1, data=pool_f)
vc_pool_f <- cluster_vcov(m_pool_f, p$ID)
bf <- coef(m_pool_f)
diff_f <- bf["edu3xexp"]
Gf <- length(unique(p$ID))
Rmatf <- matrix(0, 1, ncol(Xr)); colnames(Rmatf) <- colnames(Xr); Rmatf[1, "edu3xexp"] <- 1
wf <- wald(bf, vc_pool_f, names(bf), Rmatf, Gf-1)
reduction <- (abs(diff_f) - abs(diff_r)) / abs(diff_f)

res$sec1 <- list(
  fe_full=as.numeric(fe_full), fe_restr=as.numeric(fe_restr), fs_all=as.numeric(fs_all),
  pooled_restricted_diff=as.numeric(diff_r), pooled_restricted_wald=w,
  pooled_full_diff=as.numeric(diff_f), pooled_full_wald=wf,
  reduction_pct=as.numeric(reduction)*100, n_clusters_restricted=G, n_clusters_full=Gf)

cat("=== Section 1 ===\n")
cat(sprintf("FE full = %.3f, FE restricted = %.3f, FS = %.3f\n", fe_full, fe_restr, fs_all))
cat(sprintf("Restricted diff = %.3f, F(1,%d)=%.2f, p=%.3f\n", diff_r, w["df2"], w["F"], w["p"]))
cat(sprintf("Full diff = %.3f, F(1,%d)=%.2f, p=%.3f\n", diff_f, wf["df2"], wf["F"], wf["p"]))
cat(sprintf("Reduction = %.1f%%\n", res$sec1$reduction_pct))

writeLines(toJSON(res$sec1, auto_unbox=TRUE, digits=8), file.path(out_dir, "sec1.json"))
