"""Vector retriever: embed KB chunks and retrieve by similarity."""
from pathlib import Path

from ..config import EMBEDDING_MODEL, RAG_TOP_K, VECTOR_INDEX_PATH
from .kb_loader import load_kb_texts


class Retriever:
    """Retrieve relevant KB chunks for a query using embeddings + FAISS."""

    def __init__(self) -> None:
        self._index = None
        self._texts: list[str] = []
        self._model = None
        self._index_path = Path(VECTOR_INDEX_PATH)

    def _ensure_loaded(self) -> None:
        if self._index is not None:
            return
        import numpy as np

        try:
            from sentence_transformers import SentenceTransformer
            import faiss
        except ImportError:
            self._texts = []
            self._index = None
            return

        texts_with_ids = load_kb_texts()
        self._texts = [t for _, t in texts_with_ids]
        if not self._texts:
            return

        self._model = SentenceTransformer(EMBEDDING_MODEL)
        embeddings = self._model.encode(self._texts, show_progress_bar=False)
        embeddings = embeddings.astype("float32")
        dim = embeddings.shape[1]
        index = faiss.IndexFlatIP(dim)  # inner product (cosine if normalized)
        faiss.normalize_L2(embeddings)
        index.add(embeddings)
        self._index = index

    def retrieve(self, query: str, top_k: int | None = None) -> list[str]:
        """Return top-k relevant text chunks."""
        k = top_k if top_k is not None else RAG_TOP_K
        self._ensure_loaded()
        if not self._texts or self._index is None:
            return []

        try:
            import faiss
            q = self._model.encode([query])
            q = q.astype("float32")
            faiss.normalize_L2(q)
            scores, indices = self._index.search(q, min(k, len(self._texts)))
            return [self._texts[int(i)] for i in indices[0] if 0 <= int(i) < len(self._texts)]
        except Exception:
            return []
