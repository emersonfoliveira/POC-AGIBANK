@echo off
echo.
echo ========================================================
echo   PoC - Prevencao a Fraude e KYC Bancario
echo   Iniciando Frontend Streamlit na porta 8501...
echo ========================================================
echo.
cd /d "%~dp0"
call .venv\Scripts\activate
streamlit run src/frontend/app.py --server.port 8501 --server.address 0.0.0.0 --browser.gatherUsageStats false
pause
