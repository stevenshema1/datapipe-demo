"""Entry point to launch the pipeline API server via ``python -m pipeline.api``."""

from pipeline.api import serve

if __name__ == "__main__":
    serve()
