import base64
import datetime
import hashlib
import hmac
import json
import os
import tempfile
import time
import unittest
import uuid
from unittest import mock

os.environ.update(DEMO="1", DB_PATH=os.path.join(tempfile.mkdtemp(), "t.db"), COMMISSION_PERCENT="10", AUTO_RELEASE="0")

import app as vamo
import payments

H = {"X-App": "vamo"}
TODAY = datetime.date.today().isoformat()
PHOTO = "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff test").decode()


def post(client, path, data=None):
    return client.post("/api/" + path, headers=H, json=data or {})


def person(role):
    client, email = vamo.app.test_client(), f"{uuid.uuid4().hex}@x.pt"
    r = post(client, "register", {"role": role, "name": role, "email": email, "phone": "1", "city": "Porto",
                                  "password": "long-password-1", "vehicle": "Van", "plate": "AA"})
    assert r.status_code == 200, r.json
    client.email = email
    return client


def sql(statement, *args):
    with vamo.app.app_context():
        vamo.run(statement, *args)


def booking(**changes):
    return {"pickup": "Rua A 1, Porto", "dropoff": "Rua B 2, Braga", "details": "Sofa", "date": TODAY,
            "time": "10:00", "van_size": "medium", "helpers": "0", "price": 50} | changes


class Flow(unittest.TestCase):
    def setUp(self):
        sql("DELETE FROM hits")
        self.customer, self.driver, self.admin = person("customer"), person("driver"), person("customer")
        sql("UPDATE users SET role='admin' WHERE email=?", self.admin.email)

    def approve(self):
        for d in self.admin.get("/api/drivers").json:
            post(self.admin, f"drivers/{d['id']}/approve")

    def job(self, client, job_id):
        return next(j for j in client.get("/api/jobs").json if j["id"] == job_id)

    def test_full_trip(self):
        c, d = self.customer, self.driver
        jid = post(c, "jobs", booking(photos=[PHOTO])).json["id"]
        self.assertEqual(d.get("/api/jobs").json, [])                           # not approved yet
        self.assertEqual(post(d, f"jobs/{jid}/offer", {"price": 60}).status_code, 403)
        self.approve()
        self.assertEqual(self.job(d, jid)["pickup"], "Porto")                   # street hidden
        post(d, f"jobs/{jid}/offer", {"price": 70})
        offer = self.job(c, jid)["offers"][0]
        post(c, f"offers/{offer['id']}/counter", {"price": 60})
        self.assertEqual(post(c, f"offers/{offer['id']}/accept", {"amount_cents": 6000}).status_code, 409)
        self.assertEqual(post(d, f"offers/{offer['id']}/accept", {"amount_cents": 6000}).status_code, 200)
        self.assertEqual(post(c, f"jobs/{jid}/confirm").status_code, 409)       # too early
        self.assertEqual(post(c, f"jobs/{jid}/pay").status_code, 200)
        self.assertEqual(post(d, f"jobs/{jid}/start").status_code, 400)         # needs proof
        self.assertNotIn("pin", self.job(d, jid))
        self.assertEqual(post(d, f"jobs/{jid}/start", {"pin": self.job(c, jid)["pin"]}).status_code, 200)
        self.assertEqual(post(d, f"jobs/{jid}/delivered", {"photo": PHOTO}).status_code, 200)
        self.assertEqual(post(d, f"jobs/{jid}/confirm").status_code, 403)       # driver cannot release
        self.assertEqual(post(c, f"jobs/{jid}/confirm").status_code, 200)
        self.assertEqual(post(c, f"jobs/{jid}/confirm").status_code, 409)       # no double payout
        self.assertEqual(self.job(d, jid)["you_get_cents"], 5400)
        self.assertEqual(post(c, f"jobs/{jid}/rate", {"stars": 5}).status_code, 200)
        self.assertEqual(post(c, f"jobs/{jid}/rate", {"stars": 1}).status_code, 409)
        self.assertEqual(c.get("/api/me").status_code, 200)
        photo = self.job(c, jid)["photos"][0]["id"]
        self.assertEqual(c.get(f"/api/photos/{photo}").status_code, 200)
        self.assertEqual(vamo.app.test_client().get(f"/api/photos/{photo}").status_code, 401)
        self.assertEqual(self.admin.get("/api/stats").json["fees_cents"] >= 600, True)

    def test_helper_offers_release_and_dispute(self):
        c, d = self.customer, self.driver
        self.approve()
        jid = post(c, "jobs", booking(helpers="2")).json["id"]
        self.assertEqual(post(d, f"jobs/{jid}/offer", {"price": 80}).status_code, 400)
        post(d, f"jobs/{jid}/offer", {"price": 80, "with_helper": "on"})
        offer = self.job(c, jid)["offers"][0]["id"]
        self.assertEqual(post(c, f"offers/{offer}/remove").status_code, 200)    # decline
        self.assertEqual(self.job(c, jid)["offers"], [])
        post(d, f"jobs/{jid}/offer", {"price": 80, "with_helper": "on"})
        offer = self.job(c, jid)["offers"][0]["id"]
        post(c, f"offers/{offer}/accept", {"amount_cents": 8000})
        post(c, f"jobs/{jid}/pay")
        self.assertEqual(post(c, f"jobs/{jid}/dispute").status_code, 200)
        self.assertEqual(post(self.admin, f"jobs/{jid}/refund").status_code, 200)
        sql("UPDATE jobs SET status='delivered', delivered_at=? WHERE id=?", int(time.time()) - 49 * 3600, jid)
        with vamo.app.app_context():
            self.assertEqual(vamo.release_due(), 1)

    def test_visitor_support_and_blocks(self):
        guest = vamo.app.test_client()
        self.assertIsNone(guest.get("/api/me").json)
        self.assertEqual(post(guest, "tickets", {"contact": "a@b.pt", "message": "Hello"}).status_code, 200)
        self.assertEqual(guest.get("/api/tickets").status_code, 401)
        self.assertTrue(any(t["email"] == "a@b.pt" for t in self.admin.get("/api/tickets").json))
        for path in ("/app.py", "/vamo.db", "/schema.sql"):
            self.assertEqual(guest.get(path).status_code, 404)
        self.assertEqual(guest.post("/api/login", json={}).status_code, 403)
        self.assertEqual(post(self.customer, "jobs", booking(date="2020-01-01")).status_code, 400)
        self.assertEqual(guest.get("/api/health").json, {"ok": True})
        applicant = person("driver")
        uid = applicant.get("/api/me").json["id"]
        self.assertEqual(post(self.admin, f"drivers/{uid}/reject").status_code, 200)

    def test_free_map_search_and_distance(self):
        guest = vamo.app.test_client()
        found = [{"id": "osm:41.150000,-8.610000", "text": "Porto"}]
        sql("DELETE FROM geocache")
        with mock.patch.object(vamo.maps, "osm_search", return_value=found) as search:
            self.assertEqual(guest.get("/api/places?q=Porto").json, found)
            self.assertEqual(guest.get("/api/places?q=porto").json, found)      # from the cache
            self.assertEqual(search.call_count, 1)
        result = guest.get("/api/preview?a=osm:41.15,-8.61&b=osm:41.55,-8.42").json
        self.assertTrue(45000 < result["distance_m"] < 50000)

    def test_webhook_signature_and_push_hosts(self):
        with mock.patch.object(payments, "WEBHOOK_SECRET", "whsec_test"):
            body, stamp = json.dumps({"type": "x"}).encode(), str(int(time.time()))
            good = hmac.new(b"whsec_test", stamp.encode() + b"." + body, hashlib.sha256).hexdigest()
            self.assertTrue(payments.valid_signature(body, f"t={stamp},v1={good}"))
            self.assertFalse(payments.valid_signature(body, f"t={stamp},v1=bad"))
        self.assertTrue(vamo.push.allowed("https://web.push.apple.com/abc"))
        self.assertFalse(vamo.push.allowed("https://evil.example/fcm.googleapis.com"))


if __name__ == "__main__":
    unittest.main()
