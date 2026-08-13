FROM python:3.12-slim@sha256:84ed7ea1a8f0f65c0e57d3b78cbadb40e05fa4ef2a2e77faa6e0ef289dd263c7

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

RUN adduser --disabled-password --gecos "" appuser

WORKDIR /workspace

COPY setup.py pyproject.toml ./

RUN pip install --no-cache-dir --no-build-isolation \
    pytest==9.0.3 \
    . \
    && rm -rf /root/.cache/pip

COPY --chown=appuser:appuser . .

USER appuser

HEALTHCHECK NONE

CMD ["datapipe"]
