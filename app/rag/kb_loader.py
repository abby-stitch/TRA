"""Load knowledge base from kb/ directory."""
import json
import re
from pathlib import Path

from ..config import KB_DIR


def load_kb_texts() -> list[tuple[str, str]]:
    """Load (id, text) pairs from kb/."""
    texts: list[tuple[str, str]] = []
    kb_path = Path(KB_DIR)
    if not kb_path.exists():
        return texts

    for p in kb_path.rglob("*.md"):
        content = p.read_text(encoding="utf-8")
        # Chunk by ## headers for finer retrieval
        chunks = _chunk_markdown(content)
        for i, chunk in enumerate(chunks):
            texts.append((f"{p.stem}_{i}", chunk))

    for p in kb_path.rglob("*.json"):
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, list):
            for i, item in enumerate(data):
                texts.append((f"{p.stem}_{i}", json.dumps(item, ensure_ascii=False)))
        elif isinstance(data, dict):
            texts.append((p.stem, json.dumps(data, ensure_ascii=False)))
        else:
            texts.append((p.stem, str(data)))
    return texts


def _chunk_markdown(content: str, min_len: int = 50) -> list[str]:
    """Split markdown by ## sections, keep non-empty chunks."""
    chunks: list[str] = []
    parts = re.split(r"\n##\s+", content)
    for p in parts:
        p = p.strip()
        if len(p) >= min_len:
            chunks.append(p)
    if not chunks and content.strip():
        chunks = [content.strip()]
    return chunks
