#!/usr/bin/env Rscript
# =============================================================================
# verify_001.R -- Independent R verification for R2 Initial Check 001
# Ibarra & Suri: "Perceptual Decoys Do Not Reliably Bias Choice:
# Boundary-Condition Evidence" (bioRxiv 10.1101/2025.11.02.686051, v2)
#
# Re-derives the analysis from the OSF "Data for R" sheet of
# MegafileTestTrials.xlsx with its own code (no author code is sourced), then
# recomputes with afex / effectsize the statistics reported in the manuscript:
#   * main 3 x 2 x 4 RM-ANOVA on accuracy (level x condition x orientation)
#   * level x condition paired t-tests
#   * orientation x condition and orientation x level paired t-tests
#   * two-way outcome x condition RM-ANOVA on reaction time (n = 47)
#   * separate correct / incorrect condition RM-ANOVAs
#   * correct / incorrect paired t-tests
#   * decoy-selection count and the descriptive M/SD values quoted in the text
#
# Usage:
#   Rscript verify_001.R --data "<path to DataForR.csv or the 'Data for R'
#     sheet exported as CSV>" [--out verification_results_r.json]
# The CSV is the "Data for R" tab of MegafileTestTrials.xlsx (see the
# Reproducibility Statement). No local paths are hard-coded.
# Packages: dplyr, tidyr, afex, effectsize, psych, jsonlite.
# =============================================================================
suppressPackageStartupMessages({
  library(dplyr); library(tidyr); library(afex); library(effectsize)
  library(psych); library(jsonlite)
})

args <- commandArgs(trailingOnly = TRUE)
get_arg <- function(flag, default = NULL) {
  i <- match(flag, args); if (is.na(i)) default else args[i + 1]
}
data_path <- get_arg("--data")
out_file  <- get_arg("--out", "verification_results_r.json")
if (is.null(data_path)) stop("--data <path to the 'Data for R' CSV> is required")

d <- read.csv(data_path, stringsAsFactors = TRUE)
afex_options(es_aov = "ges")

res <- list(script = "verify_001.R", R = R.version.string,
            packages = sapply(c("afex", "effectsize", "psych"), function(p) as.character(packageVersion(p))))

# ---- 0. shared helper: run the exact outlier / exclusion pipeline -------------
# Accuracy pipeline (as in Decoy.R): remove no-response (NA) rows, compute
# participant-level mean per cell, flag cells with |z|>3 within cell, drop those
# trial rows, then let afex drop participants listwise.
build_accuracy <- function(dat) {
  dat$Correct_or_Incorrect <- as.numeric(as.character(dat$Correct_or_Incorrect))
  dat$Correct_or_Incorrect[dat$Correct_or_Incorrect == "."] <- NA
  dat <- dat[!is.na(dat$Correct_or_Incorrect), ]
  sm <- dat %>% group_by(participantClean, Binned_Level, Condition, Big_Orientation) %>%
    summarise(mean_correct = mean(Correct_or_Incorrect), .groups = "drop")
  smf <- sm %>% group_by(Binned_Level, Condition, Big_Orientation) %>%
    mutate(cell_n = n(), cell_mean = mean(mean_correct, na.rm = TRUE),
           cell_sd = sd(mean_correct, na.rm = TRUE),
           z = (mean_correct - cell_mean) / cell_sd,
           outlier = cell_n >= 3 & is.finite(z) & abs(z) > 3) %>% ungroup()
  out <- smf %>% filter(outlier)
  to_drop <- out %>% select(participantClean, Binned_Level, Condition, Big_Orientation) %>% distinct()
  dat_no <- dat %>% anti_join(to_drop, by = c("participantClean", "Binned_Level", "Condition", "Big_Orientation"))
  list(data = dat_no, outliers = out)
}

# ---- 1. accuracy pipeline -----------------------------------------------------
acc <- build_accuracy(d)
res$accuracy_pipeline <- list(
  rows_total = nrow(d), rows_after_na = nrow(acc$data) + nrow(acc$outliers),
  outlier_cells = nrow(acc$outliers),
  outlier_participants = sort(unique(acc$outliers$participantClean)))
res$accuracy_pipeline$rows_after_na <- sum(!is.na(as.numeric(as.character(d$Correct_or_Incorrect))))

# remove the 8 listwise IDs and run the 3-way RM-ANOVA
excluded_acc <- c(15, 19, 20, 26, 33, 37, 45, 49)
d42 <- acc$data %>% filter(!participantClean %in% excluded_acc)
a_main <- aov_ez(id = "participantClean", dv = "Correct_or_Incorrect", data = d42,
                 within = c("Binned_Level", "Condition", "Big_Orientation"))
res$main_anova <- as.data.frame(anova(a_main, es = "ges")) |>
  tibble::rownames_to_column("effect") |>
  transmute(effect, df1 = round(`num Df`, 2), df2 = round(`den Df`, 2),
            F = round(F, 3), ges = round(ges, 4), p = signif(`Pr(>F)`, 4))
res$main_anova_n <- length(unique(d42$participantClean))

# ---- 2. level x condition paired t-tests (n = 42) -----------------------------
agg_lc <- d42 %>% group_by(participantClean, Binned_Level, Condition) %>%
  summarise(Mean_Accuracy = mean(Correct_or_Incorrect, na.rm = TRUE), .groups = "drop")
ttest_pair <- function(df, c1, c2, level) {
  sub <- df %>% filter(Binned_Level == level)
  a <- sub$Mean_Accuracy[sub$Condition == c1]
  b <- sub$Mean_Accuracy[sub$Condition == c2]
  keep <- !is.na(a) & !is.na(b)
  a <- a[keep]; b <- b[keep]
  diff <- a - b
  z <- (diff - mean(diff)) / sd(diff)
  drop <- which(abs(z) > 3)
  if (length(drop)) { a <- a[-drop]; b <- b[-drop]; diff <- diff[-drop] }
  tt <- t.test(a, b, paired = TRUE)
  dz <- mean(diff) / sd(diff)
  list(c1 = c1, c2 = c2, level = level, n = length(a), t = unname(tt$statistic),
       p = unname(tt$p.value), M1 = mean(a), SD1 = sd(a), M2 = mean(b), SD2 = sd(b),
       dz = dz, removed = length(drop))
}
res$level_condition_ttests <- list()
lv <- 1:4
pairs <- list(c("Baseline", "Congruent"), c("Baseline", "Incongruent"), c("Congruent", "Incongruent"))
for (L in lv) for (pr in pairs)
  res$level_condition_ttests[[paste0("L", L, "_", pr[1], "vs", pr[2])]] <-
    ttest_pair(agg_lc, pr[1], pr[2], L)

# ---- 3. orientation x condition paired t-tests (n = 42) -----------------------
agg_oc <- d42 %>% group_by(participantClean, Big_Orientation, Condition) %>%
  summarise(Mean_Accuracy = mean(Correct_or_Incorrect, na.rm = TRUE), .groups = "drop")
res$orientation_condition_ttests <- list()
for (cond in c("Baseline", "Congruent", "Incongruent")) {
  sub <- agg_oc %>% filter(Condition == cond)
  a <- sub$Mean_Accuracy[sub$Big_Orientation == "Tall"]
  b <- sub$Mean_Accuracy[sub$Big_Orientation == "Wide"]
  keep <- !is.na(a) & !is.na(b); a <- a[keep]; b <- b[keep]
  diff <- a - b; z <- (diff - mean(diff)) / sd(diff); drop <- which(abs(z) > 3)
  if (length(drop)) { a <- a[-drop]; b <- b[-drop]; diff <- diff[-drop] }
  tt <- t.test(a, b, paired = TRUE)
  res$orientation_condition_ttests[[cond]] <- list(cond = cond, n = length(a),
    t = unname(tt$statistic), p = unname(tt$p.value), M_tall = mean(a), SD_tall = sd(a),
    M_wide = mean(b), SD_wide = sd(b), dz = mean(diff) / sd(diff), removed = length(drop))
}

# ---- 4. orientation x level paired t-tests (n = 42) ---------------------------
agg_ol <- d42 %>% group_by(participantClean, Binned_Level, Big_Orientation) %>%
  summarise(Mean_Accuracy = mean(Correct_or_Incorrect, na.rm = TRUE), .groups = "drop")
res$orientation_level_ttests <- list()
for (L in lv) {
  sub <- agg_ol %>% filter(Binned_Level == L)
  a <- sub$Mean_Accuracy[sub$Big_Orientation == "Tall"]
  b <- sub$Mean_Accuracy[sub$Big_Orientation == "Wide"]
  keep <- !is.na(a) & !is.na(b); a <- a[keep]; b <- b[keep]
  diff <- a - b; z <- (diff - mean(diff)) / sd(diff); drop <- which(abs(z) > 3)
  if (length(drop)) { a <- a[-drop]; b <- b[-drop]; diff <- diff[-drop] }
  tt <- t.test(a, b, paired = TRUE)
  res$orientation_level_ttests[[paste0("L", L)]] <- list(level = L, n = length(a),
    t = unname(tt$statistic), p = unname(tt$p.value), M_tall = mean(a), SD_tall = sd(a),
    M_wide = mean(b), SD_wide = sd(b), dz = mean(diff) / sd(diff), removed = length(drop))
}

# ---- 5. reaction-time pipeline (n = 47) ---------------------------------------
build_rt <- function(dat) {
  dat$ReactionTime <- as.numeric(as.character(dat$ReactionTime))
  dat$ReactionTime[dat$ReactionTime == "."] <- NA
  dat$Correct_or_Incorrect <- as.numeric(as.character(dat$Correct_or_Incorrect))
  dat$Correct_or_Incorrect[dat$Correct_or_Incorrect == "."] <- NA
  dat <- dat[!is.na(dat$ReactionTime) & !is.na(dat$Correct_or_Incorrect), ]
  agg <- dat %>% group_by(participantClean, Condition, Correct_or_Incorrect) %>%
    summarise(Mean_ReactionTime = mean(ReactionTime, na.rm = TRUE), .groups = "drop")
  af <- agg %>% group_by(Condition, Correct_or_Incorrect) %>%
    mutate(cell_n = n(), cell_mean = mean(Mean_ReactionTime, na.rm = TRUE),
           cell_sd = sd(Mean_ReactionTime, na.rm = TRUE),
           z = (Mean_ReactionTime - cell_mean) / cell_sd,
           outlier = cell_n >= 3 & is.finite(z) & abs(z) > 3) %>% ungroup()
  out <- af %>% filter(outlier)
  to_drop <- out %>% select(participantClean, Condition, Correct_or_Incorrect) %>% distinct()
  dat_no <- dat %>% anti_join(to_drop, by = c("participantClean", "Condition", "Correct_or_Incorrect"))
  list(data = dat_no, outliers = out)
}
rt <- build_rt(d)
excluded_rt <- c(7, 12, 39)
d47 <- rt$data %>% filter(!participantClean %in% excluded_rt)
res$rt_pipeline <- list(rows_total = nrow(d), rows_after_na = nrow(rt$data) + nrow(rt$outliers),
                        outlier_cells = nrow(rt$outliers),
                        outlier_participants = sort(unique(rt$outliers$participantClean)))

# two-way RM-ANOVA on trial-level RT
a_rt <- aov_ez(id = "participantClean", dv = "ReactionTime", data = d47,
               within = c("Condition", "Correct_or_Incorrect"), fun_aggregate = mean)
res$rt_twoway <- as.data.frame(anova(a_rt, es = "ges")) |>
  tibble::rownames_to_column("effect") |>
  transmute(effect, df1 = round(`num Df`, 2), df2 = round(`den Df`, 2),
            F = round(F, 3), ges = round(ges, 4), p = signif(`Pr(>F)`, 4))

# separate correct / incorrect ANOVAs
res$rt_separate <- list()
for (oc in c(1, 0)) {
  sub <- d47 %>% filter(Correct_or_Incorrect == oc)
  sagg <- sub %>% group_by(participantClean, Condition) %>%
    summarise(Mean_ReactionTime = mean(ReactionTime, na.rm = TRUE), .groups = "drop")
  ac <- aov_ez(id = "participantClean", dv = "Mean_ReactionTime", data = sagg,
               within = "Condition", fun_aggregate = mean)
  res$rt_separate[[ifelse(oc == 1, "correct", "incorrect")]] <-
    as.data.frame(anova(ac, es = "ges")) |> tibble::rownames_to_column("effect") |>
    transmute(effect, df1 = round(`num Df`, 2), df2 = round(`den Df`, 2),
              F = round(F, 3), ges = round(ges, 4), p = signif(`Pr(>F)`, 4))
}

# ---- 6. correct / incorrect paired t-tests ------------------------------------
rt_ttest <- function(dat, c1, c2, oc) {
  sub <- dat %>% filter(Correct_or_Incorrect == oc)
  agg <- sub %>% group_by(participantClean, Condition) %>%
    summarise(MRT = mean(ReactionTime, na.rm = TRUE), .groups = "drop")
  a <- agg$MRT[agg$Condition == c1]; b <- agg$MRT[agg$Condition == c2]
  keep <- !is.na(a) & !is.na(b); a <- a[keep]; b <- b[keep]
  diff <- a - b; z <- (diff - mean(diff)) / sd(diff); drop <- which(abs(z) > 3)
  if (length(drop)) { a <- a[-drop]; b <- b[-drop]; diff <- diff[-drop] }
  tt <- t.test(a, b, paired = TRUE)
  list(c1 = c1, c2 = c2, outcome = oc, n = length(a), t = unname(tt$statistic),
       p = unname(tt$p.value), M1 = mean(a), SD1 = sd(a), M2 = mean(b), SD2 = sd(b),
       dz = mean(diff) / sd(diff), removed = length(drop))
}
res$rt_ttests <- list()
for (oc in c(1, 0)) for (pr in pairs) {
  lab <- paste0(ifelse(oc == 1, "correct", "incorrect"), "_", pr[1], "vs", pr[2])
  res$rt_ttests[[lab]] <- rt_ttest(d47, pr[1], pr[2], oc)
}

# ---- 7. decoy selection and overall accuracy ----------------------------------
res$decoy_selection <- list(
  total_trials = nrow(d),
  decoy_selected = sum(grepl("Decoy", d$Clicked, ignore.case = TRUE)),
  pct = round(100 * sum(grepl("Decoy", d$Clicked, ignore.case = TRUE)) / nrow(d), 5))
res$no_response_trials <- sum(is.na(as.numeric(as.character(d$Correct_or_Incorrect))))

write_json(res, out_file, auto_unbox = TRUE, pretty = TRUE, digits = NA)
cat("wrote", out_file, "\n")
