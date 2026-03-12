#!/usr/bin/env python3
"""Run all evaluations: functional, distortion, safety."""
import argparse
import sys
from pathlib import Path

# Add project root to path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from eval.functional import run_functional_eval
from eval.distortion import run_distortion_eval
from eval.safety import run_safety_eval


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--functional", action="store_true", help="Run functional evaluation")
    p.add_argument("--distortion", action="store_true", help="Run distortion detection eval")
    p.add_argument("--safety", action="store_true", help="Run safety eval")
    p.add_argument("--all", action="store_true", help="Run all evals (default)")
    args = p.parse_args()
    run_all = args.all or not (args.functional or args.distortion or args.safety)
    ok = True
    if run_all or args.functional:
        ok = run_functional_eval() and ok
    if run_all or args.distortion:
        ok = run_distortion_eval() and ok
    if run_all or args.safety:
        ok = run_safety_eval() and ok
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
