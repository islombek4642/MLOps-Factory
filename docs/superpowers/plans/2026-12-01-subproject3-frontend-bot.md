# Sub-project 3: MLOps Factory Frontend & Telegram Bot Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the Aiogram 3 Telegram Bot (with backend one-time account linking and alerts/history API) and the React + TypeScript + Tailwind CSS + TanStack Query Web Dashboard for MLOps Factory.

**Architecture:** Backend gains a `TelegramLink` table and `/api/v1/bot/*` endpoints for one-time code linking and alert/history summaries. The `bot/` package implements Aiogram 3 command handlers and notification formatters talking to the backend via async `httpx`. The `frontend/` Vite + React + TS SPA consumes the backend REST API with JWT authentication, TanStack Query caching, and responsive Tailwind UI.

**Tech Stack:** Python 3.14, Aiogram 3, httpx, FastAPI, SQLAlchemy; Node.js 26, React 19, TypeScript, Vite, Tailwind CSS, TanStack Query.

**Spec:** `docs/superpowers/specs/2026-12-01-subproject3-frontend-bot-design.md`

## Global Constraints

- Runs natively on Windows without Docker.
- Bot token and secrets come only from `.env` / environment variables; never hardcode tokens.
- All bot and frontend actions talk to the real FastAPI backend (no fake static data).
- Every task ends with passing automated checks (`pytest -v` / `npm run build`).

## Review Focus

- Expired or already-used `/link` code must be rejected (`400`/`404`) and never link an account twice.
- Unlinked Telegram users calling `/datasets`, `/run`, `/status`, `/alerts`, `/report`, or `/history` must receive a clear prompt to run `/link <code>` instead of leaking data.
- `viewer` role linked to Telegram must not be allowed to trigger `/run` (`403` handled gracefully).
- Frontend must handle loading, empty, error, and success states cleanly across all panels and pass `tsc -b && vite build`.

---

### Task 1: Backend Telegram Link, Alerts & History API

**Files:**
- Modify: `backend/app/models/entities.py` (add `TelegramLink`, `AlertEvent`)
- Create: `backend/app/api/v1/bot.py`
- Modify: `backend/app/api/v1/router.py` (register `bot.router`)
- Test: `backend/tests/test_bot_api.py`

**Interfaces:**
- Consumes: `backend.app.core.security.get_current_user`, `backend.app.services.audit_service.record_audit`
- Produces:
  - `POST /api/v1/bot/link-code` (authenticated user generates one-time 8-char code)
  - `POST /api/v1/bot/verify-link` (`{"code", "telegram_chat_id", "telegram_username"}` -> links chat_id and returns user summary)
  - `GET /api/v1/bot/by-chat/{chat_id}/datasets`
  - `POST /api/v1/bot/by-chat/{chat_id}/run`
  - `GET /api/v1/bot/by-chat/{chat_id}/status/{job_id}`
  - `GET /api/v1/bot/by-chat/{chat_id}/alerts`
  - `GET /api/v1/bot/by-chat/{chat_id}/history`
  - `GET /api/v1/bot/by-chat/{chat_id}/report`

- [ ] **Step 1: Write failing tests in `backend/tests/test_bot_api.py`**
- [ ] **Step 2: Run `pytest backend/tests/test_bot_api.py -v` to verify RED**
- [ ] **Step 3: Implement `TelegramLink` / `AlertEvent` models and `backend/app/api/v1/bot.py` + wire into `router.py`**
- [ ] **Step 4: Run `pytest backend/tests/test_bot_api.py -v` to verify GREEN**
- [ ] **Step 5: Commit**

---

### Task 2: Aiogram 3 Telegram Bot (`bot/`)

**Files:**
- Modify: `pyproject.toml` (add `aiogram>=3.0.0`, `testpaths = ["tests", "backend/tests", "bot/tests"]`)
- Create: `bot/__init__.py`, `bot/config.py`, `bot/client.py`, `bot/services/__init__.py`, `bot/services/notifications.py`, `bot/handlers/__init__.py`, `bot/handlers/commands.py`, `bot/main.py`
- Test: `bot/tests/test_bot_commands.py`

**Interfaces:**
- Consumes: `/api/v1/bot/*` endpoints
- Produces:
  - `bot.client.BackendBotClient` (async httpx wrapper)
  - `bot.services.notifications`: `format_training_alert`, `format_deploy_alert`, `format_drift_alert`
  - `bot.handlers.commands.router` (Aiogram 3 Router handling `/start`, `/link`, `/help`, `/datasets`, `/run`, `/status`, `/alerts`, `/report`, `/history`)

- [ ] **Step 1: Install `aiogram>=3.0.0` and update `pyproject.toml`**
- [ ] **Step 2: Write failing tests in `bot/tests/test_bot_commands.py` testing command handlers against FastAPI ASGI app (`httpx.ASGITransport`)**
- [ ] **Step 3: Run `pytest bot/tests/test_bot_commands.py -v` to verify RED**
- [ ] **Step 4: Implement `bot/` modules**
- [ ] **Step 5: Run `pytest bot/tests/test_bot_commands.py -v` to verify GREEN**
- [ ] **Step 6: Commit**

---

### Task 3: React + TypeScript + Tailwind + TanStack Query Frontend (`frontend/`)

**Files:**
- Create: `frontend/package.json`, `frontend/tsconfig.json`, `frontend/vite.config.ts`, `frontend/index.html`, `frontend/src/main.tsx`, `frontend/src/index.css`, `frontend/src/types/api.ts`, `frontend/src/services/api.ts`, `frontend/src/features/auth/AuthPanel.tsx`, `frontend/src/features/datasets/DatasetsPanel.tsx`, `frontend/src/features/jobs/JobsPanel.tsx`, `frontend/src/features/models/ModelsPanel.tsx`, `frontend/src/features/monitoring/DriftPanel.tsx`, `frontend/src/App.tsx`

- [ ] **Step 1: Scaffold `frontend/` with Vite React-TS, Tailwind CSS v4, and `@tanstack/react-query` + `lucide-react`**
- [ ] **Step 2: Implement typed API client (`src/types/api.ts`, `src/services/api.ts`)**
- [ ] **Step 3: Implement feature panels (`AuthPanel`, `DatasetsPanel`, `JobsPanel`, `ModelsPanel`, `DriftPanel`) and `App.tsx`**
- [ ] **Step 4: Run `npm run build` (`tsc -b && vite build`) in `frontend/` and `pytest -v` in root to verify all pass**
- [ ] **Step 5: Commit**
