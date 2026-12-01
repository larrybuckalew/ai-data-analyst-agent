#!/usr/bin/env python3
"""Minimal Gradio UI for the AI Data Analyst Agent."""

from __future__ import annotations

from pathlib import Path

import gradio as gr

from analyst.agent import AnalystAgent, _ensure_env

ROOT = Path(__file__).resolve().parent
DEFAULT_CSV = ROOT / "data" / "florida_health_plan_premiums_sample.csv"
OUTPUT_DIR = ROOT / "examples" / "ui-runs"

SAMPLE_QUESTIONS = [
    "Which Florida county has the highest average ACA Silver monthly premium?",
    "Compare average Medicare Advantage monthly premiums by county in a bar chart.",
    "What is the average ACA monthly premium by metal level statewide?",
]


def run_analysis(csv_file, question: str):
    _ensure_env()
    question = (question or "").strip()
    if not question:
        raise gr.Error("Please enter a question.")
    if csv_file is None:
        csv_path = DEFAULT_CSV
    else:
        csv_path = Path(csv_file.name if hasattr(csv_file, "name") else csv_file)
    result = AnalystAgent().analyze(csv_path, question, OUTPUT_DIR)
    chart = str(result.chart_path) if result.chart_path else None
    detail = result.answer
    if result.retried:
        detail += "\n\n(The agent retried once after a sandbox error.)"
    if result.error:
        detail += f"\n\nSandbox error:\n{result.error}"
    detail += f"\n\nModel: {result.model}"
    return detail, chart


def build_ui() -> gr.Blocks:
    with gr.Blocks(title="AI Data Analyst Agent") as demo:
        gr.Markdown(
            """
# AI Data Analyst Agent

Upload a CSV (or use the included synthetic Florida health-plan sample) and ask a
plain-English question. A free OpenRouter model writes Python; the code runs in
an isolated [E2B](https://e2b.dev) Code Interpreter sandbox and comes back with
an answer plus a chart.

The sample file is fictional — no real members or client data.
"""
        )
        with gr.Row():
            csv_in = gr.File(label="CSV file (optional — uses the sample if empty)", file_types=[".csv"])
            question = gr.Textbox(
                label="Question",
                lines=2,
                placeholder=SAMPLE_QUESTIONS[0],
            )
        ask = gr.Button("Analyze", variant="primary")
        gr.Examples(examples=[[q] for q in SAMPLE_QUESTIONS], inputs=[question])
        answer = gr.Textbox(label="Answer", lines=8)
        chart = gr.Image(label="Chart", type="filepath")
        ask.click(run_analysis, inputs=[csv_in, question], outputs=[answer, chart])
    return demo


if __name__ == "__main__":
    build_ui().launch()
