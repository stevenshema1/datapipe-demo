FROM python:3.12-slim@sha256:84ed7ea1a8f0f65c0e57d3b78cbadb40e05fa4ef2a2e77faa6e0ef289dd263c7

RUN apt-get update && apt-get install -y --no-install-recommends \
    git=1:2.39.5-0+deb12u2 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

COPY setup.py pyproject.toml ./

RUN pip install --no-cache-dir --no-build-isolation \
    pytest==9.0.3 \
    . && \
    rm -rf /root/.cache/pip

COPY . .

RUN adduser --disabled-password --gecos "" appuser && \
    chown -R appuser:appuser /workspace

USER appuser

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

CMD ["datapipe"]
