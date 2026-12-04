"""BCMP-014 — Finance v1.1 refunds RUNTIME smoke (ADR-040 §21).

Drives a REAL uvicorn server against the dedicated scratch DB
(``edunova_014`` — migrated to head, identity rows provisioned below):

  * /openapi.json + /docs + /health + / -> 200
  * unauthenticated /finance/refunds -> 401
  * login (tenant claim) -> token
  * refund lifecycle over HTTP: contract 201 -> payment 201 -> refund
    201 -> idempotency replay 200 -> over-refund 400 -> cancel 409 ->
    full refund -> cancel 200 -> invoice status unchanged (RT-5)
  * auth probe: tenant-B token on tenant-A refund -> 403 (path probe)
  * body-reference parity: tenant-B create on tenant-A invoice -> 404

Exit 0 + "RUNTIME SMOKE PASS" only when every probe holds. The scratch
DB is dropped by the operator after the run (runbook).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from tests.api.business.test_groups_api import _provision_user

SCRATCH_URL = os.environ.get("DATABASE_URL")
if not SCRATCH_URL:
    raise SystemExit("DATABASE_URL is required (scratch database connection string)")
BASE = "http://127.0.0.1:8123"
EMAIL_A = "runtime-a@example.com"
EMAIL_B = "runtime-b@example.com"
PASSWORD = "password1"
TENANT_A = "school-bcmp014-a"
TENANT_B = "school-bcmp014-b"

REFUND_CODES = (
    "finance.contract_view",
    "finance.contract_create",
    "finance.contract_cancel",
    "finance.invoice_view",
    "finance.invoice_create",
    "finance.payment_view",
    "finance.payment_record",
    "finance.refund_view",
    "finance.refund_create",
)


def _die(msg: str) -> None:
    print(f"RUNTIME SMOKE FAIL: {msg}")
    sys.exit(1)


def _request(method: str, path: str, body=None, token: str | None = None):
    req = urllib.request.Request(f"{BASE}{path}", method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(req, data=data, timeout=15) as resp:
            raw = resp.read().decode()
            try:
                payload = json.loads(raw) if raw else None
            except json.JSONDecodeError:
                payload = raw
            return resp.status, payload
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = raw
        return e.code, payload


def _wait_health() -> None:
    for _ in range(60):
        try:
            status, _ = _request("GET", "/health")
            if status == 200:
                return
        except Exception:
            pass
        time.sleep(0.5)
    _die("server never became healthy")


def _provision_if_missing(engine, email: str, password: str, *, tenant_id: str, codes: tuple[str, ...]) -> None:
    """Idempotent user provisioning (re-runnable smoke)."""
    from sqlalchemy import text

    with engine.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM identity_users WHERE email = :e"),
            {"e": email},
        ).first()
        if exists is None:
            _provision_user(
                engine, email, password,
                tenant_id=tenant_id, permission_codes=codes,
            )


def main() -> None:
    engine = create_engine(SCRATCH_URL)
    # Scratch-DB hygiene: re-runnable (dedicated DB only). Finance rows
    # children-first; identity anchors ON CONFLICT DO NOTHING.
    with engine.begin() as conn:
        from sqlalchemy import text

        conn.execute(text("DELETE FROM refunds"))
        conn.execute(text("DELETE FROM payments"))
        conn.execute(text("DELETE FROM invoices"))
        conn.execute(text("DELETE FROM financial_contracts"))
    from scripts.smoke_finance_refunds_pg import _provision, _seed_enrollment

    with Session(engine) as session:
        _provision(session, TENANT_A)
        _provision(session, TENANT_B)
        _seed_enrollment(session, TENANT_A, "enr-bcmp014-1")
        _seed_enrollment(
            session, TENANT_A, "enr-bcmp014-2",
            student="stu-2", subject="subj-2",
        )
    _provision_if_missing(
        engine, EMAIL_A, PASSWORD,
        tenant_id=TENANT_A, codes=REFUND_CODES,
    )
    _provision_if_missing(
        engine, EMAIL_B, PASSWORD,
        tenant_id=TENANT_B, codes=REFUND_CODES,
    )
    engine.dispose()
    print("IDENTITY PROVISIONED")

    env = dict(os.environ)
    env["DATABASE_URL"] = SCRATCH_URL
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app",
         "--host", "127.0.0.1", "--port", "8123", "--log-level", "warning"],
        cwd=os.getcwd(),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        _wait_health()

        # ---- surface probes ------------------------------------------------
        for path in ("/openapi.json", "/docs", "/", "/health"):
            status, _ = _request("GET", path)
            if status != 200:
                _die(f"{path} must be 200, got {status}")
        print("SURFACE ok")

        # ---- unauthenticated gate -------------------------------------------
        status, _ = _request("POST", "/finance/refunds", {})
        if status != 401:
            _die(f"unauthenticated refund must be 401, got {status}")
        print("401 GATE ok")

        # ---- login + lifecycle ----------------------------------------------
        status, body = _request(
            "POST", "/api/v1/auth/login",
            {"email": EMAIL_A, "password": PASSWORD},
        )
        if status != 200:
            _die(f"login failed: {status} {body}")
        token = body["access_token"]

        status, body = _request(
            "POST", "/api/v1/tenants/switch",
            {"tenant_id": TENANT_A}, token=token,
        )
        if status != 200:
            _die(f"tenant switch failed: {status} {body}")
        token = body["access_token"]

        status, contract = _request(
            "POST", "/finance/contracts",
            {
                "enrollment_id": "enr-bcmp014-1",
                "currency": "DZD",
                "base_amount": "1000.00",
                "discount_amount": "100.00",
                "registration_fee": "50.00",
                "due_date": "2026-09-01",
            },
            token=token,
        )
        if status != 201:
            _die(f"contract create failed: {status} {contract}")
        invoice_id = contract["invoices"][0]["id"]
        contract_id = contract["id"]
        print("CONTRACT ok")

        status, _ = _request(
            "POST", f"/finance/invoices/{invoice_id}/payments",
            {"amount": "100.00", "method": "CASH"}, token=token,
        )
        if status != 201:
            _die(f"payment failed: {status}")
        status, _ = _request(
            "GET", f"/finance/invoices/{invoice_id}", token=token,
        )
        if status != 200:
            _die("invoice fetch failed")
        print("PAYMENT ok")

        payload = {
            "invoice_id": invoice_id,
            "amount": "40.00",
            "reason": "Enrollment cancelled (BCMP-014 runtime)",
            "idempotency_key": "rt-key-1",
            "return_method": "BANK_TRANSFER",
            "external_reference": "RT-REF-1",
        }
        status, refund = _request(
            "POST", "/finance/refunds", payload, token=token,
        )
        if status != 201:
            _die(f"refund create failed: {status} {refund}")
        refund_id = refund["id"]
        if refund["school_id"] != TENANT_A:
            _die("school_id mirror mismatch")
        if "version" in refund:
            _die("version must not be exposed")
        print("REFUND 201 ok")

        status, replay = _request(
            "POST", "/finance/refunds", payload, token=token,
        )
        if status != 200 or replay["id"] != refund_id:
            _die(f"idempotency replay must be 200 same record: {status}")
        print("REPLAY 200 ok")

        # remaining refundable = 60.00; 60.01 must be rejected
        status, _ = _request(
            "POST", "/finance/refunds",
            {
                "invoice_id": invoice_id,
                "amount": "60.01",
                "reason": "over",
                "idempotency_key": "rt-key-over",
            },
            token=token,
        )
        if status != 400:
            _die(f"over-refundable must be 400, got {status}")
        print("AMOUNT GUARD ok")

        # PARTIAL refund -> cancel stays 409 (RT-6 ordering)
        status, _ = _request(
            "POST", f"/finance/contracts/{contract_id}/cancel", token=token,
        )
        if status != 409:
            _die(f"partially refunded cancel must be 409, got {status}")
        print("CANCEL 409 ok")

        status, invoice = _request(
            "GET", f"/finance/invoices/{invoice_id}", token=token,
        )
        if status != 200 or invoice["status"] != "PARTIALLY_PAID":
            _die(f"invoice status must be unchanged (RT-5): {status} {invoice}")
        print("INVOICE UNCHANGED ok")

        # cover the remaining 60.00 -> cancel unlocked
        status, _ = _request(
            "POST", "/finance/refunds",
            {
                "invoice_id": invoice_id,
                "amount": "60.00",
                "reason": "remaining refund",
                "idempotency_key": "rt-key-2",
            },
            token=token,
        )
        if status != 201:
            _die(f"second refund failed: {status}")
        status, _ = _request(
            "POST", f"/finance/contracts/{contract_id}/cancel", token=token,
        )
        if status != 200:
            _die(f"fully refunded cancel must be 200, got {status}")
        print("CANCEL 200 ok")

        # ---- auth probes -----------------------------------------------------
        status, body = _request(
            "POST", "/api/v1/auth/login",
            {"email": EMAIL_B, "password": PASSWORD},
        )
        if status != 200:
            _die("login B failed")
        token_b = body["access_token"]
        status, body = _request(
            "POST", "/api/v1/tenants/switch",
            {"tenant_id": TENANT_B}, token=token_b,
        )
        if status != 200:
            _die("switch B failed")
        token_b = body["access_token"]

        status, _ = _request(
            "GET", f"/finance/refunds/{refund_id}", token=token_b,
        )
        if status != 403:
            _die(f"cross-tenant path read must be 403, got {status}")
        status, _ = _request(
            "POST", "/finance/refunds",
            {
                "invoice_id": invoice_id,
                "amount": "10.00",
                "reason": "foreign",
                "idempotency_key": "rt-key-b",
            },
            token=token_b,
        )
        if status != 404:
            _die(f"cross-tenant body create must be 404, got {status}")
        print("AUTH PROBES ok")

        print("=== RUNTIME SMOKE PASS ===")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    main()
