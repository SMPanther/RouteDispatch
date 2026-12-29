"""Main screen: one trip, one live map and one primary playback action."""

import logging
import sqlite3
from PySide6.QtCore import QTimer
from PySide6.QtGui import QActionGroup
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from app.ui.booking import Booking
from app.ui.city_map import CityMap
from app.ui.names import place, status_text
from app.ui.style import STYLE
from app.ui.tools import Fleet, Reports, RouteDetails, Traffic
from app.ui.widgets import button, label, menu_button


class Window(QMainWindow):
    def __init__(self, service):
        super().__init__()
        self.service = service
        self.city = service.city()
        self.is_admin = service.role == "admin"
        self.order = None
        self.animate = False
        self.explored = None
        self.setWindowTitle("RouteDispatch")
        self.resize(1140, 680)
        self.setStyleSheet(STYLE)
        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(lambda: self.checked(self.advance))
        root = QWidget()
        self.setCentralWidget(root)
        page = QVBoxLayout(root)
        page.setContentsMargins(22, 18, 22, 18)
        page.setSpacing(15)
        header = QHBoxLayout()
        header.addWidget(label("RouteDispatch", "brand"))
        header.addStretch()
        if self.is_admin:
            self.manage = menu_button(
                "Manage",
                [
                    ("Road traffic", lambda: self.tool(Traffic)),
                    ("Drivers and vehicles", lambda: self.tool(Fleet)),
                    ("Trip reports", lambda: self.tool(Reports)),
                ],
            )
            header.addWidget(self.manage)
        header.addWidget(button("New trip", self.book))
        page.addLayout(header)
        main = QHBoxLayout()
        main.setSpacing(16)
        page.addLayout(main, 1)
        left = QFrame()
        left.setObjectName("card")
        column = QVBoxLayout(left)
        column.setContentsMargins(12, 12, 12, 12)
        map_header = QHBoxLayout()
        map_header.addWidget(label("City map", "heading"))
        map_header.addStretch()
        map_header.addWidget(self.map_options())
        column.addLayout(map_header)
        self.map = CityMap(self.city)
        column.addWidget(self.map, 1)
        column.addWidget(
            label(
                "Mint line · Driver to pickup       Gold line · Delivery route", "muted"
            )
        )
        main.addWidget(left, 2)
        card = QFrame()
        card.setObjectName("card")
        card.setMinimumWidth(290)
        card.setMaximumWidth(380)
        panel = QVBoxLayout(card)
        panel.setContentsMargins(20, 18, 20, 18)
        panel.setSpacing(9)
        main.addWidget(card, 1)
        self.picker = QComboBox()
        self.picker.setAccessibleName("Select trip")
        self.picker.currentIndexChanged.connect(
            lambda: self.checked(self.show_selected)
        )
        panel.addWidget(self.picker)
        self.state = label("", "status")
        panel.addWidget(self.state)
        self.headline = label("", "large")
        panel.addWidget(self.headline)
        self.driver_info = label("", "muted")
        panel.addWidget(self.driver_info)
        panel.addSpacing(12)
        panel.addWidget(label("PICKUP", "muted"))
        self.pickup = label("", "heading")
        panel.addWidget(self.pickup)
        self.drop_label = label("DROP-OFF", "muted")
        panel.addWidget(self.drop_label)
        self.dropoff = label("")
        panel.addWidget(self.dropoff)
        panel.addStretch()
        self.details = button("View route details", lambda: self.tool(RouteDetails))
        panel.addWidget(self.details)
        controls = QHBoxLayout()
        page.addLayout(controls)
        self.run = button("Start simulation", self.toggle, True)
        self.step = button("Step 1 minute", lambda: self.checked(self.advance))
        self.speed = QComboBox()
        self.speed.addItems(["1× speed", "2× speed", "4× speed"])
        self.speed.currentIndexChanged.connect(
            lambda idx: self.timer.setInterval([1000, 500, 250][idx])
        )
        for w in (self.run, self.step, self.speed):
            w.setVisible(self.is_admin)
            controls.addWidget(w)
        controls.addStretch()
        self.clock = label("", "muted")
        controls.addWidget(self.clock)
        self.refresh()
        self.observer = QTimer(self)
        if not self.is_admin:
            self.observer.timeout.connect(lambda: self.checked(self.refresh))
            self.observer.start(2000)

    def map_options(self):
        options = menu_button("Map options", [])
        m = options.menu()
        m.addAction("Fit entire city", lambda: self.map.fit_city())
        animation = m.addAction("Animate driver movement")
        animation.setCheckable(True)
        animation.toggled.connect(lambda active: setattr(self, "animate", active))
        submenu = m.addMenu("Show intersections searched")
        group = QActionGroup(submenu)
        group.setExclusive(True)
        for text, key in [("Off", None), ("Dijkstra", "dijkstra"), ("A*", "astar")]:
            action = submenu.addAction(text)
            action.setCheckable(True)
            action.setChecked(key is None)
            group.addAction(action)
            action.triggered.connect(lambda checked, k=key: self.set_overlay(k))
        m.addAction("Export interactive map…", lambda: self.checked(self.export))
        return options

    def set_overlay(self, key):
        self.explored = key
        self.checked(self.show_selected)

    def checked(self, action):
        try:
            action()
        except (ValueError, PermissionError, sqlite3.Error, OSError) as exc:
            self.pause()
            logging.warning("Desktop action failed: %s", exc)
            QMessageBox.warning(self, "RouteDispatch", str(exc))

    def book(self):
        self.pause()
        dlg = Booking(self.service, self.city, self)
        if dlg.exec():
            self.checked(lambda: self.refresh(dlg.order_id))

    def tool(self, kind):
        self.pause()

        def open_sheet():
            if kind is RouteDetails:
                if not self.order:
                    return
                dlg = kind(self.order, self)
            elif kind is Reports:
                dlg = kind(self.service, self)
            else:
                dlg = kind(self.service, self.service.city(), self)
            dlg.exec()
            self.refresh()

        self.checked(open_sheet)

    def export(self):
        from app.ui.export_map import export_map

        if not self.order:
            raise ValueError("Book a trip first.")
        path, _ = QFileDialog.getSaveFileName(
            self, "Export map", f"trip-{self.order['id']}.html", "HTML (*.html)"
        )
        if path:
            export_map(self.service.city(), self.order, path)

    def pause(self):
        self.timer.stop()
        self.run.setText("Start simulation")

    def toggle(self):
        if self.timer.isActive():
            self.pause()
        else:
            self.timer.start()
            self.run.setText("Pause simulation")

    def advance(self):
        self.service.advance()
        self.refresh(stepping=True)

    def refresh(self, selected=None, stepping=False):
        if selected is None:
            selected = self.picker.currentData()
        orders = self.service.orders()
        self.picker.blockSignals(True)
        self.picker.clear()
        for o in orders:
            self.picker.addItem(f"{o['kind']} #{o['id']}", o["id"])
        if orders:
            self.picker.setCurrentIndex(max(0, self.picker.findData(selected)))
        self.picker.blockSignals(False)
        self.show_selected(stepping)
        # The clock may also advance while all drivers are idle (e.g. for utilization).
        if stepping and orders and all(o["status"] == "delivered" for o in orders):
            self.pause()

    def show_selected(self, stepping=False):
        oid = self.picker.currentData()
        if oid is None:
            self.order = None
            self.state.setText("No trips yet")
            self.headline.setText("Book your first trip")
            self.driver_info.setText(
                "Choose New trip to select your pickup and drop-off."
            )
            self.pickup.setText("—")
            self.dropoff.setText("—")
            self.details.setEnabled(False)
            self.map.display(None, [], False)
            return
        o = self.service.snapshot(oid)
        self.order = o
        self.details.setEnabled(True)
        self.state.setText(status_text(o))
        if o["status"] == "delivered":
            headline = f"{o['completed'] - o['created']:g} min total"
        elif o["eta"] is None:
            headline = "Awaiting assignment"
        else:
            headline = f"{o['eta']:g} min to arrival"
        self.headline.setText(headline)
        driver = (
            "No available driver yet" if not o["driver"] else f"Driver {o['driver']}"
        )
        if o["status"] == "assigned":
            driver += f" · Pickup in {o['pickup_eta']:g} min"
        self.driver_info.setText(driver)
        self.pickup.setText(place(o["pickup"]))
        self.drop_label.setText(
            "DROP-OFF" if len(o["planned"]) == 1 else "DROP-OFFS IN VISIT ORDER"
        )
        self.dropoff.setText("  →  ".join(place(s) for s in o["planned"]))
        self.clock.setText(f"Simulation time · {o['minute']:g} min")
        expanded = next(
            (
                r["expanded_ids"]
                for r in o["comparison"]
                if r["algorithm"] == self.explored
            ),
            [],
        )
        self.map.set_traffic(self.service.city().roads)
        self.map.display(o, expanded, self.animate, stepping)
