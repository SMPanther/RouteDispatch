import pytest

from app.models.store import load_city, seed_city
from app.services.simulation import DEMO_TRIP, Simulation


@pytest.fixture
def city_db(tmp_path):
    db = tmp_path / "city.sqlite3"
    seed_city(db)
    return db


@pytest.fixture
def sim(city_db):
    return Simulation(load_city(city_db), DEMO_TRIP)
