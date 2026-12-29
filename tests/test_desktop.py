import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QCoreApplication, QEvent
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
    window.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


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


def test_click_road_and_apply_traffic(desktop):
    from PySide6.QtCore import QTimer, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QPushButton

    view = desktop.map
    a, b = desktop.order["delivery_path"][:2]
    pos = view.mapFromScene((view.coord(a) + view.coord(b)) / 2)
    picked = []

    def choose():
        dlg = QApplication.activeModalWidget()
        if isinstance(dlg, Traffic):
            picked.extend([dlg.start.currentData(), dlg.end.currentData()])
            next(
                w for w in dlg.findChildren(QPushButton) if w.text() == "Heavy"
            ).click()
            dlg.save()

    QTimer.singleShot(20, choose)
    QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=pos)
    assert set(picked) == {a, b}
    assert desktop.service.city().road_between(a, b).traffic_multiplier == 3
    assert "3×" in desktop.hint.text()


def test_map_add_then_drag_new_driver(desktop):
    from PySide6.QtCore import QPoint, QTimer, Qt
    from PySide6.QtTest import QTest
    from app.ui.tools import AddDriver

    desktop.add_driver_button.click()
    view = desktop.map
    assert view.placing
    created = []

    def create():
        dlg = QApplication.activeModalWidget()
        if isinstance(dlg, AddDriver):
            dlg.save()
            created.append(dlg.driver_id)

    QTimer.singleShot(20, create)
    QTest.mouseClick(
        view.viewport(),
        Qt.MouseButton.LeftButton,
        pos=view.mapFromScene(view.coord("1-3")),
    )
    name = created[0]
    assert name in view.driver_items
    assert not view.placing
    start = view.mapFromScene(view.driver_items[name].pos())
    end = view.mapFromScene(view.coord("6-0")) + QPoint(-4, 3)
    QTest.mousePress(view.viewport(), Qt.MouseButton.LeftButton, pos=start)
    QTest.mouseMove(view.viewport(), end)
    QTest.mouseRelease(view.viewport(), Qt.MouseButton.LeftButton, pos=end)
    driver = next(d for d in desktop.service.fleet()[0] if d["name"] == name)
    assert driver["node"] == "6-0" and driver["km"] == 0


def test_map_drag_active_driver_replans_selected_route(desktop):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    view = desktop.map
    start = view.mapFromScene(view.car.pos())
    goal = view.mapFromScene(view.coord("2-2"))
    QTest.mousePress(view.viewport(), Qt.MouseButton.LeftButton, pos=start)
    QTest.mouseMove(view.viewport(), goal)
    QTest.mouseRelease(view.viewport(), Qt.MouseButton.LeftButton, pos=goal)
    assert desktop.order["status"] == "picked_up"
    assert desktop.order["eta"] == 6 and desktop.order["km"] == 0
    desktop.route_view.setCurrentIndex(2)
    assert "intersections checked" in desktop.route_info.text()
    for entry in desktop.order["comparison"]:
        assert entry["node_ids"][0] == "2-2" and entry["node_ids"][-1] == "6-0"
