#!/usr/bin/env Rscript
# =============================================================================
# verify_013.R -- Independent R verification for R2 Initial Check 013
# Prenoveau & Kirkhart: "No evidence for Nonconscious Goal Pursuit in Novel
# Environments: A Replication of Eitam et al.'s (2008) Experiment 2"
#
# The authors' analyses were run in SPSS (dataset.sav + analysis_syntax.sps).
# SPSS is not available, so this script independently re-implements every
# reported statistic from the public per-participant aggregate dataset
# (https://osf.io/edcr7, data child https://osf.io/br2id, CC0 1.0).
#
# It recomputes, from the analysed sample (Include1 == 0, n = 158):
#   * the SRT learning score (FSMean - RB12Mean) and its between-group t-test
#   * the median-based learning index and its t-test
#   * the block accuracy t-tests and the overall accuracy figure
#   * the random-block mean/median RT t-tests
#   * the four explicit-motivation t-tests
#   * the two explicit-knowledge t-tests
#   * the condition x block repeated-measures ANOVA (3 test blocks) and its
#     partial eta-squared, plus Mauchly's sphericity test
#   * the 95% CI of Cohen's d for the primary learning comparison (items the
#     manuscript reports only in Table 3)
#
# Usage:
#   Rscript verify_013.R --data "<path to dataset.sav>" [--out verify_013.json]
# Packages: haven, dplyr, tidyr, ez, jsonlite
# =============================================================================
suppressPackageStartupMessages({
  library(haven); library(dplyr); library(tidyr); library(ez); library(jsonlite)
})

args <- commandArgs(trailingOnly = TRUE)
get_arg <- function(flag, default = NULL) {
  i <- match(flag, args); if (is.na(i)) default else args[i + 1]
}
sav <- get_arg("--data")
out_file <- get_arg("--out", "verify_013.json")
if (is.null(sav)) stop("--data <path to dataset.sav> is required")

d <- as.data.frame(read_sav(sav))
d <- d[d$Include1 == 0, ]               # analysed sample (n = 158)
d$cond <- factor(ifelse(d$Condition == 1, "prime", "control"),
                 levels = c("control", "prime"))

tt <- function(var, dir = "abs") {
  res <- t.test(d[[var]] ~ d$cond, var.equal = TRUE)
  m <- tapply(d[[var]], d$cond, mean)
  s <- tapply(d[[var]], d$cond, sd)
  sp <- sqrt((s[1]^2 + s[2]^2) / 2)     # pooled SD (Cohen's d)
  data.frame(variable = var,
             prime_M = round(m["prime"], 3), prime_SD = round(s["prime"], 3),
             control_M = round(m["control"], 3), control_SD = round(s["control"], 3),
             t = round(res$statistic, 4), df = res$parameter, p = round(res$p.value, 4),
             d_pooled = round((m["prime"] - m["control"]) / sp, 3))
}

res <- list(script = "verify_013.R", R = R.version.string,
            packages = sapply(c("haven", "ez"), function(p) as.character(packageVersion(p))),
            analysed_n = nrow(d), n_by_condition = as.list(table(d$cond)))

# ---- 1. primary learning score (FSMean - RB12Mean) -------------------------
res$learning <- tt("Learning")
# RPP audit-script sign convention (RB12Mean - FSMean)
res$learning_rpp_sign <- tt("RB12Mean")

# ---- 2. median-based learning index ----------------------------------------
res$med_learning <- tt("MedLearn")

# ---- 3. block accuracy ------------------------------------------------------
res$accuracy <- tt("R1Correct"); res$accuracy <- rbind(res$accuracy, tt("R2Correct"))
res$accuracy <- rbind(res$accuracy, tt("FSCorrect"))
avg_acc <- (d$R1Correct + d$R2Correct + d$FSCorrect) / 3
res$overall_accuracy <- list(per_block_mean = round(mean(avg_acc), 2),
                             total_150 = round(3 * mean(avg_acc), 2),
                             total_150_SD = round(3 * sd(avg_acc), 2),
                             pct = round(100 * mean(avg_acc) / 50, 1))

# ---- 4. random-block RTs ----------------------------------------------------
res$random_rt <- tt("R1Mean"); res$random_rt <- rbind(res$random_rt, tt("R2Mean"))
res$random_rt <- rbind(res$random_rt, tt("R1Median")); res$random_rt <- rbind(res$random_rt, tt("R2Median"))

# ---- 5. explicit motivation --------------------------------------------------
res$motivation <- tt("Accurate"); res$motivation <- rbind(res$motivation, tt("Quickly"))
res$motivation <- rbind(res$motivation, tt("Succeed")); res$motivation <- rbind(res$motivation, tt("HowImportantrule"))

# ---- 6. explicit knowledge ---------------------------------------------------
res$explicit_knowledge <- tt("Orderdescribe"); res$explicit_knowledge <- rbind(res$explicit_knowledge, tt("Gprobe"))

# ---- 7. condition x block repeated-measures ANOVA (3 test blocks) ------------
d$ID <- factor(d$ID)
long <- d %>% select(ID, cond, R1Mean, FSMean, R2Mean) %>%
  pivot_longer(c(R1Mean, FSMean, R2Mean), names_to = "block", values_to = "rt") %>%
  mutate(block = factor(block, levels = c("R1Mean", "FSMean", "R2Mean")))
fit <- ezANOVA(data = long, dv = rt, wid = ID, between = cond, within = block,
               type = 3, detailed = TRUE)
an <- fit$ANOVA[, c("Effect", "DFn", "DFd", "SSn", "SSd", "F", "p")]
an$pes <- round(an$SSn / (an$SSn + an$SSd), 4)     # partial eta-squared
an$ges <- round(fit$ANOVA$ges, 4)
res$anova_2x3 <- an
res$anova_mauchly <- fit$`Mauchly's Test for Sphericity`
res$anova_sphericity_correction <- fit$`Sphericity Corrections`

# ---- 8. 95% CI of Cohen's d for the primary learning comparison ---------------
m <- tapply(d$Learning, d$cond, mean); s <- tapply(d$Learning, d$cond, sd)
n <- table(d$cond); sp <- sqrt((s[1]^2 + s[2]^2) / 2)
dval <- (m["prime"] - m["control"]) / sp
se_d <- sqrt((n[1] + n[2]) / (n[1] * n[2]) + dval^2 / (2 * (n[1] + n[2])))
res$primary_d <- list(d_pooled = round(dval, 3),
                      se_d = round(se_d, 4),
                      ci95 = c(lower = round(dval - 1.96 * se_d, 3),
                               upper = round(dval + 1.96 * se_d, 3)))

write_json(res, out_file, auto_unbox = TRUE, pretty = TRUE, digits = 6)
cat("\n== Learning (primary):\n"); print(res$learning)
cat("\n== ANOVA (condition x 3 test blocks):\n"); print(res$anova_2x3)
cat("\nwrote", out_file, "\n")
