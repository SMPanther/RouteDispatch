import logging
import sqlite3
import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from app.models.store import load_city, seed_city
from app.services.simulation import DEMO_TRIP, Simulation
from app.ui.window import Window
from app.utils.config import database_path


def main():
    app = QApplication(sys.argv)
    try:
        path = database_path()
        seed_city(path)
        sim = Simulation(load_city(path), DEMO_TRIP)
    except (ValueError, sqlite3.Error) as exc:
        logging.exception("Failed to open the starter city")
        QMessageBox.critical(None, "RouteDispatch", f"{exc}\nCheck your .env and run python seed.py.")
        return 1
    window = Window(sim)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
