"""API integration tests (need `pip install -r requirements.txt`). Uses a temporary SQLite DB. NO real payment gateway is called."""
import os, hmac, hashlib, json, tempfile
_tmp = tempfile.mkdtemp()
os.environ.update(DATABASE_URL=f"sqlite:///{_tmp}/t.db", STORAGE_DIR=f"{_tmp}/s", RAZORPAY_WEBHOOK_SECRET="whsec_test", RAZORPAY_KEY_SECRET="k", RAZORPAY_KEY_ID="id", ENABLE_RAZORPAY="true", AI_PROVIDER="")
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.db import SessionLocal
from app.models import Payment, CreditTx, Wallet
from sqlalchemy import select, func

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c: yield c

def reg(c, email):
    r = c.post("/api/auth/register", json={"email": email, "password": "Passw0rd!x", "name": "T"}); assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}

def test_register_login_and_signup_credits(client):
    h = reg(client, "a@test.dev"); assert client.get("/api/credits", headers=h).json()["balance"] == 30
    assert client.post("/api/auth/login", json={"email": "a@test.dev", "password": "wrong"}).status_code == 401
    assert client.get("/api/users/me").status_code == 401

def test_studio_works_with_zero_credits_and_ai_not_configured(client):
    h = reg(client, "b@test.dev")
    d = client.post("/api/documents", headers=h, json={"kind": "docx", "title": "x", "content": "<p>hi</p>"}).json()
    for fmt in ("docx", "pdf", "txt"): assert client.get(f"/api/documents/{d['id']}/download?format={fmt}", headers=h).status_code == 200
    assert client.get("/api/credits", headers=h).json()["balance"] == 30       # untouched
    assert client.post("/api/assistant/chat", headers=h, json={"message": "hi"}).status_code == 503

def test_cannot_access_other_users_documents(client):
    h1, h2 = reg(client, "c1@test.dev"), reg(client, "c2@test.dev")
    d = client.post("/api/documents", headers=h1, json={"kind": "docx", "title": "private"}).json()
    assert client.get(f"/api/documents/{d['id']}", headers=h2).status_code == 404
    assert client.get(f"/api/documents/{d['id']}/download", headers=h2).status_code == 404

def test_no_endpoint_lets_user_set_balance(client):
    h = reg(client, "d@test.dev")
    assert client.patch("/api/admin/users/1", headers=h, json={"add_credits": 999}).status_code == 403

def test_duplicate_razorpay_webhook_credits_once(client):
    h = reg(client, "e@test.dev"); uid = client.get("/api/users/me", headers=h).json()["id"]
    with SessionLocal() as db:
        p = Payment(user_id=uid, plan_id="pack-100", provider="razorpay", amount_minor=9900, currency="INR", provider_order_id="order_X"); db.add(p); db.commit()
    body = json.dumps({"event": "payment.captured", "payload": {"payment": {"entity": {"id": "pay_1", "order_id": "order_X", "amount": 9900, "currency": "INR"}}}}).encode()
    sig = hmac.new(b"whsec_test", body, hashlib.sha256).hexdigest()
    hd = {"x-razorpay-signature": sig, "x-razorpay-event-id": "evt_1", "content-type": "application/json"}
    assert client.post("/api/payments/razorpay/webhook", content=body, headers=hd).status_code == 200
    assert client.post("/api/payments/razorpay/webhook", content=body, headers=hd).json().get("duplicate") is True
    assert client.get("/api/credits", headers=h).json()["balance"] == 130
    assert client.post("/api/payments/razorpay/webhook", content=body, headers={**hd, "x-razorpay-signature": "bad"}).status_code == 400

def test_wrong_amount_does_not_credit(client):
    h = reg(client, "f@test.dev"); uid = client.get("/api/users/me", headers=h).json()["id"]
    with SessionLocal() as db: db.add(Payment(user_id=uid, plan_id="pack-100", provider="razorpay", amount_minor=9900, currency="INR", provider_order_id="order_Y")); db.commit()
    body = json.dumps({"event": "payment.captured", "payload": {"payment": {"entity": {"id": "pay_2", "order_id": "order_Y", "amount": 100, "currency": "INR"}}}}).encode()
    hd = {"x-razorpay-signature": hmac.new(b"whsec_test", body, hashlib.sha256).hexdigest(), "x-razorpay-event-id": "evt_2"}
    client.post("/api/payments/razorpay/webhook", content=body, headers=hd)
    assert client.get("/api/credits", headers=h).json()["balance"] == 30

def test_pdf_tools_reject_garbage(client):
    h = reg(client, "g@test.dev")
    r = client.post("/api/pdf/process", headers=h, data={"op": "extract", "pages": "1"}, files=[("files", ("x.pdf", b"not a pdf", "application/pdf"))])
    assert r.status_code == 415
