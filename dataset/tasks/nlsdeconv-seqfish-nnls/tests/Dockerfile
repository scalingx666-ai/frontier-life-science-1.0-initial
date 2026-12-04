FROM python:3.12-slim
RUN pip install --no-cache-dir numpy==1.26.4 pandas==2.2.3
COPY . /tests
RUN chmod +x /tests/test.sh
