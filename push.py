"""Web push without message content: the phone shows a general "you have an update" alert."""
import base64
import json
import os
import time
from urllib.parse import urlparse

import requests
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature

PRIVATE = os.getenv("VAPID_PRIVATE_KEY", "")
CONTACT = os.getenv("VAPID_CONTACT", "mailto:support@example.com")
# Only real push services, so nobody can make the server call other addresses.
HOSTS = ("fcm.googleapis.com", "updates.push.services.mozilla.com", ".push.apple.com", ".notify.windows.com")


def b64(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def allowed(endpoint):
    url = urlparse(endpoint)
    host = url.hostname or ""
    return url.scheme == "https" and any(host == h or (h.startswith(".") and host.endswith(h)) for h in HOSTS)


def _key():
    number = int.from_bytes(base64.urlsafe_b64decode(PRIVATE + "=="), "big")
    return ec.derive_private_key(number, ec.SECP256R1())


def public_key():
    if not PRIVATE:
        return ""
    return b64(_key().public_key().public_bytes(serialization.Encoding.X962,
                                                serialization.PublicFormat.UncompressedPoint))


def new_private_key():
    number = ec.generate_private_key(ec.SECP256R1()).private_numbers().private_value
    return b64(number.to_bytes(32, "big"))


def send(endpoint):
    """Send one empty push. Returns False when the phone no longer accepts it."""
    url = urlparse(endpoint)
    head = b64(json.dumps({"typ": "JWT", "alg": "ES256"}).encode())
    claims = b64(json.dumps({"aud": f"{url.scheme}://{url.netloc}", "exp": int(time.time()) + 43200,
                             "sub": CONTACT}).encode())
    r, s = decode_dss_signature(_key().sign(f"{head}.{claims}".encode(), ec.ECDSA(hashes.SHA256())))
    token = f"{head}.{claims}.{b64(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))}"
    res = requests.post(endpoint, timeout=8, allow_redirects=False,
                        headers={"Authorization": f"vapid t={token}, k={public_key()}", "TTL": "3600"})
    return res.status_code not in (404, 410)
