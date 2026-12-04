FROM python:3.12-slim
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch \
 && pip install --no-cache-dir numpy==1.26.4 pandas==2.2.3 scipy==1.17.1 scikit-learn==1.4.0 anndata==0.12.19
WORKDIR /app
COPY data /app/data
