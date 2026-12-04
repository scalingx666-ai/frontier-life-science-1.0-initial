FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    OMP_NUM_THREADS=2

# PyPI mirrors keep the build inside the sandbox time budget; the image itself
# runs fully offline.
ARG PIP_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple

# Linux/aarch64 torch wheels are CPU-only, so no separate CPU index is needed.
RUN pip install -i "$PIP_INDEX" "torch==2.5.1" \
    && pip install -i "$PIP_INDEX" "numpy<2" scanpy anndata scikit-learn scipy pandas tqdm torch-geometric

# The released method, pinned to the version used to author the reference solution.
RUN pip install -i "$PIP_INDEX" "GenKI==0.2.3"

WORKDIR /app
COPY data /app/data
