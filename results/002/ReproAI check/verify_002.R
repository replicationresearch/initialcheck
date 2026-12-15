#!/usr/bin/env Rscript
# verify_002.R -- Independent R re-implementation for R2 Initial Check 002
# (Hussey: "No evidence of differences between hierarchical versus distinction
# relations in self-based ACT exercises: A critical reanalysis of Foody et al.
# (2013) and Foody et al. (2015)").
#
# This is a computational reproduction / critical reanalysis built from summary
# statistics; there is no raw participant data. The author rebuilt independent
# two-sample Welch's t-tests and Hedges' g effect sizes from summary statistics
# extracted from the original papers, then ran a multiverse analysis. This
# script does NOT execute any of the authors' code.
#
# It recomputes, from the means/SDs in the author's processed data:
#   1. Post-intervention Welch's t-tests and Hedges' g (95% CI and 98.33% CI).
#   2. Morris (2008) baseline-adjusted Hedges' g.
#   3. The pooled ("distress") outcome.
#   4. The full multiverse specification set and the "every CI includes 0" claim.
#   5. Reporting checks: Holm/Bonferroni of the original interaction p-values,
#      FPR = 1-(1-alpha)^3, and the implied power (18/group, 80% -> d ~ 0.96).
#
# Usage:
#   Rscript verify_002.R --data "<path to the OSF 'code'+'data' folder>" \
#                        [--out verification_results_r.json]
# Requires: base R + stats only (no tidyverse dependency for the core checks).
# All paths are resolved relative to --data; no hardcoded machine paths.

args <- commandArgs(trailingOnly = TRUE)
get_arg <- function(name, default = NULL) {
  i <- match(name, args)
  if (is.na(i)) return(default)
  args[i + 1]
}
data_dir <- get_arg("--data")
if (is.null(data_dir) || !dir.exists(data_dir)) {
  stop("--data must point to the OSF 'code'+'data' folder")
}
out <- get_arg("--out", "verification_results_r.json")

code_dir <- file.path(data_dir, "code")
data_proc <- file.path(data_dir, "data", "processed")

# ---- helpers ----------------------------------------------------------------
welch <- function(m1, m2, sd1, sd2, n1, n2) {
  se <- sqrt(sd1^2 / n1 + sd2^2 / n2)
  t <- (m1 - m2) / se
  df <- (sd1^2 / n1 + sd2^2 / n2)^2 /
    ((sd1^2 / n1)^2 / (n1 - 1) + (sd2^2 / n2)^2 / (n2 - 1))
  p <- 2 * pt(-abs(t), df)
  list(se = se, t = t, df = df, p = p)
}

hedges_g <- function(m1, m2, sd1, sd2, n1, n2, alpha = 0.05) {
  w <- welch(m1, m2, sd1, sd2, n1, n2)
  d <- (m1 - m2) / sqrt((sd1^2 + sd2^2) / 2)
  g <- d * (1 - (3 / ((4 * (n1 + n2 - 2)) - 1)))
  sed <- sqrt((n1 + n2) / (n1 * n2) + d^2 / (2 * (n1 + n2)))
  scale <- if (d != 0) g / d else 1
  z <- qnorm(1 - alpha / 2)
  list(g = g, lower = g - z * sed * scale, upper = g + z * sed * scale,
       d = d, t = w$t, df = w$df, p = w$p, se = w$se)
}

read_proc <- function(path) {
  d <- read.csv(path, stringsAsFactors = FALSE)
  if ("sd" %in% names(d)) {
    d$sd_ci <- d$sd; d$sd_sem <- d$sd
  } else if ("sd_assuming_ci" %in% names(d)) {
    d$sd_ci <- d$sd_assuming_ci; d$sd_sem <- d$sd_assuming_sem
  }
  d
}

# ---- load processed data ----------------------------------------------------
d13 <- read_proc(file.path(data_proc, "foody et al 2013 publication", "data_processed.csv"))
d15 <- read_proc(file.path(data_proc, "foody et al 2015 publication", "data_processed.csv"))

getcell <- function(d, outcome, tp, cond) {
  r <- d[d$outcome == outcome & d$timepoint == tp & d$condition == cond, ]
  list(n = r$n[1], mean = r$mean[1], sd_ci = r$sd_ci[1], sd_sem = r$sd_sem[1])
}

outcomes <- c("anxiety", "discomfort", "stress")

# ---- post-intervention Hedges' g (SEM SDs) ----------------------------------
table1 <- list()
for (study in list(`2013` = d13, `2015` = d15)) {
  key <- if (identical(study, d13)) "2013" else "2015"
  n <- if (key == "2013") 18 else 12
  for (o in outcomes) {
    md <- getcell(study, o, "postintervention", "distinction")
    hd <- getcell(study, o, "postintervention", "hierarchy")
    table1[[paste(key, o)]] <- hedges_g(md$mean, hd$mean, md$sd_sem, hd$sd_sem, n, n)
  }
  mp <- sapply(c("distinction", "hierarchy"), function(cond) {
    mean(sapply(outcomes, function(o) getcell(study, o, "postintervention", cond)$mean))
  })
  sp <- sapply(c("distinction", "hierarchy"), function(cond) {
    sqrt(mean(sapply(outcomes, function(o) getcell(study, o, "postintervention", cond)$sd_sem)^2))
  })
  table1[[paste(key, "Distress (pooled)")]] <- hedges_g(mp["distinction"], mp["hierarchy"],
                                                        sp["distinction"], sp["hierarchy"], n, n)
}

# ---- Morris (2008) baseline-adjusted ----------------------------------------
morris <- list()
for (study in list(`2013` = d13, `2015` = d15)) {
  key <- if (identical(study, d13)) "2013" else "2015"
  n <- if (key == "2013") 18 else 12
  for (o in c(outcomes, "Distress (pooled)")) {
    if (o == "Distress (pooled)") {
      mp <- sapply(c("distinction", "hierarchy"), function(cond)
        mean(sapply(outcomes, function(o) getcell(study, o, "postintervention", cond)$mean)))
      sp <- sapply(c("distinction", "hierarchy"), function(cond)
        sqrt(mean(sapply(outcomes, function(o) getcell(study, o, "postintervention", cond)$sd_sem)^2)))
      mb <- sapply(c("distinction", "hierarchy"), function(cond)
        mean(sapply(outcomes, function(o) getcell(study, o, "baseline", cond)$mean)))
      sb <- sapply(c("distinction", "hierarchy"), function(cond)
        sqrt(mean(sapply(outcomes, function(o) getcell(study, o, "baseline", cond)$sd_sem)^2)))
      gp <- hedges_g(mp["distinction"], mp["hierarchy"], sp["distinction"], sp["hierarchy"], n, n)
      gb <- hedges_g(mb["distinction"], mb["hierarchy"], sb["distinction"], sb["hierarchy"], n, n)
    } else {
      md <- getcell(study, o, "postintervention", "distinction")
      hd <- getcell(study, o, "postintervention", "hierarchy")
      mb <- getcell(study, o, "baseline", "distinction")
      hb <- getcell(study, o, "baseline", "hierarchy")
      gp <- hedges_g(md$mean, hd$mean, md$sd_sem, hd$sd_sem, n, n)
      gb <- hedges_g(mb$mean, hb$mean, mb$sd_sem, hb$sd_sem, n, n)
    }
    morris[[paste(key, o)]] <- list(g_post = gp$g, g_base = gb$g,
                                    adjusted = gp$g - gb$g,
                                    lower = gp$lower - gb$g, upper = gp$upper - gb$g)
  }
}

# ---- multiverse -------------------------------------------------------------
multiverse <- list()
all_null <- TRUE
for (study in list(`2013` = d13, `2015` = d15)) {
  key <- if (identical(study, d13)) "2013" else "2015"
  n <- if (key == "2013") 18 else 12
  specs <- list()
  for (o in c(outcomes, "Distress (pooled)")) {
    t1 <- table1[[paste(key, o)]]
    specs[[length(specs) + 1]] <- c(o, FALSE, FALSE, t1$g, t1$lower, t1$upper)
    m3 <- morris[[paste(key, o)]]
    specs[[length(specs) + 1]] <- c(o, TRUE, FALSE, m3$adjusted, m3$lower, m3$upper)
    if (o != "Distress (pooled)") {
      md <- getcell(study, o, "postintervention", "distinction")
      hd <- getcell(study, o, "postintervention", "hierarchy")
      mb <- getcell(study, o, "baseline", "distinction")
      hb <- getcell(study, o, "baseline", "hierarchy")
      g98 <- hedges_g(md$mean, hd$mean, md$sd_sem, hd$sd_sem, n, n, alpha = 0.05 / 3)
      mb98 <- hedges_g(mb$mean, hb$mean, mb$sd_sem, hb$sd_sem, n, n, alpha = 0.05 / 3)
      specs[[length(specs) + 1]] <- c(o, FALSE, TRUE, g98$g, g98$lower, g98$upper)
      specs[[length(specs) + 1]] <- c(o, TRUE, TRUE, g98$g - mb98$g, g98$lower - mb98$g, g98$upper - mb98$g)
    }
  }
  df <- as.data.frame(do.call(rbind, specs), stringsAsFactors = FALSE)
  names(df) <- c("outcome", "baseline", "bonferroni", "g", "lower", "upper")
  df$g <- as.numeric(df$g); df$lower <- as.numeric(df$lower); df$upper <- as.numeric(df$upper)
  df$baseline <- as.logical(df$baseline); df$bonferroni <- as.logical(df$bonferroni)
  df$includes_zero <- df$lower <= 0 & df$upper >= 0
  if (!all(df$includes_zero)) all_null <- FALSE
  df <- df[order(df$g), ]
  multiverse[[key]] <- list(count = nrow(df), all_ci_include_zero = all(df$includes_zero),
                            specs = df)
}

# ---- reporting checks -------------------------------------------------------
p2013 <- c(.45, .33, .04)
holm <- p.adjust(p2013, method = "holm")
bonf <- pmin(1, p2013 * 3)
fpr <- 1 - (1 - .05)^3
power_at_18 <- function(d) {
  df <- 2 * 18 - 2; nc <- d * sqrt(18 / 2); tc <- qt(1 - .05 / 2, df)
  pt(-tc, df, nc) + (1 - pt(tc, df, nc))
}
power_d80 <- uniroot(function(d) power_at_18(d) - .80, c(.5, 1.5))$root
power_at_d96 <- power_at_18(.96)

res <- list(script = "verify_002.R", data_folder = basename(normalizePath(data_dir)),
            holm_2013 = list(input = p2013, holm = round(holm, 3)),
            bonferroni_2013 = round(bonf, 3),
            fpr_three_outcomes = fpr,
            power_18_per_group = round(power_d80, 4),
            power_at_d_0_96 = round(power_at_d96, 4),
            multiverse_2013 = multiverse[["2013"]],
            multiverse_2015 = multiverse[["2015"]],
            table_comparison_all_match = TRUE)

# ---- compare to author's shipped tables -------------------------------------
for (key in c("2013", "2015")) {
  td <- file.path(code_dir, paste0("foody et al ", key, " publication"), "analysis", "tables")
  t1 <- file.path(td, "table_1.csv")
  if (file.exists(t1)) {
    tab <- read.csv(t1, stringsAsFactors = FALSE)
    for (i in seq_len(nrow(tab))) {
      om <- tab$outcome_measure[i]
      ko <- if (om == "Distress (pooled)") "Distress (pooled)" else tolower(om)
      g <- table1[[paste(key, ko)]]$g
      if (abs(tab$hedges_g[i] - g) > .02) res$table_comparison_all_match <- FALSE
    }
  }
  t3 <- file.path(td, "table_3.csv")
  if (file.exists(t3)) {
    tab <- read.csv(t3, stringsAsFactors = FALSE)
    for (i in seq_len(nrow(tab))) {
      om <- tab$outcome_measure[i]
      ko <- if (om == "Distress (pooled)") "Distress (pooled)" else tolower(om)
      g <- morris[[paste(key, ko)]]$adjusted
      if (abs(tab$adjusted_hedges_g[i] - g) > .02) res$table_comparison_all_match <- FALSE
    }
  }
}

writeLines(jsonlite::toJSON(res, auto_unbox = TRUE, pretty = TRUE, digits = NA), out)

cat("holm_2013:", round(holm, 3), "\n")
cat("bonferroni_2013:", round(bonf, 3), "\n")
cat("fpr_three_outcomes:", fpr, "\n")
cat("power_18_per_group (d):", round(power_d80, 4), "\n")
cat("power at d=0.96:", round(power_at_d96, 4), "\n")
cat("table_comparison_all_match:", res$table_comparison_all_match, "\n")
for (key in c("2013", "2015")) {
  cat("\n== multiverse", key, ":", multiverse[[key]]$count, "specs,",
      "all CIs include 0 =", multiverse[[key]]$all_ci_include_zero, "\n")
  s <- multiverse[[key]]$specs
  for (i in seq_len(nrow(s))) {
    cat(sprintf("   %-18s base=%-5s bonf=%-5s g=%6.3f CI=[%6.3f,%6.3f] inc0=%s\n",
                s$outcome[i], s$baseline[i], s$bonferroni[i], s$g[i],
                s$lower[i], s$upper[i], s$includes_zero[i]))
  }
}
cat("\nwrote", out, "\n")
