# Dual-language ReproAI verification script (base R) for Submission 028.
# Usage:
#   Rscript verify_028.R [path_to_open_access_data.csv] [output_json_path]

args <- commandArgs(trailingOnly = TRUE)

resolve_csv_path <- function(cli_arg) {
  if (!is.na(cli_arg) && nzchar(cli_arg) && file.exists(cli_arg)) {
    return(cli_arg)
  }
  candidates <- c(
    "submission_tmp/028/Open access data.csv",
    "../../../submission_tmp/028/Open access data.csv",
    "Open access data.csv"
  )
  for (c in candidates) {
    if (file.exists(c)) return(c)
  }
  stop("Pass the path to 'Open access data.csv' as the first CLI argument.")
}

csv_path <- resolve_csv_path(if (length(args) >= 1) args[1] else NA_character_)
out_path <- if (length(args) >= 2 && nzchar(args[2])) args[2] else file.path(dirname(sub("^--file=", "", grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE)[1])), "verification_results_r.json")
if (is.na(out_path) || !nzchar(out_path) || grepl("^NA/", out_path)) {
  out_path <- "verification_results_r.json"
}

df <- read.csv(csv_path, na.strings = c("", " ", "  "), stringsAsFactors = FALSE)
for (cn in names(df)) {
  df[[cn]] <- suppressWarnings(as.numeric(df[[cn]]))
}
orig_cols <- ncol(df)

# Minimal self-contained JSON serializer (base R, zero external package deps)
to_json <- function(x, indent = 0) {
  pad <- paste(rep("  ", indent), collapse = "")
  pad_in <- paste(rep("  ", indent + 1), collapse = "")
  if (is.null(x)) return("null")
  if (is.list(x)) {
    nms <- names(x)
    if (is.null(nms)) {
      if (length(x) == 0) return("[]")
      parts <- vapply(x, function(el) paste0(pad_in, to_json(el, indent + 1)), character(1))
      return(paste0("[\n", paste(parts, collapse = ",\n"), "\n", pad, "]"))
    } else {
      if (length(x) == 0) return("{}")
      parts <- vapply(seq_along(x), function(i) {
        paste0(pad_in, '"', nms[i], '": ', to_json(x[[i]], indent + 1))
      }, character(1))
      return(paste0("{\n", paste(parts, collapse = ",\n"), "\n", pad, "}"))
    }
  }
  if (length(x) > 1) {
    parts <- vapply(as.list(x), function(el) to_json(el, indent + 1), character(1))
    return(paste0("[", paste(parts, collapse = ", "), "]"))
  }
  if (is.logical(x)) {
    if (is.na(x)) return("null")
    return(if (x) "true" else "false")
  }
  if (is.numeric(x)) {
    if (is.na(x) || is.nan(x)) return("null")
    return(formatC(x, digits = 12, format = "g"))
  }
  s <- as.character(x)
  s <- gsub("\\\\", "\\\\\\\\", s)
  s <- gsub('"', '\\\\"', s)
  return(paste0('"', s, '"'))
}

cronbach_alpha <- function(dat, cols) {
  sub <- dat[complete.cases(dat[, cols, drop = FALSE]), cols, drop = FALSE]
  k <- length(cols)
  item_vars <- sum(apply(sub, 2, var))
  tot_var <- var(rowSums(sub))
  alpha <- (k / (k - 1)) * (1 - item_vars / tot_var)
  list(n = nrow(sub), k = k, alpha = round(alpha, 6))
}

spss_skew_kurt <- function(x) {
  x <- x[!is.na(x)]
  n <- length(x)
  m <- mean(x)
  sd_x <- sd(x)
  z <- (x - m) / sd_x
  g1 <- (n / ((n - 1) * (n - 2))) * sum(z^3)
  g2 <- (n * (n + 1) / ((n - 1) * (n - 2) * (n - 3))) * sum(z^4) -
    (3 * (n - 1)^2 / ((n - 2) * (n - 3)))
  list(n = n, skewness_G1 = round(g1, 6), kurtosis_G2 = round(g2, 6))
}

pearson_with_ci <- function(dat, col1, col2) {
  sub <- dat[complete.cases(dat[, c(col1, col2), drop = FALSE]), c(col1, col2), drop = FALSE]
  n <- nrow(sub)
  ct <- cor.test(sub[[col1]], sub[[col2]], conf.level = 0.95)
  list(
    n = n,
    df = n - 2L,
    r = round(unname(ct$estimate), 6),
    ci_low = round(unname(ct$conf.int[1]), 6),
    ci_high = round(unname(ct$conf.int[2]), 6),
    p = unname(ct$p.value)
  )
}

run_ols <- function(dat, y_col, x_cols) {
  sub <- dat[complete.cases(dat[, c(y_col, x_cols), drop = FALSE]), c(y_col, x_cols), drop = FALSE]
  n <- nrow(sub)
  k <- length(x_cols)
  df_resid <- n - k - 1L
  fml <- as.formula(paste(y_col, "~", paste(x_cols, collapse = " + ")))
  fit <- lm(fml, data = sub)
  sm <- summary(fit)
  cf <- sm$coefficients
  ci <- confint(fit, level = 0.95)
  sd_y <- sd(sub[[y_col]])
  fstat <- sm$fstatistic
  f_p <- pf(fstat[1], fstat[2], fstat[3], lower.tail = FALSE)
  t_crit <- qt(0.975, df = df_resid)

  terms <- list()
  row_names <- c("(Intercept)", x_cols)
  out_names <- c("Intercept", x_cols)
  for (i in seq_along(row_names)) {
    rn <- row_names[i]
    on <- out_names[i]
    if (rn == "(Intercept)") {
      beta_std <- NULL
      beta_lo <- NULL
      beta_hi <- NULL
    } else {
      scale_fac <- sd(sub[[rn]]) / sd_y
      b_s <- unname(cf[rn, "Estimate"]) * scale_fac
      se_s <- unname(cf[rn, "Std. Error"]) * scale_fac
      beta_std <- round(b_s, 6)
      beta_lo <- round(b_s - t_crit * se_s, 6)
      beta_hi <- round(b_s + t_crit * se_s, 6)
    }
    terms[[on]] <- list(
      B = round(unname(cf[rn, "Estimate"]), 6),
      SE = round(unname(cf[rn, "Std. Error"]), 6),
      ci_low = round(unname(ci[rn, 1]), 6),
      ci_high = round(unname(ci[rn, 2]), 6),
      t = round(unname(cf[rn, "t value"]), 6),
      p = unname(cf[rn, "Pr(>|t|)"]),
      beta = beta_std,
      beta_ci_low = beta_lo,
      beta_ci_high = beta_hi
    )
  }

  list(
    outcome = y_col,
    n = n,
    df_model = k,
    df_resid = df_resid,
    r2 = round(sm$r.squared, 6),
    adj_r2 = round(sm$adj.r.squared, 6),
    f_stat = round(unname(fstat[1]), 6),
    f_p = unname(f_p),
    terms = terms
  )
}

std_beta_wald_contrasts <- function(dat, y_col, x_cols) {
  sub <- dat[complete.cases(dat[, c(y_col, x_cols), drop = FALSE]), c(y_col, x_cols), drop = FALSE]
  n <- nrow(sub)
  df_resid <- n - length(x_cols) - 1L
  zsub <- as.data.frame(lapply(sub, function(v) (v - mean(v)) / sd(v)))
  fml <- as.formula(paste(y_col, "~", paste(x_cols, collapse = " + ")))
  fit <- lm(fml, data = zsub)
  b <- coef(fit)
  vc <- vcov(fit)
  t_crit <- qt(0.975, df = df_resid)

  pairs <- list(
    online_minus_fam = "active_sm_fam",
    online_minus_passive = "passive_sm"
  )
  out <- list()
  for (lbl in names(pairs)) {
    ot <- pairs[[lbl]]
    diff <- unname(b["active_sm_online"] - b[ot])
    se_d <- sqrt(unname(vc["active_sm_online", "active_sm_online"] + vc[ot, ot] - 2 * vc["active_sm_online", ot]))
    t_d <- diff / se_d
    p_d <- 2 * pt(abs(t_d), df = df_resid, lower.tail = FALSE)
    out[[lbl]] <- list(
      n = n,
      df = df_resid,
      d_beta = round(diff, 6),
      se = round(se_d, 6),
      ci_low = round(diff - t_crit * se_d, 6),
      ci_high = round(diff + t_crit * se_d, 6),
      t = round(t_d, 6),
      p = p_d
    )
  }
  out
}

steiger_dependent_r <- function(dat, y_col, x1_col, x2_col) {
  sub <- dat[complete.cases(dat[, c(y_col, x1_col, x2_col), drop = FALSE]), c(y_col, x1_col, x2_col), drop = FALSE]
  n <- nrow(sub)
  r12 <- cor(sub[[y_col]], sub[[x1_col]])
  r13 <- cor(sub[[y_col]], sub[[x2_col]])
  r23 <- cor(sub[[x1_col]], sub[[x2_col]])
  r_bar <- 0.5 * (r12 + r13)
  f_val <- min((1 - r23) / (2 * (1 - r_bar^2)), 1)
  h_val <- (1 - f_val * r_bar^2) / (1 - r_bar^2)
  z_stat <- (atanh(r12) - atanh(r13)) * sqrt((n - 3) / (2 * (1 - r23) * h_val))
  p_val <- 2 * pnorm(abs(z_stat), lower.tail = FALSE)
  list(
    n = n,
    r_online = round(r12, 6),
    r_other = round(r13, 6),
    r_predictors = round(r23, 6),
    z = round(z_stat, 6),
    p = p_val
  )
}

passive_cols <- paste0("smcsq_", 1:8)
online_cols <- paste0("smcsq_", 10:15)
fam_cols <- paste0("smcsq_", 16:22)

row_mean_na <- function(dat, cols) {
  mat <- as.matrix(dat[, cols, drop = FALSE])
  apply(mat, 1, function(r) if (all(is.na(r))) NA_real_ else mean(r, na.rm = TRUE))
}

row_sum_mincount <- function(dat, cols) {
  mat <- as.matrix(dat[, cols, drop = FALSE])
  apply(mat, 1, function(r) if (all(is.na(r))) NA_real_ else sum(r, na.rm = TRUE))
}

df$passive_sm <- row_mean_na(df, passive_cols)
df$active_sm_online <- row_mean_na(df, online_cols)
df$active_sm_fam <- row_mean_na(df, fam_cols)

demographics <- list(
  N = nrow(df),
  cols = orig_cols,
  bipoc_1_n = sum(df$BIPOC == 1, na.rm = TRUE),
  bipoc_1_pct = round(mean(df$BIPOC == 1, na.rm = TRUE) * 100, 4),
  bipoc_0_n = sum(df$BIPOC == 0, na.rm = TRUE),
  bipoc_0_pct = round(mean(df$BIPOC == 0, na.rm = TRUE) * 100, 4),
  gender_0_n = sum(df$gender == 0, na.rm = TRUE),
  gender_0_pct = round(mean(df$gender == 0, na.rm = TRUE) * 100, 4),
  gender_1_n = sum(df$gender == 1, na.rm = TRUE),
  gender_2_n = sum(df$gender == 2, na.rm = TRUE),
  lgbtq_1_n = sum(df$LGBTQ == 1, na.rm = TRUE),
  lgbtq_1_pct = round(mean(df$LGBTQ == 1, na.rm = TRUE) * 100, 4),
  age_n = sum(!is.na(df$age)),
  age_mean = round(mean(df$age, na.rm = TRUE), 6),
  age_sd = round(sd(df$age, na.rm = TRUE), 6),
  college_1_n = sum(df$college == 1, na.rm = TRUE),
  college_2_n = sum(df$college == 2, na.rm = TRUE),
  college_enrolled_n = sum(df$college %in% c(1, 2), na.rm = TRUE),
  college_enrolled_pct = round(mean(df$college %in% c(1, 2), na.rm = TRUE) * 100, 4),
  college_3_n = sum(df$college == 3, na.rm = TRUE),
  college_3_pct = round(mean(df$college == 3, na.rm = TRUE) * 100, 4),
  howlongcollege_n = sum(!is.na(df$howlongcollege)),
  howlongcollege_3_n = sum(df$howlongcollege == 3, na.rm = TRUE),
  howlongcollege_3_of_134_pct = round(sum(df$howlongcollege == 3, na.rm = TRUE) / sum(!is.na(df$howlongcollege)) * 100, 4),
  howlongcollege_3_of_140_pct = round(sum(df$howlongcollege == 3, na.rm = TRUE) / 140 * 100, 4),
  howlongcollege_3_of_141_pct = round(sum(df$howlongcollege == 3, na.rm = TRUE) / nrow(df) * 100, 4)
)

ders_subscale_items <- list(
  nonacceptance = c("DERS_11_angry_NONACCEPT", "DERS_12_embarrassed_NONACCEPT", "DERS_21_ashamed_NONACCEPT",
                    "DERS_23_weak_NONACCEPT", "DERS_25_guilty_NONACCEPT", "DERS_29_irritatied_NONACCEPT"),
  goals = c("DERS_13_dif_work_done_GOAL", "DERS_18_dif_focus_GOAL", "DERS_20_still_get_done_GOAL",
            "DERS_26_dif_concentrate_GOAL", "DERS_33_dif_think_GOAL"),
  impulse = c("DERS_3_overwhelm_feel_IMPUL", "DERS_14_out_of_control_IMPUL", "DERS_19_out_of_control_IMPUL",
              "DERS_24_remain_cntrl_IMPUL", "DERS_27_dif_cntrol_bx_IMPUL", "DERS_32_lose_cntrl_IMPUL"),
  awareness = c("DERS_2_pay_attent_feel_AWAR", "DERS_6_attent_feel_AWAR", "DERS_8_care_feel_AWAR",
                "DERS_10_acknowl_emot_AWAR", "DERS_17_valid_AWAR", "DERS_34_figure_out_AWARE"),
  strategies = c("DERS_15_remain_long_time_STRAT", "DERS_16_depress_STRAT", "DERS_22_feel_better_STRAT",
                 "DERS_28_nothing_feel_better_STRAT", "DERS_30_bad_abt_self_STRAT", "DERS_31_wallow_STRAT",
                 "DERS_35_long_time_to_feel_better_STRAT", "DERS_36_emo_overwhelm_STRAT"),
  clarity = c("DERS_1_clear_feel_CLAR", "DERS_4_no_idea_feel_CLAR", "DERS_5_diff_sense_feel_CLAR",
              "DERS_7_know_feel_CLAR", "DERS_9_confuse_feel_CLAR")
)
ders_rev_cols <- c(
  "DERS_1_clear_feel_CLAR", "DERS_2_pay_attent_feel_AWAR", "DERS_6_attent_feel_AWAR",
  "DERS_7_know_feel_CLAR", "DERS_8_care_feel_AWAR", "DERS_10_acknowl_emot_AWAR",
  "DERS_17_valid_AWAR", "DERS_20_still_get_done_GOAL", "DERS_22_feel_better_STRAT",
  "DERS_24_remain_cntrl_IMPUL", "DERS_34_figure_out_AWARE"
)

emot_cols <- paste0("rEmotEx_", 1:5)
cyn_cols <- paste0("rCynicism_", 1:5)
raw_eff_cols <- paste0("rProf_eff_", 1:6)
eff_cols <- paste0("rrProf_eff_", 1:6)
psqi_comp_cols <- paste0("PSQI_", 1:7)

# PSQI Component 5 audit: 10-item (5a-5j shipped bug) vs 9-item (5b-5j Buysse et al. 1989)
c5_10_cols <- paste0("rSleep_5a_j_1_", 1:10)
c5_9_cols <- paste0("rSleep_5a_j_1_", 2:10)

recode_c5 <- function(s_vec) {
  ifelse(is.na(s_vec), NA_real_,
         ifelse(s_vec == 0, 0,
                ifelse(s_vec <= 9, 1,
                       ifelse(s_vec <= 18, 2, 3))))
}

nmiss_10 <- rowSums(is.na(df[, c5_10_cols, drop = FALSE]))
s10 <- row_sum_mincount(df, c5_10_cols)
s10[nmiss_10 > 1] <- NA_real_
c5_10 <- recode_c5(s10)

nmiss_9 <- rowSums(is.na(df[, c5_9_cols, drop = FALSE]))
s9 <- row_sum_mincount(df, c5_9_cols)
s9[nmiss_9 > 1] <- NA_real_
c5_9 <- recode_c5(s9)

df$PSQI_5_fixed9 <- c5_9
psqi_comp_fixed9_cols <- c("PSQI_1", "PSQI_2", "PSQI_3", "PSQI_4", "PSQI_5_fixed9", "PSQI_6", "PSQI_7")
nmiss_psqi_fixed9 <- rowSums(is.na(df[, psqi_comp_fixed9_cols, drop = FALSE]))
psqi_fixed9_raw <- row_sum_mincount(df, psqi_comp_fixed9_cols)
psqi_fixed9_raw[nmiss_psqi_fixed9 > 2] <- NA_real_
df$PSQI_sum_fixed9 <- psqi_fixed9_raw

alphas <- list(
  passive_sm = cronbach_alpha(df, passive_cols),
  active_sm_online = cronbach_alpha(df, online_cols),
  active_sm_fam = cronbach_alpha(df, fam_cols),
  gad7 = cronbach_alpha(df, paste0("rAnx_", 1:7)),
  phq8 = cronbach_alpha(df, paste0("PHQ_", 1:8)),
  negaffect = cronbach_alpha(df, c("rPID_8", "rPID_9", "rPID_10", "rPID_11", "rPID_15")),
  ders_nonacceptance = cronbach_alpha(df, ders_subscale_items$nonacceptance),
  ders_goals = cronbach_alpha(df, ders_subscale_items$goals),
  ders_impulse = cronbach_alpha(df, ders_subscale_items$impulse),
  ders_awareness = cronbach_alpha(df, ders_subscale_items$awareness),
  ders_strategies = cronbach_alpha(df, ders_subscale_items$strategies),
  ders_clarity = cronbach_alpha(df, ders_subscale_items$clarity),
  ders_6subscale = cronbach_alpha(df, names(ders_subscale_items)),
  mbi_emotex = cronbach_alpha(df, emot_cols),
  mbi_cynicism = cronbach_alpha(df, cyn_cols),
  mbi_acadeff = cronbach_alpha(df, eff_cols),
  mbi_16item = cronbach_alpha(df, c(emot_cols, cyn_cols, eff_cols)),
  psqi_7comp = cronbach_alpha(df, psqi_comp_cols),
  psqi_7comp_fixed9 = cronbach_alpha(df, psqi_comp_fixed9_cols)
)

df_double_rev <- df
for (c in ders_rev_cols) df_double_rev[[c]] <- 6 - df_double_rev[[c]]

max_diff_no_recode <- list()
max_diff_with_recode <- list()
unrounded_mat <- list()
for (sub_name in names(ders_subscale_items)) {
  cols <- ders_subscale_items[[sub_name]]
  m_no <- row_mean_na(df, cols)
  m_re <- row_mean_na(df_double_rev, cols)
  unrounded_mat[[sub_name]] <- m_no
  max_diff_no_recode[[sub_name]] <- round(max(abs(m_no - df[[sub_name]]), na.rm = TRUE), 6)
  max_diff_with_recode[[sub_name]] <- round(max(abs(m_re - df[[sub_name]]), na.rm = TRUE), 6)
}
unrounded_df <- as.data.frame(unrounded_mat)
df$DERS_full_scale_sum_unrounded <- row_sum_mincount(unrounded_df, names(ders_subscale_items))

prof_diffs_6 <- vapply(1:6, function(i) {
  max(abs(df[[paste0("rrProf_eff_", i)]] - (6 - df[[paste0("rProf_eff_", i)]])), na.rm = TRUE)
}, numeric(1))
prof_diffs_7 <- vapply(1:6, function(i) {
  max(abs(df[[paste0("rrProf_eff_", i)]] - (7 - df[[paste0("rProf_eff_", i)]])), na.rm = TRUE)
}, numeric(1))

ders_reverse_check <- list(
  max_abs_diff_no_recode = max_diff_no_recode,
  max_abs_diff_with_recode = max_diff_with_recode,
  awareness_shipped_mean = round(mean(df$awareness, na.rm = TRUE), 6),
  awareness_double_reversed_mean = round(mean(row_mean_na(df_double_rev, ders_subscale_items$awareness), na.rm = TRUE), 6),
  ders_full_scale_sum_diff_unrounded_max = round(max(abs(df$DERS_full_scale_sum_unrounded - df$DERS_full_scale_sum), na.rm = TRUE), 6),
  rProf_eff_vs_rrProf_eff_6minus_max_diff = round(max(prof_diffs_6), 6),
  rProf_eff_plus_rrProf_eff_minus7_max_diff = round(max(prof_diffs_7), 6)
)

anx_phq_cor <- pearson_with_ci(df, "Anx_sum", "PHQ_sum")
valid_psqi <- df$PSQI_sum[!is.na(df$PSQI_sum)]

internals_and_cutoffs <- list(
  r_anx_phq = anx_phq_cor$r,
  df_anx_phq = anx_phq_cor$df,
  ci_low_anx_phq = anx_phq_cor$ci_low,
  ci_high_anx_phq = anx_phq_cor$ci_high,
  p_anx_phq = anx_phq_cor$p,
  n_anx_phq = anx_phq_cor$n,
  int_sx_distribution = spss_skew_kurt(df$int_sx),
  gad7_mild_5_9_n = sum(df$Anx_sum >= 5 & df$Anx_sum <= 9, na.rm = TRUE),
  gad7_mod_10_14_n = sum(df$Anx_sum >= 10 & df$Anx_sum <= 14, na.rm = TRUE),
  gad7_sev_15_plus_n = sum(df$Anx_sum >= 15, na.rm = TRUE),
  phq8_major_10_19_n = sum(df$PHQ_sum >= 10 & df$PHQ_sum <= 19, na.rm = TRUE),
  phq8_sev_20_plus_n = sum(df$PHQ_sum >= 20, na.rm = TRUE),
  psqi_valid_n = length(valid_psqi),
  psqi_gt5_n = sum(valid_psqi > 5),
  psqi_gt5_pct_valid = round(mean(valid_psqi > 5) * 100, 4),
  psqi_gt5_pct_total = round(sum(valid_psqi > 5) / nrow(df) * 100, 4),
  psqi_ge5_n = sum(valid_psqi >= 5),
  psqi_ge5_pct_valid = round(mean(valid_psqi >= 5) * 100, 4),
  psqi_ge5_pct_total = round(sum(valid_psqi >= 5) / nrow(df) * 100, 4),
  hab_sleep_eff_gt100_n = sum(df$hab_sleep_eff > 100, na.rm = TRUE),
  unmapped_sleep1_ids = as.list(df$ID[!is.na(df$Sleep_1) & !(df$Sleep_1 %in% 16:24)]),
  unmapped_sleep3_ids = as.list(df$ID[!is.na(df$Sleep_3) & !(df$Sleep_3 %in% c(1:9, 12))])
)

t1_vars <- c(
  "passive_sm", "active_sm_fam", "active_sm_online", "int_sx",
  "negaffect_sum", "DERS_full_scale_sum", "PSQI_sum", "burnout_total_sum"
)
table1_descriptives <- list()
for (v in t1_vars) {
  s <- df[[v]][!is.na(df[[v]])]
  table1_descriptives[[v]] <- list(
    n = length(s),
    mean = round(mean(s), 6),
    sd = round(sd(s), 6),
    min = round(min(s), 6),
    max = round(max(s), 6)
  )
}

table1_correlations <- list()
for (i in seq_len(length(t1_vars) - 1)) {
  for (j in (i + 1):length(t1_vars)) {
    v1 <- t1_vars[i]
    v2 <- t1_vars[j]
    table1_correlations[[paste0(v1, "__x__", v2)]] <- pearson_with_ci(df, v1, v2)
  }
}

focal_correlations <- list(
  passive_sm__x__active_sm_fam = pearson_with_ci(df, "passive_sm", "active_sm_fam"),
  active_sm_online__x__int_sx = pearson_with_ci(df, "active_sm_online", "int_sx"),
  active_sm_online__x__negaffect_sum = pearson_with_ci(df, "active_sm_online", "negaffect_sum"),
  active_sm_online__x__DERS_full_scale_sum = pearson_with_ci(df, "active_sm_online", "DERS_full_scale_sum"),
  active_sm_online__x__PSQI_sum = pearson_with_ci(df, "active_sm_online", "PSQI_sum"),
  active_sm_online__x__PSQI_sum_fixed9 = pearson_with_ci(df, "active_sm_online", "PSQI_sum_fixed9"),
  active_sm_online__x__burnout_total_sum = pearson_with_ci(df, "active_sm_online", "burnout_total_sum"),
  active_sm_fam__x__active_sm_online = pearson_with_ci(df, "active_sm_fam", "active_sm_online"),
  passive_sm__x__active_sm_online = pearson_with_ci(df, "passive_sm", "active_sm_online"),
  Anx_sum__x__PHQ_sum = anx_phq_cor
)

x_cols <- c("passive_sm", "active_sm_fam", "active_sm_online")
regressions <- list(
  Table2_int_sx = run_ols(df, "int_sx", x_cols),
  Table3_negaffect_sum = run_ols(df, "negaffect_sum", x_cols),
  Table4_DERS_full_scale_sum_csv = run_ols(df, "DERS_full_scale_sum", x_cols),
  Table4_DERS_full_scale_sum_unrounded = run_ols(df, "DERS_full_scale_sum_unrounded", x_cols),
  Table5_PSQI_sum = run_ols(df, "PSQI_sum", x_cols),
  Table5_PSQI_sum_fixed9 = run_ols(df, "PSQI_sum_fixed9", x_cols),
  Table6_burnout_total_sum = run_ols(df, "burnout_total_sum", x_cols)
)

# PSQI Component 5 detailed comparison
both_c5 <- !is.na(df$sleep_dist_final) & !is.na(c5_9)
changed_mask <- both_c5 & (df$sleep_dist_final != c5_9)
valid_psqi_fixed9 <- df$PSQI_sum_fixed9[!is.na(df$PSQI_sum_fixed9)]

psqi_component5_audit <- list(
  shipped_10item_recomp_max_abs_diff = round(max(abs(c5_10[both_c5] - df$sleep_dist_final[both_c5])), 6),
  valid_c5_n = sum(both_c5),
  c5_changed_n = sum(changed_mask),
  c5_changed_pct = round(sum(changed_mask) / sum(both_c5) * 100, 4),
  c5_changed_ids = as.list(df$ID[changed_mask]),
  shipped_psqi_sum = list(
    n = length(valid_psqi),
    mean = round(mean(valid_psqi), 6),
    sd = round(sd(valid_psqi), 6),
    min = round(min(valid_psqi), 6),
    max = round(max(valid_psqi), 6),
    gt5_n = sum(valid_psqi > 5),
    gt5_pct_valid = round(mean(valid_psqi > 5) * 100, 4),
    ge5_n = sum(valid_psqi >= 5),
    ge5_pct_valid = round(mean(valid_psqi >= 5) * 100, 4)
  ),
  fixed9_psqi_sum = list(
    n = length(valid_psqi_fixed9),
    mean = round(mean(valid_psqi_fixed9), 6),
    sd = round(sd(valid_psqi_fixed9), 6),
    min = round(min(valid_psqi_fixed9), 6),
    max = round(max(valid_psqi_fixed9), 6),
    gt5_n = sum(valid_psqi_fixed9 > 5),
    gt5_pct_valid = round(mean(valid_psqi_fixed9 > 5) * 100, 4),
    ge5_n = sum(valid_psqi_fixed9 >= 5),
    ge5_pct_valid = round(mean(valid_psqi_fixed9 >= 5) * 100, 4)
  ),
  cor_active_sm_online_shipped = focal_correlations$active_sm_online__x__PSQI_sum,
  cor_active_sm_online_fixed9 = focal_correlations$active_sm_online__x__PSQI_sum_fixed9,
  table5_ols_fixed9 = regressions$Table5_PSQI_sum_fixed9,
  n_miss_psqi_counts_all = list(
    miss_0 = sum(df$N_miss_PSQI == 0, na.rm = TRUE),
    miss_1 = sum(df$N_miss_PSQI == 1, na.rm = TRUE),
    miss_2 = sum(df$N_miss_PSQI == 2, na.rm = TRUE),
    miss_3 = sum(df$N_miss_PSQI == 3, na.rm = TRUE),
    miss_7 = sum(df$N_miss_PSQI == 7, na.rm = TRUE)
  ),
  valid_psqi_with_1_or_2_missing_n = sum(df$N_miss_PSQI[!is.na(df$PSQI_sum)] %in% c(1, 2)),
  valid_psqi_with_1_or_2_missing_pct = round(mean(df$N_miss_PSQI[!is.na(df$PSQI_sum)] %in% c(1, 2)) * 100, 4)
)

# MBI reversal & subscale checks
mbi_all_raw <- as.matrix(df[, c(emot_cols, cyn_cols, raw_eff_cols), drop = FALSE])
burn_complete <- complete.cases(df[, c(emot_cols, cyn_cols, eff_cols)])

mbi_reversal_and_subscales <- list(
  raw_item_min = round(min(mbi_all_raw, na.rm = TRUE), 6),
  raw_item_max = round(max(mbi_all_raw, na.rm = TRUE), 6),
  theoretical_16item_min = 16L,
  theoretical_16item_max = 96L,
  observed_total_min_all = round(min(df$burnout_total_sum, na.rm = TRUE), 6),
  observed_total_min_complete16 = round(min(df$burnout_total_sum[burn_complete], na.rm = TRUE), 6),
  rProf_plus_rrProf_minus7_max_abs_diff = round(max(prof_diffs_7), 6),
  correlations = list(
    acad_eff_sum__x__EmotEx_sum = pearson_with_ci(df, "acad_eff_sum", "EmotEx_sum"),
    acad_eff_sum__x__cynicism_sum = pearson_with_ci(df, "acad_eff_sum", "cynicism_sum"),
    EmotEx_sum__x__cynicism_sum = pearson_with_ci(df, "EmotEx_sum", "cynicism_sum"),
    active_sm_online__x__acad_eff_sum = pearson_with_ci(df, "active_sm_online", "acad_eff_sum"),
    active_sm_online__x__EmotEx_sum = pearson_with_ci(df, "active_sm_online", "EmotEx_sum"),
    active_sm_online__x__cynicism_sum = pearson_with_ci(df, "active_sm_online", "cynicism_sum")
  )
)

# GAD-7 & PHQ-8 item/sum checks
anx_item_cols <- paste0("rAnx_", 1:7)
phq_item_cols <- paste0("PHQ_", 1:8)
anx_cmat <- cor(df[, anx_item_cols], use = "pairwise.complete.obs")
phq_cmat <- cor(df[, phq_item_cols], use = "pairwise.complete.obs")
anx_upper <- anx_cmat[upper.tri(anx_cmat)]
phq_upper <- phq_cmat[upper.tri(phq_cmat)]

check_targets <- c(
  "passive_sm", "active_sm_fam", "active_sm_online", "negaffect_sum",
  "DERS_full_scale_sum", "PSQI_sum", "PSQI_sum_fixed9", "burnout_total_sum"
)
anx_sum_cors <- list()
phq_sum_cors <- list()
for (tg in check_targets) {
  anx_sum_cors[[tg]] <- pearson_with_ci(df, "Anx_sum", tg)
  phq_sum_cors[[tg]] <- pearson_with_ci(df, "PHQ_sum", tg)
}

gad7_phq8_checks <- list(
  gad7_item_min = round(min(as.matrix(df[, anx_item_cols]), na.rm = TRUE), 6),
  gad7_item_max = round(max(as.matrix(df[, anx_item_cols]), na.rm = TRUE), 6),
  gad7_min_pairwise_r = round(min(anx_upper), 6),
  gad7_max_pairwise_r = round(max(anx_upper), 6),
  phq8_item_min = round(min(as.matrix(df[, phq_item_cols]), na.rm = TRUE), 6),
  phq8_item_max = round(max(as.matrix(df[, phq_item_cols]), na.rm = TRUE), 6),
  phq8_min_pairwise_r = round(min(phq_upper), 6),
  phq8_max_pairwise_r = round(max(phq_upper), 6),
  anx_sum_correlations = anx_sum_cors,
  phq_sum_correlations = phq_sum_cors
)

# H1 replication comparison vs Schwartz et al. (2024) & sensitivity power
h1_obs <- focal_correlations$active_sm_online__x__int_sx
h1_sub <- df[complete.cases(df[, c("active_sm_online", "int_sx")]), c("active_sm_online", "int_sx")]
r_h1_exact <- cor(h1_sub$active_sm_online, h1_sub$int_sx)
n_h1 <- nrow(h1_sub)
n_ref <- 426L
se_2samp <- sqrt(1 / (n_h1 - 3) + 1 / (n_ref - 3))
z_vs_22 <- (atanh(r_h1_exact) - atanh(0.22)) / se_2samp
z_vs_27 <- (atanh(r_h1_exact) - atanh(0.27)) / se_2samp

z_crit <- qnorm(0.975)
t_crit_h1 <- qt(0.975, df = n_h1 - 2)

power_fisher_z <- function(r_true, n_val) {
  zb <- atanh(r_true) * sqrt(n_val - 3)
  pnorm(zb - z_crit) + pnorm(-zb - z_crit)
}

power_exact_t <- function(r_true, n_val) {
  ncp <- r_true / sqrt(1 - r_true^2) * sqrt(n_val - 2)
  pt(t_crit_h1, df = n_val - 2, ncp = ncp, lower.tail = FALSE) +
    pt(-t_crit_h1, df = n_val - 2, ncp = ncp, lower.tail = TRUE)
}

r80_fisher <- tanh((z_crit + qnorm(0.80)) / sqrt(n_h1 - 3))
r80_exact_t <- uniroot(function(r_val) power_exact_t(r_val, n_h1) - 0.80, interval = c(0.01, 0.50), tol = 1e-10)$root

h1_replication_and_power <- list(
  observed = h1_obs,
  fisher_z_vs_schwartz_r22_N426 = list(
    r_ref = 0.22,
    n_ref = n_ref,
    z = round(z_vs_22, 6),
    p = 2 * pnorm(abs(z_vs_22), lower.tail = FALSE)
  ),
  fisher_z_vs_schwartz_r27_N426 = list(
    r_ref = 0.27,
    n_ref = n_ref,
    z = round(z_vs_27, 6),
    p = 2 * pnorm(abs(z_vs_27), lower.tail = FALSE)
  ),
  sensitivity_power_n139_alpha05_twotailed = list(
    power_r22_fisher_z = round(power_fisher_z(0.22, n_h1), 6),
    power_r22_exact_t = round(power_exact_t(0.22, n_h1), 6),
    power_r27_fisher_z = round(power_fisher_z(0.27, n_h1), 6),
    power_r27_exact_t = round(power_exact_t(0.27, n_h1), 6),
    r_80pct_fisher_z = round(r80_fisher, 6),
    r_80pct_exact_t = round(r80_exact_t, 6)
  )
)

# H2 standardized-beta Wald contrasts & Steiger's dependent-correlation tests
contrast_outcomes <- c(
  "int_sx", "negaffect_sum", "DERS_full_scale_sum",
  "PSQI_sum", "PSQI_sum_fixed9", "burnout_total_sum"
)
h2_contrasts <- list()
for (y_col in contrast_outcomes) {
  h2_contrasts[[y_col]] <- list(
    std_beta_wald = std_beta_wald_contrasts(df, y_col, x_cols),
    steiger_dependent_r = list(
      online_vs_fam = steiger_dependent_r(df, y_col, "active_sm_online", "active_sm_fam"),
      online_vs_passive = steiger_dependent_r(df, y_col, "active_sm_online", "passive_sm")
    )
  )
}

# SMCSQ floor percentages, age quantiles, and gender == 1 uniqueness check
s_online <- df$active_sm_online[!is.na(df$active_sm_online)]
online_item_pct1 <- list()
for (cc in online_cols) {
  v <- df[[cc]][!is.na(df[[cc]])]
  online_item_pct1[[cc]] <- round(mean(v == 1) * 100, 4)
}
fam_item_pct1 <- list()
for (cc in fam_cols) {
  v <- df[[cc]][!is.na(df[[cc]])]
  fam_item_pct1[[cc]] <- round(mean(v == 1) * 100, 4)
}
s_age <- df$age[!is.na(df$age)]
age_q <- unname(quantile(s_age, probs = c(0, 0.25, 0.50, 0.75, 1), type = 7))

smcsq_floor_and_privacy <- list(
  active_sm_online_floor = list(
    n = length(s_online),
    mean = round(mean(s_online), 6),
    sd = round(sd(s_online), 6),
    exact_1_00_n = sum(s_online == 1),
    exact_1_00_pct = round(mean(s_online == 1) * 100, 4),
    le_1_50_n = sum(s_online <= 1.5),
    le_1_50_pct = round(mean(s_online <= 1.5) * 100, 4),
    distribution = spss_skew_kurt(s_online)
  ),
  online_items_pct_eq_1 = online_item_pct1,
  online_items_pct_eq_1_min = round(min(unlist(online_item_pct1)), 4),
  online_items_pct_eq_1_max = round(max(unlist(online_item_pct1)), 4),
  fam_items_pct_eq_1 = fam_item_pct1,
  fam_items_pct_eq_1_min = round(min(unlist(fam_item_pct1)), 4),
  fam_items_pct_eq_1_max = round(max(unlist(fam_item_pct1)), 4),
  age_summary = list(
    n = length(s_age),
    mean = round(mean(s_age), 6),
    sd = round(sd(s_age), 6),
    min = round(age_q[1], 6),
    q25 = round(age_q[2], 6),
    median = round(age_q[3], 6),
    q75 = round(age_q[4], 6),
    max = round(age_q[5], 6),
    unique_2dec_values_n = length(unique(s_age))
  ),
  gender_cell_check = list(
    gender_0_n = sum(df$gender == 0, na.rm = TRUE),
    gender_1_n = sum(df$gender == 1, na.rm = TRUE),
    gender_2_n = sum(df$gender == 2, na.rm = TRUE),
    singleton_gender_1_ids = as.list(df$ID[!is.na(df$gender) & df$gender == 1])
  )
)

phq_complete <- complete.cases(df[, paste0("PHQ_", 1:8)])
anx_complete <- complete.cases(df[, paste0("rAnx_", 1:7)])
ders_sub_complete <- complete.cases(df[, names(ders_subscale_items)])

df_t2_cc <- df[phq_complete & anx_complete, ]
df_t4_cc <- df[ders_sub_complete, ]
df_t6_cc <- df[burn_complete, ]

sensitivity_complete_case <- list(
  partial_sum_ids = list(
    phq_incomplete_ids = as.list(df$ID[!phq_complete & !is.na(df$PHQ_sum)]),
    ders_subscale_incomplete_ids = as.list(df$ID[!ders_sub_complete & !is.na(df$DERS_full_scale_sum)]),
    burnout_incomplete_ids = as.list(df$ID[!burn_complete & !is.na(df$burnout_total_sum)])
  ),
  Table2_int_sx_complete = run_ols(df_t2_cc, "int_sx", x_cols),
  Table4_DERS_complete = list(
    desc_n = sum(!is.na(df_t4_cc$DERS_full_scale_sum)),
    desc_mean = round(mean(df_t4_cc$DERS_full_scale_sum, na.rm = TRUE), 6),
    desc_sd = round(sd(df_t4_cc$DERS_full_scale_sum, na.rm = TRUE), 6),
    desc_min = round(min(df_t4_cc$DERS_full_scale_sum, na.rm = TRUE), 6),
    regression = run_ols(df_t4_cc, "DERS_full_scale_sum_unrounded", x_cols)
  ),
  Table6_burnout_complete = list(
    desc_n = sum(!is.na(df_t6_cc$burnout_total_sum)),
    desc_mean = round(mean(df_t6_cc$burnout_total_sum, na.rm = TRUE), 6),
    desc_sd = round(sd(df_t6_cc$burnout_total_sum, na.rm = TRUE), 6),
    desc_min = round(min(df_t6_cc$burnout_total_sum, na.rm = TRUE), 6),
    regression = run_ols(df_t6_cc, "burnout_total_sum", x_cols)
  )
)

result <- list(
  engine = "R",
  csv_rows = nrow(df),
  csv_cols = orig_cols,
  demographics = demographics,
  alphas = alphas,
  ders_reverse_check = ders_reverse_check,
  internals_and_cutoffs = internals_and_cutoffs,
  table1_descriptives = table1_descriptives,
  table1_correlations = table1_correlations,
  focal_correlations = focal_correlations,
  regressions = regressions,
  psqi_component5_audit = psqi_component5_audit,
  mbi_reversal_and_subscales = mbi_reversal_and_subscales,
  gad7_phq8_checks = gad7_phq8_checks,
  h1_replication_and_power = h1_replication_and_power,
  h2_contrasts = h2_contrasts,
  smcsq_floor_and_privacy = smcsq_floor_and_privacy,
  sensitivity_complete_case = sensitivity_complete_case
)

writeLines(to_json(result), out_path, useBytes = TRUE)
cat(sprintf("R verification wrote %s (%d bytes)\n", out_path, file.info(out_path)$size))
