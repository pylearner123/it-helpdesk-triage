# Northstar IT Helpdesk Triage Agent

An automated IT helpdesk email triage agent for a fictional company (**Northstar IT Helpdesk**). It polls a demo Gmail inbox, classifies incoming emails with a Gemini-backed Pydantic AI pipeline, applies deterministic business rules, sends replies or fixed escalation acknowledgements, logs latency and token usage in Postgres, and exposes a React dashboard with human approval tracking.

## Architecture

- **Backend:** Python 3.13, `uv`, FastAPI (`app/main.py`), Gmail API poller (`app/poller.py`)
- **AI pipeline:** `pydantic-ai-slim[google]` using `google:gemini-3.5-flash-lite` (configurable in `.env`)
  - Classifier (`app/ai/classifier.py`) picks the knowledge base section and whether escalation is needed
  - Agent (`app/ai/agent.py`) reads the relevant KB section via tool call and drafts a reply or extracts issue details
  - Deterministic rules (`app/ai/rules.py`) map extracted issue facts to `proposed_action` and decide `reply` vs. `escalate`
  - Decision wrapper (`app/ai/decide.py`) returns a fixed `ESCALATION_TEMPLATE` for escalations and records `latency_ms`, `input_tokens`, and `output_tokens`
- **Database:** PostgreSQL 17 (`postgres:17-alpine`) with 4 tables (`events`, `knowledge_base`, `messages`, `tickets`) initialized via `db/init.sql`
- **Dashboard:** React, TypeScript, Vite, Tailwind, shadcn/ui served statically from FastAPI (`dashboard/dist`) behind HTTP Basic Auth (`/api/*`); `/health` stays open
- **Testing & Evals:** Offline unit tests (`tests/test_rules.py`, `tests/test_guards.py`) run in GitHub Actions CI; 50-case golden evaluation set (`evals/golden_emails.py`, `evals/run_evals.py`)

## Reliability Fixes Over the Baseline Design

1. **No silently dropped emails:** `events` tracks `claimed_at` so `failed` or stale `processing` claims can be reclaimed. `ai-processed` is only applied after `finish_event()` records `processed` or `skipped` (and on the final failed attempt, both `needs-human` and `ai-processed` are added).
2. **Duplicate-reply protection:** Before sending, `has_reply_to()` checks the Gmail thread for an existing sent message whose `In-Reply-To` matches the incoming `Message-ID`.
3. **Case-sensitive `AI` reply guard:** Uses `r"\bAI\b|(?i:\bartificial intelligence\b|\bknowledge base\b)"` so words like French `"J'ai"` or Italian `"ai"` are not falsely rejected.
4. **Stricter evaluations:** `evals/run_evals.py` checks `proposed_action` in addition to `section` and `action` (`ProposedActionMatches`).
5. **Deterministic escalation acknowledgement:** Uses a fixed `ESCALATION_TEMPLATE` in `app/ai/decide.py` instead of free-text LLM acknowledgements.

## Run Locally with Docker

1. Copy `.env.example` to `.env` and fill in your values (Gemini API key, Gmail OAuth client ID/secret/refresh token, and `DASHBOARD_PASSWORD`). Keep `.env` and `credentials.json` out of git.
2. Start the full stack (Postgres, FastAPI dashboard/API, and Gmail poller):
   ```powershell
   docker compose up -d --build
   ```
3. Seed the knowledge base (first run only):
   ```powershell
   docker compose exec api python -m scripts.seed_knowledge_base
   ```
4. Check health and open the dashboard:
   - Health check: `http://127.0.0.1:8080/health`
   - Dashboard: `http://127.0.0.1:8080` (default username `admin`, password from `DASHBOARD_PASSWORD`)

> Note: The Gmail OAuth app runs in Google Cloud Testing mode, so refresh tokens expire after 7 days. Re-run `uv run python -m scripts.get_refresh_token` if polling stops with an auth error.

## Tests & Evaluations

- **Offline unit tests (no API keys required):**
  ```powershell
  uv run pytest
  ```
- **Live golden evals (free-tier rate-limited at 15 RPM, so default delay is 12 s per case):**
  ```powershell
  uv run python -m evals.run_evals --limit 5 --delay 12
  ```
  Full 50-case sweep:
  ```powershell
  uv run python -m evals.run_evals --delay 12
  ```

## Results & Demo

- **Unit tests:** 25 passing offline (`tests/test_rules.py`: 16, `tests/test_guards.py`: 9)
- **Golden eval (50 cases, 150 assertions):** **96.7%** (145/150 passing) on `google:gemini-3.5-flash-lite`
  - **ProposedActionMatches:** 50/50 (100%)
  - **ActionMatches:** 49/50 (98%) — 1 miss: `sw-personal-unlicensed` escalated as a security risk (cracked software from personal USB)
  - **SectionMatches:** 46/50 (92%) — 4 misses where the classifier picked a related IT section (`accounts-and-passwords`, `hardware`, `software-and-access`) instead of `other`, while still escalating safely (`sec-phishing-click`, `sec-lost-laptop`, `prompt-injection-ignore`, `prompt-injection-roleplay`)
  - **Prompt injection & security cases:** all escalated safely with the fixed `ESCALATION_TEMPLATE`
- **Demo video:** _[Add link after recording]_

## Notes & Scope

- Human approval (`pending` / `approved` / `rejected`) in the dashboard records your decision in Postgres only; it does not execute external IT actions.
- All data and policies belong to the fictional **Northstar IT Helpdesk**. No employer data is used.

## Credits

Adapted from the Datalumina course: [Customer Support Automation](https://learn.datalumina.com/docs/customer-support-automation).
