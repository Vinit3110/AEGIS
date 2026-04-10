"""
AICS Embeddings Service — MiniLM sentence embedding loader + helper.
Lazy-loads the model on first call to avoid startup cost if unused.
"""

from sentence_transformers import SentenceTransformer
import numpy as np

_model = None


def get_model() -> SentenceTransformer:
    """Lazy-load and cache the sentence-transformer model."""
    global _model
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def embed(texts: list[str]) -> np.ndarray:
    """
    Encode a list of texts into normalized embedding vectors.
    Returns an (N, 384) ndarray of unit vectors.
    """
    return get_model().encode(texts, normalize_embeddings=True)
