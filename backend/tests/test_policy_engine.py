from types import SimpleNamespace

import pytest

from app.services.policy_engine import check_policy, overall_outcome


def policy(**changes):
    values = {
        "id": "p1",
        "name": "Large loans need approval",
        "source": "input",
        "field_name": "loan_amount",
        "operator": "gt",
        "value": 1000000,
        "effect": "require_approval",
    }
    return SimpleNamespace(**{**values, **changes})


def decision(loan_amount=1500000, confidence=0.9):
    return SimpleNamespace(
        input_data={"loan_amount": loan_amount},
        output_data={"result": "approved"},
        confidence=confidence,
    )


@pytest.mark.parametrize(
    "amount, expected",
    [
        (1500000, "triggered"),
        (1000000, "not_triggered"),
        ("1500000", "indeterminate"),
        (True, "indeterminate"),
        (None, "indeterminate"),
    ],
)
def test_rule_status(amount, expected):
    assert check_policy(policy(), decision(amount))["status"] == expected


def test_missing_field_is_not_silently_passed():
    result = check_policy(policy(field_name="salary"), decision())

    assert result["status"] == "indeterminate"


def test_output_and_confidence_rules():
    output_rule = policy(source="output", field_name="result", operator="eq", value="approved")
    confidence_rule = policy(source="confidence", field_name=None, operator="lt", value=0.6)

    assert check_policy(output_rule, decision())["status"] == "triggered"
    assert check_policy(confidence_rule, decision(confidence=0.4))["status"] == "triggered"
    assert check_policy(confidence_rule, decision(confidence=None))["status"] == "indeterminate"


def test_most_serious_outcome_wins():
    approval = {"status": "triggered", "effect": "require_approval"}
    violation = {"status": "triggered", "effect": "violation"}
    unknown = {"status": "indeterminate", "effect": "violation"}
    clear = {"status": "not_triggered", "effect": "violation"}

    assert overall_outcome([]) == "no_policies"
    assert overall_outcome([clear]) == "passed"
    assert overall_outcome([clear, approval]) == "approval_required"
    assert overall_outcome([approval, unknown]) == "indeterminate"
    assert overall_outcome([approval, unknown, violation]) == "violation"