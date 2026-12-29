# Translation of inputs/007/01_code/02_descriptives.do (Stata 18) into R.
# Working directory: staged author root (inputs/007); "$data" = 00_data.
# Differences: Stata's `sum` reports Obs/Mean/Std. dev./Min/Max (sd with n-1, as R's sd);
# `fre` (user-written) is replaced by table() with counts and percentages; `corr` uses
# listwise deletion over the listed variables, reproduced with use = "complete.obs".
# Value labels are dropped; the stored codes are used.

suppressPackageStartupMessages(library(haven))
rd <- function(path) as.data.frame(haven::zap_labels(haven::read_dta(path)))
summ <- function(d, vars) {
  out <- do.call(rbind, lapply(vars, function(v) {
    x <- d[[v]]; x <- x[!is.na(x)]
    data.frame(Variable = v, Obs = length(x), Mean = mean(x), Std.dev = sd(x), Min = min(x), Max = max(x))
  }))
  print(out, row.names = FALSE, digits = 7)
}
fre <- function(d, v) {
  x <- d[[v]]; tb <- table(x, useNA = "ifany")
  cat("\n", v, "\n", sep = "")
  print(data.frame(value = names(tb), freq = as.integer(tb), percent = 100 * as.integer(tb) / length(x)), row.names = FALSE)
}

# Lines 20-29: Table 2 left panel (FE)
fe <- rd("00_data/validation_fe.dta")
cat("FE: sum callback_strict\n"); summ(fe, "callback_strict")
fre(fe, "occupational_field")

# Lines 32-45: Table 2 right panel (FS)
fs <- rd("00_data/validation_fs.dta")
cat("\nFS: sum invitation_dich\n"); summ(fs, "invitation_dich")
fs$recruiter_responsible[!is.na(fs$recruiter_responsible) & fs$recruiter_responsible <= -1] <- NA  # recode (min/-1=.)
fre(fs, "occupational_field"); fre(fs, "recruiter_responsible")
summ(fs, c("socdesire_std", "time_use", "survatt_std"))

# Lines 49-56: Table S5
cat("\nTable S5 (FS correlations)\n")
print(cor(fs[, c("fs_applicant_female", "fs_applicant_migration", "fs_applicant_education", "fs_ses", "fs_achievement")],
          use = "complete.obs"), digits = 4)
# Lines 60-65: Table S6
cat("\nTable S6 (FE correlations)\n")
print(cor(fe[, c("fe_applicant_female", "fe_applicant_migration", "fe_applicant_education")], use = "complete.obs"), digits = 4)
