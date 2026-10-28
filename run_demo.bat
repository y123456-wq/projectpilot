@echo off
setlocal
cd /d "%~dp0"
echo Starting Research Agent Team...
echo Open http://127.0.0.1:8000 after the server starts.
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
endlocal

