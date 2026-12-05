@echo off
cd /d "%~dp0"
echo Launching DataMind Browser Web Application (Streamlit) on http://localhost:8502 ...
"%~dp0.venv\Scripts\python.exe" -m streamlit run "%~dp0app.py" --server.port 8502
