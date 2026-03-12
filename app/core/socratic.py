"""Socratic questioning: template-first, optional LLM completion."""
from .state import WorkflowStep
from ..rag import Retriever
from ..llm import get_provider

# Template questions by step (one question per step)
SOCRATIC_TEMPLATES: dict[WorkflowStep, list[str]] = {
    WorkflowStep.SocraticQuestions: [
        "What evidence supports your automatic thought?",
        "What facts or experiences back it up?",
        "What would someone who agrees with this thought say?",
    ],
    WorkflowStep.CollectEvidenceFor: [
        "What evidence goes against your automatic thought?",
        "Is there another way to look at this?",
        "What would a friend say about this situation?",
    ],
    WorkflowStep.CollectEvidenceAgainst: [
        "Based on the evidence, what's a more balanced or alternative thought?",
        "What would you tell a friend in the same situation?",
        "If you rated the evidence for and against, which is stronger?",
    ],
}


class SocraticGenerator:
    """Generate single-question Socratic prompts: template-first, LLM optional."""

    def __init__(self, use_llm: bool = False) -> None:
        self.use_llm = use_llm
        self._retriever = Retriever()

    def generate(self, step: WorkflowStep, automatic_thought: str) -> str:
        """Return one clear question for the step."""
        templates = SOCRATIC_TEMPLATES.get(step, [])
        base = templates[0] if templates else "What comes to mind?"

        if not self.use_llm:
            return base

        try:
            chunks = self._retriever.retrieve(automatic_thought, top_k=2)
            if not chunks:
                return base
            llm = get_provider()
            prompt = (
                f"User's automatic thought: {automatic_thought}\n"
                f"Relevant Socratic prompts from knowledge base:\n" + "\n".join(chunks[:2])
                + f"\n\nGenerate ONE short, warm Socratic question to guide reflection. "
                f"Do not diagnose. Output only the question, no JSON."
            )
            resp = llm.complete(
                [{"role": "user", "content": prompt}],
                temperature=0.5,
                max_tokens=80,
            )
            q = resp.strip().strip('"')
            if len(q) > 10 and "?" in q:
                return q
        except Exception:
            pass
        return base
