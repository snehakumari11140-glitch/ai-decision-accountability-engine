import json
from types import SimpleNamespace

import pytest
from openai import OpenAIError
from pydantic import ValidationError

from app.schemas.explanation import Explanation, Factor
from app.services.explainer import (
    ExplanationError,
    build_prompt,
    generate_explanation,
    make_client,
)

DECISION = SimpleNamespace(
    id="secret-id",
    recorded_by="secret-user",
    decision_type="loan_approval",
    input_data={"loan_amount": 1500000},
    output_data={"result": "approved"},
    reported_explanation=None,
)


def explanation(*fields):
    return Explanation(
        summary="A loan was approved.",
        factors=[Factor(field=name, relevance="Size of the loan") for name in fields],
        missing_information=["Applicant income"],
    )


class FakeClient:
    """Stands in for OpenAI, so tests are free, offline and repeatable."""

    def __init__(self, parsed=None, error=None):
        self.parsed, self.error, self.sent = parsed, error, None
        self.responses = self

    def parse(self, **kwargs):
        self.sent = kwargs
        if self.error:
            raise self.error
        return SimpleNamespace(output_parsed=self.parsed)


def test_returns_the_structured_explanation():
    client = FakeClient(explanation("loan_amount"))

    result = generate_explanation(client, "test-model", DECISION)

    assert result.explanation.summary == "A loan was approved."
    assert result.fields_not_in_input == []
    assert client.sent["store"] is False
    assert client.sent["text_format"] is Explanation


def test_invented_fields_are_flagged():
    client = FakeClient(explanation("loan_amount", "credit_score"))

    result = generate_explanation(client, "test-model", DECISION)

    assert result.fields_not_in_input == ["credit_score"]


def test_prompt_leaves_out_internal_ids():
    prompt = build_prompt(DECISION)

    assert "secret" not in prompt
    assert json.loads(prompt)["input_data"] == {"loan_amount": 1500000}


def test_service_failure_does_not_leak_details():
    client = FakeClient(error=OpenAIError("sensitive details"))

    with pytest.raises(ExplanationError) as caught:
        generate_explanation(client, "test-model", DECISION)

    assert "sensitive" not in str(caught.value)


def test_empty_answer_is_an_error():
    with pytest.raises(ExplanationError):
        generate_explanation(FakeClient(parsed=None), "test-model", DECISION)


def test_missing_configuration_is_reported():
    settings = SimpleNamespace(openai_api_key=None, openai_model=None)

    with pytest.raises(ExplanationError):
        make_client(settings)


def test_extra_keys_are_rejected():
    with pytest.raises(ValidationError):
        Explanation(summary="x", factors=[], missing_information=[], verdict="fair")