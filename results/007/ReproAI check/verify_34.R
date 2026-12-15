# verify_34.R - Sections 3 (Figure 1) & 4 (Figure 2) of
# Schimke, Annen & Hochmuth (2026) reanalysis.
# Reimplementation of reanalysis.do Sections 3-4 (pooled FE-FS models) in R.
# Usage: Rscript verify_34.R <data_dir> <out_dir>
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
  occupational_field=fe$occupational_field, wave=fe$wave, experiment=0)
fs2 <- data.frame(ID=fs$ID, invitation=as.numeric(fs$invitation_dich),
  applicant_female=fs$fs_applicant_female, applicant_migration=fs$fs_applicant_migration,
  applicant_education=fs$fs_applicant_education,
  occupational_field=fs$occupational_field, wave=fs$wave, experiment=1)
p <- rbind(fe2, fs2)

# factors (Stata base levels: education b2, field b1, experiment b0)
p$edu_f <- factor(p$applicant_education, levels=c(1,2,3))
p$edu_f <- relevel(p$edu_f, ref=2)
p$fld_f <- factor(p$occupational_field, levels=c(1,2,3,4))
p$exp_f <- factor(p$experiment, levels=c(0,1))
p$mig_f <- factor(p$applicant_migration, levels=c(0,1))
p$fem_f <- factor(p$applicant_female, levels=c(0,1))
p$wave_f <- factor(p$wave, levels=c(1,2))

# cluster_vcov on the non-aliased (non-NA coef) columns of the design matrix
cluster_vcov <- function(model, cluster){
  Xfull <- model.matrix(model); u <- residuals(model)
  keep <- !is.na(coef(model))
  X <- Xfull[, keep, drop=FALSE]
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

# Predict a design row value for a given (edu, field, exp), other covariates at means.
# Uses the model matrix means; overrides focal columns.
pred_row <- function(X, b, colnames_all, edu, fld, exp, means){
  x <- means
  # zero out all focal-related columns, then set
  # edu dummies: edu3 (level 3 vs base 2), edu1 (level 1 vs base 2)
  x[grep("^edu_f", colnames_all)] <- 0
  x[grep("^fld_f", colnames_all)] <- 0
  x[grep("^exp_f", colnames_all)] <- 0
  x[grep(":.*fld_f|fld_f:", colnames_all)] <- 0
  x[grep("edu_f.*exp_f|exp_f.*edu_f", colnames_all)] <- 0
  x[grep("edu_f.*fld_f.*exp_f|fld_f.*edu_f.*exp_f", colnames_all)] <- 0
  x[grep("edu_f.*exp_f.*fld_f", colnames_all)] <- 0
  x["edu_f3"] <- as.numeric(edu==3)
  x["edu_f1"] <- as.numeric(edu==1)
  x["fld_f2"] <- as.numeric(fld==2)
  x["fld_f3"] <- as.numeric(fld==3)
  x["fld_f4"] <- as.numeric(fld==4)
  x["exp_f1"] <- exp
  # interactions
  x["edu_f3:fld_f2"] <- as.numeric(edu==3)*as.numeric(fld==2)
  x["edu_f3:fld_f3"] <- as.numeric(edu==3)*as.numeric(fld==3)
  x["edu_f3:fld_f4"] <- as.numeric(edu==3)*as.numeric(fld==4)
  x["edu_f1:fld_f2"] <- as.numeric(edu==1)*as.numeric(fld==2)
  x["edu_f1:fld_f3"] <- as.numeric(edu==1)*as.numeric(fld==3)
  x["edu_f1:fld_f4"] <- as.numeric(edu==1)*as.numeric(fld==4)
  x["edu_f3:exp_f1"] <- as.numeric(edu==3)*exp
  x["edu_f1:exp_f1"] <- as.numeric(edu==1)*exp
  x["fld_f2:exp_f1"] <- as.numeric(fld==2)*exp
  x["fld_f3:exp_f1"] <- as.numeric(fld==3)*exp
  x["fld_f4:exp_f1"] <- as.numeric(fld==4)*exp
  x["edu_f3:fld_f2:exp_f1"] <- as.numeric(edu==3)*as.numeric(fld==2)*exp
  x["edu_f3:fld_f3:exp_f1"] <- as.numeric(edu==3)*as.numeric(fld==3)*exp
  x["edu_f3:fld_f4:exp_f1"] <- as.numeric(edu==3)*as.numeric(fld==4)*exp
  x["edu_f1:fld_f2:exp_f1"] <- as.numeric(edu==1)*as.numeric(fld==2)*exp
  x["edu_f1:fld_f3:exp_f1"] <- as.numeric(edu==1)*as.numeric(fld==3)*exp
  x["edu_f1:fld_f4:exp_f1"] <- as.numeric(edu==1)*as.numeric(fld==4)*exp
  as.numeric(x %*% b)
}

res <- list()

# ============================================================================
# Section 3: Figure 1 - dropout AME by field x experiment
# ============================================================================
# Model: invitation ~ edu*field*exp + mig*exp + fem*exp + wave*exp, cluster(ID)
m1 <- lm(invitation ~ edu_f*fld_f*exp_f + mig_f*exp_f + fem_f*exp_f + wave_f*exp_f, data=p)
V1 <- cluster_vcov(m1, p$ID)
b1 <- coef(m1)
X1 <- model.matrix(m1)
cn1 <- colnames(X1)
means1 <- colMeans(X1)
# ALIASED columns -> R set NA; need coefs non-NA. Check.
cat("=== Figure 1 model: n coefs, NA coefs ===\n")
cat(length(b1), "coefs; NA:", sum(is.na(b1)), "\n")
# build non-NA coefficient vector (set NA to 0) and matching design
keep <- !is.na(b1)
b1n <- b1[keep]
cn1k <- cn1[keep]

pred_row2 <- function(edu, fld, exp, means, cn, b, keep){
  x <- rep(0, length(cn))
  names(x) <- cn
  x <- means * 0   # start zero; we override focal, others at means
  x[names(means)] <- means
  # set focal to zero then set
  x[cn] <- 0
  x["edu_f3"] <- as.numeric(edu==3)
  x["edu_f1"] <- as.numeric(edu==1)
  x["fld_f2"] <- as.numeric(fld==2); x["fld_f3"] <- as.numeric(fld==3); x["fld_f4"] <- as.numeric(fld==4)
  x["exp_f1"] <- exp
  x["edu_f3:fld_f2"] <- as.numeric(edu==3)*as.numeric(fld==2)
  x["edu_f3:fld_f3"] <- as.numeric(edu==3)*as.numeric(fld==3)
  x["edu_f3:fld_f4"] <- as.numeric(edu==3)*as.numeric(fld==4)
  x["edu_f1:fld_f2"] <- as.numeric(edu==1)*as.numeric(fld==2)
  x["edu_f1:fld_f3"] <- as.numeric(edu==1)*as.numeric(fld==3)
  x["edu_f1:fld_f4"] <- as.numeric(edu==1)*as.numeric(fld==4)
  x["edu_f3:exp_f1"] <- as.numeric(edu==3)*exp
  x["edu_f1:exp_f1"] <- as.numeric(edu==1)*exp
  x["fld_f2:exp_f1"] <- as.numeric(fld==2)*exp
  x["fld_f3:exp_f1"] <- as.numeric(fld==3)*exp
  x["fld_f4:exp_f1"] <- as.numeric(fld==4)*exp
  x["edu_f3:fld_f2:exp_f1"] <- as.numeric(edu==3)*as.numeric(fld==2)*exp
  x["edu_f3:fld_f3:exp_f1"] <- as.numeric(edu==3)*as.numeric(fld==3)*exp
  x["edu_f3:fld_f4:exp_f1"] <- as.numeric(edu==3)*as.numeric(fld==4)*exp
  x["edu_f1:fld_f2:exp_f1"] <- as.numeric(edu==1)*as.numeric(fld==2)*exp
  x["edu_f1:fld_f3:exp_f1"] <- as.numeric(edu==1)*as.numeric(fld==3)*exp
  x["edu_f1:fld_f4:exp_f1"] <- as.numeric(edu==1)*as.numeric(fld==4)*exp
  x[keep]
}

# AME of dropout (edu=3 vs 2) for each field and experiment
fields <- c(1,2,3,4)
fieldnames <- c("electronic","laboratory","administration","media")
ames <- matrix(NA, 4, 2)
se_ames <- matrix(NA, 4, 2)
pvals <- rep(NA, 4)
for (fi in seq_along(fields)) {
  f <- fields[fi]
  for (ei in c(0,1)) {
    r3 <- pred_row2(3, f, ei, means1, cn1, b1, keep)
    r2 <- pred_row2(2, f, ei, means1, cn1, b1, keep)
    diffv <- r3 - r2
    ame <- as.numeric(diffv %*% b1n)
    se <- sqrt(as.numeric(t(diffv) %*% V1 %*% diffv))
    ames[fi, ei+1] <- ame
    se_ames[fi, ei+1] <- se
  }
  # Wald test FE (exp=0) vs FS (exp=1): difference of AMEs = 0
  d0 <- pred_row2(3,f,0,means1,cn1,b1,keep) - pred_row2(2,f,0,means1,cn1,b1,keep)
  d1 <- pred_row2(3,f,1,means1,cn1,b1,keep) - pred_row2(2,f,1,means1,cn1,b1,keep)
  R <- d1 - d0
  num <- as.numeric(t(R) %*% b1n)
  den <- as.numeric(t(R) %*% V1 %*% R)
  stat <- num^2/den
  pvals[fi] <- pf(stat, 1, 3001, lower.tail=FALSE)
}
cat("=== Section 3 Figure 1: dropout AMEs ===\n")
for (fi in seq_along(fields)) {
  cat(sprintf("%-12s FE=%.3f (SE %.3f)  FS=%.3f (SE %.3f)  Wald p=%.3f\n",
    fieldnames[fi], ames[fi,1], se_ames[fi,1], ames[fi,2], se_ames[fi,2], pvals[fi]))
}
res$figure1 <- list(fields=setNames(lapply(seq_along(fields), function(fi)
  list(field=fieldnames[fi], FE_AME=ames[fi,1], FE_SE=se_ames[fi,1],
       FS_AME=ames[fi,2], FS_SE=se_ames[fi,2], Wald_p=pvals[fi])), fieldnames))

# Model fit (footnote 5): F(25,3001)=5.61, R2=0.022, adjR2=0.019
ss_res <- sum(residuals(m1)^2)
ss_tot <- sum((p$invitation - mean(p$invitation))^2)
r2 <- 1 - ss_res/ss_tot
N <- nrow(p); K <- sum(keep)
adjr2 <- 1 - (1-r2)*(N-1)/(N-K)
# Cluster-robust Wald F for the full model (all non-intercept coefs = 0),
# df2 = G-1 (number of clusters - 1) as reported by Stata.
G <- length(unique(p$ID))
Vred <- V1
Kred <- ncol(Vred)
Rmod <- cbind(0, diag(Kred-1))   # exclude intercept (first column)
Rmod <- matrix(Rmod, nrow=Kred-1)
q <- Kred-1
betared <- b1n
bstat <- as.numeric(t(Rmod %*% betared) %*% solve(Rmod %*% Vred %*% t(Rmod)) %*% (Rmod %*% betared))
fstat <- bstat/q
fp <- pf(fstat, q, G-1, lower.tail=FALSE)
cat(sprintf("Figure 1 model fit: F(%d,%d)=%.2f, p=%.4f, R2=%.3f, adjR2=%.3f, N=%d, G=%d\n", q, G-1, fstat, fp, r2, adjr2, N, G))
res$figure1_fit <- list(F_stat=fstat, df_m=q, df_r=G-1, p=fp, R2=r2, adjR2=adjr2, N=N, G=G)

# ============================================================================
# Section 4: Figure 2 - migration AME by field x experiment
# ============================================================================
# Model: invitation ~ edu*exp + mig*field*exp + fem*exp + wave*exp, cluster(ID)
m2 <- lm(invitation ~ edu_f*exp_f + mig_f*fld_f*exp_f + fem_f*exp_f + wave_f*exp_f, data=p)
V2 <- cluster_vcov(m2, p$ID)
b2 <- coef(m2)
X2 <- model.matrix(m2)
cn2 <- colnames(X2)
means2 <- colMeans(X2)
keep2 <- !is.na(b2)
b2n <- b2[keep2]
cat("\n=== Figure 2 model: n coefs, NA coefs ===\n")
cat(length(b2), "coefs; NA:", sum(is.na(b2)), "\n")

pred_row3 <- function(mig, fld, exp, means, cn, b, keep){
  x <- rep(0, length(cn)); names(x) <- cn
  x[names(means)] <- means
  x[cn] <- 0
  x["mig_f1"] <- mig
  x["fld_f2"] <- as.numeric(fld==2); x["fld_f3"] <- as.numeric(fld==3); x["fld_f4"] <- as.numeric(fld==4)
  x["exp_f1"] <- exp
  x["mig_f1:fld_f2"] <- mig*as.numeric(fld==2)
  x["mig_f1:fld_f3"] <- mig*as.numeric(fld==3)
  x["mig_f1:fld_f4"] <- mig*as.numeric(fld==4)
  x["exp_f1:mig_f1"] <- exp*mig
  x["exp_f1:fld_f2"] <- exp*as.numeric(fld==2)
  x["exp_f1:fld_f3"] <- exp*as.numeric(fld==3)
  x["exp_f1:fld_f4"] <- exp*as.numeric(fld==4)
  x["exp_f1:mig_f1:fld_f2"] <- exp*mig*as.numeric(fld==2)
  x["exp_f1:mig_f1:fld_f3"] <- exp*mig*as.numeric(fld==3)
  x["exp_f1:mig_f1:fld_f4"] <- exp*mig*as.numeric(fld==4)
  x[keep]
}

ames2 <- matrix(NA, 4, 2); se2 <- matrix(NA, 4, 2); pvals2 <- rep(NA,4)
for (fi in seq_along(fields)) {
  f <- fields[fi]
  for (ei in c(0,1)) {
    r1 <- pred_row3(1, f, ei, means2, cn2, b2, keep2)
    r0 <- pred_row3(0, f, ei, means2, cn2, b2, keep2)
    diffv <- r1 - r0
    ames2[fi, ei+1] <- as.numeric(diffv %*% b2n)
    se2[fi, ei+1] <- sqrt(as.numeric(t(diffv) %*% V2 %*% diffv))
  }
  d0 <- pred_row3(1,f,0,means2,cn2,b2,keep2) - pred_row3(0,f,0,means2,cn2,b2,keep2)
  d1 <- pred_row3(1,f,1,means2,cn2,b2,keep2) - pred_row3(0,f,1,means2,cn2,b2,keep2)
  R <- d1 - d0
  num <- as.numeric(t(R) %*% b2n)
  den <- as.numeric(t(R) %*% V2 %*% R)
  stat <- num^2/den
  pvals2[fi] <- pf(stat, 1, 3001, lower.tail=FALSE)
}
cat("\n=== Section 4 Figure 2: migration AMEs ===\n")
for (fi in seq_along(fields)) {
  cat(sprintf("%-12s FE=%.3f (SE %.3f)  FS=%.3f (SE %.3f)  Wald p=%.3f\n",
    fieldnames[fi], ames2[fi,1], se2[fi,1], ames2[fi,2], se2[fi,2], pvals2[fi]))
}
res$figure2 <- list(fields=setNames(lapply(seq_along(fields), function(fi)
  list(field=fieldnames[fi], FE_AME=ames2[fi,1], FE_SE=se2[fi,1],
       FS_AME=ames2[fi,2], FS_SE=se2[fi,2], Wald_p=pvals2[fi])), fieldnames))

writeLines(toJSON(res, auto_unbox=TRUE, digits=8), file.path(out_dir, "fig12.json"))
cat("\nWrote fig12.json\n")



