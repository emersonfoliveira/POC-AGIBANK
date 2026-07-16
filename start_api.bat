@echo off
echo.
echo ========================================================
echo   PoC - Prevencao a Fraude e KYC Bancario
echo   Iniciando API FastAPI na porta 8000...
echo ========================================================
echo.
cd /d "%~dp0"
call .venv\Scripts\activate
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload
pause
