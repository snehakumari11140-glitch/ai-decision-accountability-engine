# Audit log

Each organization has its own SHA-256 hash chain. An action and its audit entry
are saved in the same database transaction.

## Endpoints (admin and auditor only)

- `GET /api/v1/audit/events` lists entries, newest first.
- `GET /api/v1/audit/verify` checks the chain and the logged records.

## Logged actions

User registered, created and updated; model version registered; decision
recorded; evidence added; policy created and switched; evaluation completed;
review submitted.

## Limits

The log is tamper-evident in some cases, not tamper-proof. It does not detect:

- removal of the newest entries, or a rebuild of the whole chain;
- a user's role or status, or a policy's on/off switch, edited directly in the database;
- changes to records created before logging was added.

Logins are not logged. A valid result shows that records match the log. It does
not show that a decision was correct or fair.