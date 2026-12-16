from fastapi.testclient import TestClient

from routerbench.api import app
from routerbench.data import load_examples

client = TestClient(app)


def test_health_and_models():
    assert client.get("/health").json()["status"] == "ok"
    names = [m["name"] for m in client.get("/models").json()]
    assert names[0] == "rules-baseline" and "large-api" in names


def test_route_agreement_on_benchmark_text():
    text = load_examples()[0].text
    body = client.post("/route", json={"text": text, "policy": "agreement"}).json()
    assert body["output"]["email"] == "laura.chen@example.com"
    assert len(body["attempts"]) >= 2 and body["attempts"][-1]["accepted"]


def test_route_single_model_and_new_text():
    body = client.post("/route", json={"text": "Sam Lee, sam.lee@example.com, 2 footrests please.",
                                       "policy": "rules-baseline"}).json()
    assert body["answered_by"] == "rules-baseline" and body["output"]["quantity"] == 2


def test_unknown_policy_is_404():
    assert client.post("/route", json={"text": "hello there", "policy": "nope"}).status_code == 404


def test_benchmark_endpoint():
    assert "Routing policies" in client.post("/benchmark").json()["summary_markdown"]
