import sqlite3
from contextlib import closing

from app.models.city import City, Node, Road


def seed_city(path):
    """Create a starter city once. Preserve later changes to existing road weights."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("CREATE TABLE IF NOT EXISTS nodes (id TEXT PRIMARY KEY, x_km REAL NOT NULL, y_km REAL NOT NULL)")
        db.execute("""
            CREATE TABLE IF NOT EXISTS edges (
                from_id TEXT REFERENCES nodes(id) NOT NULL,
                to_id TEXT REFERENCES nodes(id) NOT NULL,
                distance_km REAL NOT NULL CHECK(distance_km > 0),
                speed_kmh REAL NOT NULL CHECK(speed_kmh > 0),
                traffic_multiplier REAL NOT NULL CHECK(traffic_multiplier >= 1),
                PRIMARY KEY (from_id, to_id))
        """)
        for y in range(5):
            for x in range(7):
                db.execute("INSERT OR IGNORE INTO nodes VALUES (?, ?, ?)", (f"{x}-{y}", x, y))
        for y in range(5):
            for x in range(7):
                for nx, ny in [(x + 1, y), (x, y + 1)]:
                    if nx < 7 and ny < 5:
                        db.execute("INSERT OR IGNORE INTO edges VALUES (?, ?, 1, 60, 1)",
                                   (f"{x}-{y}", f"{nx}-{ny}"))


def load_city(path):
    if not path.is_file():
        raise ValueError("City database missing. Run python seed.py first.")
    with closing(sqlite3.connect(path)) as db:
        return read_city(db)


def read_city(db):
    nodes = [Node(*row) for row in db.execute("SELECT id, x_km, y_km FROM nodes ORDER BY id")]
    roads = [Road(*row) for row in db.execute("""
        SELECT from_id, to_id, distance_km, speed_kmh, traffic_multiplier
        FROM edges ORDER BY from_id, to_id
    """)]
    return City({n.id: n for n in nodes}, roads)
