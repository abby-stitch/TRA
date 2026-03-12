"""Local record storage (JSON files + index)."""
import json
import uuid
from datetime import datetime
from pathlib import Path

from .schemas import ThoughtRecord
from ..config import RECORDS_DIR, INDEX_PATH


class RecordStore:
    """Store and retrieve Thought Records as JSON files."""

    def __init__(self) -> None:
        self.records_dir = Path(RECORDS_DIR)
        self.index_path = Path(INDEX_PATH)
        self._index: list[dict] = []
        self._load_index()

    def _load_index(self) -> None:
        if self.index_path.exists():
            with open(self.index_path, encoding="utf-8") as f:
                self._index = json.load(f)
        else:
            self._index = []

    def _save_index(self) -> None:
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.index_path, "w", encoding="utf-8") as f:
            json.dump(self._index, f, ensure_ascii=False, indent=2)

    def validate(self, record: ThoughtRecord) -> list[str]:
        """Return list of validation errors; empty if valid."""
        errs = []
        if not record.id:
            errs.append("id is required")
        if not record.created_at:
            errs.append("created_at is required")
        if not record.session_id:
            errs.append("session_id is required")
        if not record.situation and not record.automatic_thought:
            errs.append("at least situation or automatic_thought required")
        for e in record.emotion + record.emotion_rerate:
            if not 0 <= e.intensity_0_100 <= 100:
                errs.append(f"emotion intensity must be 0-100: {e.name}")
        return errs

    def save(self, record: ThoughtRecord) -> Path:
        """Save record to disk and update index."""
        errs = self.validate(record)
        if errs:
            raise ValueError(f"Record validation failed: {'; '.join(errs)}")
        path = self.records_dir / f"{record.id}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(record.model_dump(), f, ensure_ascii=False, indent=2)
        entry = {
            "id": record.id,
            "session_id": record.session_id,
            "created_at": record.created_at,
        }
        if not any(e["id"] == record.id for e in self._index):
            self._index.append(entry)
            self._index.sort(key=lambda e: e["created_at"], reverse=True)
            self._save_index()
        return path

    def get(self, record_id: str) -> ThoughtRecord | None:
        """Load a record by id."""
        path = self.records_dir / f"{record_id}.json"
        if not path.exists():
            return None
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return ThoughtRecord.model_validate(data)

    def list_all(self) -> list[ThoughtRecord]:
        """List all records (chronological, newest first)."""
        records = []
        for entry in self._index:
            r = self.get(entry["id"])
            if r:
                records.append(r)
        return records

    def list_by_session(self, session_id: str) -> list[ThoughtRecord]:
        """List records for a session."""
        return [r for r in self.list_all() if r.session_id == session_id]

    @staticmethod
    def create_id() -> str:
        return str(uuid.uuid4())
