# Vamô

Van moves across Portugal: customers post a job and a price, van owners accept or counter,
payment is held until delivery is confirmed. English and European Portuguese.

## 1. Test it (fake money)
Needs Python 3.10 or newer.

| System | Commands |
|---|---|
| Windows (PowerShell) | `py -m pip install -r requirements.txt` then `py run_demo.py` |
| macOS, Linux, Raspberry Pi | `python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt && python run_demo.py` |
| GitHub Codespaces (works from a phone) | `pip install -r requirements.txt && python run_demo.py`, then open port 5000 from the Ports tab |

Open http://localhost:5000. Demo logins (buttons on the home page), password `demo-password-1`:
`customer@demo.pt`, `driver@demo.pt`, `admin@demo.pt`.

Automated tests: `python -m unittest -v`

### Full test route
1. Customer: post a move.
2. Sign out. Driver: send an offer.
3. Sign out. Customer: counter or accept, then pay (demo) and note the pickup PIN.
4. Driver: My trips, enter the PIN, Start trip.
5. Customer: note the delivery PIN. Driver: enter it, Mark delivered.
6. Customer: confirm, then rate. Admin: check Overview, Drivers, Support.

Tip: use a normal window for the customer and a private window for the driver.

## 2. Launch (example: Render)
1. Create a PostgreSQL database. The free one expires after 30 days, so use paid for real customers.
2. New Web Service from this repository.
   Build: `pip install -r requirements.txt`  Start: `gunicorn -w 2 --threads 4 app:app`
   Health check path: `/api/health`
3. Add the settings in `env.example`, plus `PYTHON_VERSION=3.13.5`. Never set `DEMO` on a live server.
   Make `SECRET_KEY` with `python -c "import secrets; print(secrets.token_hex(32))"`.
4. Register on your live site, then in the server shell: `flask --app app make-admin you@example.com`
5. Stripe (test keys first): turn on Connect and the payment methods you want. Add a webhook to
   `https://your-address/api/stripe-webhook` for `checkout.session.completed` and
   `checkout.session.async_payment_succeeded`.
6. Google Maps: enable Places API (New), Routes API and Maps JavaScript API. Use two restricted keys and set
   daily limits. Without keys the app uses public OpenStreetMap servers, which are only fit for testing.
7. Notifications: `flask --app app make-push-keys`, save the result as `VAPID_PRIVATE_KEY`.
8. Do one real small payment, release and refund before inviting customers.

`gunicorn` does not run on Windows. Use `run_demo.py` there.

## Before real customers
- Licences for carrying goods, terms, refunds, privacy notice, DAC7 tax reporting: ask a lawyer and accountant.
- Add email checks, password reset and email or SMS alerts. Keep `AUTO_RELEASE=0` until alerts exist.
- Check the name "Vamô" is free to use (trademark and web address).
- Back up the database and add error monitoring.

## Growing
Use PostgreSQL, then add more web servers (logins and rate limits already work across servers).
Later: move photos to file storage, send alerts from a background worker, add page-by-page job lists by distance,
and load test.
