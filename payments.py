"""Stripe Connect over its REST API: collect on the platform, pay the driver later."""
import hashlib
import hmac
import os
import time
import requests

KEY = os.getenv("STRIPE_SECRET_KEY", "")
WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "")


def _call(method, path, data=None, idem=None):
    headers = {"Idempotency-Key": idem} if idem else {}
    r = requests.request(method, "https://api.stripe.com/v1/" + path, auth=(KEY, ""),
                         data=data, headers=headers, timeout=20)
    r.raise_for_status()
    return r.json()


def checkout(job_id, cents, base_url):
    """Hosted payment page. Stripe shows the methods you switch on in its dashboard."""
    return _call("POST", "checkout/sessions", {
        "mode": "payment",
        "line_items[0][quantity]": 1,
        "line_items[0][price_data][currency]": "eur",
        "line_items[0][price_data][unit_amount]": cents,
        "line_items[0][price_data][product_data][name]": f"Van move #{job_id}",
        "metadata[job_id]": job_id,
        "payment_intent_data[transfer_group]": f"job_{job_id}",
        "success_url": base_url + "/?paid=1",
        "cancel_url": base_url + "/",
    })["url"]


def charge_of(payment_intent):
    return _call("GET", f"payment_intents/{payment_intent}")["latest_charge"]


def release(job_id, cents, account, charge_id):
    _call("POST", "transfers", {"amount": cents, "currency": "eur", "destination": account,
                                "source_transaction": charge_id, "transfer_group": f"job_{job_id}"},
          idem=f"release-{job_id}")


def refund(payment_intent):
    _call("POST", "refunds", {"payment_intent": payment_intent}, idem=f"refund-{payment_intent}")


def new_driver_account(email):
    return _call("POST", "accounts", {"type": "express", "country": "PT", "email": email,
                                      "capabilities[transfers][requested]": "true"})["id"]


def onboarding_link(account, base_url):
    return _call("POST", "account_links", {"account": account, "type": "account_onboarding",
                                           "refresh_url": base_url + "/", "return_url": base_url + "/"})["url"]


def valid_signature(payload, header, tolerance=300):
    """Check the Stripe-Signature header so nobody can fake a payment."""
    if not WEBHOOK_SECRET or not header:
        return False
    parts = [p.split("=", 1) for p in header.split(",") if "=" in p]
    stamp = next((v for k, v in parts if k == "t"), "")
    if not stamp.isdigit() or abs(time.time() - int(stamp)) > tolerance:
        return False
    expected = hmac.new(WEBHOOK_SECRET.encode(), stamp.encode() + b"." + payload, hashlib.sha256).hexdigest()
    return any(k == "v1" and hmac.compare_digest(v, expected) for k, v in parts)
