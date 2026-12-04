FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    OMP_NUM_THREADS=2

# PyPI mirror keeps the build inside the sandbox time budget; the image runs offline.
ARG PIP_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple

# Linux/aarch64 torch wheels are CPU-only.
RUN pip install -i "$PIP_INDEX" "torch==2.5.1" \
    && pip install -i "$PIP_INDEX" "numpy<2" pandas scikit-learn scipy tqdm \
       rdkit typed-argument-parser hyperopt tensorboardX

WORKDIR /app
# Released code of the GERO chemprop fork (predict.py + chemprop package + exe scripts).
# Kept outside /app because /app is a mount point at run time.
COPY code /opt/gero_code
# Compound library (structures only) and the released model checkpoint.
COPY data /app/data
