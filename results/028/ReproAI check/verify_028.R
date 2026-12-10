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
out_path <- if (length(args) >= 2 && nzchar(args[2])) args[2] else "verification_results_r.json"

df <- read.csv(csv_path, na.strings = c("", " ", "  "), stringsAsFactors = FALSE)
for (cn in names(df)) {
  df[[cn]] <- suppressWarnings(as.numeric(df[[cn]]))
}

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

run_ols <- function(dat, y_col, x_cols) {
  sub <- dat[complete.cases(dat[, c(y_col, x_cols), drop = FALSE]), c(y_col, x_cols), drop = FALSE]
  n <- nrow(sub)
  fml <- as.formula(paste(y_col, "~", paste(x_cols, collapse = " + ")))
  fit <- lm(fml, data = sub)
  sm <- summary(fit)
  cf <- sm$coefficients
  ci <- confint(fit, level = 0.95)
  sd_y <- sd(sub[[y_col]])
  fstat <- sm$fstatistic
  f_p <- pf(fstat[1], fstat[2], fstat[3], lower.tail = FALSE)

  terms <- list()
  row_names <- c("(Intercept)", x_cols)
  out_names <- c("Intercept", x_cols)
  for (i in seq_along(row_names)) {
    rn <- row_names[i]
    on <- out_names[i]
    beta_std <- if (rn == "(Intercept)") NULL else round(unname(cf[rn, "Estimate"]) * sd(sub[[rn]]) / sd_y, 6)
    terms[[on]] <- list(
      B = round(unname(cf[rn, "Estimate"]), 6),
      SE = round(unname(cf[rn, "Std. Error"]), 6),
      ci_low = round(unname(ci[rn, 1]), 6),
      ci_high = round(unname(ci[rn, 2]), 6),
      t = round(unname(cf[rn, "t value"]), 6),
      p = unname(cf[rn, "Pr(>|t|)"]),
      beta = beta_std
    )
  }

  list(
    outcome = y_col,
    n = n,
    r2 = round(sm$r.squared, 6),
    adj_r2 = round(sm$adj.r.squared, 6),
    f_stat = round(unname(fstat[1]), 6),
    f_p = unname(f_p),
    terms = terms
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
  cols = ncol(df) - 3L,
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
eff_cols <- paste0("rrProf_eff_", 1:6)
psqi_comp_cols <- paste0("PSQI_", 1:7)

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
  psqi_7comp = cronbach_alpha(df, psqi_comp_cols)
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

prof_diffs <- vapply(1:6, function(i) {
  max(abs(df[[paste0("rrProf_eff_", i)]] - (6 - df[[paste0("rProf_eff_", i)]])), na.rm = TRUE)
}, numeric(1))

ders_reverse_check <- list(
  max_abs_diff_no_recode = max_diff_no_recode,
  max_abs_diff_with_recode = max_diff_with_recode,
  awareness_shipped_mean = round(mean(df$awareness, na.rm = TRUE), 6),
  awareness_double_reversed_mean = round(mean(row_mean_na(df_double_rev, ders_subscale_items$awareness), na.rm = TRUE), 6),
  ders_full_scale_sum_diff_unrounded_max = round(max(abs(df$DERS_full_scale_sum_unrounded - df$DERS_full_scale_sum), na.rm = TRUE), 6),
  rProf_eff_vs_rrProf_eff_6minus_max_diff = round(max(prof_diffs), 6)
)

ct_anx_phq <- cor.test(df$Anx_sum, df$PHQ_sum, use = "complete.obs")
valid_psqi <- df$PSQI_sum[!is.na(df$PSQI_sum)]

internals_and_cutoffs <- list(
  r_anx_phq = round(unname(ct_anx_phq$estimate), 6),
  p_anx_phq = ct_anx_phq$p.value,
  n_anx_phq = sum(complete.cases(df[, c("Anx_sum", "PHQ_sum")])),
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
    sub <- df[complete.cases(df[, c(v1, v2)]), c(v1, v2)]
    ct <- cor.test(sub[[v1]], sub[[v2]])
    table1_correlations[[paste0(v1, "__x__", v2)]] <- list(
      n = nrow(sub),
      r = round(unname(ct$estimate), 6),
      p = ct$p.value
    )
  }
}

x_cols <- c("passive_sm", "active_sm_fam", "active_sm_online")
regressions <- list(
  Table2_int_sx = run_ols(df, "int_sx", x_cols),
  Table3_negaffect_sum = run_ols(df, "negaffect_sum", x_cols),
  Table4_DERS_full_scale_sum_csv = run_ols(df, "DERS_full_scale_sum", x_cols),
  Table4_DERS_full_scale_sum_unrounded = run_ols(df, "DERS_full_scale_sum_unrounded", x_cols),
  Table5_PSQI_sum = run_ols(df, "PSQI_sum", x_cols),
  Table6_burnout_total_sum = run_ols(df, "burnout_total_sum", x_cols)
)

phq_complete <- complete.cases(df[, paste0("PHQ_", 1:8)])
anx_complete <- complete.cases(df[, paste0("rAnx_", 1:7)])
ders_sub_complete <- complete.cases(df[, names(ders_subscale_items)])
burn_complete <- complete.cases(df[, c(emot_cols, cyn_cols, eff_cols)])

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
  csv_cols = ncol(df) - 4L,
  demographics = demographics,
  alphas = alphas,
  ders_reverse_check = ders_reverse_check,
  internals_and_cutoffs = internals_and_cutoffs,
  table1_descriptives = table1_descriptives,
  table1_correlations = table1_correlations,
  regressions = regressions,
  sensitivity_complete_case = sensitivity_complete_case
)

writeLines(to_json(result), out_path, useBytes = TRUE)
cat(sprintf("R verification wrote %s (%d bytes)\n", out_path, file.info(out_path)$size))
