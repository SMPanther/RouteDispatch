"""All clock advances, assignments and position updates are committed atomically."""

import json
from math import isfinite
from sqlite3 import IntegrityError
from werkzeug.security import check_password_hash

from app.models.operations import database
from app.models.store import read_city
from app.services.routing import Router


def records(db, sql, args=()):
    return [dict(row) for row in db.execute(sql, args)]


def clock(db):
    return db.execute("SELECT minute FROM clock WHERE id=1").fetchone()[0]


def event(db, oid, now, label):
    db.execute(
        "INSERT INTO delivery_logs(order_id,minute,event) VALUES (?,?,?)",
        (oid, now, label),
    )


def assign(db, router, now):
    pending = records(db, "SELECT * FROM orders WHERE status='pending' ORDER BY id")
    for order in pending:
        available = records(
            db,
            """SELECT * FROM drivers WHERE online=1 AND name NOT IN
            (SELECT driver FROM orders WHERE status IN ('assigned','picked_up'))""",
        )
        candidates = []
        for driver in available:
            leg = router.route(driver["node"], order["pickup"])
            if leg.reachable:
                candidates.append((leg.travel_minutes, driver["name"]))
        if candidates:
            _, name = min(candidates)
            db.execute(
                "UPDATE orders SET driver=?,status='assigned' WHERE id=?",
                (name, order["id"]),
            )
            event(db, order["id"], now, "Assigned " + name)
            settle(db, order["id"], now)


def settle(db, oid, now):
    """Apply all arrivals at the current intersection, including zero-length pickup."""
    row = db.execute(
        """SELECT o.*,d.node FROM orders o JOIN drivers d ON d.name=o.driver
                        WHERE o.id=?""",
        (oid,),
    ).fetchone()
    if row["next_node"] or row["status"] == "delivered":
        return
    stage = row["stage"]
    stops = json.loads(row["planned"])
    if stage == -1 and row["node"] == row["pickup"]:
        stage = 0
        db.execute("UPDATE orders SET status='picked_up',stage=0 WHERE id=?", (oid,))
        event(db, oid, now, "Picked up")
    if 0 <= stage < len(stops) and row["node"] == stops[stage]:
        stage += 1
        db.execute("UPDATE orders SET stage=? WHERE id=?", (stage, oid))
        event(db, oid, now, "Reached " + row["node"])
        if stage == len(stops):
            db.execute(
                "UPDATE orders SET status='delivered',completed=? WHERE id=?",
                (now, oid),
            )
            event(db, oid, now, "Delivered")


def move(db, router, oid, start, duration):
    remaining = duration
    while remaining > 1e-8:
        row = db.execute(
            """SELECT o.*, d.node FROM orders o JOIN drivers d ON o.driver=d.name
                             WHERE o.id=?""",
            (oid,),
        ).fetchone()
        if row["status"] == "delivered":
            return
        a = row["node"]
        b, left, total = row["next_node"], row["edge_left"], row["edge_total"]
        if b is None:
            goal = (
                row["pickup"]
                if row["stage"] < 0
                else json.loads(row["planned"])[row["stage"]]
            )
            leg = router.route(a, goal)
            if not leg.reachable:
                raise ValueError("The current route is disconnected.")
            b = leg.node_ids[1]
            total = left = router.city.road_between(a, b).travel_minutes
        used = min(remaining, left)
        distance = router.city.road_between(a, b).distance_km * used / total
        remaining -= used
        left -= used
        reached = left <= 1e-8
        db.execute(
            "UPDATE drivers SET node=?,busy_min=busy_min+?,km=km+? WHERE name=?",
            (b if reached else a, used, distance, row["driver"]),
        )
        db.execute(
            "UPDATE orders SET next_node=?,edge_left=?,edge_total=?,km=km+? WHERE id=?",
            (
                None if reached else b,
                0 if reached else left,
                0 if reached else total,
                distance,
                oid,
            ),
        )
        if reached:
            settle(db, oid, start + duration - remaining)


class Dispatch:
    def __init__(self, path, user, role):
        self.path, self.user, self.role = path, user, role

    @classmethod
    def login(cls, path, user, password):
        with database(path) as db:
            entry = db.execute("SELECT * FROM users WHERE name=?", (user,)).fetchone()
            if not entry or not check_password_hash(entry["password_hash"], password):
                raise ValueError("Username or password is incorrect.")
            return cls(path, user, entry["role"])

    def admin(self):
        if self.role != "admin":
            raise PermissionError("Administrator access required.")

    def city(self):
        with database(self.path) as db:
            return read_city(db)

    def orders(self):
        with database(self.path) as db:
            where, args = (
                ("", ()) if self.role == "admin" else ("WHERE customer=?", (self.user,))
            )
            return records(
                db, "SELECT * FROM orders " + where + " ORDER BY id DESC", args
            )

    def place(self, pickup, stops, kind="Delivery"):
        if (
            kind not in ("Delivery", "Ride")
            or not isinstance(stops, list)
            or not 1 <= len(stops) <= 10
        ):
            raise ValueError(
                "Choose Delivery or Ride and one to ten destination stops."
            )
        if (
            not all(isinstance(s, str) for s in [pickup, *stops])
            or pickup in stops
            or len(set(stops)) != len(stops)
        ):
            raise ValueError("Choose distinct pickup and destination intersections.")
        with database(self.path, True) as db:
            router = Router(read_city(db))
            planned, _ = router.through(pickup, stops, nearest=True)
            now = clock(db)
            oid = db.execute(
                """INSERT INTO orders(customer,kind,pickup,stops,planned,created)
                                VALUES (?,?,?,?,?,?)""",
                (self.user, kind, pickup, json.dumps(stops), json.dumps(planned), now),
            ).lastrowid
            event(db, oid, now, "Placed")
            assign(db, router, now)
            return oid

    def advance(self, minutes=1):
        self.admin()
        if (
            not isinstance(minutes, int)
            or isinstance(minutes, bool)
            or not 1 <= minutes <= 60
        ):
            raise ValueError("Choose 1 to 60 whole minutes.")
        with database(self.path, True) as db:
            router, now = Router(read_city(db)), clock(db)
            for _ in range(minutes):
                assign(db, router, now)
                for item in records(
                    db, "SELECT id FROM orders WHERE status IN ('assigned','picked_up')"
                ):
                    move(db, router, item["id"], now, 1)
                db.execute(
                    "UPDATE drivers SET service_min=service_min+1 WHERE online=1"
                )
                now += 1
                assign(db, router, now)
            db.execute("UPDATE clock SET minute=? WHERE id=1", (now,))

    def traffic(self, a, b, multiplier):
        self.admin()
        if (
            not isinstance(multiplier, (int, float))
            or not isfinite(multiplier)
            or not 1 <= multiplier <= 20
        ):
            raise ValueError("Traffic multiplier must be between 1 and 20.")
        with database(self.path, True) as db:
            cur = db.execute(
                """UPDATE edges SET traffic_multiplier=? WHERE
                (from_id=? AND to_id=?) OR (from_id=? AND to_id=?)""",
                (multiplier, a, b, b, a),
            )
            if not cur.rowcount:
                raise ValueError("Select a connected road.")

    def save_vehicle(self, plate, model):
        self.admin()
        if not plate.strip() or not model.strip():
            raise ValueError("Enter a plate and vehicle model.")
        with database(self.path, True) as db:
            db.execute(
                """INSERT INTO vehicles VALUES (?,?) ON CONFLICT(plate)
                          DO UPDATE SET model=excluded.model""",
                (plate.strip(), model.strip()),
            )

    def save_driver(self, name, node, plate, online=True):
        self.admin()
        if not name.strip():
            raise ValueError("Enter a driver ID.")
        name = name.strip()
        with database(self.path, True) as db:
            if db.execute(
                "SELECT 1 FROM orders WHERE driver=? AND status IN ('assigned','picked_up')",
                (name,),
            ).fetchone():
                raise ValueError("Finish this driver's current trip first.")
            try:
                db.execute(
                    """INSERT INTO drivers(name,node,plate,online,joined) VALUES (?,?,?,?,?)
                          ON CONFLICT(name) DO UPDATE SET node=excluded.node,plate=excluded.plate,
                          online=excluded.online""",
                    (name, node, plate, int(online), clock(db)),
                )
            except IntegrityError as exc:
                raise ValueError(
                    "Use a valid intersection and a registered vehicle assigned to no other driver."
                ) from exc
            assign(db, Router(read_city(db)), clock(db))

    def add_driver(self, node, name="", plate=None, online=True):
        """Assign IDs and an available vehicle inside the same write transaction."""
        self.admin()
        with database(self.path, True) as db:
            city = read_city(db)
            if node not in city.nodes:
                raise ValueError("Choose a starting intersection on the map.")
            drivers = {r[0] for r in db.execute("SELECT name FROM drivers")}
            name = name.strip()
            if not name:
                number = 1
                while f"D-{number:02d}" in drivers:
                    number += 1
                name = f"D-{number:02d}"
            if name in drivers:
                raise ValueError(
                    f"{name} already exists. Choose it under Manage to edit it, or leave the ID blank."
                )
            if plate is None:
                free = db.execute(
                    "SELECT plate FROM vehicles WHERE plate NOT IN (SELECT plate FROM drivers) ORDER BY plate LIMIT 1"
                ).fetchone()
                if free:
                    plate = free[0]
                else:
                    number = 1
                    while db.execute(
                        "SELECT 1 FROM vehicles WHERE plate=?", (f"SIM-{number:03d}",)
                    ).fetchone():
                        number += 1
                    plate = f"SIM-{number:03d}"
                    db.execute(
                        "INSERT INTO vehicles VALUES (?,?)", (plate, "Dispatch car")
                    )
            elif not db.execute(
                "SELECT 1 FROM vehicles WHERE plate=?", (plate,)
            ).fetchone():
                raise ValueError(
                    "Choose a registered vehicle or use automatic assignment."
                )
            if db.execute("SELECT 1 FROM drivers WHERE plate=?", (plate,)).fetchone():
                raise ValueError(
                    f"{plate} is already assigned. Choose automatic assignment."
                )
            now = clock(db)
            db.execute(
                "INSERT INTO drivers(name,node,plate,online,joined) VALUES (?,?,?,?,?)",
                (name, node, plate, int(online), now),
            )
            assign(db, Router(city), now)
            return name

    def reposition_driver(self, name, node):
        """Move the marker in simulated space. Mileage records only driven edges."""
        self.admin()
        with database(self.path, True) as db:
            city = read_city(db)
            if node not in city.nodes:
                raise ValueError("Drop the driver at a city intersection.")
            if not db.execute(
                "UPDATE drivers SET node=? WHERE name=?", (node, name)
            ).rowcount:
                raise ValueError("This driver is no longer in the fleet.")
            active = db.execute(
                "SELECT id FROM orders WHERE driver=? AND status IN ('assigned','picked_up')",
                (name,),
            ).fetchone()
            now = clock(db)
            if active:
                oid = active[0]
                db.execute(
                    "UPDATE orders SET next_node=NULL,edge_left=0,edge_total=0 WHERE id=?",
                    (oid,),
                )
                event(db, oid, now, "Repositioned to " + node)
                settle(db, oid, now)
            assign(db, Router(city), now)

    def map_drivers(self):
        self.admin()
        with database(self.path) as db:
            return records(
                db,
                """SELECT d.name,d.plate,d.online,o.id AS trip_id,
                    a.x_km + COALESCE((b.x_km-a.x_km)*(1-o.edge_left/o.edge_total),0) AS x,
                    a.y_km + COALESCE((b.y_km-a.y_km)*(1-o.edge_left/o.edge_total),0) AS y
                FROM drivers d JOIN nodes a ON a.id=d.node
                LEFT JOIN orders o ON o.driver=d.name AND o.status IN ('assigned','picked_up')
                LEFT JOIN nodes b ON b.id=o.next_node ORDER BY d.name""",
            )

    def fleet(self):
        self.admin()
        with database(self.path) as db:
            return records(db, "SELECT * FROM drivers ORDER BY name"), records(
                db, "SELECT * FROM vehicles ORDER BY plate"
            )

    def reports(self):
        self.admin()
        with database(self.path) as db:
            trips = records(
                db,
                """SELECT id,kind,driver,completed-created AS minutes,km
                                  FROM orders WHERE status='delivered' ORDER BY id""",
            )
            fleet = records(
                db,
                """SELECT name,km,busy_min,service_min,
                           COALESCE(100.0*busy_min/NULLIF(service_min,0),0) AS utilization
                           FROM drivers ORDER BY name""",
            )
            return dict(
                trips=trips,
                fleet=fleet,
                total_km=sum(d["km"] for d in fleet),
                minute=clock(db),
            )

    def snapshot(self, oid):
        with database(self.path) as db:
            row = db.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
            if not row or (self.role != "admin" and row["customer"] != self.user):
                raise ValueError("Order unavailable.")
            data = dict(row)
            city = read_city(db)
            router = Router(city)
            planned = json.loads(row["planned"])
            _, itinerary = router.through(row["pickup"], planned)
            _, input_order = router.through(row["pickup"], json.loads(row["stops"]))
            data.update(
                minute=clock(db),
                planned=planned,
                delivery_path=itinerary.node_ids,
                optimized_min=itinerary.travel_minutes,
                input_min=input_order.travel_minutes,
                comparison=router.compare(row["pickup"], planned),
                logs=records(
                    db,
                    "SELECT minute,event FROM delivery_logs WHERE order_id=? ORDER BY id",
                    (oid,),
                ),
            )
            data.update(
                pickup_path=[row["pickup"]], position=None, pickup_eta=None, eta=None
            )
            if not row["driver"]:
                return data
            # Historical trips end at their own destination, even if the driver has moved on.
            node = (
                planned[-1]
                if row["status"] == "delivered"
                else db.execute(
                    "SELECT node FROM drivers WHERE name=?", (row["driver"],)
                ).fetchone()[0]
            )
            a = city.nodes[node]
            position = (a.x_km, a.y_km)
            anchor = row["next_node"] or node
            prefix = [node, anchor] if anchor != node else [node]
            if row["next_node"]:
                b = city.nodes[anchor]
                t = 1 - row["edge_left"] / row["edge_total"]
                position = (
                    a.x_km + (b.x_km - a.x_km) * t,
                    a.y_km + (b.y_km - a.y_km) * t,
                )
            data["position"] = position
            if row["stage"] < 0:
                approach = router.route(anchor, row["pickup"])
                data["pickup_path"] = prefix + approach.node_ids[1:]
                data["pickup_eta"] = row["edge_left"] + approach.travel_minutes
                data["eta"] = data["pickup_eta"] + itinerary.travel_minutes
            elif row["status"] == "delivered":
                data.update(pickup_eta=0, eta=0)
            else:
                _, route = router.through(anchor, planned[row["stage"] :])
                data.update(
                    delivery_path=prefix + route.node_ids[1:],
                    pickup_eta=0,
                    eta=row["edge_left"] + route.travel_minutes,
                )
            return data
