# AI Decision Accountability Engine

A platform to record, explain and audit decisions made by AI systems.

## Status
Phase 2: database layer and migrations.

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
## Database
Create PostgreSQL databases `ade_dev` and `ade_test`, set their URLs in `backend/.env`,
then run `alembic upgrade head` from `backend`.