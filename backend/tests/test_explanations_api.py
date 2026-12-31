from types import SimpleNamespace

import pytest
from openai import OpenAIError

from app.api import explanations
from app.api.explanations import get_explainer
from app.main import app
from tests.test_auth import auth_header, register
from tests.test_decisions import record, setup_model
from tests.test_explainer import FakeClient, explanation


def url(decision):
    return f"/api/v1/decisions/{decision['id']}/explanations"


def setup_decision(client):
    admin, model = setup_model(client)
    decision = record(client, admin, model, input_data={"loan_amount": 1500000}).json()
    return admin, decision


@pytest.fixture
def use_fake(client):
    """Replace OpenAI for one test. The client fixture removes it afterwards."""

    def use(fake):
        app.dependency_overrides[get_explainer] = lambda: (fake, "test-model")
        return fake

    return use


class SequenceClient(FakeClient):
    """Gives a different answer on each call."""

    def __init__(self, *answers):
        super().__init__()
        self.answers, self.calls = list(answers), 0

    def parse(self, **kwargs):
        self.calls += 1
        return SimpleNamespace(output_parsed=self.answers.pop(0))


def test_explanation_is_saved_labelled_and_audited(client, use_fake):
    admin, decision = setup_decision(client)
    use_fake(FakeClient(explanation("loan_amount")))

    response = client.post(url(decision), headers=admin)
    stored = client.get(url(decision), headers=admin).json()
    audit = client.get("/api/v1/audit/verify", headers=admin).json()
    latest = client.get("/api/v1/audit/events", headers=admin).json()[0]

    assert response.status_code == 201
    assert response.json()["attempts"] == 1
    assert "not been independently verified" in response.json()["notice"]
    assert [item["id"] for item in stored] == [response.json()["id"]]
    assert latest["event_type"] == "explanation.generated"
    assert audit["valid"] is True, audit["problem"]


def test_invented_field_causes_one_retry(client, use_fake):
    admin, decision = setup_decision(client)
    fake = use_fake(SequenceClient(explanation("credit_score"), explanation("loan_amount")))

    response = client.post(url(decision), headers=admin)

    assert fake.calls == 2
    assert response.json()["attempts"] == 2
    assert response.json()["fields_not_in_input"] == []


def test_retries_stop_and_the_problem_stays_visible(client, use_fake):
    admin, decision = setup_decision(client)
    fake = use_fake(SequenceClient(explanation("credit_score"), explanation("credit_score")))

    response = client.post(url(decision), headers=admin)

    assert fake.calls == 2
    assert response.json()["fields_not_in_input"] == ["credit_score"]


def test_ai_failure_saves_nothing(client, use_fake):
    admin, decision = setup_decision(client)
    use_fake(FakeClient(error=OpenAIError("sensitive details")))

    response = client.post(url(decision), headers=admin)

    assert response.status_code == 502
    assert "sensitive" not in response.text
    assert client.get(url(decision), headers=admin).json() == []


def test_missing_configuration_returns_503(client, monkeypatch):
    admin, decision = setup_decision(client)
    empty = SimpleNamespace(openai_api_key=None, openai_model=None)
    monkeypatch.setattr(explanations, "get_settings", lambda: empty)

    assert client.post(url(decision), headers=admin).status_code == 503


def test_explanations_are_limited_per_decision(client, use_fake):
    admin, decision = setup_decision(client)
    use_fake(FakeClient(explanation("loan_amount")))

    codes = [client.post(url(decision), headers=admin).status_code for _ in range(4)]

    assert codes == [201, 201, 201, 409]


def test_login_and_organization_are_enforced(client, use_fake):
    _, decision = setup_decision(client)
    fake = use_fake(FakeClient(explanation("loan_amount")))
    register(client, organization_name="Other", organization_slug="other", email="boss@other.com")
    outsider = auth_header(client, email="boss@other.com")

    assert client.post(url(decision)).status_code == 401
    assert client.post(url(decision), headers=outsider).status_code == 404
    assert client.get(url(decision), headers=outsider).status_code == 404
    assert fake.sent is None  # nothing was sent to the AI