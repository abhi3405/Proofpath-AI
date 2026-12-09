#!/usr/bin/env bash
set -e
cd backend && python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt && [ -f .env ] || cp ../.env.example .env
(uvicorn app.main:app --reload --port 8000 &) ; cd ../frontend && npm install && npm run dev
