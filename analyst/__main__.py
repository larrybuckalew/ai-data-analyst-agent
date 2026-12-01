"""CLI: python -m analyst data/file.csv "Your question" --out examples"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .agent import AnalystAgent, _ensure_env


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Ask a plain-English question about a CSV. An LLM writes Python; "
        "the code runs in an E2B Code Interpreter sandbox and returns an answer plus a chart."
    )
    parser.add_argument("csv", type=Path, help="Path to a CSV file (no PII).")
    parser.add_argument("question", help="Plain-English question about the data.")
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("examples"),
        help="Directory for the answer text and chart PNG (default: examples).",
    )
    parser.add_argument(
        "--name",
        help="Output file stem (default: a slug of the question).",
    )
    args = parser.parse_args(argv)

    try:
        _ensure_env()
        result = AnalystAgent().analyze(args.csv, args.question, args.out, run_name=args.name)
    except Exception as exc:  # noqa: BLE001
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"Answer: {result.answer}")
    if result.chart_path:
        print(f"Chart:  {result.chart_path}")
    else:
        print("Chart:  (none)")
    print(f"Model:  {result.model}")
    if result.retried:
        print("Note:   retried once after a sandbox error")
    if result.error:
        print(f"Error:  {result.error}")
        return 2
    if result.extras.get("answer_path"):
        print(f"Log:    {result.extras['answer_path']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
