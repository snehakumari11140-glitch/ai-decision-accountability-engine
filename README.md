# AI Decision Accountability Engine

A platform to record, explain and audit decisions made by AI systems.

## Status
Phase 5 complete: evidence, policies and policy evaluation.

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

## Evidence
Attach evidence with `POST /api/v1/decisions/{decision_id}/evidence` and list it with `GET`.
The server stores a SHA-256 fingerprint of the content. A mismatch shows the content or
hash changed. A match does not prove the evidence is true, or that someone with database
access did not change both.

## Policies and evaluation
Admins create rules at `POST /api/v1/policies`. Check a decision with
`POST /api/v1/decisions/{decision_id}/evaluations`.

Outcomes: `violation`, `indeterminate`, `approval_required`, `passed`, `no_policies`.
`passed` only means the configured rules did not match. It does not mean the decision
was fair or correct.

## Demo
With the server running, run `python demo.py` from `backend` using an admin account.