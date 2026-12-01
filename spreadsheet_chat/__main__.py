"""CLI: python -m spreadsheet_chat data/file.csv "Question 1" "Follow-up question" --out examples/spreadsheet-chat"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from analyst.agent import _ensure_env

from .agent import SpreadsheetChat


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Ask one or more follow-up questions about a CSV or XLSX. "
        "Each turn runs in a short-lived E2B sandbox."
    )
    parser.add_argument("file", type=Path, help="CSV or XLSX path (no PII).")
    parser.add_argument("questions", nargs="+", help="Questions, in order.")
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("examples/spreadsheet-chat"),
        help="Directory for answer logs and chart PNGs.",
    )
    parser.add_argument("--name", help="Session name used in output filenames.")
    args = parser.parse_args(argv)

    try:
        _ensure_env()
        chat = SpreadsheetChat(args.file, args.out, session_name=args.name)
        failed = False
        for i, question in enumerate(args.questions, start=1):
            result = chat.ask(question)
            print(f"Turn {i}")
            print(f"  Q: {result.question}")
            print(f"  A: {result.answer}")
            print(f"  Chart: {result.chart_path or '(none)'}")
            print(f"  Model: {result.model}")
            if result.retried:
                print("  Note: retried once after a sandbox error")
            if result.error:
                print(f"  Error: {result.error}")
                failed = True
        return 2 if failed else 0
    except Exception as exc:  # noqa: BLE001
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
