"""Local demo: record a 15 lakh loan decision and check it against policies."""

import getpass
import json
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:8000/api/v1"


def call(method, path, token=None, body=None, form=None):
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
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)
    except urllib.error.URLError:
        raise SystemExit("Cannot reach the server. Start uvicorn in another terminal.")


def expect(result, *codes):
    status, body = result
    if status not in codes:
        raise SystemExit(f"Request failed with {status}: {body}")
    return body


email = input("Email: ").strip()
password = getpass.getpass("Password (typing stays hidden): ")
token = expect(
    call("POST", "/auth/login", form={"username": email, "password": password}), 200
)["access_token"]

models = expect(call("GET", "/model-versions", token), 200)
if models:
    model = models[0]
else:
    model = expect(
        call("POST", "/model-versions", token,
             {"model_name": "loan-scorer", "version": "1.0.0", "provider": "in-house"}),
        201,
    )

# 409 means the policy already exists, which is fine.
expect(
    call("POST", "/policies", token,
         {"name": "Large loans need approval", "decision_type": "loan_approval",
          "source": "input", "field_name": "loan_amount", "operator": "gt",
          "value": 1000000, "effect": "require_approval"}),
    201, 409,
)

decision = expect(
    call("POST", "/decisions", token,
         {"external_id": f"DEMO-{int(time.time())}", "model_version_id": model["id"],
          "decision_type": "loan_approval", "input_data": {"loan_amount": 1500000},
          "output_data": {"result": "approved"}, "decided_at": "2026-12-26T10:00:00+05:30"}),
    201,
)

evaluation = expect(call("POST", f"/decisions/{decision['id']}/evaluations", token), 201)

print(f"\nDecision: {decision['external_id']}")
print(f"OUTCOME:  {evaluation['outcome']}")
for result in evaluation["results"]:
    print(f"  - {result['policy_name']}: {result['status']} (actual {result['actual']})")