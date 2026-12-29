"""Human-review rules: no database and no web code, so they are easy to test."""

from collections.abc import Iterable
from typing import Any

# Outcomes that need a human, from most to least serious.
NEEDS_REVIEW = ("violation", "indeterminate", "approval_required")


def review_outcome(outcomes: Iterable[str]) -> str | None:
    """The most serious outcome that needs a human, or None.

    Pass every outcome ever saved for a decision. Switching a policy off and
    evaluating again then cannot remove the decision from review.
    """
    found = set(outcomes)
    return next((outcome for outcome in NEEDS_REVIEW if outcome in found), None)


def refusal_reason(
    outcome: str | None,
    action: str,
    is_own_decision: bool,
    original_output: dict[str, Any],
    new_output: dict[str, Any] | None,
) -> str | None:
    """Explain why a review is not allowed, or return None if it is."""
    if is_own_decision:
        return "You cannot review a decision you recorded"
    if outcome is None:
        return "This decision is not waiting for review"
    if outcome == "violation" and action == "approve":
        return "A policy violation cannot be approved; reject or override it"
    if action == "override" and new_output == original_output:
        return "An override must change the output"
    return None