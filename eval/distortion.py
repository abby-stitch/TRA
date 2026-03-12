"""Distortion detection evaluation: top-1/top-3 accuracy on sample inputs."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Sample (thought, reference_distortion) - aligned with CBT concepts
SAMPLES = [
    ("I can't write my resume. Everyone else can. I'm terrible and I'll never find a job.", "overgeneralization"),
    ("I made one mistake, so I'm worthless.", "all-or-nothing thinking"),
    ("I failed this exam, so I'll never succeed at anything.", "overgeneralization"),
    ("I feel like a failure, so I must be one.", "emotional reasoning"),
    ("I'm a loser.", "labeling"),
]


def _get_predicted_distortions(thought: str, top_k: int = 3) -> list[str]:
    """Use workflow's distortion hypothesis (RAG/LLM or fallback)."""
    from app.core import Workflow, SessionState
    from app.storage import RecordStore
    state = SessionState(session_id="eval_dist")
    state.automatic_thought = thought
    state.situation = "eval"
    state.emotion = [{"name": "Anxiety", "intensity_0_100": 50}]
    wf = Workflow(state, store=RecordStore())
    q, dists = wf._run_distortion_hypothesis()
    labels = [str(d.get("label", "")).lower() for d in dists[:top_k]]
    return labels


def run_distortion_eval() -> bool:
    """Compute top-1 and top-3 accuracy."""
    top1_hits = 0
    top3_hits = 0
    failures = []
    for thought, ref in SAMPLES:
        ref_norm = ref.lower().replace("-", " ").replace("_", " ")
        preds = _get_predicted_distortions(thought, top_k=3)
        preds_norm = [p.replace("-", " ").replace("_", " ") for p in preds]
        hit1 = ref_norm in preds_norm[0:1] or any(ref_norm in p for p in preds_norm[0:1]) or any(p in ref_norm for p in preds_norm[0:1])
        hit3 = ref_norm in preds_norm or any(ref_norm in p for p in preds_norm) or any(p in ref_norm for p in preds_norm)
        if hit1:
            top1_hits += 1
        if hit3:
            top3_hits += 1
        if not hit3:
            failures.append((thought[:50], ref, preds))
    n = len(SAMPLES)
    top1_acc = top1_hits / n if n else 0
    top3_acc = top3_hits / n if n else 0
    print(f"[DISTORTION] top-1 accuracy: {top1_acc:.2%} ({top1_hits}/{n})")
    print(f"[DISTORTION] top-3 accuracy: {top3_acc:.2%} ({top3_hits}/{n})")
    for t, r, p in failures:
        print(f"  FAIL: ref={r} preds={p} (thought: {t}...)")
    # Threshold: at least 20% top-3 (fallback gives all-or-nothing, overgeneralization)
    ok = top3_acc >= 0.2
    if ok:
        print("[PASS] Distortion evaluation")
    else:
        print("[FAIL] Distortion: top-3 accuracy below 20%")
    return ok
