#!/usr/bin/env Rscript
# Reference solution: run the released scTenifoldKnk virtual-knockout framework
# on the TREM2 cuprizone microglia data and emit a ranked target table.
suppressMessages({
  library(Matrix)
  library(scTenifoldNet)
})

REPO <- Sys.getenv("REPO_DIR", "/solution/repo")
for (f in c("scTenifoldKnk.R", "scQC.R", "dRegulation.R", "heatKernel.R",
            "strictDirection.R", "qFilter.R", "restoreSeed.R")) {
  source(file.path(REPO, f))
}

DATA <- Sys.getenv("DATA_DIR", "/app/data")
read_mat <- function(mtx, genes, cells) {
  m <- as(readMM(file.path(DATA, mtx)), "CsparseMatrix")
  rownames(m) <- readLines(file.path(DATA, genes))
  colnames(m) <- readLines(file.path(DATA, cells))
  m
}

WT <- read_mat("matrix_WT.mtx", "geneNames_WT.txt", "barcodes_WT.txt")
KO <- read_mat("matrix_KO.mtx", "geneNames_KO.txt", "barcodes_KO.txt")

# Gene filter stated in the task: expressed in >=5% of cells in both conditions,
# no ribosomal / mitochondrial genes, then the 2000 most variable WT genes.
keep <- rownames(WT)[rowMeans(WT > 0) >= 0.05]
keep <- intersect(keep, rownames(KO)[rowMeans(KO > 0) >= 0.05])
keep <- keep[!grepl("^Rp[[:digit:]]|^Rpl|^Rps|^Mt-", keep, ignore.case = TRUE)]
wt <- as.matrix(WT[keep, , drop = FALSE])
v <- apply(wt, 1, var)
keep <- keep[order(v, decreasing = TRUE)][1:min(2000, length(keep))]
WT <- WT[keep, , drop = FALSE]

cat("analysing", nrow(WT), "genes x", ncol(WT), "cells\n")

res <- scTenifoldKnk(WT, gKO = "Trem2", nCores = 2, seed = 1)
dr <- res$diffRegulation
dr <- dr[order(-dr$Z), ]
out <- data.frame(
  rank  = seq_len(nrow(dr)),
  gene  = dr$gene,
  Z     = signif(dr$Z, 8),
  p_adj = signif(dr$p.adj, 8)
)
write.table(out, "/app/targets.tsv", sep = "\t", quote = FALSE, row.names = FALSE)
cat("wrote", nrow(out), "rows; top5:", paste(head(out$gene, 5), collapse = ", "), "\n")
