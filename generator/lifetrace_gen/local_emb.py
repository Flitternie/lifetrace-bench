"""Local embedder for candidate retrieval: hashed TF-IDF vectors over word unigrams and bigrams.

Used by the leak filter and the audit to pick candidate records without an embedding API. It is a lexical retriever,
so its retrieval numbers are comparable to BM25.
"""
from __future__ import annotations

import hashlib
import math
import re
from collections import Counter

import numpy as np

TOK = re.compile(r"[a-z0-9$]+")
DIM = 4096


def _feats(text: str) -> Counter:
    w = TOK.findall(text.lower())
    return Counter(w + [a + "_" + b for a, b in zip(w, w[1:])])


def _h(t: str) -> int:
    return int(hashlib.md5(t.encode()).hexdigest()[:8], 16) % DIM


class LocalEmbedder:
    def __init__(self, corpus: list[str] | None = None):
        self.df, self.n = Counter(), 0
        if corpus:
            self.fit(corpus)

    def fit(self, corpus: list[str]):
        for t in corpus:
            self.df.update(set(_feats(t)))
        self.n = len(corpus)

    def _vec(self, text: str) -> list[float]:
        v = np.zeros(DIM, dtype=np.float32)
        for f, c in _feats(text).items():
            v[_h(f)] += (1 + math.log(c)) * math.log((1 + self.n) / (1 + self.df.get(f, 0)) + 1)
        nrm = np.linalg.norm(v)
        return (v / nrm if nrm else v).tolist()

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if not self.n:
            self.fit(texts)
        return [self._vec(t) for t in texts]

    def save(self):
        pass
