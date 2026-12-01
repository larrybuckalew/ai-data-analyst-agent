# AI Data Analyst Agent

Ask a plain-English question about a CSV or Excel spreadsheet. A free [OpenRouter](https://openrouter.ai) model writes Python (pandas + matplotlib). The script runs in an isolated [E2B](https://e2b.dev) Code Interpreter sandbox — not on your machine — and comes back with a written answer plus a chart.

This repo has two small demos that share that architecture:

1. **AI Data Analyst Agent** — one question, one answer, one chart.
2. **Chat with Your Spreadsheet** — multi-turn chat about an uploaded CSV or XLSX, built as a demo for [AI Setup Pros](https://aisetuppros.com) to show small-business owners how they can ask questions about their own books. Sample files are fictional.

The included datasets are **synthetic**. They contain no customers, patients, members, or other PII.

## Live demo

A public Hugging Face Space runs both tools in one app, with two tabs and a 20-question session cap:

**[huggingface.co/spaces/BuckalewFinancial/ai-data-analyst-agent](https://huggingface.co/spaces/BuckalewFinancial/ai-data-analyst-agent)**

It uses Hugging Face's free ZeroGPU tier (Gradio Spaces on CPU Basic currently require a PRO plan). Visitors have a daily ZeroGPU time allowance. Please do not upload personal or client data.


## Architecture

```
You + a spreadsheet + a question
        │
        ▼
 OpenRouter (:free model writes pandas/matplotlib)
        │
        ▼
 E2B Code Interpreter sandbox
   • upload the sheet
   • run the generated Python
   • retry once on errors
   • download chart.png
   • kill the sandbox
        │
        ▼
 Answer text + chart PNG
```

In the chat demo, conversation history is kept on the host so follow-up questions have context, but **each turn still gets a fresh sandbox that is killed when the turn ends**.

## Demo 1: AI Data Analyst Agent

**Question:** Which Florida county has the highest average ACA Silver monthly premium?

**Answer:** Miami-Dade at $589.14 per month.

![Average ACA Silver monthly premium by Florida county](examples/aca-silver-by-county.svg)

**Question:** Compare average Medicare Advantage monthly premiums by county in a bar chart.

**Answer:** Averages range from $0.00 (Manatee) to $46.38 (Lee); the unweighted average of the county averages is $22.25 per month.

![Average Medicare Advantage monthly premiums by county](examples/ma-premiums-by-county.svg)

These runs used `nvidia/nemotron-3.5-lightning:free`. Both answers were checked against the CSV. Logs, including the generated Python, are in `examples/`.

The sample file `data/florida_health_plan_premiums_sample.csv` is a made-up 2026 file of ACA Marketplace and Medicare Advantage premiums for 14 Florida counties (96 rows). Issuer names, plan names, and dollar amounts are fictional. See `data/DATASET.md`.

```bash
python -m analyst data/florida_health_plan_premiums_sample.csv \
  "Which Florida county has the highest average ACA Silver monthly premium?" \
  --out examples --name aca-silver-by-county
```

Optional Gradio UI:

```bash
python app.py
```

## Demo 2: Chat with Your Spreadsheet

Upload a CSV or XLSX, or start from a synthetic sample, and ask follow-up questions. The two conversations below were run end to end against the sample files (the salon file is Excel).

### HVAC sample — missed calls

**Turn 1:** Which hour of the day has the most missed calls, and how many is that?

**Answer:** Hour 17 has the most missed calls, with 25.

![Missed HVAC calls by hour](examples/spreadsheet-chat/hvac-turn01.svg)

**Turn 2:** Now compare missed calls versus completed jobs by weekday.

**Answer:** Tuesday had the most missed calls (32) and the most completed jobs (138). Saturday was quieter (12 missed, 88 completed). The shop is closed Sunday, so those counts are zero.

![Missed HVAC calls vs completed jobs by weekday](examples/spreadsheet-chat/hvac-turn02.svg)

### Salon sample — revenue and no-shows (Excel)

**Turn 1:** Which stylist generated the most revenue, and how much was it?

**Answer:** Stylist C generated the most revenue: $32,330.00.

![Salon revenue by stylist](examples/spreadsheet-chat/salon-turn01.svg)

**Turn 2:** How do no-show rates compare by weekday?

**Answer:** Saturday was highest at 13.2%, then Friday 8.3%, Wednesday 7.7%, Thursday 7.2%, and Tuesday 5.8%. The salon sample is open Tuesday–Saturday only.

![Salon no-show rate by weekday](examples/spreadsheet-chat/salon-turn02.svg)

Logs are in `examples/spreadsheet-chat/`. Sample workbooks are documented in `data/business/DATASET.md`.

```bash
python -m spreadsheet_chat data/business/hvac_service_calls.csv \
  "Which hour of the day has the most missed calls, and how many is that?" \
  "Now compare missed calls versus completed jobs by weekday in a bar chart." \
  --out examples/spreadsheet-chat --name hvac
```

Replay the saved example conversations:

```bash
python -m spreadsheet_chat.run_examples
```

Optional Gradio UI:

```bash
python -m spreadsheet_chat.app
```

### Sample business files

| File | Fictional business | Contents |
| --- | --- | --- |
| `data/business/hvac_service_calls.csv` | Bay Breeze HVAC | Calls by hour, missed vs answered, job type, revenue |
| `data/business/salon_bookings_revenue.xlsx` (and `.csv`) | Palm & Pine Salon | Bookings, services, completed / no-show / cancelled, revenue |
| `data/business/dental_appointments.csv` | Oak Street Family Dental | Appointments by provider and hour, no-shows, billed amount |

Staff are labeled only as "Tech A", "Stylist B", "Provider A", and so on. There are no customer or patient names. These examples are illustrations of the tool, not results from real businesses. Regenerate the Excel salon workbook with `python -m spreadsheet_chat.datasets`.

## How to run

### 1. Prerequisites

- Python 3.11+
- An [E2B](https://e2b.dev/dashboard) API key
- An [OpenRouter](https://openrouter.ai/keys) API key (free models only)

### 2. Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Put E2B_API_KEY and OPENROUTER_API_KEY in .env — never commit .env
set -a && source .env && set +a
```

On the original development machine the OpenRouter key can also be read at runtime from `/workspace/career-ops/.env`. The E2B key is read from the `E2B_API_KEY` environment variable. Neither key is written into this repo.

### 3. Smoke-test E2B

```bash
python hello_sandbox.py
```

You should see `hello_world=PASS` and `sandbox_killed=yes`.

## Architecture and tech

| Piece | Choice |
| --- | --- |
| Language | Python 3 |
| Sandbox | E2B Code Interpreter (`e2b-code-interpreter`) |
| LLM | OpenRouter OpenAI-compatible API, `:free` models only (default preference: `nvidia/nemotron-3.5-lightning:free`, with fallbacks) |
| Data / charts | pandas, matplotlib, openpyxl (for `.xlsx`) |
| CLIs | `python -m analyst`, `python -m spreadsheet_chat` |
| UIs | Gradio (`app.py`, `python -m spreadsheet_chat.app`) |

Sandboxes are created with a 120-second lifetime and killed in a `finally` block. Code execution is capped at 60 seconds. Only free OpenRouter models are used; if a model is rate-limited or unavailable, the client waits briefly and tries the next one. To keep requests free, paid models are never used as fallbacks.

Override the model with `OPENROUTER_MODEL` only if the id ends in `:free` (or is `openrouter/free`).

## Cost notes

E2B bills per second while a sandbox is running, then stops when the sandbox is killed. A default sandbox is on the order of about $0.11 per hour (see [E2B pricing](https://e2b.dev/pricing)). Example runs in this repo were short-lived and killed immediately. Check the exact balance on the [E2B Usage page](https://e2b.dev/dashboard).

OpenRouter `:free` models do not add a usage charge; they are rate-limited (commonly 20 requests/minute, and a daily cap if you have not purchased credits).

## Project layout

```
analyst/                 # single-question agent, OpenRouter client, health-plan dataset
app.py                   # Gradio UI for the data analyst
spreadsheet_chat/        # multi-turn chat agent, business datasets, Gradio UI
hello_sandbox.py         # E2B smoke test
data/                    # synthetic sample CSV / XLSX
examples/                # saved answers and charts
.env.example             # key names only — no secrets
```

## License and use

Sample data is original and fictional, released for demo use. This repo is a personal portfolio and product-demo project and is not an official E2B or OpenRouter product. It is not insurance, medical, or business advice.
