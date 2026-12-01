#!/usr/bin/env python3
"""Run two multi-turn example conversations and save answers plus charts."""

from __future__ import annotations

import sys
from pathlib import Path

from spreadsheet_chat.agent import SpreadsheetChat
from spreadsheet_chat.datasets import BUSINESS_DIR, write_samples

EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "examples" / "spreadsheet-chat"

CONVERSATIONS = [
    {
        "name": "hvac",
        "file": BUSINESS_DIR / "hvac_service_calls.csv",
        "questions": [
            "Which hour of the day has the most missed calls, and how many is that?",
            "Now compare missed calls versus completed jobs by weekday in a bar chart.",
        ],
    },
    {
        "name": "salon",
        "file": BUSINESS_DIR / "salon_bookings_revenue.xlsx",
        "questions": [
            "Which stylist generated the most revenue, and how much was it?",
            "How do no-show rates compare by weekday? Show a bar chart.",
        ],
    },
]


def main() -> int:
    write_samples()
    failed = False
    for conv in CONVERSATIONS:
        path = Path(conv["file"])
        if not path.is_file():
            print(f"error: missing {path}", file=sys.stderr)
            return 1
        print(f"=== {conv['name']}: {path.name} ===")
        chat = SpreadsheetChat(path, EXAMPLES_DIR, session_name=conv["name"])
        for i, question in enumerate(conv["questions"], start=1):
            result = chat.ask(question)
            print(f"Turn {i} Q: {result.question}")
            print(f"Turn {i} A: {result.answer}")
            print(f"Turn {i} chart: {result.chart_path or '(none)'}")
            print(f"Turn {i} model: {result.model} retried={result.retried}")
            if result.error:
                print(f"Turn {i} error: {result.error}")
                failed = True
            print()
    return 2 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
