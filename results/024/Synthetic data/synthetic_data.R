#!/usr/bin/env Rscript
# ==============================================================================
# R analysis & verification script for the SYNTHETIC dataset of submission 024
# ("Decalage in Infants' Search for a Person Versus an Object in a Delayed
# Response Task", J. L. Shinskey).
#
# NO REAL PARTICIPANT DATA. synthetic_data.csv was constructed solely from the
# published/SPSS summary statistics (see SYNTHETIC_DATA_GENERATION.html).
#
# Usage:
#   Rscript synthetic_data.R                  # verify existing synthetic_data.csv
#   Rscript synthetic_data.R --regenerate     # rerun generate_synthetic.py first
#
# Requirements: base R + stats only (no third-party packages required).
# ==============================================================================

args <- commandArgs(trailingOnly = FALSE)
file_arg <- grep("^--file=", args, value = TRUE)
script_dir <- if (length(file_arg) > 0L) {
  dirname(normalizePath(sub("^--file=", "", file_arg[1L]), mustWork = FALSE))
} else {
  "."
}
trail_args <- commandArgs(trailingOnly = TRUE)

if ("--regenerate" %in% trail_args) {
  gen_path <- file.path(script_dir, "generate_synthetic.py")
  if (!file.exists(gen_path)) {
    stop("Cannot find generate_synthetic.py at: ", gen_path)
  }
  py_bin <- Sys.getenv("PYTHON_BIN", unset = "")
  if (!nzchar(py_bin)) py_bin <- Sys.which("python")
  if (!nzchar(py_bin)) py_bin <- Sys.which("python3")
  if (!nzchar(py_bin)) {
    stop("No Python interpreter found on PATH (set PYTHON_BIN env var to use --regenerate).")
  }
  cat("Regenerating synthetic_data.csv via:", py_bin, gen_path, "\n")
  rc <- system2(py_bin, args = c(shQuote(gen_path)))
  if (!identical(rc, 0L)) {
    stop("generate_synthetic.py failed with exit status: ", rc)
  }
}

csv_path <- file.path(script_dir, "synthetic_data.csv")
if (!file.exists(csv_path)) {
  stop("Cannot find synthetic_data.csv at: ", csv_path)
}
df <- read.csv(csv_path, stringsAsFactors = FALSE)
stopifnot(nrow(df) == 22L)

# ---------------- Helper functions (SPSS-matching definitions) ----------------
fmt_num <- function(x, dp) {
  s <- sprintf(paste0("%.", dp, "f"), x)
  ifelse(startsWith(s, "-") & as.numeric(s) == 0, paste0("0.", strrep("0", dp)), s)
}

results <- list()
record_check <- function(section, stat, achieved, target, dp, p_lt001 = FALSE) {
  if (p_lt001) {
    status <- if (achieved < 0.0005) "MATCH" else if (achieved < 0.001) "CLOSE" else "DEVIATES"
    t_str <- "<.001"
  } else {
    diff_val <- abs(achieved - target)
    if (identical(fmt_num(achieved, dp), fmt_num(target, dp))) {
      status <- "MATCH"
    } else if (diff_val <= 3 * 10^(-dp) + 1e-12) {
      status <- "CLOSE"
    } else {
      status <- "DEVIATES"
    }
    t_str <- fmt_num(target, dp)
  }
  results[[length(results) + 1L]] <<- data.frame(
    section = section,
    stat = stat,
    target = t_str,
    achieved = fmt_num(achieved, max(dp, 3L) + 1L),
    achieved_rounded = fmt_num(achieved, dp),
    abs_diff = if (p_lt001) NA_real_ else abs(achieved - target),
    status = status,
    stringsAsFactors = FALSE
  )
}

spss_haverage <- function(x, p) {
  x <- sort(x)
  n <- length(x)
  pos <- (n + 1) * p
  k <- floor(pos)
  g <- pos - k
  if (k < 1L) return(x[1L])
  if (k >= n) return(x[n])
  x[k] + g * (x[k + 1L] - x[k])
}

spss_skewness <- function(x) {
  n <- length(x)
  xc <- x - mean(x)
  m2 <- mean(xc^2)
  m3 <- mean(xc^3)
  g1 <- m3 / (m2^(3 / 2))
  sqrt(n * (n - 1)) / (n - 2) * g1
}

spss_kurtosis <- function(x) {
  n <- length(x)
  xc <- x - mean(x)
  m2 <- mean(xc^2)
  m4 <- mean(xc^4)
  g2 <- m4 / (m2^2) - 3
  ((n + 1) * g2 + 6) * (n - 1) / ((n - 2) * (n - 3))
}

# Exact Mann-Whitney U distribution (not tie-corrected, matching SPSS Exact Sig.)
mw_exact_p <- function(n1, n2, u_obs) {
  N <- n1 + n2
  max_s <- N * (N + 1L) / 2L
  dp <- matrix(0, nrow = n1 + 1L, ncol = max_s + 1L)
  dp[1L, 1L] <- 1
  for (v in seq_len(N)) {
    k_max <- min(v, n1)
    for (k in seq(from = k_max, to = 1L, by = -1L)) {
      s_hi <- max_s - v
      if (s_hi >= 0L) {
        dp[k + 1L, (v + 1L):(max_s + 1L)] <-
          dp[k + 1L, (v + 1L):(max_s + 1L)] + dp[k, 1L:(s_hi + 1L)]
      }
    }
  }
  r1_counts <- dp[n1 + 1L, ]
  min_r1 <- n1 * (n1 + 1L) / 2L
  u_probs <- r1_counts[(min_r1 + 1L):(min_r1 + n1 * n2 + 1L)] / choose(N, n1)
  idx <- seq_len(floor(u_obs) + 1L)
  min(1.0, 2 * sum(u_probs[idx]))
}

mann_whitney_spss <- function(v, g) {
  r <- rank(v, ties.method = "average")
  n1 <- sum(g == 1L)
  n2 <- sum(g == 2L)
  R1 <- sum(r[g == 1L])
  R2 <- sum(r[g == 2L])
  U1 <- R1 - n1 * (n1 + 1) / 2
  U <- min(U1, n1 * n2 - U1)
  N <- n1 + n2
  t_cnt <- as.numeric(table(v))
  var_u <- n1 * n2 / (N * (N - 1)) * ((N^3 - N) / 12 - sum(t_cnt^3 - t_cnt) / 12)
  Z <- (U - n1 * n2 / 2) / sqrt(var_u)
  list(
    R1 = R1, R2 = R2, U = U, Z = Z,
    p = 2 * pnorm(-abs(Z)),
    p_exact = mw_exact_p(n1, n2, U)
  )
}

cronbach_spss <- function(M) {
  C <- cov(M)
  k <- ncol(M)
  alpha <- k / (k - 1) * (1 - sum(diag(C)) / sum(C))
  R <- cov2cor(C)
  rbar <- (sum(R) - k) / (k * (k - 1))
  std_alpha <- k * rbar / (1 + (k - 1) * rbar)
  tot <- rowSums(M)
  list(
    N = nrow(M), alpha = alpha, std_alpha = std_alpha,
    mean = mean(tot), var = var(tot), R = R,
    item_mean = colMeans(M), item_sd = apply(M, 2L, sd)
  )
}

# ---------------- 1. Recompute AQS theme means & verify CSV -------------------
themes <- list(
  QProxM = c("Q3r_Prox", "Q10r_Prox", "Q11r_Prox", "Q16_Prox", "Q21r_Prox",
             "Q23r_Prox", "Q24r_Prox", "Q25_Prox", "Q30r_Prox"),
  QDiffM = c("Q1_Diff", "Q9r_Diff", "Q12_Diff", "Q13r_Diff", "Q19_Diff"),
  QAffM  = c("Q5_Aff", "Q7_Aff", "Q8_Aff", "Q17_Aff", "Q26_Aff"),
  QSocM  = c("Q2_Soc", "Q4_Soc", "Q6_Soc", "Q14r_Soc", "Q15_Soc", "Q18r_Soc",
             "Q22r_Soc", "Q27r_Soc", "Q28r_Soc", "Q29_Soc"),
  QEndM  = c("Q20_End", "Q31r_End")
)
all_items <- c(
  "Q1_Diff", "Q2_Soc", "Q3r_Prox", "Q4_Soc", "Q5_Aff", "Q6_Soc", "Q7_Aff",
  "Q8_Aff", "Q9r_Diff", "Q10r_Prox", "Q11r_Prox", "Q12_Diff", "Q13r_Diff",
  "Q14r_Soc", "Q15_Soc", "Q16_Prox", "Q17_Aff", "Q18r_Soc", "Q19_Diff",
  "Q20_End", "Q21r_Prox", "Q22r_Soc", "Q23r_Prox", "Q24r_Prox", "Q25_Prox",
  "Q26_Aff", "Q27r_Soc", "Q28r_Soc", "Q29_Soc", "Q30r_Prox", "Q31r_End"
)

cat("=== 1. Theme Means (Recomputed from 31 AQS Items) ===\n")
theme_targets <- list(
  QProxM = c(22, 5.4369, 0.81272),
  QDiffM = c(22, 4.3364, 1.29965),
  QAffM  = c(22, 3.6636, 1.27449),
  QSocM  = c(22, 3.9040, 0.96485),
  QEndM  = c(21, 3.6190, 1.29330)
)
recomp <- list()
for (nm in names(themes)) {
  sub_mat <- as.matrix(df[, themes[[nm]], drop = FALSE])
  cnt_avail <- rowSums(!is.na(sub_mat))
  vals <- ifelse(cnt_avail == 0L, NA_real_, rowMeans(sub_mat, na.rm = TRUE))
  recomp[[nm]] <- vals
  csv_vals <- df[[nm]]
  agree <- all(is.na(vals) == is.na(csv_vals)) &&
    all(abs(vals[!is.na(vals)] - csv_vals[!is.na(csv_vals)]) < 1e-5)
  record_check("Theme means", paste0(nm, " stored column = item mean"), as.numeric(agree), 1.0, 0L)
  vv <- vals[!is.na(vals)]
  tg <- theme_targets[[nm]]
  record_check("Theme means", paste0(nm, " N"), length(vv), tg[1L], 0L)
  record_check("Theme means", paste0(nm, " Mean"), mean(vv), tg[2L], 4L)
  record_check("Theme means", paste0(nm, " SD"), sd(vv), tg[3L], 5L)
  cat(sprintf("  %-6s  N=%2d  M=%.4f (target %.4f)  SD=%.5f (target %.5f)  csv_match=%s\n",
              nm, length(vv), mean(vv), tg[2L], sd(vv), tg[3L], agree))
}

overall_recomp <- ifelse(rowSums(is.na(df[, all_items])) == 0L, rowSums(df[, all_items]), NA_real_)
overall_agree <- all(is.na(overall_recomp) == is.na(df$AQSOverall)) &&
  all(abs(overall_recomp[!is.na(overall_recomp)] - df$AQSOverall[!is.na(df$AQSOverall)]) < 1e-6)
cat(sprintf("  AQSOverall stored column = sum of 31 complete items: %s\n\n", overall_agree))

# ---------------- 2. Table S1 (Object Delays) & Table S2 (Failure Types) ------
cat("=== 2. Table S1 (Object Delays by Order) & Table S2 (Failure Types) ===\n")
obj_o1_tgt <- c(0, 0, 0, 3, 5, 5, 5, 8, 10, 30, 60)
obj_o2_tgt <- c(0, 0, 0, 3, 3, 3, 3, 5, 8, 50, 50)
o1_ok <- identical(sort(as.integer(df$ObjHidDelFail[df$Order == 1L])), as.integer(obj_o1_tgt))
o2_ok <- identical(sort(as.integer(df$ObjHidDelFail[df$Order == 2L])), as.integer(obj_o2_tgt))
record_check("Behaviour", "Object delays Order 1 = Table S1", as.numeric(o1_ok), 1.0, 0L)
record_check("Behaviour", "Object delays Order 2 = Table S1", as.numeric(o2_ok), 1.0, 0L)
print(table(Delay_s = df$ObjHidDelFail, Order = df$Order))
cat(sprintf("Object failure type: no-search=%d, incorrect=%d\n",
            sum(df$ObjFailType == 0L), sum(df$ObjFailType == 1L)))
cat(sprintf("Person failure type: no-search=%d, incorrect=%d\n\n",
            sum(df$PersFailType == 0L), sum(df$PersFailType == 1L)))

# ---------------- 3. Delay Descriptives & Normality (Shapiro-Wilk) ------------
cat("=== 3. Delay Descriptives & Shapiro-Wilk Normality ===\n")
desc_targets <- list(
  ObjHidDelFail  = list(M = c(11.41, 2), SD = c(18.270, 3), Var = c(333.777, 3),
                        Mdn = c(4.00, 2), Q1 = c(0.00, 2), Q3 = c(8.50, 2),
                        Skew = c(1.916, 3), Kurt = c(2.360, 3), Min = c(0, 0),
                        Max = c(60, 0), SW = c(0.630, 3)),
  PersHidDelFail = list(M = c(2.77, 2), SD = c(4.800, 3), Var = c(23.041, 3),
                        Mdn = c(0.00, 2), Q1 = c(0.00, 2), Q3 = c(3.50, 2),
                        Skew = c(2.498, 3), Kurt = c(7.400, 3), Min = c(0, 0),
                        Max = c(20, 0), SW = c(0.638, 3))
)
for (v in names(desc_targets)) {
  x <- df[[v]]
  tg <- desc_targets[[v]]
  sw <- shapiro.test(x)
  vals <- list(
    M = mean(x), SD = sd(x), Var = var(x), Mdn = median(x),
    Q1 = spss_haverage(x, 0.25), Q3 = spss_haverage(x, 0.75),
    Skew = spss_skewness(x), Kurt = spss_kurtosis(x),
    Min = min(x), Max = max(x), SW = unname(sw$statistic)
  )
  for (k in names(vals)) {
    record_check("Descriptives", paste(v, k), vals[[k]], tg[[k]][1L], as.integer(tg[[k]][2L]))
  }
  cat(sprintf("  %-14s M=%.3f SD=%.3f Mdn=%.2f IQR=[%.2f, %.2f] Skew=%.3f Kurt=%.3f SW=%.3f (p=%.3g)\n",
              v, vals$M, vals$SD, vals$Mdn, vals$Q1, vals$Q3, vals$Skew, vals$Kurt, vals$SW, sw$p.value))
}
cat("\n")

# ---------------- 4. Paired Wilcoxon Signed-Rank Test -------------------------
cat("=== 4. Paired Wilcoxon Signed-Rank (ObjHidDelFail vs PersHidDelFail) ===\n")
d <- df$ObjHidDelFail - df$PersHidDelFail
nz <- d[d != 0]
r_abs <- rank(abs(nz), ties.method = "average")
neg_n <- sum(nz < 0)
pos_n <- sum(nz > 0)
ties_n <- sum(d == 0)
neg_sum <- sum(r_abs[nz < 0])
pos_sum <- sum(r_abs[nz > 0])
neg_mean <- neg_sum / neg_n
pos_mean <- pos_sum / pos_n
n_nz <- length(nz)
t_w <- as.numeric(table(abs(nz)))
var_w <- n_nz * (n_nz + 1) * (2 * n_nz + 1) / 24 - sum(t_w^3 - t_w) / 48
Z_w <- (min(pos_sum, neg_sum) - n_nz * (n_nz + 1) / 4) / sqrt(var_w)
p_w <- 2 * pnorm(-abs(Z_w))
wt <- suppressWarnings(wilcox.test(df$ObjHidDelFail, df$PersHidDelFail, paired = TRUE,
                                   exact = FALSE, correct = FALSE))

record_check("Wilcoxon", "Negative ranks n (Obj < Pers)", neg_n, 5, 0L)
record_check("Wilcoxon", "Positive ranks n (Obj > Pers)", pos_n, 13, 0L)
record_check("Wilcoxon", "Ties n", ties_n, 4, 0L)
record_check("Wilcoxon", "Negative mean rank", neg_mean, 6.50, 2L)
record_check("Wilcoxon", "Negative sum of ranks", neg_sum, 32.50, 2L)
record_check("Wilcoxon", "Positive mean rank", pos_mean, 10.65, 2L)
record_check("Wilcoxon", "Positive sum of ranks", pos_sum, 138.50, 2L)
record_check("Wilcoxon", "Z (tie-corrected)", Z_w, -2.342, 3L)
record_check("Wilcoxon", "Asymp. Sig. (2-tailed)", p_w, 0.019, 3L)
record_check("Wilcoxon", "stats::wilcox.test p (cross-check)", wt$p.value, 0.019, 3L)

cat(sprintf("  Neg=%d (mean=%.2f, sum=%.2f)  Pos=%d (mean=%.2f, sum=%.2f)  Ties=%d\n",
            neg_n, neg_mean, neg_sum, pos_n, pos_mean, pos_sum, ties_n))
cat(sprintf("  Z=%.3f  p=%.4f  wilcox.test p=%.4f  r(N=18 non-tied)=%.3f  r(N=22)=%.3f\n\n",
            Z_w, p_w, wt$p.value, abs(Z_w) / sqrt(n_nz), abs(Z_w) / sqrt(nrow(df))))

# ---------------- 5. Failure-Type Exact Binomial / McNemar Tests --------------
cat("=== 5. Failure-Type Exact McNemar / Binomial Tests ===\n")
mcnemar_exact <- function(no_search, incorrect) {
  tab <- table(factor(no_search, levels = c(0L, 1L)), factor(incorrect, levels = c(0L, 1L)))
  b <- tab[1L, 2L]
  c <- tab[2L, 1L]
  min(1.0, 2 * pbinom(min(b, c), b + c, 0.5))
}
p_mc_obj <- mcnemar_exact(as.integer(df$ObjFailType == 0L), as.integer(df$ObjFailType == 1L))
p_mc_pers <- mcnemar_exact(as.integer(df$PersFailType == 0L), as.integer(df$PersFailType == 1L))
record_check("Failure type", "Object: no-search n", sum(df$ObjFailType == 0L), 11, 0L)
record_check("Failure type", "Object: incorrect n", sum(df$ObjFailType == 1L), 11, 0L)
record_check("Failure type", "Object: McNemar exact p", p_mc_obj, 1.000, 3L)
record_check("Failure type", "Person: no-search n", sum(df$PersFailType == 0L), 18, 0L)
record_check("Failure type", "Person: incorrect n", sum(df$PersFailType == 1L), 4, 0L)
record_check("Failure type", "Person: McNemar exact p", p_mc_pers, 0.004, 3L)
cat(sprintf("  Object 11 vs 11: exact p=%.3f  |  Person 18 vs 4: exact p=%.3f\n\n",
            p_mc_obj, p_mc_pers))

# ---------------- 6. Condition-Order Mann-Whitney U Tests ---------------------
cat("=== 6. Condition-Order Mann-Whitney U Tests ===\n")
mw_targets <- list(
  PersHidDelFail = c(R1 = 120.00, R2 = 133.00, U = 54.000, Z = -0.481, p = 0.630, p_exact = 0.699),
  ObjHidDelFail  = c(R1 = 135.50, R2 = 117.50, U = 51.500, Z = -0.602, p = 0.547, p_exact = 0.562),
  DelayDiff      = c(R1 = 139.00, R2 = 114.00, U = 48.000, Z = -0.830, p = 0.406, p_exact = 0.438)
)
mw_vars <- list(
  PersHidDelFail = df$PersHidDelFail,
  ObjHidDelFail  = df$ObjHidDelFail,
  DelayDiff      = df$ObjHidDelFail - df$PersHidDelFail
)
for (vn in names(mw_vars)) {
  res <- mann_whitney_spss(mw_vars[[vn]], df$Order)
  tg <- mw_targets[[vn]]
  record_check("Mann-Whitney", paste(vn, "R1"), res$R1, tg["R1"], 2L)
  record_check("Mann-Whitney", paste(vn, "R2"), res$R2, tg["R2"], 2L)
  record_check("Mann-Whitney", paste(vn, "U"), res$U, tg["U"], 3L)
  record_check("Mann-Whitney", paste(vn, "Z"), res$Z, tg["Z"], 3L)
  record_check("Mann-Whitney", paste(vn, "p"), res$p, tg["p"], 3L)
  record_check("Mann-Whitney", paste(vn, "p_exact"), res$p_exact, tg["p_exact"], 3L)
  cat(sprintf("  %-14s R1=%.1f R2=%.1f U=%.1f Z=%.3f p=%.3f p_exact=%.3f\n",
              vn, res$R1, res$R2, res$U, res$Z, res$p, res$p_exact))
}
cat("\n")

# ---------------- 7. Fisher's Exact Test (Study x Direction) ------------------
cat("=== 7. Fisher's Exact Test (Slaughter & Boh 13/1 vs Present 5/13) ===\n")
p_gt_o <- sum(d < 0)
o_gt_p <- sum(d > 0)
ft_mat <- matrix(c(13L, p_gt_o, 1L, o_gt_p), nrow = 2L, byrow = FALSE,
                 dimnames = list(Study = c("Slaughter & Boh (2001)", "Present study"),
                                 Direction = c("Person > Object", "Object > Person")))
ft_res <- fisher.test(ft_mat)
OR_sample <- (ft_mat[1L, 1L] * ft_mat[2L, 2L]) / (ft_mat[1L, 2L] * ft_mat[2L, 1L])
se_logOR <- sqrt(sum(1 / ft_mat))
ci_woolf <- exp(log(OR_sample) + c(-1, 1) * qnorm(0.975) * se_logOR)
record_check("Fisher", "Exact two-sided p", ft_res$p.value, 0.000, 3L, p_lt001 = TRUE)
record_check("Fisher", "Sample OR", OR_sample, 33.800, 3L)
record_check("Fisher", "Woolf 95% CI lower", ci_woolf[1L], 3.455, 3L)
record_check("Fisher", "Woolf 95% CI upper", ci_woolf[2L], 330.622, 3L)
cat(sprintf("  fisher.test exact p=%.6g  Sample OR=%.3f  Woolf 95%% CI=[%.3f, %.3f]\n\n",
            ft_res$p.value, OR_sample, ci_woolf[1L], ci_woolf[2L]))

# ---------------- 8. Six Listwise Cronbach's Alpha Analyses -------------------
cat("=== 8. Listwise Cronbach's Alpha Reliability Analyses ===\n")
rel_targets <- list(
  Overall = list(N = 20, alpha = 0.653, std_alpha = 0.652, mean = 135.45, var = 373.208),
  QProxM  = list(N = 20, alpha = 0.298, std_alpha = 0.111, mean = 49.55,  var = 52.576),
  QDiffM  = list(N = 22, alpha = 0.501, std_alpha = 0.521, mean = 21.68,  var = 42.227),
  QAffM   = list(N = 21, alpha = 0.619, std_alpha = 0.660, mean = 18.00,  var = 40.300),
  QSocM   = list(N = 20, alpha = 0.615, std_alpha = 0.628, mean = 38.70,  var = 100.221),
  QEndM   = list(N = 21, alpha = -0.414, std_alpha = -0.513, mean = 7.24, var = 6.690)
)
rel_sets <- c(list(Overall = all_items), themes)
for (k in names(rel_sets)) {
  sub_df <- df[, rel_sets[[k]], drop = FALSE]
  M <- as.matrix(sub_df[complete.cases(sub_df), , drop = FALSE])
  r <- cronbach_spss(M)
  tg <- rel_targets[[k]]
  record_check("Reliability", paste(k, "N"), r$N, tg$N, 0L)
  record_check("Reliability", paste(k, "alpha"), r$alpha, tg$alpha, 3L)
  record_check("Reliability", paste(k, "std_alpha"), r$std_alpha, tg$std_alpha, 3L)
  record_check("Reliability", paste(k, "scale mean"), r$mean, tg$mean, 2L)
  record_check("Reliability", paste(k, "scale variance"), r$var, tg$var, 3L)
  cat(sprintf("  %-7s  N=%2d  alpha=% .3f (tgt % .3f)  std=% .3f (tgt % .3f)  M=%.2f  Var=%.3f\n",
              k, r$N, r$alpha, tg$alpha, r$std_alpha, tg$std_alpha, r$mean, r$var))
  if (k == "QEndM") {
    r_end <- r$R[1L, 2L]
    record_check("Reliability", "r(Q20_End, Q31r_End) N=21", r_end, -0.204, 3L)
    cat(sprintf("           Endurance inter-item r = %.3f (target -0.204)\n", r_end))
  }
}
cat("\n")

# ---------------- 9. Pairwise Two-Tailed Spearman Matrix (Table 2) ------------
cat("=== 9. Pairwise Two-Tailed Spearman Correlations (vs Corrected SPSS Output) ===\n")
sp_targets <- list(
  c("QProxM", "QDiffM", -0.134, 0.553),
  c("QProxM", "QAffM",  -0.618, 0.002),
  c("QProxM", "QSocM",  -0.210, 0.349),
  c("QProxM", "QEndM",  -0.180, 0.435),
  c("QProxM", "ObjHidDelFail", 0.040, 0.859),
  c("QProxM", "PersHidDelFail", -0.215, 0.336),
  c("QDiffM", "QAffM",  0.337, 0.125),
  c("QDiffM", "QSocM",  0.685, 0.000),
  c("QDiffM", "QEndM",  0.102, 0.660),
  c("QDiffM", "ObjHidDelFail", 0.076, 0.736),
  c("QDiffM", "PersHidDelFail", 0.211, 0.347),
  c("QAffM",  "QSocM",  0.548, 0.008),
  c("QAffM",  "QEndM",  0.064, 0.782),
  c("QAffM",  "ObjHidDelFail", -0.167, 0.457),
  c("QAffM",  "PersHidDelFail", 0.167, 0.457),
  c("QSocM",  "QEndM",  0.389, 0.082),
  c("QSocM",  "ObjHidDelFail", -0.225, 0.313),
  c("QSocM",  "PersHidDelFail", 0.263, 0.238),
  c("QEndM",  "ObjHidDelFail", -0.044, 0.848),
  c("QEndM",  "PersHidDelFail", 0.149, 0.518),
  c("ObjHidDelFail", "PersHidDelFail", 0.051, 0.823)
)
all_vars <- c(recomp, list(ObjHidDelFail = df$ObjHidDelFail, PersHidDelFail = df$PersHidDelFail))
for (row_sp in sp_targets) {
  a <- row_sp[1L]
  b <- row_sp[2L]
  rho_t <- as.numeric(row_sp[3L])
  p_t <- as.numeric(row_sp[4L])
  ok <- !is.na(all_vars[[a]]) & !is.na(all_vars[[b]])
  x <- all_vars[[a]][ok]
  y <- all_vars[[b]][ok]
  n_p <- length(x)
  rho <- cor(x, y, method = "spearman")
  tval <- rho * sqrt((n_p - 2) / (1 - rho^2))
  pval <- 2 * pt(-abs(tval), df = n_p - 2)
  record_check("Spearman", paste0("rho ", a, "-", b), rho, rho_t, 3L)
  record_check("Spearman", paste0("p ", a, "-", b), pval, p_t, 3L,
               p_lt001 = (a == "QDiffM" && b == "QSocM"))
  note <- ""
  if (a == "QSocM" && b == "PersHidDelFail") note <- " [manuscript Table 2 typo: .626]"
  if (a == "QProxM" && b == "QAffM") note <- " [manuscript Table 2 sign error: .62**]"
  if (a == "QProxM" && b == "QEndM") note <- " [manuscript Table 2 sign error: .18]"
  cat(sprintf("  %-14s - %-14s (N=%2d): rho=% .4f (SPSS % .3f)  p=%.4f (SPSS %s)%s\n",
              a, b, n_p, rho, rho_t, pval,
              if (a == "QDiffM" && b == "QSocM") "<.001" else sprintf("%.3f", p_t), note))
}

# ---------------- 10. Overall Summary -----------------------------------------
rep_df <- do.call(rbind, results)
cat("\n=== 10. Verification Summary ===\n")
print(table(Status = rep_df$status))
cat("\nBy section:\n")
print(table(Section = rep_df$section, Status = rep_df$status))

non_match <- rep_df[rep_df$status != "MATCH", ]
if (nrow(non_match) > 0L) {
  cat("\nNon-exact items (if any):\n")
  print(non_match, row.names = FALSE)
} else {
  cat("\nAll checked statistics match SPSS targets to printed precision.\n")
}
