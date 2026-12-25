"""Optional dense semantic retrieval using an OpenAI-compatible embeddings service.
No network calls are made unless explicitly selected and configured.
"""
import json
import math
import os
import urllib.request
import urllib.parse
from typing import Sequence


class EmbeddingError(ValueError):
    pass


def _endpoint():
    base = os.getenv("EMBEDDING_BASE_URL", os.getenv("LLM_BASE_URL", "")).rstrip("/")
    model = os.getenv("EMBEDDING_MODEL", "")
    parsed = urllib.parse.urlsplit(base)
    local = parsed.hostname in {"localhost", "127.0.0.1", "::1"}
    if not model or not base:
        raise EmbeddingError("Configure EMBEDDING_MODEL and EMBEDDING_BASE_URL in .env.")
    if parsed.scheme != "https" and not (parsed.scheme == "http" and local):
        raise EmbeddingError("Embeddings endpoint must be HTTPS or local loopback HTTP.")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise EmbeddingError("Invalid embeddings endpoint.")
    return base, model


def embed(texts: Sequence[str]):
    """One batch of document and query embeddings; no business rows are sent."""
    base, model = _endpoint()
    key = os.getenv("EMBEDDING_API_KEY", os.getenv("LLM_API_KEY", ""))
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    body = json.dumps({"model": model, "input": list(texts)}).encode()
    req = urllib.request.Request(base + "/embeddings", data=body, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            doc = json.loads(response.read(4_000_000))
        items = sorted(doc["data"], key=lambda item: item["index"])
        if [item["index"] for item in items] != list(range(len(texts))):
            raise ValueError("Embedding count/index mismatch")
        vecs = [item["embedding"] for item in items]
        if not vecs or not (1 <= len(vecs[0]) <= 8192):
            raise ValueError("Embedding size")
        size = len(vecs[0])
        for v in vecs:
            if len(v) != size or not all(type(x) in (int, float) and math.isfinite(x) for x in v):
                raise ValueError("Invalid embedding")
            if not any(v):
                raise ValueError("Zero embedding")
        return vecs
    except (OSError, KeyError, TypeError, ValueError, IndexError):
        raise EmbeddingError("Embeddings service failed or returned invalid vectors. Check settings or use offline mode.") from None


def cosine(a, b):
    """Vector similarity: dot product divided by vector magnitudes."""
    return sum(x*y for x,y in zip(a,b)) / (math.sqrt(sum(x*x for x in a))*math.sqrt(sum(x*x for x in b)))


def dense_retrieve(question, metrics, k=2):
    """Build the tiny in-memory vector index and rank by cosine similarity."""
    ids = list(metrics)
    docs = [metrics[m]["title"] + ". " + metrics[m]["definition"] + ". Synonyms: " +
            ", ".join(metrics[m]["aliases"]) for m in ids]
    query_vector, *vectors = embed([question, *docs])
    ranked = sorted(((cosine(query_vector, v), m) for v,m in zip(vectors,ids)), reverse=True)
    return [{"metric": m, "title": metrics[m]["title"], "definition": metrics[m]["definition"],
             "source": metrics[m]["source"], "score": round(score, 3)}
            for score,m in ranked[:k] if score > 0]

