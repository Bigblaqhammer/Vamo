"""One small database layer: SQLite on your computer, PostgreSQL when DATABASE_URL is set."""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
URL = os.getenv("DATABASE_URL", "")
PG = URL.startswith(("postgres://", "postgresql://"))
PATH = os.getenv("DB_PATH", os.path.join(HERE, "vamo.db"))

if PG:
    import psycopg
    from psycopg.rows import dict_row
    from psycopg_pool import ConnectionPool

    IntegrityError = psycopg.IntegrityError
    pool = ConnectionPool(URL, kwargs={"autocommit": True, "row_factory": dict_row},
                          min_size=1, max_size=int(os.getenv("DB_POOL", "10")), open=True)
else:
    IntegrityError = sqlite3.IntegrityError


def connect():
    if PG:
        return pool.getconn()
    conn = sqlite3.connect(PATH, timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def close(conn):
    if PG:
        pool.putconn(conn)
    else:
        conn.close()


def execute(conn, sql, args=()):
    # Queries are written with "?" and always pass values separately (no SQL injection).
    return conn.execute(sql.replace("?", "%s") if PG else sql, args)


def setup():
    """Create any missing tables."""
    with open(os.path.join(HERE, "schema.sql"), encoding="utf-8") as f:
        schema = f.read()
    schema = schema.replace("{ID}", "SERIAL PRIMARY KEY" if PG else "INTEGER PRIMARY KEY")
    schema = schema.replace("{BLOB}", "BYTEA" if PG else "BLOB")
    conn = connect()
    try:
        if PG:                                   # only one server creates tables at a time
            conn.execute("SELECT pg_advisory_lock(4815)")
        for statement in schema.split(";"):
            conn.execute(statement)
        if PG:
            conn.execute("SELECT pg_advisory_unlock(4815)")
    finally:
        close(conn)
