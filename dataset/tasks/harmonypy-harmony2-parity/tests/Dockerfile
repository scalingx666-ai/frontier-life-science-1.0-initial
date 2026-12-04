FROM python:3.12-slim
RUN pip install --no-cache-dir numpy==2.3.4
COPY . /tests
RUN chmod +x /tests/test.sh
