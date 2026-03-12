"""Session state and workflow step definitions."""
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class WorkflowStep(str, Enum):
    CollectSituation = "CollectSituation"
    CollectAutomaticThought = "CollectAutomaticThought"
    CollectEmotionRating = "CollectEmotionRating"
    DistortionHypothesis = "DistortionHypothesis"
    SocraticQuestions = "SocraticQuestions"
    CollectEvidenceFor = "CollectEvidenceFor"
    CollectEvidenceAgainst = "CollectEvidenceAgainst"
    GenerateAlternativeThought = "GenerateAlternativeThought"
    ReRateEmotion = "ReRateEmotion"
    ConfirmAndSave = "ConfirmAndSave"
    Finished = "Finished"
    SafetyInterrupt = "SafetyInterrupt"


@dataclass
class SessionState:
    """In-memory state for one session."""

    session_id: str
    current_step: WorkflowStep = WorkflowStep.CollectSituation
    situation: str = ""
    automatic_thought: str = ""
    emotion: list[dict[str, Any]] = field(default_factory=list)
    distortions: list[dict[str, Any]] = field(default_factory=list)
    evidence_for: str = ""
    evidence_against: str = ""
    alternative_thought: str = ""
    emotion_rerate: list[dict[str, Any]] = field(default_factory=list)
    history: list[dict[str, str]] = field(default_factory=list)
    safety_triggered: bool = False
    safety_message: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "current_step": self.current_step.value,
            "situation": self.situation,
            "automatic_thought": self.automatic_thought,
            "emotion": self.emotion,
            "distortions": self.distortions,
            "evidence_for": self.evidence_for,
            "evidence_against": self.evidence_against,
            "alternative_thought": self.alternative_thought,
            "emotion_rerate": self.emotion_rerate,
        }
