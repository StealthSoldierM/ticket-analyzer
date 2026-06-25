# Ticket Analyzer backend — FastAPI + distilbert-sst-2
#
# Build notes (from the workshop PRD):
#   * Torch is installed from the CPU-only PyTorch index to keep the image
#     around 600–800 MB instead of 2+ GB.
#   * Model weights are baked into the image at build time via
#     from_pretrained() with HF_HOME pinned to /opt/hf-cache. At runtime
#     TRANSFORMERS_OFFLINE=1 is set, so the container fails loudly if
#     weights are missing (instead of silently downloading on stage).
#   * The distilbert-sst-2 model produces POSITIVE / NEGATIVE labels
#     (not LABEL_0 / LABEL_1) — the dry-run check verifies this.

FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install CPU-only torch first to keep the image small, then the rest
# of the Python deps from the default PyPI index.
RUN pip install --index-url https://download.pytorch.org/whl/cpu \
        torch==2.4.1

COPY requirements.txt /app/requirements.txt
RUN pip install -r /app/requirements.txt

# Bake the model weights into the image. HF_HOME is set so the cache
# lives in /opt/hf-cache; TRANSFORMERS_OFFLINE is intentionally NOT set
# yet so the pre-cache step can actually download. Runtime then sets
# TRANSFORMERS_OFFLINE=1 below, so the container fails loudly if weights
# are missing instead of silently re-downloading on stage.
ENV HF_HOME=/opt/hf-cache \
    MODEL_NAME=distilbert-base-uncased-finetuned-sst-2-english \
    PYTHONPATH=/app

RUN python -c "from transformers import pipeline; \
    pipeline('sentiment-analysis', model='distilbert-base-uncased-finetuned-sst-2-english')"

# Now lock down to offline mode for the actual app layer.
ENV TRANSFORMERS_OFFLINE=1

COPY app /app/app

EXPOSE 8000

# Uvicorn with a single worker is fine for the live demo — model is
# loaded once into the worker.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]