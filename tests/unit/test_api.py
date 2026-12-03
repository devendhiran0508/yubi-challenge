import pytest
from fastapi.testclient import TestClient

from auditor.api import create_app

LATE_CALL = {
    "call_id": "C1", "started_at": "2026-12-01T21:00:00+05:30",
    "customer": {"customer_id": "U1", "name": "A", "amount_due": "100",
                 "due_date": "2026-11-01"},
    "turns": [{"speaker": "agent", "text": "Hello"}],
}


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(str(tmp_path / "test.db")))


def test_audit_stores_violation_once(client):
    for _ in range(2):
        assert client.post("/audit", json=LATE_CALL).status_code == 200
    [row] = client.get("/violations").json()
    assert row["rule_id"] == "calling_hours"


def test_review_decision_survives_reaudit(client):
    client.post("/audit", json=LATE_CALL)
    row_id = client.get("/violations").json()[0]["id"]
    client.post(f"/violations/{row_id}/review", json={"decision": "rejected"})
    client.post("/audit", json=LATE_CALL)
    assert client.get("/violations").json()[0]["decision"] == "rejected"
    assert client.get("/violations", params={"pending": True}).json() == []


def test_bad_requests(client):
    assert client.post("/audit", json={"call_id": "x"}).status_code == 422
    assert client.post("/violations/99/review", json={"decision": "confirmed"}).status_code == 404
    assert client.post("/violations/1/review", json={"decision": "maybe"}).status_code == 422
