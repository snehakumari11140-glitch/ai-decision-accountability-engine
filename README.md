# AI Decision Accountability Engine

A platform to record, explain and audit decisions made by AI systems.

## Status
Phase 4: decision ingestion and version tracking.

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
## Authentication
Set `JWT_SECRET_KEY` in `backend/.env`. Register at `POST /api/v1/auth/register`,
then use **Authorize** in the API docs.

Known limitations: registration is open, and there is no login rate limiting,
logout or password reset yet.
## Decisions
Admins and developers can register model versions at `POST /api/v1/model-versions`
and record decisions at `POST /api/v1/decisions`. All roles can read their own
organization's decisions.

Explanations are reported by the source system and are not verified.
Records are not yet tamper-evident.