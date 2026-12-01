"""Run an LLM-written pandas/matplotlib script inside a short-lived E2B sandbox."""

from __future__ import annotations

import io
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
from e2b_code_interpreter import Sandbox

from .llm import complete

SANDBOX_DATA = "/home/user/data.csv"
SANDBOX_CHART = "/home/user/chart.png"
SANDBOX_TIMEOUT_S = 120
CODE_TIMEOUT_S = 60


@dataclass
class AnalystResult:
    question: str
    answer: str
    code: str
    model: str
    chart_path: Path | None = None
    stdout: str = ""
    stderr: str = ""
    retried: bool = False
    error: str | None = None
    extras: dict = field(default_factory=dict)


def _profile_csv(csv_path: Path, max_rows: int = 6) -> tuple[str, pd.DataFrame]:
    df = pd.read_csv(csv_path)
    buf = io.StringIO()
    buf.write(f"Path: {SANDBOX_DATA}\n")
    buf.write(f"Rows: {len(df)}  Columns: {len(df.columns)}\n")
    buf.write("Columns and dtypes:\n")
    for col in df.columns:
        dtype = df[col].dtype
        nonempty = df[col].replace("", pd.NA).notna().sum()
        buf.write(f"  - {col} ({dtype}, {nonempty} non-empty)\n")
    buf.write("\nFirst rows:\n")
    buf.write(df.head(max_rows).to_csv(index=False))
    return buf.getvalue(), df


def _build_prompt(question: str, profile: str, repair: str | None = None) -> str:
    parts = [
        f"DATA_PATH = {SANDBOX_DATA!r}",
        f"CHART_PATH = {SANDBOX_CHART!r}",
        "",
        "CSV profile:",
        profile,
        "",
        "User question:",
        question.strip(),
    ]
    if repair:
        parts.extend(
            [
                "",
                "The previous script failed. Fix it. Previous error and output:",
                repair,
            ]
        )
    return "\n".join(parts)


def _join_logs(messages) -> str:
    if not messages:
        return ""
    if isinstance(messages, str):
        return messages
    parts = []
    for item in messages:
        if isinstance(item, str):
            parts.append(item)
        else:
            parts.append(getattr(item, "text", str(item)))
    return "".join(parts)


def _extract_answer(stdout: str) -> str:
    if not stdout:
        return ""
    for line in stdout.splitlines():
        if line.strip().upper().startswith("ANSWER:"):
            return line.split(":", 1)[1].strip()
    # Fall back to the last non-empty line of stdout
    lines = [ln.strip() for ln in stdout.splitlines() if ln.strip()]
    return lines[-1] if lines else ""


def _safe_slug(text: str, limit: int = 40) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (slug or "result")[:limit]


class AnalystAgent:
    def analyze(
        self,
        csv_path: str | Path,
        question: str,
        output_dir: str | Path,
        run_name: str | None = None,
    ) -> AnalystResult:
        csv_path = Path(csv_path).expanduser().resolve()
        if not csv_path.is_file():
            raise FileNotFoundError(csv_path)
        output_dir = Path(output_dir).expanduser().resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
        run_name = run_name or _safe_slug(question)

        _ensure_env()
        profile, _df = _profile_csv(csv_path)
        prompt = _build_prompt(question, profile)
        code, model = complete(prompt)

        result = AnalystResult(question=question, answer="", code=code, model=model)
        sbx = None
        csv_bytes = csv_path.read_bytes()
        try:
            sbx = Sandbox.create(timeout=SANDBOX_TIMEOUT_S)
            sbx.files.write(SANDBOX_DATA, csv_bytes)
            execution = sbx.run_code(code, timeout=CODE_TIMEOUT_S)
            stdout = _join_logs(execution.logs.stdout if execution.logs else "")
            stderr = _join_logs(execution.logs.stderr if execution.logs else "")
            err = execution.error
            err_text = ""
            if err:
                err_text = f"{getattr(err, 'name', 'Error')}: {getattr(err, 'value', err)}\n"
                traceback = getattr(err, "traceback", "")
                if traceback:
                    err_text += str(traceback)

            if err or not stdout.strip():
                result.retried = True
                repair = (
                    "Previous Python:\n"
                    f"{code}\n\n"
                    f"stdout:\n{stdout}\n\n"
                    f"stderr:\n{stderr}\n\n"
                    f"error:\n{err_text or 'No ANSWER: line and little or no stdout.'}"
                )
                code, model = complete(_build_prompt(question, profile, repair=repair))
                result.code = code
                result.model = model
                execution = sbx.run_code(code, timeout=CODE_TIMEOUT_S)
                stdout = _join_logs(execution.logs.stdout if execution.logs else "")
                stderr = _join_logs(execution.logs.stderr if execution.logs else "")
                err = execution.error
                err_text = ""
                if err:
                    err_text = f"{getattr(err, 'name', 'Error')}: {getattr(err, 'value', err)}\n"
                    traceback = getattr(err, "traceback", "")
                    if traceback:
                        err_text += str(traceback)

            result.stdout = stdout
            result.stderr = stderr
            result.answer = _extract_answer(stdout)
            if err:
                result.error = err_text.strip()
                if not result.answer:
                    result.answer = "The sandbox code failed after one retry. See error details."

            chart_path = output_dir / f"{run_name}.png"
            if sbx.files.exists(SANDBOX_CHART):
                png = sbx.files.read(SANDBOX_CHART, format="bytes")
                chart_path.write_bytes(png)
                result.chart_path = chart_path

            answer_path = output_dir / f"{run_name}.txt"
            answer_path.write_text(self._format_saved_output(result), encoding="utf-8")
            result.extras["answer_path"] = str(answer_path)
            return result
        finally:
            if sbx is not None:
                try:
                    sbx.kill()
                except Exception:
                    pass

    @staticmethod
    def _format_saved_output(result: AnalystResult) -> str:
        chart = str(result.chart_path) if result.chart_path else "(no chart file)"
        error = result.error or "(none)"
        return (
            f"Question: {result.question}\n"
            f"Answer: {result.answer}\n"
            f"Model: {result.model}\n"
            f"Retried: {result.retried}\n"
            f"Chart: {chart}\n"
            f"Error: {error}\n\n"
            f"--- stdout ---\n{result.stdout}\n\n"
            f"--- stderr ---\n{result.stderr}\n\n"
            f"--- code ---\n{result.code}\n"
        )


def _ensure_env() -> None:
    if not os.environ.get("E2B_API_KEY"):
        raise RuntimeError("E2B_API_KEY is not set in the environment.")
