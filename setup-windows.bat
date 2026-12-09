@echo off
REM ProofPath AI - one-time setup (Windows 10/11, no admin rights needed)
echo ==== Backend ====
cd backend
python -m venv .venv || (echo Install Python 3.11+ from python.org first & exit /b 1)
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
if not exist .env copy ..\.env.example .env
cd ..
echo ==== Frontend ====
cd frontend
call npm install || (echo Install Node.js 20+ from nodejs.org first & exit /b 1)
cd ..
echo.
echo Setup done. Now run start-windows.bat
