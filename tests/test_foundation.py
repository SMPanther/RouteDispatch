import sqlite3
from contextlib import closing

import pytest

from app import create_app
from app.models.city import Road
from app.models.store import load_city, seed_city


def test_seed_can_run_twice_and_preserves_traffic(city_db):
    with closing(sqlite3.connect(city_db)) as db, db:
        db.execute("UPDATE edges SET traffic_multiplier=2 WHERE from_id='0-0' AND to_id='1-0'")
    seed_city(city_db)
    city = load_city(city_db)
    assert (len(city.nodes), len(city.roads)) == (35, 58)
    assert city.road_between("1-0", "0-0").travel_minutes == 2


def test_road_weight_units():
    assert Road("A", "B", 3, 60, 2).travel_minutes == 6


def test_starting_position_and_eta(sim):
    assert sim.position() == (0, 4)
    assert sim.status == "assigned"
    assert sim.snapshot()["pickup_eta_min"] == 4
    assert sim.snapshot()["delivery_eta_min"] == 10


def test_fractional_edge_progress(sim):
    sim.advance(0.5)
    assert sim.position() == (0.5, 4)


def test_arrival_at_pickup(sim):
    sim.advance(4)
    assert sim.status == "picked_up"
    assert sim.position() == (2, 2)
    assert sim.snapshot()["delivery_eta_min"] == 6


def test_completion_clamps_clock_and_position(sim):
    sim.advance(12)
    sim.advance()
    assert sim.status == "delivered"
    assert sim.minute == 10
    assert sim.position() == (6, 0)
    assert sim.snapshot()["delivery_eta_min"] == 0


def test_reject_backwards_step(sim):
    with pytest.raises(ValueError):
        sim.advance(-1)
    assert sim.minute == 0


def test_missing_database_returns_setup_error(tmp_path):
    client = create_app(tmp_path / "missing.sqlite3").test_client()
    assert client.get("/api/demo").status_code == 503


def test_api_reads_same_initial_state(city_db, sim):
    response = create_app(city_db).test_client().get("/api/demo")
    assert response.status_code == 200
    assert response.json["status"] == sim.status
    assert response.json["position_km"] == list(sim.position())
