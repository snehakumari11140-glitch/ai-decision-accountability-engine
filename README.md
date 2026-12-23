# AI Decision Accountability Engine

A platform to record, explain and audit decisions made by AI systems.

## Status
Phase 1: backend foundation and health endpoint.

## Run the backend (Windows PowerShell)
```powershell
cd backend
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn app.main:app --reload
```
API docs: http://127.0.0.1:8000/docs

## Test
```powershell
python -m pytest -v
```