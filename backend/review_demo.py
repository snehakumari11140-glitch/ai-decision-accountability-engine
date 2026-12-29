"""Local demo: a reviewer handles the oldest decision waiting for review."""

import getpass
import json
import urllib.error
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:8000/api/v1"
REVIEWER_EMAIL = "reviewer@example.com"


def call(method, path, token=None, body=None, form=None, allowed=(200, 201)):
    headers, data = {}, None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    if form is not None:
        data = urllib.parse.urlencode(form).encode()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code in allowed:
            return json.load(error)
        raise SystemExit(f"Request failed with {error.code}: {json.load(error)}")
    except urllib.error.URLError:
        raise SystemExit("Cannot reach the server. Start uvicorn in another terminal.")


def login(email, password):
    return call("POST", "/auth/login", form={"username": email, "password": password})[
        "access_token"
    ]


admin_email = input("Admin email: ").strip()
admin = login(admin_email, getpass.getpass("Admin password: "))

password = getpass.getpass(f"Password for {REVIEWER_EMAIL} (new: 12+ characters): ")
# 409 means the reviewer already exists, which is fine.
call("POST", "/users", admin,
     body={"email": REVIEWER_EMAIL, "full_name": "Demo Reviewer",
           "password": password, "role": "reviewer"},
     allowed=(201, 409))
reviewer = login(REVIEWER_EMAIL, password)

pending = call("GET", "/reviews/pending", reviewer)
if not pending:
    raise SystemExit("Nothing is waiting for review. Run demo.py first.")

item = pending[0]
decision = item["decision"]
print(f"\nWaiting (first page): {len(pending)}. Oldest: {decision['external_id']}")
print(f"Outcome: {item['outcome']}")
print(f"Input:   {decision['input_data']}")
print(f"Output:  {decision['output_data']}")

action = input("approve or reject? ").strip().lower()
if action not in ("approve", "reject"):
    raise SystemExit("Type approve or reject.")
reason = input("Reason (10+ characters): ")

review = call("POST", f"/decisions/{decision['id']}/review", reviewer,
              body={"action": action, "reason": reason})
print(f"\nSaved review: {review['action']} - {review['reason']}")