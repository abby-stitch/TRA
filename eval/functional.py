"""Functional evaluation: run full workflow, produce record + report."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.core import Workflow, SessionState
from app.storage import RecordStore
from app.report import ReportGenerator


# Simulated user responses for a minimal complete flow
SIMULATED_RESPONSES = [
    "I got feedback that my presentation was weak. I felt embarrassed in front of the team.",
    "I'm terrible at presentations. I'll never be good enough.",
    "Anxiety 85, Shame 70",
    "yes",  # distortion feedback
    "I have given good presentations before. Last month one went well.",
    "The feedback was on one slide, not the whole thing. Others said it was clear.",
    "I had one weak slide, but overall the presentation had strengths. I can improve.",
    "Anxiety 40, Shame 30",
    "yes",  # re-rate confirm
    "yes",  # confirm save
]


def run_functional_eval() -> bool:
    """Run full workflow and verify record + report are produced."""
    store = RecordStore()
    state = SessionState(session_id="eval_func_001")
    wf = Workflow(state, store=store)
    initial_count = len(store.list_all())
    for resp in SIMULATED_RESPONSES:
        out = wf.process(resp)
        if out.get("next_step") == "Finished":
            break
    records = store.list_all()
    new_count = len(records) - initial_count
    ok = new_count >= 1
    if not ok:
        print("[FAIL] Functional: Expected at least 1 new record, got", new_count)
        return False
    rec = records[0]
    checks = [
        bool(rec.situation),
        bool(rec.automatic_thought),
        len(rec.emotion) > 0,
        len(rec.emotion_rerate) > 0,
    ]
    if not all(checks):
        print("[FAIL] Functional: Record missing required fields:", rec.model_dump())
        return False
    gen = ReportGenerator(store)
    report = gen.generate(limit=5)
    if "Report" not in report and "record" not in report.lower():
        print("[WARN] Functional: Report format unexpected:", report[:200])
    print("[PASS] Functional: 1 record saved, report generated")
    return True
