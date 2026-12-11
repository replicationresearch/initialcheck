# Independent R verification of Submission 027 (Pre-review revision v2, Lee et al.)
# against the public Zenodo dataset (https://doi.org/10.5281/zenodo.24459556).
# Usage: Rscript verify_027_v2.R "<path>/replication_loneliness_dataset.dta" "<out_json>"

suppressMessages({
  library(haven)
  library(jsonlite)
})

args <- commandArgs(TRUE)
dta_path <- args[1]
out_json <- if (length(args) >= 2) args[2] else "verification_results_r.json"

d <- read_dta(dta_path)
num <- function(x) as.numeric(zap_labels(x))

var_info <- lapply(names(d), function(nm) {
  list(name = nm, label = as.character(attr(d[[nm]], "label") %||% ""))
})
`%||%` <- function(a, b) if (is.null(a) || length(a) == 0) b else a
var_info <- lapply(names(d), function(nm) {
  lbl <- attr(d[[nm]], "label")
  list(name = nm, label = if (is.null(lbl)) "" else as.character(lbl))
})

wave_vars <- grep("^r[0-9]+", names(d), value = TRUE)
non_w6_vars <- grep("^r(?!6)[0-9]+", names(d), perl = TRUE, value = TRUE)

a_all <- num(d$r6agey_e)
p_all <- num(d$r6proxy)
iw6 <- table(num(d$r6iwstat), useNA = "no")

D <- data.frame(
  age   = a_all,
  proxy = p_all,
  lon   = num(d$r6flone),
  mst   = num(d$r6mstat),
  srh   = num(d$r6shlt),
  fem   = as.numeric(num(d$ragender) == 2),
  chron = num(d$r6hibpe) + num(d$r6diabe) + num(d$r6cancre) + num(d$r6lunge) +
          num(d$r6hearte) + num(d$r6stroke) + num(d$r6psyche) + num(d$r6arthre),
  gross = num(d$r6grossa),
  fine  = num(d$r6finea),
  hc    = num(d$r6homcar),
  doc   = num(d$r6doctim)
)
D$mar <- c(`1` = 1, `2` = 2, `3` = 3, `4` = 4, `5` = 5, `6` = NA, `7` = 6, `8` = 7)[as.character(D$mst)]

fig1 <- list(
  total_rows_in_dta = nrow(d),
  inw6_resp_alive   = sum(!is.na(a_all)),
  excluded_age_le64 = sum(!is.na(a_all) & a_all < 65),
  aged_65_plus      = sum(!is.na(a_all) & a_all >= 65),
  excluded_proxy    = sum(!is.na(a_all) & a_all >= 65 & p_all == 1, na.rm = TRUE),
  non_proxy_65_plus = sum(!is.na(a_all) & a_all >= 65 & p_all == 0, na.rm = TRUE)
)

sel <- subset(D, !is.na(age) & age >= 65 & !is.na(proxy) & proxy == 0)
vars <- c("lon", "fem", "mar", "srh", "chron", "gross", "fine", "hc", "doc")
s <- sel[complete.cases(sel[, vars]), ]
fig1$excluded_missing_vars <- nrow(sel) - nrow(s)
fig1$analytic_n <- nrow(s)

# Table 1 & 2 descriptives
mode_val <- as.numeric(names(which.max(table(s$age))))
tab1 <- list(
  n = nrow(s),
  female_n = sum(s$fem == 1),
  male_n = sum(s$fem == 0),
  age_mean = mean(s$age),
  age_sd = sd(s$age),
  age_min = min(s$age),
  age_max = max(s$age),
  age_mode = mode_val,
  marital_counts = as.list(setNames(as.integer(table(factor(s$mar, levels = 1:7))),
                                    c("married", "married_absent", "partnered", "separated", "divorced", "widowed", "never_married")))
)

# Table 3 chi-squares
chi_stat <- function(x) {
  tb <- table(x, s$lon)
  ct <- suppressWarnings(chisq.test(tb, correct = FALSE))
  k <- min(dim(tb)) - 1
  list(
    chi2 = unname(ct$statistic),
    df = unname(ct$parameter),
    p = ct$p.value,
    cramers_v = unname(sqrt(ct$statistic / (sum(tb) * k)))
  )
}
rep_mar <- matrix(c(422, 40, 21, 33, 168, 1002, 60, 4691, 34, 128, 54, 472, 1736, 174), ncol = 2)
ct_rep_mar <- suppressWarnings(chisq.test(rep_mar, correct = FALSE))

tab3 <- list(
  gender = chi_stat(s$fem),
  marital_actual_n9055 = c(chi_stat(s$mar), list(widowed_lonely = sum(s$mar == 6 & s$lon == 1))),
  marital_printed_n9035 = list(chi2 = unname(ct_rep_mar$statistic), df = unname(ct_rep_mar$parameter), sum_lonely = sum(rep_mar[, 1])),
  srh = chi_stat(s$srh),
  homecare = chi_stat(s$hc)
)

# Table 4 t-tests & Hedges' g
tab4 <- lapply(setNames(c("age", "chron", "gross", "fine", "doc"), c("age", "chron", "gross", "fine", "doc")), function(v) {
  a <- s[[v]][s$lon == 1]
  b <- s[[v]][s$lon == 0]
  n1 <- length(a); n0 <- length(b)
  sp <- sqrt(((n1 - 1) * var(a) + (n0 - 1) * var(b)) / (n1 + n0 - 2))
  d_cohen <- (mean(a) - mean(b)) / sp
  J <- 1 - 3 / (4 * (n1 + n0) - 9)
  tt <- t.test(a, b, var.equal = TRUE)
  list(
    mean_lonely = mean(a), sd_lonely = sd(a),
    mean_not = mean(b), sd_not = sd(b),
    t = unname(tt$statistic), df = unname(tt$parameter), p = tt$p.value,
    cohens_d = d_cohen, hedges_g = d_cohen * J
  )
})

# Table 5 logistic regression
s$srhf <- factor(s$srh)
s$marf <- factor(ifelse(s$mar %in% c(4, 5), 45, s$mar), levels = c(1, 2, 3, 45, 6, 7))
m <- glm(lon ~ srhf + chron + gross + fine + marf, data = s, family = binomial)
co <- summary(m)$coefficients
coefs <- lapply(seq_len(nrow(co)), function(i) {
  b <- co[i, 1]; se <- co[i, 2]
  list(
    term = rownames(co)[i],
    B = unname(b), SE = unname(se),
    OR = unname(exp(b)),
    CI_lo = unname(exp(b - qnorm(0.975) * se)),
    CI_hi = unname(exp(b + qnorm(0.975) * se)),
    z = unname(co[i, 3]),
    p = unname(co[i, 4])
  )
})

L0 <- m$null.deviance; L1 <- m$deviance; n <- nrow(s)
ph <- fitted(m); pr <- ph >= 0.19
g_dec <- cut(ph, quantile(ph, 0:10 / 10), include.lowest = TRUE)
obs_hl <- tapply(s$lon, g_dec, sum); exp_hl <- tapply(ph, g_dec, sum); nn_hl <- tapply(ph, g_dec, length)
hl_chi2 <- unname(sum((obs_hl - exp_hl)^2 / (exp_hl * (1 - exp_hl / nn_hl))))

excluded_p <- lapply(setNames(c("age", "fem", "hc", "doc"), c("age", "fem", "hc", "doc")), function(v) {
  m2 <- update(m, as.formula(paste(". ~ . +", v)))
  unname(anova(m, m2, test = "LRT")[2, 5])
})

# Table 6 z-tests vs Theeke (2009) printed estimates
orig_B  <- c(0.249, 0.374, 0.744, 1.179, 0.082, 0.118, 0.191, 2.474, 0.573, 1.155, 1.599, 1.112)
orig_SE <- c(0.133, 0.130, 0.138, 0.160, 0.024, 0.023, 0.056, 0.252, 0.247, 0.119, 0.089, 0.175)
rep_B   <- co[-1, 1]
rep_SE  <- co[-1, 2]
z_diff  <- (rep_B - orig_B) / sqrt(rep_SE^2 + orig_SE^2)
p_diff  <- 2 * pnorm(-abs(z_diff))
tab6 <- lapply(seq_along(orig_B), function(i) {
  list(term = rownames(co)[i + 1], z_diff = unname(z_diff[i]), p_diff = unname(p_diff[i]))
})

out <- list(
  engine = paste0("R ", getRversion()),
  wave_audit = list(
    total_variables = ncol(d),
    wave_prefixed_count = length(wave_vars),
    non_wave6_prefixed_count = length(non_w6_vars),
    actual_wave = "Wave 6 (2002)",
    reported_wave_in_v2 = "2020 (Wave 15)",
    rand_documented_inw6_2002 = 18165L,
    rand_documented_inw15_2020 = 15723L
  ),
  variables = var_info,
  figure1 = fig1,
  lonely_n = sum(s$lon == 1),
  not_lonely_n = sum(s$lon == 0),
  table1 = tab1,
  table3 = tab3,
  table4 = tab4,
  table5 = list(
    coefficients = coefs,
    neg2LL_initial = L0,
    neg2LL_final = L1,
    lr_chi2 = L0 - L1,
    lr_df = m$df.null - m$df.residual,
    mcfadden_r2 = 1 - L1 / L0,
    nagelkerke_r2 = (1 - exp((L1 - L0) / n)) / (1 - exp(-L0 / n)),
    hl_chi2 = hl_chi2,
    hl_p = 1 - pchisq(hl_chi2, 8),
    sens_lonely_pct = 100 * mean(pr[s$lon == 1]),
    spec_not_lonely_pct = 100 * mean(!pr[s$lon == 0]),
    overall_acc_pct = 100 * mean(pr == (s$lon == 1)),
    excluded_lrt_p = excluded_p
  ),
  table6 = tab6
)

writeLines(toJSON(out, auto_unbox = TRUE, pretty = TRUE, digits = 8), out_json)
cat("Wrote R verification JSON:", out_json, "\n")
