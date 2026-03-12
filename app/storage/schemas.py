"""JSON schema and Pydantic models for Thought Records."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class EmotionEntry(BaseModel):
    name: str
    intensity_0_100: int = Field(ge=0, le=100)


class DistortionEntry(BaseModel):
    label: str
    evidence_snippet: Optional[str] = None
    confidence: Optional[float] = None


class SafetyInfo(BaseModel):
    risk_level: str = "none"  # none | medium | high
    triggered: bool = False
    message_shown: Optional[str] = None


class ThoughtRecord(BaseModel):
    id: str
    created_at: str
    session_id: str
    situation: str = ""
    automatic_thought: str = ""
    emotion: list[EmotionEntry] = Field(default_factory=list)
    distortions: list[DistortionEntry] = Field(default_factory=list)
    evidence_for: str = ""
    evidence_against: str = ""
    alternative_thought: str = ""
    emotion_rerate: list[EmotionEntry] = Field(default_factory=list)
    safety: SafetyInfo = Field(default_factory=SafetyInfo)
