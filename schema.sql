CREATE TABLE IF NOT EXISTS users(
  id {ID}, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, phone TEXT NOT NULL,
  pw_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('customer','driver','admin')),
  city TEXT, vehicle TEXT, plate TEXT, approved INTEGER NOT NULL DEFAULT 0, stripe_account TEXT);
CREATE TABLE IF NOT EXISTS jobs(
  id {ID}, customer_id INTEGER NOT NULL REFERENCES users(id),
  pickup TEXT NOT NULL, dropoff TEXT NOT NULL, pickup_place TEXT, dropoff_place TEXT,
  details TEXT NOT NULL, move_date TEXT NOT NULL, move_time TEXT NOT NULL, van_size TEXT NOT NULL,
  helpers INTEGER NOT NULL DEFAULT 0, price_cents INTEGER NOT NULL,
  distance_m INTEGER, duration_s INTEGER, polyline TEXT,
  status TEXT NOT NULL DEFAULT 'open', driver_id INTEGER REFERENCES users(id),
  agreed_cents INTEGER, commission_cents INTEGER, payment_intent TEXT, charge_id TEXT,
  pickup_pin TEXT, delivery_pin TEXT, pin_tries INTEGER NOT NULL DEFAULT 0, delivered_at BIGINT,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS offers(
  id {ID}, job_id INTEGER NOT NULL REFERENCES jobs(id), driver_id INTEGER NOT NULL REFERENCES users(id),
  amount_cents INTEGER NOT NULL, last_by TEXT NOT NULL, UNIQUE(job_id, driver_id));
CREATE TABLE IF NOT EXISTS tickets(
  id {ID}, user_id INTEGER REFERENCES users(id), contact TEXT, job_id INTEGER,
  message TEXT NOT NULL, reply TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS photos(
  id {ID}, job_id INTEGER NOT NULL REFERENCES jobs(id), user_id INTEGER NOT NULL, kind TEXT NOT NULL, data {BLOB} NOT NULL);
CREATE TABLE IF NOT EXISTS ratings(
  job_id INTEGER NOT NULL, from_user INTEGER NOT NULL, to_user INTEGER NOT NULL,
  stars INTEGER NOT NULL CHECK(stars BETWEEN 1 AND 5), comment TEXT, PRIMARY KEY(job_id, from_user));
CREATE TABLE IF NOT EXISTS subscriptions(endpoint TEXT PRIMARY KEY, user_id INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS hits(k TEXT NOT NULL, ts DOUBLE PRECISION NOT NULL);
CREATE TABLE IF NOT EXISTS geocache(q TEXT PRIMARY KEY, result TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS jobs_status ON jobs(status, move_date);
CREATE INDEX IF NOT EXISTS jobs_customer ON jobs(customer_id);
CREATE INDEX IF NOT EXISTS jobs_driver ON jobs(driver_id);
CREATE INDEX IF NOT EXISTS photos_job ON photos(job_id);
CREATE INDEX IF NOT EXISTS ratings_to ON ratings(to_user);
CREATE INDEX IF NOT EXISTS hits_key ON hits(k, ts)
