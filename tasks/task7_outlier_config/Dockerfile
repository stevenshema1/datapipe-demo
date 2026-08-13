FROM python:3.12-slim@sha256:3f5c97e6f2c4c0d2e0323332d77d14dd20d8b1f192c5126abfaa8c68f7b6cb1e

WORKDIR /app

RUN pip install --no-cache-dir pytest==9.0.3

COPY . .

RUN pip install -e . --no-cache-dir

CMD ["pytest", "tasks/task7_outlier_config/", "-v"]
