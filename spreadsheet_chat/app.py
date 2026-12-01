#!/usr/bin/env python3
"""Gradio UI: Chat with Your Spreadsheet (AI Setup Pros demo)."""

from __future__ import annotations

from pathlib import Path

import gradio as gr

from analyst.agent import _ensure_env
from spreadsheet_chat.agent import SpreadsheetChat
from spreadsheet_chat.datasets import BUSINESS_DIR, SAMPLES

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "examples" / "spreadsheet-chat" / "ui-runs"

SAMPLE_PATHS = {
    key: BUSINESS_DIR / f"{meta['stem']}.{meta['format']}"
    for key, meta in SAMPLES.items()
}

SAMPLE_LABELS = {meta["title"]: key for key, meta in SAMPLES.items()}


def _load_session(sample_label: str, upload, state: dict):
    _ensure_env()
    if upload is not None:
        path = Path(upload.name if hasattr(upload, "name") else upload)
        name = "upload-" + path.stem
    elif sample_label and sample_label in SAMPLE_LABELS:
        key = SAMPLE_LABELS[sample_label]
        path = SAMPLE_PATHS[key]
        name = key
    else:
        raise gr.Error("Choose a sample spreadsheet or upload a CSV/XLSX.")
    if not path.is_file():
        raise gr.Error(f"File not found: {path}")
    chat = SpreadsheetChat(path, OUTPUT_DIR, session_name=name)
    state = {"session": chat, "messages": []}
    notice = (
        f"Loaded **{path.name}** ({sum(len(p.profile.splitlines()) and 1 for p in chat.prepared)} file(s) in the sandbox). "
        "Ask a question about the sheet. This is a synthetic demo dataset — not a real business."
        if upload is None
        else f"Loaded **{path.name}**. Ask a question about the sheet."
    )
    # Simpler notice:
    notice = f"Loaded **{path.name}**. Ask a question about the columns in this sheet."
    if upload is None:
        notice += " This file is synthetic sample data, not a real business."
    return notice, state, None


def _respond(message: str, state: dict):
    _ensure_env()
    message = (message or "").strip()
    if not message:
        raise gr.Error("Type a question first.")
    if not state or "session" not in state:
        raise gr.Error("Load a sample or upload a spreadsheet first.")
    chat: SpreadsheetChat = state["session"]
    result = chat.ask(message)
    answer = result.answer
    if result.retried:
        answer += "\n\n(The agent retried once after a sandbox error.)"
    if result.error:
        answer += f"\n\nSandbox error:\n{result.error}"
    messages = list(state.get("messages") or [])
    messages.append({"role": "user", "content": message})
    messages.append({"role": "assistant", "content": answer})
    state = {**state, "messages": messages}
    chart = str(result.chart_path) if result.chart_path else None
    return messages, state, chart, ""


def build_ui() -> gr.Blocks:
    with gr.Blocks(title="Chat with Your Spreadsheet") as demo:
        gr.Markdown(
            """
# Chat with Your Spreadsheet

Upload a CSV or Excel file, or start from a synthetic sample, and ask questions
in plain English. A free OpenRouter model writes Python; each answer runs in an
isolated [E2B](https://e2b.dev) sandbox that is shut down afterward.

This is a demo for exploring your own spreadsheets. Sample files are fictional
and contain no customer or patient names. Not insurance or business advice.
"""
        )
        state = gr.State({})
        with gr.Row():
            sample = gr.Dropdown(
                label="Synthetic sample",
                choices=list(SAMPLE_LABELS.keys()),
                value=list(SAMPLE_LABELS.keys())[0],
            )
            upload = gr.File(label="Or upload CSV / XLSX", file_types=[".csv", ".xlsx", ".xls"])
            load = gr.Button("Load spreadsheet", variant="primary")
        status = gr.Markdown("Load a spreadsheet to start chatting.")
        chatbot = gr.Chatbot(label="Conversation", height=420, type="messages")
        chart = gr.Image(label="Latest chart", type="filepath")
        question = gr.Textbox(
            label="Question",
            placeholder="e.g. Which hour of the day has the most missed calls?",
        )
        ask = gr.Button("Ask", variant="primary")
        load.click(_load_session, inputs=[sample, upload, state], outputs=[status, state, chart])
        ask.click(_respond, inputs=[question, state], outputs=[chatbot, state, chart, question])
        question.submit(_respond, inputs=[question, state], outputs=[chatbot, state, chart, question])
    return demo


if __name__ == "__main__":
    build_ui().launch()
