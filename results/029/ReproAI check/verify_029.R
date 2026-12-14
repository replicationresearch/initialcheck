#!/usr/bin/env Rscript
# =============================================================================
# verify_029.R -- Independent R verification for R2 Initial Check 029
# Schnyder, Wyssen & Ertl: "Mental Self-Rotation During Passive Whole-Body
# Rotation: A Replication of van Elk & Blanke (2014)"
#
# Re-derives the processed data from the raw BIDS-style TSV files with its own
# code (no author code is sourced), then recomputes with afex / lme4 / emmeans:
#   * Tables A1, A2, A3 (repeated-measures ANOVAs, GG-corrected)
#   * Table A4 (linear mixed-effects model on log RT; Satterthwaite df by
#     default, Kenward-Roger with --kr, as in the manuscript -- slow)
#   * post-hoc congruency contrasts per phase (emmeans)
#   * Tables A5, A6, 7 (spatial-compatibility control)
#   * items the manuscript does not report: 95% CIs for the congruency effect
#     per phase, 95% CI of partial eta^2 (effectsize), and a sensitivity check
#     of the 2-SD outlier rule computed WITHOUT error / no-response trials.
#
# Usage:
#   Rscript verify_029.R --data "<path to the OSF 'real data' folder>" \
#                        [--out verification_results_r.json] [--kr]
# The 'real data' folder is the one downloaded from https://osf.io/y9xga/.
# Packages: dplyr, tidyr, readr, afex, lme4, lmerTest, car, emmeans,
#           effectsize, jsonlite (pbkrtest only with --kr).
# =============================================================================
suppressPackageStartupMessages({
  library(dplyr); library(tidyr); library(readr)
  library(afex); library(lme4); library(lmerTest); library(car)
  library(emmeans); library(effectsize); library(jsonlite)
})

args <- commandArgs(trailingOnly = TRUE)
get_arg <- function(flag, default = NULL) {
  i <- match(flag, args); if (is.na(i)) default else args[i + 1]
}
data_dir <- get_arg("--data")
out_file <- get_arg("--out", "verification_results_r.json")
use_kr   <- "--kr" %in% args
if (is.null(data_dir)) stop("--data <path to the OSF 'real data' folder> is required")
raw_dir <- file.path(data_dir, "data", "raw", "chair data")

# ---- 1. raw -> processed (own implementation) ------------------------------
ids <- read_tsv(file.path(raw_dir, "participants.tsv"), show_col_types = FALSE)$participant_id
build_one <- function(pid) {
  d <- read_tsv(file.path(raw_dir, pid, "ses-001", paste0(pid, "_ses-001_task-vanElk_beh.tsv")),
                show_col_types = FALSE)
  img  <- sub("_dark2", "", d$image, fixed = TRUE)
  stim <- sub("_.*$", "", img); hand <- sub("^.*_", "", img)
  mdir <- c(R = "CW", L = "CCW", "0" = "0")[substr(stim, 1, 1)]
  ori  <- ifelse(nchar(stim) == 1, "0", substring(stim, 2))
  btn  <- toupper(substr(d$resp_button, 2, 2))
  rt   <- 1000 * d$resp_time
  corr <- ifelse(btn == "O", "no resp", ifelse(hand == btn, "correct", "incorrect"))
  non0 <- mdir != "0"
  m <- mean(rt[non0]); s <- sd(rt[non0])
  # sensitivity variant: 2-SD rule on correct, responded, non-0 trials only
  ok <- non0 & corr == "correct"
  m2 <- mean(rt[ok]); s2 <- sd(rt[ok])
  tibble(id = pid, phase = d$phase,
         chair = ifelse(d$rot_dir == "right", "CW", "CCW"),
         mental = unname(mdir), orient = ori, hand = hand, rt = rt, corr = corr,
         outlier = !(abs(rt - m) <= 2 * s),
         outlier_alt = !(abs(rt - m2) <= 2 * s2),
         sw_response = d$response)
}
df <- bind_rows(lapply(ids, build_one)) |>
  mutate(exclusion = corr != "correct" | outlier | mental == "0",
         exclusion_alt = corr != "correct" | outlier_alt | mental == "0",
         cue = case_when(orient %in% c("0", "45") ~ hand,
                         orient == "90" & mental == "CCW" ~ "L",
                         orient == "90" & mental == "CW" ~ "R",
                         orient == "135" & hand == "L" ~ "R",
                         TRUE ~ "L"))

res <- list(script = "verify_029.R", R = R.version.string,
            packages = sapply(c("afex", "lme4", "lmerTest", "emmeans", "effectsize", "car"),
                              function(p) as.character(packageVersion(p))))

shipped <- file.path(data_dir, "data", "processed", "data_processed_chair.csv")
if (file.exists(shipped)) {
  sh <- read_csv(shipped, show_col_types = FALSE)
  res$raw_to_processed <- list(
    rows = c(mine = nrow(df), shipped = nrow(sh)),
    rt_identical = isTRUE(all.equal(df$rt, sh$rt)),
    correctness_identical = all(df$corr == sh$correctness),
    outlier_identical = all(df$outlier == sh$outlier),
    exclusion_identical = all(df$exclusion == sh$exclusion),
    mental_identical = all(df$mental == as.character(sh$mental_rotation_direction)),
    chair_identical = all(df$chair == sh$chair_rotation_direction),
    color_cue_identical = all(df$cue == sh$color_cue))
}
res$software_response_by_phase <- as.data.frame.matrix(table(df$phase, df$sw_response))
res$error_rates_pct <- c(incorrect = round(100 * mean(df$corr == "incorrect"), 2),
                         no_response = round(100 * mean(df$corr == "no resp"), 2))

# ---- 2. ANOVAs ---------------------------------------------------------------
afex_options(es_aov = "pes", correction_aov = "GG")
tab <- function(a) {
  as.data.frame(anova(a, es = c("pes", "ges"), correction = "GG")) |>
    tibble::rownames_to_column("effect") |>
    transmute(effect, df1 = round(`num Df`, 2), df2 = round(`den Df`, 2), F = round(F, 3),
              p = signif(`Pr(>F)`, 4), pes = round(pes, 4), ges = round(ges, 4))
}
keep <- filter(df, !exclusion)
cm <- keep |> group_by(id, chair, mental, orient, phase) |> summarise(rt = mean(rt), .groups = "drop")
# Note: afex applies GG to every df1 > 1 effect; rstatix (used by the authors)
# applies it only when Mauchly's test is significant. Both are reported.
a1 <- aov_ez("id", "rt", filter(cm, phase == "acc"), within = c("chair", "mental", "orient"))
a2 <- aov_ez("id", "rt", filter(cm, phase == "dec"), within = c("chair", "mental", "orient"))
cm3 <- cm |> group_by(id, chair, mental, phase) |> summarise(rt = mean(rt), .groups = "drop")
a3 <- aov_ez("id", "rt", cm3, within = c("chair", "mental", "phase"))
res$A1_acc <- tab(a1); res$A2_dec <- tab(a2); res$A3_phase <- tab(a3)
sph <- function(a) {
  m <- unclass(suppressWarnings(summary(a$Anova, multivariate = FALSE))$sphericity.tests)
  data.frame(effect = rownames(m), W = round(m[, 1], 4), p = signif(m[, 2], 4), row.names = NULL)
}
res$mauchly <- list(A1 = sph(a1), A2 = sph(a2))

# ---- 3. confidence intervals the manuscript does not report ------------------
cong <- cm3 |> mutate(cong = ifelse(chair == mental, "congruent", "incongruent")) |>
  group_by(id, phase, cong) |> summarise(rt = mean(rt), .groups = "drop") |>
  pivot_wider(names_from = cong, values_from = rt) |> mutate(effect = incongruent - congruent)
res$congruency_effect_ms <- cong |> group_by(phase) |>
  summarise(M = mean(effect), lo = t.test(effect)$conf.int[1], hi = t.test(effect)$conf.int[2],
            t = unname(t.test(effect)$statistic), dz = mean(effect) / sd(effect), .groups = "drop") |>
  mutate(across(where(is.numeric), ~ round(.x, 3)))
res$pes_CI95 <- list(
  acc_interaction = as.data.frame(F_to_eta2(13.8564, 1, 19, ci = .95, alternative = "two.sided")),
  three_way       = as.data.frame(F_to_eta2(5.4004, 1, 19, ci = .95, alternative = "two.sided")),
  original_acc    = as.data.frame(F_to_eta2(7.7, 1, 17, ci = .95, alternative = "two.sided")))

# ---- 4. LMM (Table A4) --------------------------------------------------------
lm_dat <- keep |> mutate(cong = factor(ifelse(chair == mental, "congruent", "incongruent")),
                         orient = factor(orient), phase = factor(phase), id = factor(id))
op <- options(contrasts = c("contr.sum", "contr.poly"))
m <- lmerTest::lmer(log(rt) ~ orient * cong * phase + (1 + orient | id), data = lm_dat)
res$lmm_singular <- isSingular(m)
sat <- as.data.frame(anova(m, type = 3, ddf = "Satterthwaite"))
res$A4_lmm_satterthwaite <- sat |> tibble::rownames_to_column("effect") |>
  transmute(effect, df1 = NumDF, df2 = round(DenDF, 1), F = round(`F value`, 3), p = signif(`Pr(>F)`, 4))
if (use_kr) {
  kr <- as.data.frame(car::Anova(m, type = 3, test.statistic = "F"))
  res$A4_lmm_kenward_roger <- kr |> tibble::rownames_to_column("effect")
}
res$A4_pes <- as.data.frame(eta_squared(m, partial = TRUE))
emm <- emmeans(m, pairwise ~ cong | phase)
res$A4_posthoc <- as.data.frame(summary(emm$contrasts, infer = TRUE))
options(op)

# ---- 5. spatial compatibility (A5, A6, Table 7) -------------------------------
sc <- keep |> filter(orient != "90") |> group_by(id, cue, hand, chair, phase) |>
  summarise(rt = mean(rt), .groups = "drop")
res$A5_spatial_acc <- tab(aov_ez("id", "rt", filter(sc, phase == "acc"), within = c("cue", "hand", "chair")))
res$A6_spatial_dec <- tab(aov_ez("id", "rt", filter(sc, phase == "dec"), within = c("cue", "hand", "chair")))
res$table7 <- sc |> group_by(phase, cue, hand, chair) |>
  summarise(M = round(mean(rt)), SE = round(sd(rt) / sqrt(n())), .groups = "drop")

# ---- 6. sensitivity: outlier rule on correct trials only ----------------------
cm_alt <- filter(df, !exclusion_alt) |> group_by(id, chair, mental, orient, phase) |>
  summarise(rt = mean(rt), .groups = "drop")
res$sensitivity_outlier_correct_only <- list(
  A1_acc = tab(aov_ez("id", "rt", filter(cm_alt, phase == "acc"), within = c("chair", "mental", "orient"))),
  A2_dec = tab(aov_ez("id", "rt", filter(cm_alt, phase == "dec"), within = c("chair", "mental", "orient"))),
  excluded_pct = round(100 * mean(df$exclusion_alt[df$mental != "0"]), 2),
  excluded_pct_original_rule = round(100 * mean(df$exclusion[df$mental != "0"]), 2))

write_json(res, out_file, auto_unbox = TRUE, pretty = TRUE, digits = NA)
cat("\n== Raw -> processed:\n"); print(res$raw_to_processed)
cat("\n== A1 (acc)\n"); print(res$A1_acc)
cat("\n== A2 (dec)\n"); print(res$A2_dec)
cat("\n== A3 (phase)\n"); print(res$A3_phase)
cat("\n== Congruency effect (incongruent - congruent, ms) with 95% CI\n"); print(res$congruency_effect_ms)
cat("\n== A4 LMM (Satterthwaite)\n"); print(res$A4_lmm_satterthwaite)
if (use_kr) { cat("\n== A4 LMM (Kenward-Roger)\n"); print(res$A4_lmm_kenward_roger) }
cat("\n== A4 post-hoc\n"); print(res$A4_posthoc)
cat("\n== A5 / A6\n"); print(res$A5_spatial_acc); print(res$A6_spatial_dec)
cat("\n== Sensitivity (2-SD rule on correct trials only)\n"); print(res$sensitivity_outlier_correct_only)
cat("\nwrote", out_file, "\n")
