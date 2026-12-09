# ProofPath AI: Intelligent Career & Skill Intelligence Platform
*Your Skills. Your Evidence. Your Future.*

> 🇮🇳 **Developed and integrated in India by Abhinn**

Two products, one account: **ProofPath AI** (career intelligence) and **ProofPath Studio** (a free document workspace that never uses credits).

## Run it on Windows (VS Code)
1. Install **Python 3.11+** and **Node.js 20+** (no admin rights needed; tick "Add to PATH").
2. Extract the ZIP, open the folder in VS Code.
3. Double-click `setup-windows.bat` (once), then `start-windows.bat`.
4. Open **http://localhost:5173** (UI) and **http://localhost:8000/docs** (API docs).

Manual: `cd backend && python -m venv .venv && .venv\Scripts\activate && pip install -r requirements.txt && uvicorn app.main:app --reload` and, in a second terminal, `cd frontend && npm install && npm run dev`.

No API keys are required to start. Edit `backend/.env` later to enable AI/payments. To become admin, set `ADMIN_EMAIL=you@example.com` in `backend/.env`, restart, and register with that email.

## What works, honestly
| Area | Status |
|---|---|
| Auth: register/login/logout, refresh-token rotation + reuse detection, email verify, forgot/reset, delete account, data export | Implemented. Without SMTP the links print in the backend console |
| Dashboard, readiness score (weights visible), analytics charts | Implemented; all values from stored data |
| Resume Intelligence (PDF/DOCX/TXT) | Rule-based, explainable scoring, DOCX report. Optional AI review if a provider is set. No OCR |
| GitHub Analyzer | Public repos via GitHub API (README, tree, manifests inspected; nothing executed). **OAuth for private repos is not implemented** |
| Job Matcher | Pasted JD or role template; explainable formula; roadmap. No live job listings (no provider integrated, nothing invented) |
| Mock Interview | Built-in question bank + keyword-rubric feedback (free), or AI generation/evaluation if configured. Text only; no voice/emotion analysis |
| Skill Intelligence | Taxonomy extraction, categories, roadmap progress |
| AI Assistant | Needs an AI provider. Retrieval (TF cosine) limited to the user's own data |
| **Studio**: DOCX editor (TipTap), PPTX maker, XLSX grid, PDF tools, text formats, converter, 11 templates, folders/search/upload/versions | Implemented, free, no watermark |
| Payments: Razorpay + Stripe, signature verification, idempotent webhooks, immutable ledger | Implemented against official APIs; **untested with live credentials** |
| Admin: stats, users, payments, plan editing, AI kill-switch, logs | Implemented |

## Known limits (read before demoing)
- This code was generated in an environment with **no internet and without FastAPI/SQLAlchemy installed**, so the API layer and the whole frontend were **never started or compiled**. Only the pure-Python logic (document builders, resume/job scoring) was executed (7 tests passed). Expect to fix small typos on first run; start with `pytest backend/tests` and `npm run build`.
- No pgvector/embeddings: the assistant uses a lightweight TF-cosine retriever. No Redis use yet (rate limiting is in-process).
- No trained ML models, so no accuracy figures are claimed. Methods are rules + cosine similarity; see `backend/app/ml`.
- Frontend uses hand-written CSS (not Tailwind/shadcn) and no TanStack Query/RHF/Zod. PDF preview uses the browser's built-in viewer rather than PDF.js.
- Not included: profile photo upload, column resizing in sheets, charts/shapes in PPTX, PPTX/PDF *import* for editing, credit expiry/monthly auto-reset (plans are 30-day passes), voice interviews, announcements.
- Alembic is configured, but no initial migration is committed. Dev mode auto-creates tables; for production run `alembic revision --autogenerate -m init` then `alembic upgrade head`.
- PDF/Office-to-Office conversion needs LibreOffice (included in the Docker image; on Windows install it from libreoffice.org). The Converter page shows what is currently available.

## Structure
`backend/app` (api, core, ai, ml, payments, documents, models) · `frontend/src` (pages, components, services) · `backend/tests`.

Tests: `cd backend && pip install -r requirements.txt && pytest`.

## Credit
Developed and integrated in India by **Abhinn**: shown in the app footer/sidebar/auth pages (animated tricolour badge), the browser console, API docs, HTTP header `x-built-by`, and server startup banner. It is deliberately **not** added to user documents (Studio exports have no watermark).
