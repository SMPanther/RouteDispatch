from concurrent.futures import ThreadPoolExecutor
import pytest
from app import create_app
from app.models.operations import database
from app.services.dispatch import Dispatch
from seed import seed_demo


@pytest.fixture
def teams(tmp_path):
    path = tmp_path / "city.sqlite3"
    seed_demo(path)
    return (
        Dispatch.login(path, "admin", "DispatchDemo8!"),
        Dispatch.login(path, "customer", "CampusDemo8!"),
    )


def test_seed_existing_trip_is_idempotent(teams):
    admin, _ = teams
    admin.advance(2)
    seed_demo(admin.path)
    assert len(admin.orders()) == 1
    assert admin.snapshot(1042)["minute"] == 2


def test_login_and_role_boundaries(teams):
    admin, user = teams
    with pytest.raises(ValueError):
        Dispatch.login(admin.path, "admin", "wrong")
    with pytest.raises(PermissionError):
        user.advance()
    with pytest.raises(PermissionError):
        user.save_vehicle("A", "Van")
    new = admin.place("1-1", ["6-0"])
    assert all(o["id"] != new for o in user.orders())
    with pytest.raises(ValueError):
        user.snapshot(new)


def test_delivery_reports_and_utilization(teams):
    admin, _ = teams
    before = admin.snapshot(1042)
    assert (before["driver"], before["pickup_eta"], before["eta"]) == ("D-03", 4, 10)
    admin.advance(4)
    assert admin.snapshot(1042)["status"] == "picked_up"
    admin.advance(6)
    assert admin.snapshot(1042)["status"] == "delivered"
    admin.advance(10)
    report = admin.reports()
    assert report["trips"][0]["minutes"] == 10
    assert report["total_km"] == 10
    assert report["fleet"][0]["utilization"] == 50


def test_live_traffic_replans_and_freezes_entered_edge(teams):
    admin, _ = teams
    first = admin.snapshot(1042)["pickup_path"]
    admin.traffic(first[0], first[1], 5)
    changed = admin.snapshot(1042)["pickup_path"]
    assert changed[1] != first[1]
    for r in admin.city().roads:
        if "0-4" in (r.from_id, r.to_id):
            admin.traffic(r.from_id, r.to_id, 2)
    admin.advance()
    state = admin.snapshot(1042)
    assert state["edge_left"] == 1
    admin.traffic("0-4", state["next_node"], 9)
    assert admin.snapshot(1042)["edge_left"] == 1
    admin.advance()
    assert admin.snapshot(1042)["position"] == tuple(
        map(int, state["next_node"].split("-"))
    )


def test_pending_retries_and_concurrent_reservations(teams):
    admin, user = teams
    with ThreadPoolExecutor(2) as pool:
        ids = list(pool.map(lambda _: user.place("6-4", ["6-0"]), range(2)))
    assert sorted(user.snapshot(i)["status"] for i in ids) == ["pending", "picked_up"]
    admin.advance(4)
    assert all(user.snapshot(i)["status"] != "pending" for i in ids)


def test_customer_multistop_trip(teams):
    admin, user = teams
    oid = user.place("6-4", ["6-0", "6-3"], kind="Ride")
    assert user.snapshot(oid)["planned"] == ["6-3", "6-0"]
    admin.advance(4)
    data = user.snapshot(oid)
    assert data["status"] == "delivered"
    assert data["km"] == 4
    assert [l["event"] for l in data["logs"]][-3:] == [
        "Reached 6-3",
        "Reached 6-0",
        "Delivered",
    ]


def test_off_shift_and_vehicle_management(teams):
    admin, _ = teams
    admin.save_vehicle("LHR-X", "Van")
    admin.save_driver("D-X", "1-1", "LHR-X", False)
    admin.advance(2)
    assert admin.reports()["fleet"][-1]["service_min"] == 0
    with pytest.raises(ValueError):
        admin.save_driver("D-03", "2-2", "LHR-X")


def test_bad_order_rolls_back(teams):
    admin, user = teams
    with pytest.raises(ValueError):
        user.place("bad", ["1-2"])
    assert len(admin.orders()) == 1


def test_http_role_checks(teams):
    admin, _ = teams
    client = create_app(admin.path).test_client()
    assert client.get("/api/orders").status_code == 401
    user = ("customer", "CampusDemo8!")
    assert client.post("/api/clock", json={}, auth=user).status_code == 403
    response = client.post(
        "/api/orders", json={"pickup": "6-4", "stops": ["6-1"]}, auth=user
    )
    assert response.status_code == 201
    assert response.json["status"] == "picked_up"
