"""Generate progress reports from stored records."""
from collections import Counter
from typing import Any

from ..storage import RecordStore
from ..storage.schemas import ThoughtRecord, EmotionEntry


class ReportGenerator:
    """Generate reports: timeline, distortion distribution, emotion trends, feedback."""

    def __init__(self, store: RecordStore) -> None:
        self.store = store

    def generate(
        self,
        session_id: str | None = None,
        limit: int = 10,
        format: str = "text",  # text | dict
    ) -> str | dict[str, Any]:
        """Generate report. Returns text or dict based on format."""
        records = (
            self.store.list_by_session(session_id)
            if session_id
            else self.store.list_all()
        )
        records = records[:limit]
        timeline = self._timeline(records)
        distortion_dist = self._distortion_distribution(records)
        emotion_trends = self._emotion_trends(records)
        feedback = self._encouraging_feedback(records, emotion_trends)
        data = {
            "timeline": timeline,
            "distortion_distribution": distortion_dist,
            "emotion_trends": emotion_trends,
            "feedback": feedback,
            "total_records": len(records),
        }
        if format == "dict":
            return data
        return self._format_text(data)

    def _timeline(self, records: list[ThoughtRecord]) -> list[dict[str, Any]]:
        """Chronological summary (newest first)."""
        out = []
        for r in records:
            out.append({
                "created_at": r.created_at,
                "situation_preview": (r.situation or "")[:80] + ("..." if len(r.situation or "") > 80 else ""),
                "automatic_thought_preview": (r.automatic_thought or "")[:80] + ("..." if len(r.automatic_thought or "") > 80 else ""),
                "alternative_thought_preview": (r.alternative_thought or "")[:80] + ("..." if len(r.alternative_thought or "") > 80 else ""),
            })
        return out

    def _distortion_distribution(self, records: list[ThoughtRecord]) -> dict[str, int]:
        """Count of each distortion type across records."""
        c: Counter[str] = Counter()
        for r in records:
            for d in r.distortions:
                c[d.label] += 1
        return dict(c)

    def _emotion_trends(
        self, records: list[ThoughtRecord]
    ) -> list[dict[str, Any]]:
        """Before/after intensity changes per emotion per record."""
        trends = []
        for r in records:
            em_before = {e.name: e.intensity_0_100 for e in r.emotion}
            em_after = {e.name: e.intensity_0_100 for e in r.emotion_rerate}
            for name, before in em_before.items():
                after = em_after.get(name)
                if after is not None:
                    trends.append({
                        "emotion": name,
                        "before": before,
                        "after": after,
                        "change": after - before,
                        "created_at": r.created_at,
                    })
        return trends

    def _encouraging_feedback(
        self,
        records: list[ThoughtRecord],
        emotion_trends: list[dict[str, Any]],
    ) -> str:
        """Template-based encouraging feedback."""
        if not records:
            return "No records yet. Start a thought record when you're ready."
        n = len(records)
        total_decrease = sum(
            t["change"] for t in emotion_trends if t["change"] < 0
        )
        if total_decrease < 0:
            return (
                f"You've completed {n} thought record(s). "
                f"Your emotional intensity decreased in several areas — "
                f"keep practicing this reflection."
            )
        if n >= 3:
            return (
                f"You've completed {n} thought records. "
                f"Consistent practice helps build new thinking habits. "
                f"Well done for engaging with the process."
            )
        return (
            f"You've completed {n} thought record(s). "
            f"Every record is a step toward more balanced thinking."
        )

    def _format_text(self, data: dict[str, Any]) -> str:
        """Format report as readable text."""
        parts = []
        parts.append(f"# CBT Thought Record Report ({data['total_records']} record(s))")
        parts.append("")
        parts.append("## Timeline (recent)")
        for t in data["timeline"]:
            parts.append(f"- [{t['created_at']}] {t['situation_preview']}")
        parts.append("")
        parts.append("## Distortion types")
        for label, count in data["distortion_distribution"].items():
            parts.append(f"- {label}: {count}")
        parts.append("")
        parts.append("## Emotion changes (before → after)")
        for t in data["emotion_trends"][:10]:
            parts.append(
                f"- {t['emotion']}: {t['before']} → {t['after']} "
                f"({t['change']:+d})"
            )
        parts.append("")
        parts.append("## Feedback")
        parts.append(data["feedback"])
        return "\n".join(parts)
