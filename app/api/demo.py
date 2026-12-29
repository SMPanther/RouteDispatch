"""Read-only fixture endpoint for development and Codespaces."""
import sqlite3

from flask import Blueprint, current_app

from app.models.store import load_city
from app.services.simulation import DEMO_TRIP, Simulation

demo = Blueprint("demo", __name__)


@demo.get("/api/demo")
def initial_snapshot():
    try:
        city = load_city(current_app.config["DATABASE"])
        return Simulation(city, DEMO_TRIP).snapshot()
    except (sqlite3.Error, ValueError):
        current_app.logger.exception("Could not load demo city")
        return {"error": "Demo city unavailable. Check configuration and run python seed.py."}, 503
