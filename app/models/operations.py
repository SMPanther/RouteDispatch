import sqlite3
from contextlib import contextmanager
from werkzeug.security import generate_password_hash

from app.models.store import seed_city

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
    name TEXT PRIMARY KEY, password_hash TEXT NOT NULL, role TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS vehicles(
    plate TEXT PRIMARY KEY, model TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS drivers(
    name TEXT PRIMARY KEY, node TEXT NOT NULL REFERENCES nodes(id),
    plate TEXT UNIQUE NOT NULL REFERENCES vehicles(plate), online INTEGER NOT NULL DEFAULT 1,
    joined REAL NOT NULL, service_min REAL NOT NULL DEFAULT 0, busy_min REAL NOT NULL DEFAULT 0,
    km REAL NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS clock(id INTEGER PRIMARY KEY CHECK(id=1), minute REAL NOT NULL);
CREATE TABLE IF NOT EXISTS orders(
    id INTEGER PRIMARY KEY, customer TEXT NOT NULL REFERENCES users(name), kind TEXT NOT NULL,
    pickup TEXT NOT NULL REFERENCES nodes(id), stops TEXT NOT NULL, planned TEXT NOT NULL,
    stage INTEGER NOT NULL DEFAULT -1, status TEXT NOT NULL DEFAULT 'pending',
    driver TEXT REFERENCES drivers(name), created REAL NOT NULL, completed REAL,
    next_node TEXT REFERENCES nodes(id), edge_left REAL NOT NULL DEFAULT 0,
    edge_total REAL NOT NULL DEFAULT 0, km REAL NOT NULL DEFAULT 0);
CREATE UNIQUE INDEX IF NOT EXISTS busy_driver ON orders(driver)
    WHERE status IN ('assigned','picked_up');
CREATE TABLE IF NOT EXISTS delivery_logs(
    id INTEGER PRIMARY KEY, order_id INTEGER REFERENCES orders(id), minute REAL, event TEXT);
"""


@contextmanager
def database(path, write=False):
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield db
        db.commit()
    finally:
        db.close()


def seed_operations(path):
    seed_city(path)
    with database(path, True) as db:
        for statement in SCHEMA.split(";"):
            if statement.strip():
                db.execute(statement)
        db.execute("INSERT OR IGNORE INTO clock VALUES (1,0)")
        for name, role, password in [
            ("admin", "admin", "DispatchDemo8!"),
            ("customer", "customer", "CampusDemo8!"),
        ]:
            if not db.execute("SELECT 1 FROM users WHERE name=?", (name,)).fetchone():
                db.execute(
                    "INSERT INTO users VALUES (?,?,?)",
                    (name, generate_password_hash(password), role),
                )
        for name, node, plate, model in [
            ("D-03", "0-4", "LHR-103", "City hatchback"),
            ("D-07", "6-4", "LHR-207", "Delivery van"),
        ]:
            db.execute("INSERT OR IGNORE INTO vehicles VALUES (?,?)", (plate, model))
            db.execute(
                "INSERT OR IGNORE INTO drivers(name,node,plate,joined) VALUES (?,?,?,0)",
                (name, node, plate),
            )
