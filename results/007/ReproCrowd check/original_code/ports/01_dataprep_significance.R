# Translation of inputs/007/01_code/01_dataprep_significance.do (Stata 18) into R.
# Stata is not available on this computer, so the authors' do-file is translated line by line.
# Working directory: the staged author root (inputs/007), so "$data" = 00_data and
# "$posted" = 02_posted (00_master.do lines 18-25 define these globals relative to the package root).
#
# Differences between the languages:
# - haven::read_dta returns Stata missing values (., .a-.z) as NA; value labels are dropped
#   (zap_labels) so that only the stored numeric codes are used, as in Stata's calculations.
# - Stata's `append` fills variables that exist in only one file with missing values; here the
#   missing columns are added as NA before rbind.
# - Stata's `sort` is not stable within ties; R's order() is. The row order within ID/experiment
#   ties has no influence on any later estimate.

suppressPackageStartupMessages(library(haven))

data_dir <- "00_data"
posted   <- "02_posted"
dir.create(posted, showWarnings = FALSE, recursive = TRUE)

rd <- function(path) {
  d <- as.data.frame(haven::zap_labels(haven::read_dta(path)))
  for (v in names(d)) { attr(d[[v]], "label") <- NULL; attr(d[[v]], "format.stata") <- NULL }
  d
}

# --- Original lines 24-38: FE data, rename to FS names, recode dropout, experiment = 0 ---------
fe <- rd(file.path(data_dir, "validation_fe.dta"))
fe <- fe[, c("ID", "callback_strict", "fe_applicant_female", "fe_applicant_migration",
             "fe_applicant_dropout", "occupational_field", "wave")]
names(fe)[names(fe) == "callback_strict"]        <- "invitation"
names(fe)[names(fe) == "fe_applicant_female"]    <- "applicant_female"
names(fe)[names(fe) == "fe_applicant_migration"] <- "applicant_migration"
# recode fe_applicant_dropout (0=2 "Abitur")(1=3 "Dropout"), gen(applicant_education)
# (values not listed in a recode rule are copied unchanged; missing stays missing)
fe$applicant_education <- ifelse(!is.na(fe$fe_applicant_dropout) & fe$fe_applicant_dropout == 0, 2,
                           ifelse(!is.na(fe$fe_applicant_dropout) & fe$fe_applicant_dropout == 1, 3,
                                  fe$fe_applicant_dropout))
fe$experiment <- 0
haven::write_dta(fe, file.path(posted, "validation_fe_significance.dta"))

# --- Original lines 41-52: FS data, rename, experiment = 1 -------------------------------------
fs <- rd(file.path(data_dir, "validation_fs.dta"))
fs <- fs[, c("ID", "vignette_nr", "fs_applicant_education", "fs_applicant_migration",
             "fs_applicant_female", "fs_ses", "fs_achievement", "occupational_field",
             "invitation_dich", "wave")]
names(fs)[names(fs) == "fs_applicant_female"]    <- "applicant_female"
names(fs)[names(fs) == "fs_applicant_migration"] <- "applicant_migration"
names(fs)[names(fs) == "fs_applicant_education"] <- "applicant_education"
names(fs)[names(fs) == "invitation_dich"]        <- "invitation"
fs$experiment <- 1

# --- Original lines 55-59: append FE to FS, sort by ID experiment, save ------------------------
allv <- union(names(fs), names(fe))
for (v in setdiff(allv, names(fs))) fs[[v]] <- NA_real_
for (v in setdiff(allv, names(fe))) fe[[v]] <- NA_real_
pooled <- rbind(fs[, allv], fe[, allv])
pooled <- pooled[order(pooled$ID, pooled$experiment), ]
rownames(pooled) <- NULL
haven::write_dta(pooled, file.path(posted, "validation_significance_test.dta"))

cat("Saved", file.path(posted, "validation_significance_test.dta"), "with", nrow(pooled), "observations\n")
