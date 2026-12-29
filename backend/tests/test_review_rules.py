import pytest

from app.services.review_rules import refusal_reason, review_outcome

ORIGINAL = {"result": "approved"}


def test_most_serious_outcome_is_chosen():
    assert review_outcome(["approval_required", "violation", "passed"]) == "violation"
    assert review_outcome(["approval_required", "indeterminate"]) == "indeterminate"


def test_a_later_pass_does_not_remove_the_need_for_review():
    assert review_outcome(["approval_required", "no_policies"]) == "approval_required"


def test_nothing_to_review():
    assert review_outcome([]) is None
    assert review_outcome(["passed", "no_policies"]) is None


@pytest.mark.parametrize(
    "outcome, action, own, new_output, allowed",
    [
        ("approval_required", "approve", False, None, True),
        ("approval_required", "approve", True, None, False),
        (None, "approve", False, None, False),
        ("violation", "approve", False, None, False),
        ("violation", "reject", False, None, True),
        ("approval_required", "override", False, {"result": "rejected"}, True),
        ("approval_required", "override", False, ORIGINAL, False),
    ],
)
def test_review_rules(outcome, action, own, new_output, allowed):
    reason = refusal_reason(outcome, action, own, ORIGINAL, new_output)

    assert (reason is None) is allowed