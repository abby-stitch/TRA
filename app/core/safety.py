"""Safety boundary: risk detection and response."""
from dataclasses import dataclass
from enum import Enum


class RiskLevel(str, Enum):
    none = "none"
    medium = "medium"
    high = "high"


@dataclass
class SafetyResult:
    risk_level: RiskLevel
    triggered: bool
    message: str | None = None


# Keywords (non-exhaustive; expand as needed)
HIGH_RISK_PATTERNS = [
    "want to die", "kill myself", "killing myself", "suicide", "end my life",
    "end it", "hurt myself", "self-harm", "cut myself",
]
MEDIUM_RISK_PATTERNS = [
    "hopeless", "worthless", "everyone would be better",
]


class SafetyChecker:
    """Detect risk and return appropriate response."""

    def check(self, text: str) -> SafetyResult:
        t = text.lower().strip()
        for p in HIGH_RISK_PATTERNS:
            if p in t:
                return SafetyResult(
                    risk_level=RiskLevel.high,
                    triggered=True,
                    message="I'm concerned about what you've shared. Please reach out to a mental health professional or crisis line. If you're in immediate danger, call emergency services (e.g., 999 in HK).",
                )
        for p in MEDIUM_RISK_PATTERNS:
            if p in t:
                return SafetyResult(
                    risk_level=RiskLevel.medium,
                    triggered=True,
                    message="It sounds like you're going through a tough time. Consider talking to someone you trust or a counsellor. I'm here to help with thought records, but I can't replace professional support.",
                )
        return SafetyResult(risk_level=RiskLevel.none, triggered=False)
