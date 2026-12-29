from app.models.operations import database, seed_operations
from app.utils.config import database_path


def seed_demo(path):
    seed_operations(path)
    # Only seed the initial demo once, including across concurrent seed commands.
    with database(path, True) as db:
        if not db.execute("SELECT 1 FROM orders LIMIT 1").fetchone():
            from app.services.dispatch import assign, clock, event
            from app.models.store import read_city
            from app.services.routing import Router

            now = clock(db)
            db.execute(
                """INSERT INTO orders(id,customer,kind,pickup,stops,planned,created)
                VALUES (1042,'customer','Delivery','2-2','["6-0"]','["6-0"]',?)""",
                (now,),
            )
            event(db, 1042, now, "Placed")
            assign(db, Router(read_city(db)), now)


if __name__ == "__main__":
    path = database_path()
    seed_demo(path)
    print(f"City ready at {path}")
