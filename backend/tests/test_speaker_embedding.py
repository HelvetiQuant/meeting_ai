"""Speaker embedding unit tests (no model load required)."""
import numpy as np
import pytest
from mip.engines.speaker.embedding import cosine_similarity


def test_cosine_similarity_identical():
    a = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    assert cosine_similarity(a, a) == pytest.approx(1.0, abs=1e-6)


def test_cosine_similarity_orthogonal():
    a = np.array([1.0, 0.0], dtype=np.float32)
    b = np.array([0.0, 1.0], dtype=np.float32)
    assert cosine_similarity(a, b) == pytest.approx(0.0, abs=1e-6)


def test_cosine_similarity_opposite():
    a = np.array([1.0, 0.0], dtype=np.float32)
    b = np.array([-1.0, 0.0], dtype=np.float32)
    assert cosine_similarity(a, b) == pytest.approx(-1.0, abs=1e-6)


def test_cosine_similarity_range():
    rng = np.random.default_rng(42)
    for _ in range(100):
        a = rng.random(192).astype(np.float32)
        b = rng.random(192).astype(np.float32)
        a /= np.linalg.norm(a)
        b /= np.linalg.norm(b)
        sim = cosine_similarity(a, b)
        assert -1.0 <= sim <= 1.0
