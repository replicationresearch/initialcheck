# Independent check of ADV-001 (016): are clean IPIP_OC / IPIP_CC swapped relative to SPSS RENAME (IV05 -> CC, IV06 -> OC)?
suppressMessages(library(readxl)); a <- commandArgs(TRUE)
raw <- as.data.frame(read_excel(a[1])); cl <- as.data.frame(read_excel(a[2]))
blk <- function(d, pat) { m <- as.matrix(d[, grep(pat, names(d)), drop = FALSE]); suppressWarnings(matrix(as.numeric(m), nrow(m))) }
R <- list(T1 = blk(raw, "^IV01_"), CC = blk(raw, "^IV05_"), OC = blk(raw, "^IV06_"), T2 = blk(raw, "^IV07_"))
C <- list(T1 = blk(cl, "^IPIP_T1_"), CC = blk(cl, "^IPIP_CC_"), OC = blk(cl, "^IPIP_OC_"), T2 = blk(cl, "^IPIP_T2_"))
cat("cols raw", sapply(R, ncol), "| clean", sapply(C, ncol), "\n")
sub <- function(small, big) { s <- small[!is.na(small)]; b <- big[!is.na(big)]; if (!length(s)) return(NA)
  ts <- table(factor(s, 1:7)); tb <- table(factor(b, 1:7)); all(ts <= tb) }
res <- t(sapply(seq_len(nrow(cl)), function(i) {
  cand <- which(sapply(seq_len(nrow(raw)), function(j) isTRUE(sub(C$T1[i, ], R$T1[j, ])) && isTRUE(sub(C$T2[i, ], R$T2[j, ]))))
  if (length(cand) != 1) return(c(n = length(cand), OCinIV06 = NA, OCinIV05 = NA, CCinIV05 = NA, CCinIV06 = NA))
  j <- cand; c(n = 1, OCinIV06 = sub(C$OC[i, ], R$OC[j, ]), OCinIV05 = sub(C$OC[i, ], R$CC[j, ]),
               CCinIV05 = sub(C$CC[i, ], R$CC[j, ]), CCinIV06 = sub(C$CC[i, ], R$OC[j, ])) }))
cat("clean rows:", nrow(cl), " uniquely matched via T1+T2:", sum(res[, "n"] == 1), "\n")
u <- res[res[, "n"] == 1, ]
cat("clean OC within raw IV06 (RENAME=OC):", sum(u[, "OCinIV06"], na.rm = TRUE), " within raw IV05 (RENAME=CC):", sum(u[, "OCinIV05"], na.rm = TRUE), "\n")
cat("clean CC within raw IV05 (RENAME=CC):", sum(u[, "CCinIV05"], na.rm = TRUE), " within raw IV06 (RENAME=OC):", sum(u[, "CCinIV06"], na.rm = TRUE), "\n")