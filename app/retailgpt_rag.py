"""Bounded local hybrid retrieval, with optional offline pretrained CPU encoder."""

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from app.retailgpt_nlp import SECRET, normalize_text, tokenize

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
MAX_CHUNKS = 256
MAX_CHARS = 1800
MODEL_REVISION = "c9745ed1d9f207416be6d2e6f8de32d1f16199bf"


@dataclass(frozen=True)
class Chunk:
    source: str
    text: str


def ingest(directory, names):
    chunks = []
    seen = set()
    for name in names:
        path = Path(directory) / name
        if not path.is_file() or path.stat().st_size > 256_000:
            continue
        for paragraph in path.read_text(encoding="utf-8").split("\n\n"):
            clean = normalize_text(paragraph)
            if len(clean) < 60 or SECRET.search(clean):
                continue
            words = clean.split()
            block = []
            length = 0
            for word in words:
                if len(word) > MAX_CHARS:
                    continue
                if length + len(word) + 1 > MAX_CHARS:
                    text = " ".join(block)
                    if text and (name, text) not in seen:
                        chunks.append(Chunk(name, text))
                        seen.add((name, text))
                    block, length = [], 0
                block.append(word)
                length += len(word) + 1
            text = " ".join(block)
            if text and (name, text) not in seen:
                chunks.append(Chunk(name, text))
                seen.add((name, text))
            if len(chunks) >= MAX_CHUNKS:
                return tuple(chunks[:MAX_CHUNKS])
    return tuple(chunks)


@lru_cache(maxsize=1)
def pretrained_encoder():
    """Never download weights during a public request; no GPU or training."""
    if os.getenv("RETAILGPT_SEMANTIC") != "1":
        return None
    try:
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(
            MODEL, revision=MODEL_REVISION, device="cpu",
            local_files_only=True, trust_remote_code=False,
        )
    except (ImportError, OSError, RuntimeError, ValueError):
        return None


def normalized_vectors(values):
    array = np.asarray(values, dtype=np.float32)
    if array.ndim != 2 or not np.isfinite(array).all():
        raise ValueError("Invalid embedding matrix.")
    norms = np.linalg.norm(array, axis=1, keepdims=True)
    if not np.isfinite(norms).all() or np.any(norms == 0):
        raise ValueError("Invalid embedding norms.")
    return array / norms


class RetrievalIndex:
    def __init__(self, chunks, encoder=None):
        self.chunks = tuple(chunks)
        self.encoder = None
        self.dense = None
        self.lexical = None
        if not self.chunks:
            return
        self.lexical = TfidfVectorizer(
            tokenizer=tokenize, token_pattern=None, lowercase=False,
            ngram_range=(1, 2), max_features=6000, dtype=np.float32,
        )
        try:
            self.matrix = self.lexical.fit_transform([c.text for c in chunks])
        except ValueError:
            self.lexical = None
        if encoder is not None:
            try:
                vectors = normalized_vectors(encoder.encode(
                    [c.text for c in chunks], batch_size=8,
                    show_progress_bar=False, convert_to_numpy=True,
                ))
                if vectors.shape[0] == len(chunks):
                    self.encoder, self.dense = encoder, vectors
            except (OSError, RuntimeError, ValueError, TypeError):
                pass

    def rank(self, question, k=2, *, semantic=True):
        if not self.chunks or not tokenize(question):
            return []
        scores = np.zeros(len(self.chunks), dtype=np.float32)
        eligible = np.zeros(len(self.chunks), dtype=bool)
        if self.lexical is not None:
            lexical = (self.matrix @ self.lexical.transform([question]).T).toarray().ravel()
            eligible |= lexical > 0.10
            scores += lexical
        if semantic and self.encoder is not None:
            try:
                query = normalized_vectors(self.encoder.encode(
                    [question], show_progress_bar=False, convert_to_numpy=True,
                ))
                if query.shape != (1, self.dense.shape[1]):
                    raise ValueError("Embedding dimensions differ.")
                similarities = self.dense @ query[0]
                eligible |= similarities > 0.40
                scores += np.maximum(similarities, 0)
            except (OSError, RuntimeError, ValueError, TypeError):
                pass
        order = np.argsort(-scores, kind="stable")
        return [self.chunks[i] for i in order if eligible[i]][:k]


@lru_cache(maxsize=2)
def cached_index(directory, names, revisions, semantic_enabled):
    # Revisions invalidate the index when approved files change.
    return RetrievalIndex(ingest(directory, names), pretrained_encoder() if semantic_enabled else None)


def get_index(directory, names):
    directory = Path(directory)
    revisions = tuple(
        (name, (directory / name).stat().st_mtime_ns, (directory / name).stat().st_size)
        for name in names if (directory / name).is_file()
    )
    return cached_index(directory, tuple(names), revisions, os.getenv("RETAILGPT_SEMANTIC") == "1")
