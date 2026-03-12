"""Agent-driven workflow: LLM guides conversation, extracts state from natural dialogue."""
import json
import re
from datetime import datetime
from typing import Any

from .state import SessionState, WorkflowStep
from .prompts import AGENT_SYSTEM
from ..llm import get_provider
from ..storage import RecordStore
from ..storage.schemas import (
    ThoughtRecord,
    EmotionEntry,
    DistortionEntry,
    SafetyInfo,
)


def _parse_command(text: str) -> str | None:
    t = text.strip().lower()
    if t in ("back", "prev", "previous", "返回"):
        return "back"
    if t in ("skip", "跳过"):
        return "skip"
    if t in ("end", "quit", "exit", "结束"):
        return "end"
    return None


def _parse_emotion(obj: Any) -> list[dict[str, Any]]:
    """Parse emotion from LLM output or text like 'Anxiety 80, Sadness 60'."""
    if isinstance(obj, list):
        out = []
        for e in obj:
            if isinstance(e, dict) and "name" in e:
                intensity = int(e.get("intensity_0_100", 50))
                intensity = min(100, max(0, intensity))
                out.append({"name": str(e["name"]), "intensity_0_100": intensity})
        return out
    if isinstance(obj, str):
        entries = []
        for part in re.split(r"[,;，；]", obj.strip()):
            part = part.strip()
            m = re.search(r"(\d+)\s*$", part)
            if m:
                name = part[: m.start()].strip()
                intensity = min(100, max(0, int(m.group(1))))
                if name:
                    entries.append({"name": name, "intensity_0_100": intensity})
        return entries
    return []


def _extract_json(s: str) -> str:
    s = s.strip()
    start = s.find("{")
    end = s.rfind("}") + 1
    if start >= 0 and end > start:
        return s[start:end]
    return s


def _state_summary(state: SessionState) -> str:
    """Summary of current record for LLM context."""
    parts = []
    if state.situation:
        parts.append(f"situation: {state.situation}")
    if state.automatic_thought:
        parts.append(f"automatic_thought: {state.automatic_thought}")
    if state.emotion:
        parts.append(f"emotion: {state.emotion}")
    if state.distortions:
        labels = [d.get("label", "") for d in state.distortions]
        parts.append(f"distortions (identified): {labels}")
    if state.evidence_for:
        parts.append(f"evidence_for: {state.evidence_for}")
    if state.evidence_against:
        parts.append(f"evidence_against: {state.evidence_against}")
    if state.alternative_thought:
        parts.append(f"alternative_thought: {state.alternative_thought}")
    if state.emotion_rerate:
        parts.append(f"emotion_rerate: {state.emotion_rerate}")
    if not parts:
        return "(empty - starting fresh)"
    return "\n".join(parts)


class Workflow:
    """Agent workflow: LLM drives each turn, extracts structured data from dialogue."""

    def __init__(self, state: SessionState, store: RecordStore | None = None) -> None:
        self.state = state
        self.store = store or RecordStore()
        self._llm = get_provider()

    def process(self, user_input: str) -> dict[str, Any]:
        """Process user message; return {reply, next_step, state_delta, finished}."""
        cmd = _parse_command(user_input)
        if cmd == "end":
            return {
                "reply": "Session ended. You can start a new thought record anytime.",
                "next_step": "Finished",
                "finished": True,
            }

        # Run distortion hypothesis when we have thought+emotion but no distortions yet
        if (
            self.state.automatic_thought
            and self.state.emotion
            and not self.state.distortions
            and cmd != "back"
        ):
            q, distortions = self._run_distortion_hypothesis()
            self.state.distortions = distortions

        messages = self._build_messages(user_input)
        resp = self._llm.complete(messages, temperature=0.6, max_tokens=512)
        parsed = self._parse_agent_response(resp)
        reply = parsed.get("reply", "我可以怎样帮你？")
        state_delta = parsed.get("state_delta", {})
        ready_to_save = parsed.get("ready_to_save", False)

        self._apply_state_delta(state_delta)

        if ready_to_save and self._record_complete():
            record = self._build_record()
            self.store.save(record)
            self._reset_state()
            return {
                "reply": reply + "\n\n记录已保存。需要的话可以开始新的练习。",
                "next_step": "Finished",
                "finished": True,
            }

        self.state.history.append({"role": "user", "content": user_input})
        self.state.history.append({"role": "assistant", "content": reply})

        return {
            "reply": reply,
            "next_step": "Conversation",
            "finished": False,
        }

    def _build_messages(self, user_input: str) -> list[dict[str, str]]:
        messages = [{"role": "system", "content": AGENT_SYSTEM}]
        ctx = (
            "Current thought record state:\n"
            + _state_summary(self.state)
            + "\n\nUser's message:"
        )
        if self.state.history:
            for h in self.state.history[-10:]:
                messages.append({"role": h["role"], "content": h["content"]})
        messages.append({"role": "user", "content": ctx + "\n\n" + user_input})
        return messages

    def _parse_agent_response(self, resp: str) -> dict[str, Any]:
        try:
            raw = _extract_json(resp)
            data = json.loads(raw)
            return data
        except (json.JSONDecodeError, TypeError):
            return {"reply": resp, "state_delta": {}}

    def _apply_state_delta(self, delta: dict[str, Any]) -> None:
        if "situation" in delta and delta["situation"]:
            self.state.situation = str(delta["situation"]).strip()
        if "automatic_thought" in delta and delta["automatic_thought"]:
            self.state.automatic_thought = str(delta["automatic_thought"]).strip()
        if "emotion" in delta and delta["emotion"]:
            self.state.emotion = _parse_emotion(delta["emotion"])
        if "distortions" in delta and delta["distortions"]:
            if isinstance(delta["distortions"], list):
                self.state.distortions = [
                    {
                        "label": d.get("label", "unknown"),
                        "evidence_snippet": d.get("evidence_snippet"),
                        "confidence": d.get("confidence"),
                    }
                    for d in delta["distortions"]
                    if isinstance(d, dict)
                ]
        if "evidence_for" in delta and delta["evidence_for"]:
            self.state.evidence_for = str(delta["evidence_for"]).strip()
        if "evidence_against" in delta and delta["evidence_against"]:
            self.state.evidence_against = str(delta["evidence_against"]).strip()
        if "alternative_thought" in delta and delta["alternative_thought"]:
            self.state.alternative_thought = str(delta["alternative_thought"]).strip()
        if "emotion_rerate" in delta and delta["emotion_rerate"]:
            self.state.emotion_rerate = _parse_emotion(delta["emotion_rerate"])

    def _record_complete(self) -> bool:
        return bool(
            self.state.situation
            and self.state.automatic_thought
            and self.state.emotion
            and self.state.evidence_for
            and self.state.evidence_against
            and self.state.alternative_thought
            and self.state.emotion_rerate
        )

    def _reset_state(self) -> None:
        """Clear state for new record; keep session_id."""
        sid = self.state.session_id
        self.state.situation = ""
        self.state.automatic_thought = ""
        self.state.emotion = []
        self.state.distortions = []
        self.state.evidence_for = ""
        self.state.evidence_against = ""
        self.state.alternative_thought = ""
        self.state.emotion_rerate = []
        self.state.history = []

    def _run_distortion_hypothesis(self) -> tuple[str, list[dict[str, Any]]]:
        """RAG + LLM to suggest distortions."""
        thought = self.state.automatic_thought
        try:
            from ..rag import Retriever
            from ..config import RAG_TOP_K
            retriever = Retriever()
            chunks = retriever.retrieve(thought, top_k=RAG_TOP_K)
            if chunks:
                prompt = (
                    f"Automatic thought: {thought}\n"
                    f"Relevant CBT concepts:\n" + "\n".join(chunks[:3])
                    + '\n\nList 1-3 possible cognitive distortions. Output JSON only: {"distortions": [{"label": "type name in English", "evidence_snippet": "snippet from thought", "confidence": 0.8}]}'
                )
                resp = self._llm.complete(
                    [{"role": "user", "content": prompt}],
                    temperature=0.3,
                    max_tokens=256,
                )
                try:
                    data = json.loads(_extract_json(resp))
                    dists = data.get("distortions", [])
                    if dists:
                        return (
                            "可能的认知扭曲: "
                            + "、".join(str(d.get("label", "")) for d in dists),
                            dists,
                        )
                except (json.JSONDecodeError, TypeError):
                    pass
        except Exception:
            pass
        fallbacks = [
            {"label": "all-or-nothing thinking", "confidence": 0.5},
            {"label": "overgeneralization", "confidence": 0.5},
        ]
        return "Possible distortions: all-or-nothing thinking, overgeneralization", fallbacks

    def _build_record(self) -> ThoughtRecord:
        from ..storage import RecordStore
        return ThoughtRecord(
            id=RecordStore.create_id(),
            created_at=datetime.utcnow().isoformat() + "Z",
            session_id=self.state.session_id,
            situation=self.state.situation,
            automatic_thought=self.state.automatic_thought,
            emotion=[EmotionEntry(**e) for e in self.state.emotion],
            distortions=[
                DistortionEntry(
                    label=d.get("label", "unknown"),
                    evidence_snippet=d.get("evidence_snippet"),
                    confidence=d.get("confidence"),
                )
                for d in self.state.distortions
            ],
            evidence_for=self.state.evidence_for,
            evidence_against=self.state.evidence_against,
            alternative_thought=self.state.alternative_thought,
            emotion_rerate=[EmotionEntry(**e) for e in self.state.emotion_rerate],
            safety=SafetyInfo(
                risk_level="high" if self.state.safety_triggered else "none",
                triggered=self.state.safety_triggered,
                message_shown=self.state.safety_message if self.state.safety_triggered else None,
            ),
        )
