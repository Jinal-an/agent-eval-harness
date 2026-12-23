"""CLI eval harness runner with formatted scorecard and CI regression gate."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any

from agent_eval_harness.agent import run_agent
from agent_eval_harness.graders import GradeResult, grade_case

DEFAULT_CASES_PATH = Path(__file__).resolve().parents[2] / "evals" / "golden_cases.json"


def run_suite(cases_path: str | Path | None = None) -> tuple[list[GradeResult], dict[str, Any]]:
    path = Path(cases_path) if cases_path else DEFAULT_CASES_PATH
    with path.open("r", encoding="utf-8") as fh:
        cases = json.load(fh)

    results = [grade_case(c, run_agent(c["prompt"])) for c in cases]
    total = len(results)
    passed = sum(1 for r in results if r.passed)
    summary = {
        "total_cases": total,
        "passed_cases": passed,
        "failed_cases": total - passed,
        "pass_rate": round(passed / total, 3) if total else 0.0,
        "avg_score": round(sum(r.score for r in results) / total, 3) if total else 0.0,
        "avg_latency_ms": round(sum(r.latency_ms for r in results) / total, 2) if total else 0.0,
    }
    return results, summary


def print_scorecard(results: list[GradeResult], summary: dict[str, Any]) -> None:
    header = f"{'CASE ID':<34} {'CATEGORY':<18} {'STATUS':<7} {'SCORE':<6} {'MS':<7} TOOLS"
    print(header)
    print("-" * (len(header) + 18))
    for r in results:
        status = "PASS" if r.passed else "FAIL"
        print(
            f"{r.case_id:<34} {r.category:<18} {status:<7} {r.score:<6.2f} {r.latency_ms:<7.2f} {','.join(r.tools_called)}"
        )
        for fail in r.failures:
            print(f"   -> FAILURE: {fail}")
    print("-" * (len(header) + 18))
    print(
        f"SUMMARY: {summary['passed_cases']}/{summary['total_cases']} passed "
        f"(pass_rate={summary['pass_rate']*100:.1f}%, avg_score={summary['avg_score']:.2f}, "
        f"avg_latency={summary['avg_latency_ms']:.2f}ms)"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run vendor-neutral agent evaluation suite.")
    parser.add_argument("--cases", default=str(DEFAULT_CASES_PATH))
    parser.add_argument("--min-pass-rate", type=float, default=1.0)
    parser.add_argument("--report-json", default="")
    args = parser.parse_args()

    results, summary = run_suite(args.cases)
    print_scorecard(results, summary)

    if args.report_json:
        out_path = Path(args.report_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w", encoding="utf-8") as fh:
            json.dump({"summary": summary, "results": [asdict(r) for r in results]}, fh, indent=2)

    if summary["pass_rate"] < args.min_pass_rate:
        sys.exit(1)


if __name__ == "__main__":
    main()
