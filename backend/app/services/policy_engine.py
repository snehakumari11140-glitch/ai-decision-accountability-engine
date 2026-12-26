"""Pure rule-checking logic: no database and no web code, and no eval()."""

import operator
from typing import Any

OPERATORS = {
    "eq": operator.eq,
    "ne": operator.ne,
    "gt": operator.gt,
    "gte": operator.ge,
    "lt": operator.lt,
    "lte": operator.le,
}


def value_kind(value: Any) -> str | None:
    if isinstance(value, bool):  # check first: Python treats True as the number 1
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "text"
    return None


def read_actual(policy: Any, decision: Any) -> Any:
    if policy.source == "confidence":
        return decision.confidence
    data = decision.input_data if policy.source == "input" else decision.output_data
    return data.get(policy.field_name)


def check_policy(policy: Any, decision: Any) -> dict[str, Any]:
    """Check one rule. 'indeterminate' means it could not be checked."""
    actual = read_actual(policy, decision)
    if value_kind(actual) is None or value_kind(actual) != value_kind(policy.value):
        status = "indeterminate"
    elif OPERATORS[policy.operator](actual, policy.value):
        status = "triggered"
    else:
        status = "not_triggered"

    # Copy the rule into the result, so history still makes sense later.
    return {
        "policy_id": str(policy.id),
        "policy_name": policy.name,
        "source": policy.source,
        "field_name": policy.field_name,
        "operator": policy.operator,
        "expected": policy.value,
        "actual": actual,
        "effect": policy.effect,
        "status": status,
    }


def overall_outcome(results: list[dict[str, Any]]) -> str:
    """Pick the most serious result."""
    if not results:
        return "no_policies"
    triggered = {r["effect"] for r in results if r["status"] == "triggered"}
    if "violation" in triggered:
        return "violation"
    if any(r["status"] == "indeterminate" for r in results):
        return "indeterminate"
    if "require_approval" in triggered:
        return "approval_required"
    return "passed"