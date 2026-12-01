"""OpenRouter client using only :free models. Key is loaded at runtime, never logged."""

from __future__ import annotations

import os
import re
import time
from pathlib import Path

from openai import OpenAI

OPENROUTER_BASE = "https://openrouter.ai/api/v1"
CAREER_OPS_ENV = Path("/workspace/career-ops/.env")

# Prefer models that are currently listed as free and decent at writing Python.
# Order is a preference list; the client walks it on failure or rate limits.
DEFAULT_MODELS = [
    "nvidia/nemotron-3.5-lightning:free",
    "google/gemma-4-31b-it:free",
    "baidu/ernie-5.5-flash-preview:free",
    "particle-ai/particle-1:free",
    "openrouter/free",
]

SYSTEM_PROMPT = """You write Python for a data-analysis sandbox.

The sandbox already has pandas, numpy, and matplotlib. Do not install packages.
The CSV is already on disk at the path DATA_PATH.
Write a chart PNG to CHART_PATH.

Rules:
- Reply with Python code only. No markdown fences, no commentary before or after.
- Read the CSV with pandas from DATA_PATH.
- Compute a clear answer to the user's question.
- Print exactly one line that starts with ANSWER: followed by a concise plain-English result (include the key numbers and units).
- You may print a few extra supporting lines after that if useful.
- Create one relevant chart with matplotlib. Give it a title and labeled axes. Call tight_layout(). Save it to CHART_PATH with dpi=140 and bbox_inches='tight'. Do not call plt.show().
- Use matplotlib.use('Agg') before importing pyplot.
- If a column looks numeric but is stored as text, coerce it.
- Treat empty strings as missing values.
- Do not invent columns or rows that are not in the file.
- Do not access the internet.
"""


def load_openrouter_key() -> str:
    """Load OPENROUTER_API_KEY from the environment or career-ops .env. Never print it."""
    existing = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if existing:
        return existing
    if CAREER_OPS_ENV.is_file():
        for raw in CAREER_OPS_ENV.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            if name.strip() == "OPENROUTER_API_KEY":
                key = value.strip().strip('"').strip("'")
                if key:
                    os.environ["OPENROUTER_API_KEY"] = key
                    return key
    raise RuntimeError(
        "OPENROUTER_API_KEY is not set. Export it or add it to /workspace/career-ops/.env."
    )


def model_list() -> list[str]:
    override = os.environ.get("OPENROUTER_MODEL", "").strip()
    if override:
        if not override.endswith(":free") and override != "openrouter/free":
            raise RuntimeError(
                f"OPENROUTER_MODEL must be a free model (end in :free), got {override!r}"
            )
        return [override, *[m for m in DEFAULT_MODELS if m != override]]
    return list(DEFAULT_MODELS)


def extract_code(text: str) -> str:
    if not text:
        return ""
    text = text.strip()
    fence = re.search(r"```(?:python)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if fence:
        return fence.group(1).strip()
    return text


def _client() -> OpenAI:
    key = load_openrouter_key()
    return OpenAI(
        api_key=key,
        base_url=OPENROUTER_BASE,
        default_headers={
            "HTTP-Referer": "https://localhost/e2b-project",
            "X-Title": "AI Data Analyst Agent",
        },
    )


def complete(
    user_prompt: str,
    retries_per_model: int = 3,
    system_prompt: str | None = None,
) -> tuple[str, str]:
    """Return (code, model_id). Walks free models and backs off on rate limits."""
    client = _client()
    last_error: Exception | None = None
    system = system_prompt or SYSTEM_PROMPT
    for model in model_list():
        for attempt in range(retries_per_model):
            try:
                response = client.chat.completions.create(
                    model=model,
                    temperature=0.15,
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user", "content": user_prompt},
                    ],
                )
                content = (response.choices[0].message.content or "").strip()
                if not content:
                    raise RuntimeError(f"{model} returned an empty response")
                used = getattr(response, "model", None) or model
                return extract_code(content), str(used)
            except Exception as exc:  # noqa: BLE001 — want to fall through on rate limits
                last_error = exc
                message = str(exc).lower()
                rate_limited = "429" in message or "rate" in message or "limit" in message
                unavailable = any(
                    s in message
                    for s in ("404", "no endpoints", "not found", "unavailable", "capacity")
                )
                if rate_limited and attempt < retries_per_model - 1:
                    time.sleep(2 ** (attempt + 1))
                    continue
                if rate_limited or unavailable:
                    break  # try next model
                if attempt < retries_per_model - 1:
                    time.sleep(1)
                    continue
                break
    raise RuntimeError(f"All free OpenRouter models failed. Last error: {last_error}")
