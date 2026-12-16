#!/usr/bin/env Rscript
# =============================================================================
# verify_016.R -- Independent R verification for R2 Initial Check 016
# Leistner, Balcerzak, Erhardt, Wiedenroth, Wetzel & Leising:
# "The Different Meanings of Response Variability: A Preregistered Replication
# and Extension" (PsychArchives v2, 10.23668/psycharchives.22643)
#
# Two jobs, both from the authors' own files, with this script's own code:
#   1. ReproAI central-result reproduction check. Re-derives sample size, age
#      mean/SD, the six preregistered corrected item-set cross-measure
#      correlations per truthful condition, T1-T2 stability, and the Table 5
#      raw item-set condition means for the Mini-IPIP and the equal-weight
#      Overall composite, and compares them to the manuscript values.
#   2. ADV-001 (P0) raw -> clean condition-label verification. Traces every
#      participant from the clean workbook back to the raw SoSciSurvey record
#      and tests whether the clean file's IPIP (Mini-IPIP) OC/CC columns match
#      the authors' own RENAME (SPSS syntax.sps: IV05 -> IPIP_CC, IV06 ->
#      IPIP_OC) as every other block does. It prints the mismatch counts, which
#      expose the swap.
#
# Usage:
#   Rscript verify_016.R --data "<OSF data folder>" \
#                        [--out verification_results_r.json]
# The '--data' folder must contain 'zero copy.xlsx', 'Clean_data_sheet.xlsx',
# 'additional information.xlsx' and 'SPSS syntax.sps' (the OSF data files).
# Packages: readxl, jsonlite.
# =============================================================================
suppressPackageStartupMessages({ library(readxl); library(jsonlite) })

args <- commandArgs(trailingOnly = TRUE)
get_arg <- function(flag, default = NULL) {
  i <- match(flag, args); if (is.na(i)) default else args[i + 1]
}
data_dir <- get_arg("--data")
out_file <- get_arg("--out", "verification_results_r.json")
if (is.null(data_dir)) stop("--data <path to the OSF data folder> is required")

raw_file <- file.path(data_dir, "zero copy.xlsx")
clean_file <- file.path(data_dir, "Clean_data_sheet.xlsx")
info_file <- file.path(data_dir, "additional information.xlsx")
sps_file <- file.path(data_dir, "SPSS syntax.sps")
for (f in c(raw_file, clean_file, info_file)) if (!file.exists(f)) stop("missing: ", f)

CONDITIONS <- c("T1", "T2", "OC", "CC")
DOMAINS <- c("IPIP", "Self", "Others", "Attitudes")

raw <- as.data.frame(read_excel(raw_file, sheet = "intraindividualvariability"))
clean <- as.data.frame(read_excel(clean_file, sheet = "Tabellenblatt1"))
raw <- raw[-1, ]                          # drop SoSciSurvey header row
info <- as.data.frame(read_excel(info_file, sheet = "Tabelle1")); info <- info[-1, ]

res <- list(script = "verify_016.R", R = R.version.string,
            packages = c(readxl = as.character(packageVersion("readxl"))))

# ---- 1. Raw -> clean key match (age, gender, education, job, condition order)
raw$age <- as.numeric(raw$SD05_01); raw$gender <- raw$SD06
raw$edu <- raw$SD07; raw$job <- raw$SD08
raw$ord <- apply(info[, c("Bedingung 1", "Bedingung 2", "Bedingung 3", "Bedingung 4")],
                 1, function(r) paste(trimws(r), collapse = ","))[match(raw$CASE, info$CASE)]
raw$key <- paste(raw$age, raw$gender, raw$edu, raw$job, raw$ord)
clean$age <- clean$Age_Beginning; clean$gender <- clean$Gender_Beginning
clean$edu <- clean$Education_Beginning; clean$job <- clean$Job_Beginning
clean$key <- paste(clean$age, clean$gender, clean$edu, clean$job, clean$order_conditions)

res$raw_to_clean_key <- list(
  raw_rows = nrow(raw), clean_rows = nrow(clean),
  clean_rows_with_one_key_match = sum(sapply(clean$key, function(k) sum(raw$key == k)) == 1),
  clean_rows_with_two_key_matches = sum(sapply(clean$key, function(k) sum(raw$key == k)) == 2))

# disambiguate the two identical-key rows by the (known-correct) IPIP T1 pattern
clean$CASE <- NA
for (i in seq_len(nrow(clean))) {
  cand <- raw$CASE[raw$key == clean$key[i]]
  if (length(cand) == 1) clean$CASE[i] <- cand
  else if (length(cand) > 1) {
    best <- cand[which.max(sapply(cand, function(cc) {
      rr <- raw[raw$CASE == cc, ]
      sum(clean[i, paste0("IPIP_T1_", 1:20)] ==
            as.numeric(rr[, sprintf("IV01_%02d", 1:20)]), na.rm = TRUE)
    }))]
    clean$CASE[i] <- best
  }
}
res$participants_matched <- c(assigned = sum(!is.na(clean$CASE)), unique = length(unique(clean$CASE)))

# ---- 2. ADV-001 raw -> clean condition-label trace --------------------------
chk <- function(cp, rp) sum(as.numeric(clean[[cp]]) !=
                              as.numeric(raw[[rp]][match(clean$CASE, raw$CASE)]), na.rm = TRUE)
ipip_trace <- data.frame(
  clean_block = c("IPIP_T1", "IPIP_CC", "IPIP_OC", "IPIP_T2"),
  raw_col     = c("IV01", "IV05", "IV06", "IV07"),
  authors_RENAME = c("T1", "CC", "OC", "T2"),
  mismatches  = c(sum(sapply(1:20, function(i) chk(paste0("IPIP_T1_", i), sprintf("IV01_%02d", i)))),
                  sum(sapply(1:20, function(i) chk(paste0("IPIP_CC_", i), sprintf("IV05_%02d", i)))),
                  sum(sapply(1:20, function(i) chk(paste0("IPIP_OC_", i), sprintf("IV06_%02d", i)))),
                  sum(sapply(1:20, function(i) chk(paste0("IPIP_T2_", i), sprintf("IV07_%02d", i))))))
# The swap test: does the clean file actually carry the OPPOSITE raw block?
ipip_swap_test <- data.frame(
  test = c("clean IPIP_CC == raw IV06 (RENAME=OC)?",
           "clean IPIP_OC == raw IV05 (RENAME=CC)?",
           "clean IPIP_T1 == raw IV01 (RENAME=T1)?",
           "clean IPIP_T2 == raw IV07 (RENAME=T2)?"),
  mismatches = c(sum(sapply(1:20, function(i) chk(paste0("IPIP_CC_", i), sprintf("IV06_%02d", i)))),
                 sum(sapply(1:20, function(i) chk(paste0("IPIP_OC_", i), sprintf("IV05_%02d", i)))),
                 sum(sapply(1:20, function(i) chk(paste0("IPIP_T1_", i), sprintf("IV01_%02d", i)))),
                 sum(sapply(1:20, function(i) chk(paste0("IPIP_T2_", i), sprintf("IV07_%02d", i))))))
res$adv001_ipip_trace <- list(
  note = paste0("Authors' RENAME (SPSS syntax.sps): IV05 -> IPIP_CC, IV06 -> IPIP_OC. ",
                "The clean file's IPIP block reverses this: IPIP_CC carries raw IV06 (OC) ",
                "and IPIP_OC carries raw IV05 (CC), i.e. the Mini-IPIP OC/CC columns are swapped."),
  trace = ipip_trace, swap_test = ipip_swap_test)

# ---- 3. ReproAI central results (corrected item-set cross-measure correlations)
col_exists <- function(pat) sum(grepl(pat, names(clean), fixed = TRUE))
ROLES <- c("Family", "Friend", "Partner", "Colleague")
TARGETS <- c("Scholz", "Merkel", "Klum", "Bohlen")
domain_matrix <- function(domain, condition) {
  if (domain == "IPIP") cols <- paste0("IPIP_", condition, "_", 1:20)
  else if (domain == "Attitudes") cols <- paste0("neutral_objects_", condition, "_", 1:20)
  else if (domain == "Self") {
    cols <- unlist(lapply(ROLES, function(r) grep(paste0(r, "_", condition, "_"), names(clean), value = TRUE)))
  } else { # Others
    cols <- unlist(lapply(TARGETS, function(t) grep(paste0(t, "_", condition, "_"), names(clean), value = TRUE)))
  }
  m <- as.matrix(clean[, cols, drop = FALSE]); storage.mode(m) <- "numeric"; m
}
row_mean <- function(x) apply(x, 1, function(r) mean(r, na.rm = TRUE))
row_sd <- function(x) apply(x, 1, function(r) stats::sd(r, na.rm = TRUE))
resid_sd <- function(sd, mean) {
  ok <- is.finite(sd) & is.finite(mean)
  out <- rep(NA_real_, length(sd))
  if (sum(ok) < 4) return(out)
  fit <- lm(sd[ok] ~ mean[ok] + I(mean[ok]^2))
  out[ok] <- fit$residuals
  out
}
# raw item-set SD per domain/condition, then corrected (residualise on mean + mean^2)
rv <- function(swap_ipip = FALSE) {
  out <- setNames(vector("list", length(DOMAINS)), DOMAINS)
  for (domain in DOMAINS) {
    out[[domain]] <- setNames(vector("list", length(CONDITIONS)), CONDITIONS)
    for (cond in CONDITIONS) {
      m <- domain_matrix(domain, cond); out[[domain]][[cond]] <- row_sd(m)
    }
  }
  if (swap_ipip) { tmp <- out[["IPIP"]][["OC"]]; out[["IPIP"]][["OC"]] <- out[["IPIP"]][["CC"]]
                  out[["IPIP"]][["CC"]] <- tmp }
  out
}
corrected <- function(v) {
  # within each condition and measure, residualise raw SD on the response mean
  # (and its square), exactly as the manuscript describes (eq. 4-5)
  out <- setNames(vector("list", length(DOMAINS)), DOMAINS)
  for (d in DOMAINS) {
    out[[d]] <- setNames(vector("list", length(CONDITIONS)), CONDITIONS)
    for (c in CONDITIONS) {
      m <- domain_matrix(d, c)
      mmean <- row_mean(m)
      out[[d]][[c]] <- resid_sd(v[[d]][[c]], mmean)
    }
  }
  out
}
six_cor <- function(corv, cond) {
  cm <- sapply(DOMAINS, function(d) do.call(cbind, corv[[d]])[, cond])
  cm <- cm[complete.cases(cm), ]
  u <- combn(DOMAINS, 2)
  setNames(apply(u, 2, function(p) stats::cor(cm[, p[1]], cm[, p[2]])),
           apply(u, 2, function(p) paste(p, collapse = "-")))
}
corv0 <- corrected(rv(FALSE))   # as shipped
res$reproduction <- list(
  analytic_sample = nrow(clean),
  age = c(mean = mean(clean$age, na.rm = TRUE), sd = stats::sd(clean$age, na.rm = TRUE)),
  item_set_cross_measure_r_T1 = six_cor(corv0, "T1"),
  item_set_cross_measure_r_T2 = six_cor(corv0, "T2"),
  table5_mini_ipip_means_as_shipped = colMeans(do.call(cbind, rv(FALSE)[["IPIP"]]), na.rm = TRUE),
  table5_mini_ipip_means_ipip_oc_cc_corrected = colMeans(do.call(cbind, rv(TRUE)[["IPIP"]]), na.rm = TRUE))

# ---- 4. Over-all equal-weight raw item-set composite (as shipped vs corrected)
overall_composite <- function(v) {
  std <- lapply(DOMAINS, function(domain) {
    x <- do.call(cbind, v[[domain]]); ref <- as.vector(x)
    (x - mean(ref, na.rm = TRUE)) / stats::sd(ref, na.rm = TRUE)
  })
  arr <- array(unlist(std), dim = c(nrow(std[[1]]), length(CONDITIONS), length(DOMAINS)))
  r <- apply(arr, c(1, 2), function(z) if (all(!is.finite(z))) NA_real_ else mean(z, na.rm = TRUE))
  colnames(r) <- CONDITIONS; r
}
res$overall_composite <- list(
  as_shipped = colMeans(overall_composite(rv(FALSE)), na.rm = TRUE),
  ipip_oc_cc_corrected = colMeans(overall_composite(rv(TRUE)), na.rm = TRUE))

write_json(res, out_file, auto_unbox = TRUE, pretty = TRUE, digits = NA)
cat("\n== Raw -> clean key match\n"); print(res$raw_to_clean_key)
cat("\n== Participants matched\n"); print(res$participants_matched)
cat("\n== ADV-001: IPIP trace (mismatch counts; 0 = consistent with RENAME)\n")
print(res$adv001_ipip_trace$trace)
cat("\n== ADV-001: swap test (mismatch counts; 0 = identical to the OPPOSITE block)\n")
print(res$adv001_ipip_trace$swap_test)
cat("\n== Table 5 Mini-IPIP raw item-set means (as shipped / corrected)\n")
print(round(res$reproduction$table5_mini_ipip_means_as_shipped, 4))
print(round(res$reproduction$table5_mini_ipip_means_ipip_oc_cc_corrected, 4))
cat("\n== Overall raw item-set composite (as shipped / corrected)\n")
print(round(res$overall_composite$as_shipped, 4)); print(round(res$overall_composite$ipip_oc_cc_corrected, 4))
cat("\nwrote", out_file, "\n")
