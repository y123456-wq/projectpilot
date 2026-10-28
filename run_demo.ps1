$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
Write-Host "Starting Research Agent Team..."
Write-Host "Open http://127.0.0.1:8000 after the server starts."
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload

