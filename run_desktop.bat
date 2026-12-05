@echo off
cd /d "%~dp0"
echo Launching DataMind Offline Desktop Application (PySide6)...
"%~dp0.venv\Scripts\python.exe" "%~dp0main.py"
