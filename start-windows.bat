@echo off
REM Starts backend (port 8000) and frontend (port 5173) in two windows
start "ProofPath Backend" cmd /k "cd backend && call .venv\Scripts\activate && uvicorn app.main:app --reload --port 8000"
start "ProofPath Frontend" cmd /k "cd frontend && npm run dev"
timeout /t 6 >nul
start http://localhost:5173
echo UI: http://localhost:5173   API docs: http://localhost:8000/docs
