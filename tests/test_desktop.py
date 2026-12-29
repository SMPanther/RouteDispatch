import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from app.services.dispatch import Dispatch
from app.ui.window import Window
from app.ui.booking import Login, Booking
from app.ui.tools import RouteDetails, Traffic, Fleet, Reports
from seed import seed_demo
import pytest


@pytest.fixture
def desktop(tmp_path):
    app = QApplication.instance() or QApplication([])
    path = tmp_path / "app.sqlite3"
    seed_demo(path)
    login = Login(path)
    login.authenticate("admin", "DispatchDemo8!")
    window = Window(login.session)
    window.show()
    app.processEvents()
    yield window
    window.close()


def test_guided_trip(desktop):
    w = desktop
    assert w.headline.text() == "10 min to arrival"
    assert w.pickup.text() == "Campus Gate"
    w.run.click()
    assert w.timer.isActive()
    w.run.click()
    for _ in range(4):
        w.step.click()
    assert w.state.text() == "On the way to drop-off"
    for _ in range(6):
        w.step.click()
    assert w.state.text() == "Trip complete" and w.headline.text() == "10 min total"
    assert Reports(w.service).trips.rowCount() == 1
    assert RouteDetails(w.order).comparison.rowCount() == 2
    w.set_overlay("astar")
    assert w.map.overlays


def test_booking_named_stops_and_validation(desktop):
    form = Booking(desktop.service, desktop.city)
    assert all(
        form.pickup.itemText(i) != form.pickup.itemData(i)
        for i in range(form.pickup.count())
    )
    form.dropoff.setCurrentIndex(form.dropoff.findData("2-2"))
    form.submit()
    assert form.order_id is None and not form.error.isHidden()
    form.dropoff.setCurrentIndex(form.dropoff.findData("6-0"))
    form.pickup.setCurrentIndex(form.pickup.findData("6-4"))
    form.add_stop()
    form.stops[0].setCurrentIndex(form.stops[0].findData("6-3"))
    form.submit()
    desktop.refresh(form.order_id)
    assert desktop.order["planned"] == ["6-3", "6-0"]


def test_manage_traffic_and_fleet(desktop):
    dlg = Traffic(desktop.service, desktop.city)
    edge = (dlg.start.currentData(), dlg.end.currentData())
    dlg.factor.setValue(3)
    dlg.save()
    assert desktop.service.city().road_between(*edge).traffic_multiplier == 3
    fleet = Fleet(desktop.service, desktop.city)
    fleet.plate.setText("NEW-123")
    fleet.model.setText("Van")
    fleet.save_vehicle()
    fleet = Fleet(desktop.service, desktop.city)
    fleet.name.setText("D-99")
    fleet.vehicle.setCurrentText("NEW-123")
    fleet.save_driver()
    assert any(driver["name"] == "D-99" for driver in desktop.service.fleet()[0])


def test_customer_desktop_controls(desktop):
    service = Dispatch.login(desktop.service.path, "customer", "CampusDemo8!")
    w = Window(service)
    assert not hasattr(w, "manage") and w.step.isHidden()
    assert w.observer.isActive()
    w.close()


def test_offline_interactive_map_export(tmp_path):
    from app.ui.export_map import export_map

    path = tmp_path / "city.db"
    seed_demo(path)
    session = Dispatch.login(path, "admin", "DispatchDemo8!")
    out = tmp_path / "map.html"
    export_map(session.city(), session.snapshot(1042), out)
    text = out.read_text(encoding="utf8")
    assert "Plotly.newPlot" in text and "Order 1042" in text
    assert '<script src="https' not in text
