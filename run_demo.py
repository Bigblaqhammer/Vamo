"""Start Vamô on your own computer with test accounts and fake payments.  Run: python run_demo.py"""
import datetime
import os

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["DEMO"] = "1"
os.environ["DB_PATH"] = os.path.join(HERE, "demo.db")
for name in ("DATABASE_URL", "STRIPE_SECRET_KEY", "SECRET_KEY"):   # never touch real data
    os.environ.pop(name, None)

from werkzeug.security import generate_password_hash

import app as vamo

PASSWORD = "demo-password-1"


def seed():
    with vamo.app.app_context():
        if vamo.one("SELECT 1 AS x FROM users WHERE email='customer@demo.pt'"):
            return
        ids = {}
        for role, name in (("customer", "Ana Costa"), ("driver", "João Mendes"), ("admin", "Admin")):
            ids[role] = vamo.insert(
                "INSERT INTO users(name,email,phone,pw_hash,role,city,vehicle,plate,approved) VALUES(?,?,?,?,?,?,?,?,?)",
                name, f"{role}@demo.pt", "+351 900 000 000", generate_password_hash(PASSWORD), role,
                "Porto", "Medium van, Renault Trafic", "AA-00-AA", 1)
        day = (datetime.date.today() + datetime.timedelta(days=2)).isoformat()
        vamo.run("""INSERT INTO jobs(customer_id,pickup,dropoff,pickup_place,dropoff_place,details,move_date,move_time,
                    van_size,helpers,price_cents,distance_m,pickup_pin,delivery_pin)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                 ids["customer"], "Rua de Cedofeita, Porto", "Praça da República, Braga",
                 "osm:41.151900,-8.620400", "osm:41.551800,-8.422900", "Sofa, a bed frame and 6 boxes",
                 day, "10:00", "medium", 1, 6500, 47800, "1234", "5678")


if __name__ == "__main__":
    seed()
    port = int(os.getenv("PORT", "5000"))
    print(f"\n  Vamô demo: http://localhost:{port}\n  Stop with Ctrl+C\n")
    vamo.app.run(host="127.0.0.1", port=port)
