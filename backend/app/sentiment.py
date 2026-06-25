"""Sentiment analysis wrapper around distilbert-sst-2.

Loaded once at process startup (see main.py). The container runs with
TRANSFORMERS_OFFLINE=1 so any missing weights fail loudly at runtime.
"""
import os
from functools import lru_cache

from transformers import pipeline


@lru_cache(maxsize=1)
def get_classifier():
    model_name = os.environ.get("MODEL_NAME", "distilbert-base-uncased-finetuned-sst-2-english")
    return pipeline("sentiment-analysis", model=model_name)


def analyze(text: str) -> tuple[str, float]:
    """Return (label, confidence). Label is POSITIVE or NEGATIVE for distilbert-sst-2."""
    result = get_classifier()(text, truncation=True, max_length=512)[0]
    # distilbert-sst-2 emits POSITIVE / NEGATIVE natively; keep them as-is.
    label = result["label"].upper()
    confidence = float(result["score"])
    return label, confidence