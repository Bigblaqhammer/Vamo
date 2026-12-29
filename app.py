"""Vamô: connects people moving things with van owners in Portugal."""
import base64
import datetime
import json
import os
import re
import secrets
import threading
import time

import click
import requests
from flask import Flask, abort, g, jsonify, request, send_from_directory, session
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash, generate_password_hash

import db
import maps
import payments
import push

HERE = os.path.dirname(os.path.abspath(__file__))
DEMO = os.getenv("DEMO") == "1"                      # fake payments, for testing only
BASE_URL = os.getenv("BASE_URL", "http://localhost:5000").rstrip("/")
COMMISSION = float(os.getenv("COMMISSION_PERCENT", "0"))  # change later to start charging
PUBLIC = {"app.js", "style.css", "sw.js", "manifest.json", "icon-192.png", "icon-512.png"}
RELEASE_HOURS = 48
AUTO_RELEASE = os.getenv("AUTO_RELEASE", "1") == "1"
SIZES = ("small", "medium", "large")

app = Flask(__name__, static_folder=None)
if os.getenv("TRUST_PROXY") == "1":                  # set on a host, so visitor addresses are correct
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
secret = os.getenv("SECRET_KEY")
if not secret and not DEMO:
    raise SystemExit("Set SECRET_KEY, or run: python run_demo.py")
if DEMO and payments.KEY.startswith("sk_live"):
    raise SystemExit("DEMO mode cannot run with a live payment key.")
app.config.update(SECRET_KEY=secret or "demo-only", SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=not DEMO, MAX_CONTENT_LENGTH=4 * 1024 * 1024)
db.setup()


def conn():
    if "db" not in g:
        g.db = db.connect()
    return g.db


@app.teardown_appcontext
def close_db(_):
    if "db" in g:
        db.close(g.pop("db"))


def run(sql, *args):
    return db.execute(conn(), sql, args)


def one(sql, *args):
    return run(sql, *args).fetchone()


def every(sql, *args):
    return run(sql, *args).fetchall()


def insert(sql, *args):
    return run(sql + " RETURNING id", *args).fetchall()[0]["id"]


def fail(message, code=400):
    abort(app.response_class(json.dumps({"error": message}), code, mimetype="application/json"))


def body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        fail("Send JSON")
    return data


def text(data, key, limit=200, required=True):
    value = str(data.get(key) or "").strip()[:limit]
    if required and not value:
        fail(f"Fill in: {key}")
    return value


def cents(data):
    try:
        value = round(float(data.get("price")) * 100)
    except (TypeError, ValueError, OverflowError):
        fail("Enter a price")
    if not 500 <= value <= 500000:
        fail("Price must be between 5 and 5000 euros")
    return value


def current():
    return one("SELECT * FROM users WHERE id=?", session.get("uid") or 0)


def me(*roles):
    user = current()
    if not user:
        fail("Please sign in", 401)
    if roles and user["role"] not in roles:
        fail("Not allowed", 403)
    return user


def photo_bytes(value):
    """Accept a small JPEG sent by the app."""
    try:
        head, data = str(value).split(",", 1)
        raw = base64.b64decode(data, validate=True)
    except ValueError:
        fail("Photo could not be read")
    if head != "data:image/jpeg;base64" or not raw.startswith(b"\xff\xd8\xff") or len(raw) > 900_000:
        fail("Photo could not be read")
    return raw


def save_photo(job_id, user_id, kind, raw):
    run("INSERT INTO photos(job_id,user_id,kind,data) VALUES(?,?,?,?)", job_id, user_id, kind, raw)


def push_to(endpoints):
    for endpoint in endpoints:
        try:
            if not push.send(endpoint):
                with app.app_context():
                    run("DELETE FROM subscriptions WHERE endpoint=?", endpoint)
        except Exception:                             # a failed alert must never break a booking
            app.logger.warning("Push failed", exc_info=True)


def notify(*user_ids):
    if not push.PRIVATE or not user_ids:
        return
    marks = ",".join("?" * len(user_ids))
    found = [r["endpoint"] for r in every(f"SELECT endpoint FROM subscriptions WHERE user_id IN ({marks})", *user_ids)]
    if found:
        threading.Thread(target=push_to, args=(found,), daemon=True).start()


def rating(user_id):
    r = one("SELECT AVG(stars) AS avg, COUNT(*) AS n FROM ratings WHERE to_user=?", user_id)
    return {"avg": round(float(r["avg"]), 1) if r["n"] else None, "n": r["n"]}


def job_or_404(job_id):
    return one("SELECT * FROM jobs WHERE id=?", job_id) or fail("Job not found", 404)


def move(job_id, old, new):
    """Change status only if nobody else changed it first (stops double payouts)."""
    marks = ",".join("?" * len(old))
    if run(f"UPDATE jobs SET status=? WHERE id=? AND status IN ({marks})", new, job_id, *old).rowcount != 1:
        fail("This job has already changed. Refresh the page.", 409)


@app.before_request
def guard():
    # A custom header cannot be sent by another site's form, which blocks forged requests.
    if request.method == "POST" and request.path != "/api/stripe-webhook":
        if request.headers.get("X-App") != "vamo":
            fail("Bad request", 403)


@app.after_request
def headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.errorhandler(requests.RequestException)
def outside_service(error):
    app.logger.error("Outside service failed: %s", error)
    return jsonify(error="A payment or map service did not answer. Try again."), 502


@app.get("/")
def index():
    return send_from_directory(HERE, "index.html")


@app.get("/<name>")
def files(name):
    if name not in PUBLIC:          # never serve code, keys or the database
        abort(404)
    return send_from_directory(HERE, name)


@app.get("/api/health")
def health():
    one("SELECT 1 AS ok")
    return jsonify(ok=True)


@app.get("/api/config")
def config():
    demo_accounts = DEMO and bool(one("SELECT 1 AS x FROM users WHERE email='driver@demo.pt'"))
    google = bool(maps.KEY and os.getenv("GOOGLE_BROWSER_KEY"))
    return jsonify(mapsKey=os.getenv("GOOGLE_BROWSER_KEY", "") if google else "", search="google" if google else "osm",
                   demo=DEMO, demoAccounts=demo_accounts, pushKey=push.public_key(), commission=COMMISSION)


# ---------- accounts ----------
def limit(key, most=10, window=600):
    """Rate limit stored in the database, so it works across several servers."""
    now = time.time()
    run("DELETE FROM hits WHERE k=? AND ts<?", key, now - window)
    if one("SELECT COUNT(*) AS n FROM hits WHERE k=?", key)["n"] >= most:
        fail("Too many tries. Wait a few minutes.", 429)
    run("INSERT INTO hits(k,ts) VALUES(?,?)", key, now)


@app.post("/api/register")
def register():
    limit("reg:" + str(request.remote_addr), most=30 if DEMO else 10)
    d = body()
    role = d.get("role")
    if role not in ("customer", "driver"):
        fail("Pick customer or driver")
    password = str(d.get("password") or "")
    if len(password) < 10:
        fail("Password needs 10 or more characters")
    driver = role == "driver"
    email = text(d, "email", 120).lower()
    if "@" not in email:
        fail("Enter a valid email")
    try:
        uid = insert("INSERT INTO users(name,email,phone,pw_hash,role,city,vehicle,plate) VALUES(?,?,?,?,?,?,?,?)",
                     text(d, "name", 80), email, text(d, "phone", 30), generate_password_hash(password), role,
                     text(d, "city", 80, driver), text(d, "vehicle", 80, driver), text(d, "plate", 20, driver))
    except db.IntegrityError:
        fail("That email is already used")
    session.clear()
    session["uid"] = uid
    return jsonify(ok=True)


@app.post("/api/login")
def login():
    d = body()
    email = text(d, "email", 120).lower()
    limit(f"login:{request.remote_addr}:{email}")
    user = one("SELECT * FROM users WHERE email=?", email)
    if not user or not check_password_hash(user["pw_hash"], str(d.get("password") or "")):
        fail("Wrong email or password", 401)
    session.clear()
    session["uid"] = user["id"]
    return jsonify(ok=True)


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


@app.get("/api/me")
def whoami():
    u = current()
    if not u:
        return jsonify(None)
    return jsonify({k: u[k] for k in ("id", "name", "role", "approved")}
                   | {"payouts": bool(u["stripe_account"]), "rating": rating(u["id"])})


# ---------- maps ----------
def visitor(kind, most):
    u = current()
    limit(f"{kind}:{u['id'] if u else request.remote_addr}", most=most)     # protects your map bill


@app.get("/api/places")
def places():
    """Address search. Google suggests while typing. The free service only runs on a button press."""
    query = request.args.get("q", "").strip()[:120]
    if len(query) < 3:
        return jsonify([])
    if maps.KEY and os.getenv("GOOGLE_BROWSER_KEY"):
        visitor("places", 120)
        return jsonify(maps.suggest(query, request.args.get("s", "")[:36]))
    saved = one("SELECT result FROM geocache WHERE q=?", query.lower())
    if saved:
        return jsonify(json.loads(saved["result"]))
    visitor("places", 30)
    limit("osm-global", most=1, window=1)            # the public service allows 1 search per second
    found = maps.osm_search(query)
    run("INSERT INTO geocache(q,result) VALUES(?,?) ON CONFLICT(q) DO NOTHING", query.lower(), json.dumps(found))
    return jsonify(found)


def measure(a, b):
    """Return distance, seconds, Google line and map points for two chosen places."""
    pa, pb = maps.point(a), maps.point(b)
    if pa and pb:
        return maps.straight_line_m(pa, pb), None, None, [pa, pb]
    if maps.KEY and a and b and not a.startswith("osm:") and not b.startswith("osm:"):
        distance, seconds, line = maps.route(a, b)
        return distance, seconds, line, None
    return None, None, None, None


@app.get("/api/preview")
def preview():
    visitor("preview", 40)
    distance, seconds, line, points = measure(request.args.get("a", "")[:300], request.args.get("b", "")[:300])
    return jsonify(distance_m=distance, duration_s=seconds, polyline=line, points=points)


# ---------- jobs and price talks ----------
@app.post("/api/jobs")
def create_job():
    u = me("customer")
    limit(f"job:{u['id']}", most=20)
    d = body()
    try:
        day = datetime.date.fromisoformat(str(d.get("date")))
    except ValueError:
        fail("Pick a date")
    if day < datetime.date.today():
        fail("Date is in the past")
    when = str(d.get("time") or "")
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", when):
        fail("Pick a time")
    size = d.get("van_size")
    if size not in SIZES:
        fail("Pick a van size")
    helpers = str(d.get("helpers", "0"))
    if helpers not in ("0", "1", "2"):
        fail("Pick the number of helpers")
    a, b = text(d, "pickup_place", 300, False), text(d, "dropoff_place", 300, False)
    if maps.KEY and os.getenv("GOOGLE_BROWSER_KEY") and not (a and b):
        fail("Choose both addresses from the list")
    photos = d.get("photos") or []
    if not isinstance(photos, list) or len(photos) > 3:
        fail("Up to 3 photos")
    photos = [photo_bytes(p) for p in photos]
    values = (u["id"], text(d, "pickup"), text(d, "dropoff"), a, b, text(d, "details", 500), day.isoformat(),
              when, size, int(helpers), cents(d))
    distance, duration, line, _ = measure(a, b)
    job_id = insert("""INSERT INTO jobs(customer_id,pickup,dropoff,pickup_place,dropoff_place,details,move_date,
                       move_time,van_size,helpers,price_cents,distance_m,duration_s,polyline,pickup_pin,delivery_pin)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", *values, distance, duration, line,
                    f"{secrets.randbelow(10000):04d}", f"{secrets.randbelow(10000):04d}")
    for raw in photos:
        save_photo(job_id, u["id"], "item", raw)
    notify(*[r["id"] for r in every("SELECT id FROM users WHERE role='driver' AND approved=1 LIMIT 200")])
    return jsonify(ok=True, id=job_id)


@app.get("/api/jobs")
def list_jobs():
    u = me("customer", "driver", "admin")
    if u["role"] == "customer":
        rows = every("SELECT * FROM jobs WHERE customer_id=? ORDER BY id DESC LIMIT 50", u["id"])
    elif u["role"] == "admin":
        rows = every("""SELECT * FROM jobs WHERE status IN ('disputed','paid','started','delivered','releasing','refunding')
                      ORDER BY status!='disputed', id LIMIT 100""")
    elif u["approved"]:
        rows = every("""SELECT * FROM jobs WHERE (status='open' AND move_date>=?) OR driver_id=?
                      ORDER BY id DESC LIMIT 100""", datetime.date.today().isoformat(), u["id"])
    else:
        return jsonify([])
    result = []
    for j in rows:
        item = {k: j[k] for k in ("id", "pickup", "dropoff", "details", "move_date", "price_cents",
                                  "distance_m", "duration_s", "polyline", "status", "agreed_cents", "helpers", "van_size", "move_time")}
        mine = u["role"] == "driver" and j["driver_id"] == u["id"]
        if u["role"] == "driver" and not mine:
            # Before payment, drivers see the area only, not the door number.
            item["pickup"] = j["pickup"].split(",", 1)[-1].strip()
            item["dropoff"] = j["dropoff"].split(",", 1)[-1].strip()
            item["polyline"] = None
        if u["role"] != "admin":
            sql = """SELECT o.id,o.driver_id,o.amount_cents,o.last_by,x.name,x.vehicle FROM offers o
                     JOIN users x ON x.id=o.driver_id WHERE o.job_id=?"""
            args = [j["id"]]
            if u["role"] == "driver":
                sql += " AND o.driver_id=?"
                args.append(u["id"])
            item["offers"] = [dict(o) for o in every(sql, *args)] if j["status"] == "open" else []
            for o in item["offers"]:
                o["rating"] = rating(o.pop("driver_id"))
        if j["status"] in ("paid", "started", "delivered", "disputed"):
            other = j["driver_id"] if u["role"] == "customer" else j["customer_id"]
            if u["role"] == "customer" or mine:
                c = one("SELECT name,phone,plate FROM users WHERE id=?", other)
                item["contact"] = dict(c)
        if mine and j["agreed_cents"]:
            item["you_get_cents"] = j["agreed_cents"] - j["commission_cents"]
        elif u["role"] == "driver":
            item["agreed_cents"] = None
        involved = mine or u["id"] == j["customer_id"] or u["role"] == "admin"
        item["photos"] = [dict(p) for p in every("SELECT id,kind FROM photos WHERE job_id=?", j["id"])
                          if involved or p["kind"] == "item"]
        ends = [maps.point(j["pickup_place"]), maps.point(j["dropoff_place"])]
        item["points"] = ends if involved and all(ends) else None
        item["mine"] = mine
        if u["role"] == "customer":
            if j["status"] == "paid":
                item["pin"] = j["pickup_pin"]
            elif j["status"] == "started":
                item["pin"] = j["delivery_pin"]
        if u["role"] == "driver":
            item["customer_rating"] = rating(j["customer_id"])
        if AUTO_RELEASE and j["status"] == "delivered" and j["delivered_at"]:
            item["release_at"] = j["delivered_at"] + RELEASE_HOURS * 3600
        if j["status"] == "completed" and u["role"] != "admin" and involved:
            item["can_rate"] = not one("SELECT 1 FROM ratings WHERE job_id=? AND from_user=?", j["id"], u["id"])
        result.append(item)
    return jsonify(result)


@app.post("/api/jobs/<int:job_id>/offer")
def make_offer(job_id):
    """Driver offers or matches a price."""
    u = me("driver")
    if not u["approved"]:
        fail("Your account is waiting for approval", 403)
    d = body()
    amount = cents(d)
    job = job_or_404(job_id)
    if job["status"] != "open":
        fail("Job is no longer open", 409)
    if job["helpers"] and not d.get("with_helper"):
        fail("Confirm that you will bring a helper")
    run("""INSERT INTO offers(job_id,driver_id,amount_cents,last_by) VALUES(?,?,?,'driver')
           ON CONFLICT(job_id,driver_id) DO UPDATE SET amount_cents=excluded.amount_cents,last_by='driver'""",
        job_id, u["id"], amount)
    notify(job["customer_id"])
    return jsonify(ok=True)


@app.post("/api/offers/<int:offer_id>/<action>")
def answer_offer(offer_id, action):
    u = me("customer", "driver")
    offer = one("SELECT * FROM offers WHERE id=?", offer_id) or fail("Offer not found", 404)
    job = job_or_404(offer["job_id"])
    owner = job["customer_id"] if u["role"] == "customer" else offer["driver_id"]
    if owner != u["id"]:
        fail("Not allowed", 403)
    if job["status"] != "open":
        fail("Job is no longer open", 409)
    d = body()
    if action == "remove":                            # driver withdraws, or customer declines
        run("DELETE FROM offers WHERE id=?", offer_id)
        notify(offer["driver_id"] if u["role"] == "customer" else job["customer_id"])
        return jsonify(ok=True)
    if offer["last_by"] == u["role"]:
        fail("Wait for the other side to answer", 409)
    if action == "counter" and u["role"] == "customer":
        run("UPDATE offers SET amount_cents=?,last_by='customer' WHERE id=?", cents(d), offer_id)
    elif action == "accept":
        # The price sent by the screen must match, in case it changed a second ago.
        if d.get("amount_cents") != offer["amount_cents"]:
            fail("The price changed. Check it again.", 409)
        fee = round(offer["amount_cents"] * COMMISSION / 100)
        changed = run("""UPDATE jobs SET status='agreed',driver_id=?,agreed_cents=?,commission_cents=?
                         WHERE id=? AND status='open'""",
                      offer["driver_id"], offer["amount_cents"], fee, job["id"]).rowcount
        if changed != 1:
            fail("Job is no longer open", 409)
    else:
        fail("Unknown action", 404)
    notify(offer["driver_id"] if u["role"] == "customer" else job["customer_id"])
    return jsonify(ok=True)


# ---------- money ----------
def payout(job, from_status):
    driver = one("SELECT * FROM users WHERE id=?", job["driver_id"])
    move(job["id"], from_status, "releasing")
    try:
        if not DEMO:
            if not driver["stripe_account"]:
                fail("The driver has not set up payouts yet. Contact support.", 409)
            payments.release(job["id"], job["agreed_cents"] - job["commission_cents"],
                             driver["stripe_account"], job["charge_id"])
    except BaseException:
        run("UPDATE jobs SET status=? WHERE id=?", job["status"], job["id"])
        raise
    run("UPDATE jobs SET status='completed' WHERE id=?", job["id"])
    notify(job["driver_id"], job["customer_id"])


def give_back(job, from_status):
    move(job["id"], from_status, "refunding")
    try:
        if not DEMO:
            payments.refund(job["payment_intent"])
    except BaseException:
        run("UPDATE jobs SET status=? WHERE id=?", job["status"], job["id"])
        raise
    run("UPDATE jobs SET status='refunded' WHERE id=?", job["id"])


@app.post("/api/jobs/<int:job_id>/<action>")
def job_action(job_id, action):
    u = me()
    job = job_or_404(job_id)
    customer = u["id"] == job["customer_id"]
    driver = u["id"] == job["driver_id"]
    admin = u["role"] == "admin"
    if not (customer or driver or admin):
        fail("Not allowed", 403)
    if action == "pay" and customer:
        if job["status"] != "agreed":
            fail("Nothing to pay", 409)
        if DEMO:
            move(job_id, ["agreed"], "paid")
            notify(job["driver_id"])
            return jsonify(ok=True)
        account = one("SELECT stripe_account FROM users WHERE id=?", job["driver_id"])["stripe_account"]
        if not account:
            fail("The driver is still setting up payouts. Try later.", 409)
        return jsonify(url=payments.checkout(job_id, job["agreed_cents"], BASE_URL))
    if action in ("start", "delivered") and driver:
        before, after, pin_field, kind = (("paid", "started", "pickup_pin", "pickup") if action == "start"
                                          else ("started", "delivered", "delivery_pin", "delivery"))
        if job["status"] != before:
            fail("This job has already changed. Refresh the page.", 409)
        d = body()
        raw = photo_bytes(d["photo"]) if d.get("photo") else None
        if not raw:
            if not d.get("pin"):
                fail("Add the PIN or a photo")
            tries = run("UPDATE jobs SET pin_tries=pin_tries+1 WHERE id=? AND pin_tries<10", job_id).rowcount
            if not tries:
                fail("Too many wrong PINs. Use a photo.", 429)
            if not secrets.compare_digest(str(d["pin"]).encode(), str(job[pin_field]).encode()):
                fail("Wrong PIN")
        move(job_id, [before], after)
        if raw:
            save_photo(job_id, u["id"], kind, raw)
        run("UPDATE jobs SET pin_tries=0 WHERE id=?", job_id)
        if after == "delivered":
            run("UPDATE jobs SET delivered_at=? WHERE id=?", int(time.time()), job_id)
        notify(job["customer_id"])
    elif action == "confirm" and customer:
        if job["status"] != "delivered":
            fail("The driver has not marked it delivered", 409)
        payout(job, ["delivered"])
    elif action == "dispute" and (customer or driver):
        move(job_id, ["paid", "started", "delivered"], "disputed")
    elif action == "cancel" and customer:
        if job["status"] == "paid":
            give_back(job, ["paid"])
        else:
            move(job_id, ["open", "agreed"], "cancelled")
    elif action == "release" and admin:
        payout(job, ["disputed", "delivered"])
    elif action == "refund" and admin:
        give_back(job, ["disputed", "paid", "started"])
    elif action == "rate" and (customer or driver):
        if job["status"] != "completed":
            fail("Rate after the move is completed", 409)
        d = body()
        stars = str(d.get("stars"))
        if stars not in ("1", "2", "3", "4", "5"):
            fail("Pick 1 to 5 stars")
        try:
            run("INSERT INTO ratings(job_id,from_user,to_user,stars,comment) VALUES(?,?,?,?,?)", job_id, u["id"],
                job["driver_id"] if customer else job["customer_id"], int(stars), text(d, "comment", 300, False))
        except db.IntegrityError:
            fail("You already rated this move", 409)
    else:
        fail("Not allowed", 403)
    return jsonify(ok=True)


@app.get("/api/photos/<int:photo_id>")
def photo(photo_id):
    u = me()
    p = one("SELECT * FROM photos WHERE id=?", photo_id) or fail("Photo not found", 404)
    job = job_or_404(p["job_id"])
    involved = u["id"] in (job["customer_id"], job["driver_id"]) or u["role"] == "admin"
    open_to_drivers = p["kind"] == "item" and job["status"] == "open" and u["role"] == "driver" and u["approved"]
    if not (involved or open_to_drivers):
        fail("Not allowed", 403)
    return app.response_class(bytes(p["data"]), mimetype="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})


@app.post("/api/push")
def subscribe():
    u = me()
    d = body()
    endpoint = str(d.get("endpoint") or "")[:600]
    if d.get("off"):
        run("DELETE FROM subscriptions WHERE endpoint=? AND user_id=?", endpoint, u["id"])
    elif push.allowed(endpoint):
        run("""INSERT INTO subscriptions(endpoint,user_id) VALUES(?,?)
               ON CONFLICT(endpoint) DO UPDATE SET user_id=excluded.user_id""", endpoint, u["id"])
    else:
        fail("Notifications are not supported on this browser")
    return jsonify(ok=True)


def release_due():
    """Pay drivers for moves delivered 48 hours ago with no problem reported."""
    count = 0
    cutoff = int(time.time()) - RELEASE_HOURS * 3600
    for job in every("SELECT * FROM jobs WHERE status='delivered' AND delivered_at<=?", cutoff):
        try:
            payout(job, ["delivered"])
            count += 1
        except Exception:
            app.logger.warning("Automatic release failed for move %s", job["id"], exc_info=True)
    return count


def release_loop():
    while True:
        time.sleep(600)
        try:
            with app.app_context():
                release_due()
        except Exception:
            app.logger.warning("Release check failed", exc_info=True)


if AUTO_RELEASE:
    threading.Thread(target=release_loop, daemon=True).start()


@app.cli.command("release-due")
def release_due_command():
    print("Released", release_due())


@app.cli.command("make-push-keys")
def make_push_keys():
    print("VAPID_PRIVATE_KEY=" + push.new_private_key())


@app.post("/api/stripe-webhook")
def stripe_webhook():
    if not payments.valid_signature(request.get_data(), request.headers.get("Stripe-Signature", "")):
        abort(400)
    event = request.get_json()
    if event["type"] not in ("checkout.session.completed", "checkout.session.async_payment_succeeded"):
        return "", 200
    paid = event["data"]["object"]
    if paid.get("payment_status") != "paid":      # Multibanco confirms later
        return "", 200
    job = one("SELECT * FROM jobs WHERE id=?", paid["metadata"].get("job_id"))
    intent = paid["payment_intent"]
    if job and job["payment_intent"] == intent:   # Stripe can send an event twice
        return "", 200
    if job and job["status"] == "agreed" and paid["amount_total"] == job["agreed_cents"]:
        charge = payments.charge_of(intent)
        changed = run("""UPDATE jobs SET status='paid',payment_intent=?,charge_id=?
                         WHERE id=? AND status='agreed'""", intent, charge, job["id"]).rowcount
        if changed:
            notify(job["driver_id"], job["customer_id"])
            return "", 200
    payments.refund(intent)                       # paid twice or job cancelled
    return "", 200


@app.post("/api/payouts")
def payout_setup():
    u = me("driver")
    if DEMO:
        fail("Payout setup is off in demo mode")
    account = u["stripe_account"]
    if not account:
        account = payments.new_driver_account(u["email"])
        run("UPDATE users SET stripe_account=? WHERE id=?", account, u["id"])
    return jsonify(url=payments.onboarding_link(account, BASE_URL))


# ---------- support and admin ----------
@app.route("/api/tickets", methods=["GET", "POST"])
def tickets():
    if request.method == "POST":                      # visitors can ask for help without an account
        u = current()
        limit(f"ticket:{u['id'] if u else request.remote_addr}")
        d = body()
        number = str(d.get("job_id") or "").lstrip("#")
        run("INSERT INTO tickets(user_id,contact,job_id,message) VALUES(?,?,?,?)",
            u["id"] if u else None, None if u else text(d, "contact", 120),
            int(number) if number.isdigit() and len(number) < 10 else None, text(d, "message", 1000))
        return jsonify(ok=True)
    u = me()
    sql = """SELECT t.id,t.job_id,t.message,t.reply,COALESCE(x.name,'Visitor') AS name,
             COALESCE(x.email,t.contact) AS email FROM tickets t LEFT JOIN users x ON x.id=t.user_id"""
    if u["role"] == "admin":
        rows = every(sql + " ORDER BY CASE WHEN t.reply IS NULL THEN 0 ELSE 1 END, t.id DESC LIMIT 100")
    else:
        rows = every(sql + " WHERE t.user_id=? ORDER BY t.id DESC LIMIT 50", u["id"])
    return jsonify([dict(r) for r in rows])


@app.post("/api/tickets/<int:ticket_id>/reply")
def reply(ticket_id):
    me("admin")
    run("UPDATE tickets SET reply=? WHERE id=?", text(body(), "reply", 1000), ticket_id)
    return jsonify(ok=True)


@app.get("/api/stats")
def stats():
    me("admin")
    count = lambda sql: one(sql)["n"]
    return jsonify(
        customers=count("SELECT COUNT(*) AS n FROM users WHERE role='customer'"),
        drivers=count("SELECT COUNT(*) AS n FROM users WHERE role='driver' AND approved=1"),
        waiting=count("SELECT COUNT(*) AS n FROM users WHERE role='driver' AND approved=0"),
        open=count("SELECT COUNT(*) AS n FROM jobs WHERE status='open'"),
        disputed=count("SELECT COUNT(*) AS n FROM jobs WHERE status='disputed'"),
        completed=count("SELECT COUNT(*) AS n FROM jobs WHERE status='completed'"),
        held_cents=count("SELECT COALESCE(SUM(agreed_cents),0) AS n FROM jobs WHERE status IN ('paid','started','delivered','disputed')"),
        fees_cents=count("SELECT COALESCE(SUM(commission_cents),0) AS n FROM jobs WHERE status='completed'"))


@app.get("/api/drivers")
def drivers():
    me("admin")
    rows = every("SELECT id,name,email,phone,city,vehicle,plate FROM users WHERE role='driver' AND approved=0 ORDER BY id")
    return jsonify([dict(r) for r in rows])


@app.post("/api/drivers/<int:uid>/approve")
def approve(uid):
    me("admin")
    run("UPDATE users SET approved=1 WHERE id=? AND role='driver'", uid)
    notify(uid)
    return jsonify(ok=True)


@app.post("/api/drivers/<int:uid>/reject")
def reject(uid):
    me("admin")
    run("DELETE FROM subscriptions WHERE user_id=?", uid)
    run("UPDATE tickets SET user_id=NULL, contact='removed applicant' WHERE user_id=?", uid)
    run("DELETE FROM users WHERE id=? AND role='driver' AND approved=0", uid)
    return jsonify(ok=True)


@app.cli.command("make-admin")
@click.argument("email")
def make_admin(email):
    """Turn an existing account into an admin."""
    n = run("UPDATE users SET role='admin' WHERE email=?", email.lower()).rowcount
    print("Done" if n else "No account with that email")


if __name__ == "__main__":
    app.run(debug=False)
