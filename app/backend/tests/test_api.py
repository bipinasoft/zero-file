"""End-to-end API test on SQLite. Needs the packages in requirements.txt.
Run: cd backend && pytest -q
"""
import os

import pytest

os.environ["DATABASE_URL"] = "sqlite:///./test_zerofile.db"
os.environ["OTP_DEV_MODE"] = "true"
os.environ["ANTHROPIC_API_KEY"] = ""

fastapi = pytest.importorskip("fastapi")
pytest.importorskip("sqlalchemy")
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    if os.path.exists("test_zerofile.db"):
        os.remove("test_zerofile.db")
    with TestClient(app) as c:
        yield c
    os.remove("test_zerofile.db")


def login(client, phone, name=None):
    r = client.post("/api/auth/otp/request", json={"phone": phone})
    assert r.status_code == 200
    r = client.post("/api/auth/otp/verify", json={"phone": phone, "code": r.json()["dev_code"], "name": name})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_full_customer_and_staff_flow(client):
    # Public nil check
    r = client.post("/api/nil-check", json={"salary_income": 350000, "tds_paid": 12000})
    assert r.json()["verdict"] == "should_file" and r.json()["refund_estimate"] == 12000

    cust = login(client, "9876543210", "Asha")
    assert client.post("/api/auth/consent", headers=cust, json={"purposes": ["tax_filing", "refund_tracking"]}).json()["needs_consent"] is False

    # Create filing → pay → share docs
    f = client.post("/api/filings", headers=cust, json={"inputs": {"salary_income": 350000, "tds_paid": 12000}}).json()
    assert f["status"] == "draft" and f["price_inr"] == 99 and f["triage"] == "green"
    pay = client.post("/api/payments/order", headers=cust, json={"filing_id": f["id"]}).json()
    client.post(f"/api/payments/{pay['id']}/dev-confirm", headers=cust)
    assert client.get(f"/api/filings/{f['id']}", headers=cust).json()["status"] == "docs_pending"
    client.post(f"/api/filings/{f['id']}/status", headers=cust, json={"status": "in_preparation"})

    # Preparer prepares (green → straight to approval)
    prep = login(client, "9000000002")
    q = client.get("/api/staff/queue", headers=prep).json()
    assert q[0]["customer_phone"] == "98XXXXXX10"
    r = client.post(f"/api/staff/filings/{f['id']}/status", headers=prep, json={"status": "awaiting_approval"})
    assert r.status_code == 200

    # Customer approves, staff files with acknowledgement number
    client.post(f"/api/filings/{f['id']}/status", headers=cust, json={"status": "ready_to_file"})
    r = client.post(f"/api/staff/filings/{f['id']}/status", headers=prep, json={"status": "filed"})
    assert r.status_code == 400  # needs ack number
    r = client.post(f"/api/staff/filings/{f['id']}/status", headers=prep, json={"status": "filed", "acknowledgement_no": "123456789012345"})
    assert r.json()["status"] == "filed"
    events = client.get(f"/api/filings/{f['id']}", headers=cust).json()["events"]
    assert [e["to_status"] for e in events][-1] == "filed"

    # Customers cannot use staff API
    assert client.get("/api/staff/queue", headers=cust).status_code == 403


def test_amber_case_needs_ca(client):
    cust = login(client, "9876500000")
    f = client.post("/api/filings", headers=cust, json={"inputs": {"salary_income": 900000, "deductions_80c": 150000}}).json()
    assert f["triage"] == "amber" and f["price_inr"] == 499
    pay = client.post("/api/payments/order", headers=cust, json={"filing_id": f["id"]}).json()
    client.post(f"/api/payments/{pay['id']}/dev-confirm", headers=cust)
    client.post(f"/api/filings/{f['id']}/status", headers=cust, json={"status": "in_preparation"})
    prep = login(client, "9000000002")
    assert client.post(f"/api/staff/filings/{f['id']}/status", headers=prep, json={"status": "awaiting_approval"}).status_code == 400
    client.post(f"/api/staff/filings/{f['id']}/status", headers=prep, json={"status": "ca_review"})
    assert client.post(f"/api/staff/filings/{f['id']}/status", headers=prep, json={"status": "awaiting_approval"}).status_code == 403
    ca = login(client, "9000000001")
    assert client.post(f"/api/staff/filings/{f['id']}/status", headers=ca, json={"status": "awaiting_approval"}).status_code == 200


def test_agent_chat_and_confirm(client):
    r = client.post("/api/agent/chat", json={"message": "6 lakh salary, TDS 18000"}).json()
    assert "₹18,000" in r["reply"] and r["engine"] == "offline"
    cust = login(client, "9876511111")
    r = client.post("/api/agent/chat", headers=cust, json={"message": "start my filing"}).json()
    assert r["pending_actions"]
    out = client.post("/api/agent/confirm", headers=cust, json={"action": r["pending_actions"][0]}).json()
    assert out["status"] == "draft"
    assert len(client.get("/api/filings", headers=cust).json()) == 1
