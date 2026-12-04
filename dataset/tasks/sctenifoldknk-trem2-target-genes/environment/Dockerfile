FROM r-base:4.4.1

# Minimal runtime for scTenifoldKnk: RSpectra/RcppEigen are the only packages
# that need compiling; the rest are tiny. Installed one at a time to stay
# inside the memory budget of the build sandbox.
RUN Rscript -e 'options(repos = c(CRAN = "https://cloud.r-project.org"), Ncpus = 1); \
    install.packages(c("Matrix", "MASS", "cli", "ps", "RhpcBLASctl", "RSpectra", "reshape2", "scTenifoldNet"))' \
    && Rscript -e 'cat("scTenifoldNet", as.character(packageVersion("scTenifoldNet")), "\n"); library(scTenifoldNet)'

WORKDIR /app
COPY data /app/data
