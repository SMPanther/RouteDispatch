import sqlite3
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPlainTextEdit,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from app.ui.names import place
from app.ui.widgets import Sheet, button, label, locations, table


class Traffic(Sheet):
    def __init__(self, service, city, parent=None, road=None):
        super().__init__("Road traffic", parent)
        self.service, self.city = service, city
        self.start = locations(city, road[0] if road else "2-2")
        self.end = QComboBox()
        self.factor = QDoubleSpinBox()
        self.factor.setRange(1, 20)
        self.factor.setSingleStep(0.5)
        self.factor.setSuffix(" ×")
        layout = QFormLayout()
        presets = QHBoxLayout()
        for title, value in [("Normal", 1), ("Moderate", 1.5), ("Heavy", 3)]:
            presets.addWidget(button(title, lambda v=value: self.factor.setValue(v)))
        layout.addRow("From", self.start)
        layout.addRow("Connected road to", self.end)
        layout.addRow("Traffic level", presets)
        layout.addRow("Travel time multiplier", self.factor)
        self.estimate = label("", "status")
        layout.addRow(self.estimate)
        self.factor.valueChanged.connect(self.update_estimate)
        self.layout_box.addLayout(layout)
        self.layout_box.addWidget(
            label(
                "1× is normal. At 2× this road takes twice as long. Drivers can change course at the next intersection.",
                "muted",
            )
        )
        self.layout_box.addWidget(self.error)
        self.layout_box.addWidget(button("Update road", self.save, True))
        self.start.currentIndexChanged.connect(self.select_start)
        self.end.currentIndexChanged.connect(self.show_weight)
        self.select_start()
        if road:
            self.end.setCurrentIndex(self.end.findData(road[1]))
        self.update_estimate()

    def update_estimate(self):
        if self.end.currentData():
            road = self.city.road_between(
                self.start.currentData(), self.end.currentData()
            )
            base = road.travel_minutes / road.traffic_multiplier
            self.estimate.setText(
                f"Normal: {base:g} min   →   With this traffic: {base * self.factor.value():g} min"
            )

    def select_start(self):
        a = self.start.currentData()
        adjacent = [
            r.to_id if r.from_id == a else r.from_id
            for r in self.city.roads
            if a in (r.from_id, r.to_id)
        ]
        self.end.clear()
        for b in sorted(adjacent, key=place):
            self.end.addItem(place(b), b)

    def show_weight(self):
        if self.end.currentData():
            self.factor.setValue(
                self.city.road_between(
                    self.start.currentData(), self.end.currentData()
                ).traffic_multiplier
            )
            self.update_estimate()

    def save(self):
        try:
            self.service.traffic(
                self.start.currentData(), self.end.currentData(), self.factor.value()
            )
        except (ValueError, PermissionError, sqlite3.Error) as exc:
            self.fail(str(exc))
        else:
            self.accept()


class Fleet(Sheet):
    def __init__(self, service, city, parent=None):
        super().__init__("Drivers and vehicles", parent)
        self.service = service
        self.resize(580, 480)
        tabs = QTabWidget()
        self.layout_box.addWidget(tabs)

        def tab(caption):
            page = QWidget()
            tabs.addTab(page, caption)
            return QVBoxLayout(page)

        drivers = tab("Drivers")
        self.driver_list = QComboBox()
        self.name = QLineEdit()
        self.name.setPlaceholderText("Automatic ID (optional to enter your own)")
        self.vehicle = QComboBox()
        self.location = locations(city, "0-4")
        self.online = QCheckBox("Available for assignments")
        form = QFormLayout()
        for text, w in [
            ("Choose driver", self.driver_list),
            ("Driver name or ID", self.name),
            ("Vehicle", self.vehicle),
            ("Current location", self.location),
            ("", self.online),
        ]:
            form.addRow(text, w)
        drivers.addLayout(form)
        drivers.addWidget(button("Save driver", self.save_driver, True))
        drivers.addStretch()
        vehicles = tab("Vehicles")
        self.vehicle_list = QComboBox()
        self.plate, self.model = QLineEdit(), QLineEdit()
        form = QFormLayout()
        form.addRow("Choose vehicle", self.vehicle_list)
        form.addRow("Registration plate", self.plate)
        form.addRow("Model", self.model)
        vehicles.addLayout(form)
        vehicles.addWidget(button("Save vehicle", self.save_vehicle, True))
        vehicles.addStretch()
        self.layout_box.addWidget(self.error)
        tabs.currentChanged.connect(lambda: self.error.hide())
        self.driver_list.currentIndexChanged.connect(self.choose_driver)
        self.vehicle_list.currentIndexChanged.connect(self.choose_vehicle)
        self.reload()

    def reload(self):
        drivers, vehicles = self.service.fleet()
        self.drivers = {d["name"]: d for d in drivers}
        self.vehicles = {v["plate"]: v for v in vehicles}

        for widget, title, items in [
            (self.driver_list, "Add a driver", self.drivers),
            (self.vehicle_list, "Add a vehicle", self.vehicles),
        ]:
            widget.clear()
            widget.addItem(title, None)
            for key in items:
                widget.addItem(key, key)

    def choose_driver(self):
        key = self.driver_list.currentData()
        row = self.drivers.get(key, {})
        self.name.setText(key or "")
        self.name.setReadOnly(bool(key))
        self.vehicle.clear()
        if not row:
            self.vehicle.addItem("Choose or create a vehicle automatically", None)
        used = {d["plate"] for d in self.drivers.values() if d["name"] != key}
        for plate in self.vehicles:
            if plate not in used:
                self.vehicle.addItem(plate, plate)
        if row:
            self.vehicle.setCurrentText(row["plate"])
        self.location.setCurrentIndex(self.location.findData(row.get("node", "0-4")))
        self.online.setChecked(bool(row.get("online", True)))

    def choose_vehicle(self):
        key = self.vehicle_list.currentData()
        self.plate.setText(key or "")
        self.plate.setReadOnly(bool(key))
        self.model.setText(self.vehicles.get(key, {}).get("model", ""))

    def save_vehicle(self):
        try:
            self.service.save_vehicle(self.plate.text(), self.model.text())
        except (ValueError, PermissionError, sqlite3.Error) as exc:
            self.fail(str(exc))
        else:
            self.accept()

    def save_driver(self):
        try:
            if self.driver_list.currentData() is None:
                self.service.add_driver(
                    self.location.currentData(),
                    self.name.text(),
                    self.vehicle.currentData(),
                    self.online.isChecked(),
                )
            else:
                self.service.save_driver(
                    self.name.text(),
                    self.location.currentData(),
                    self.vehicle.currentData(),
                    self.online.isChecked(),
                )
        except (ValueError, PermissionError, sqlite3.Error) as exc:
            self.fail(str(exc))
        else:
            self.accept()


class AddDriver(Sheet):
    def __init__(self, service, node, parent=None):
        super().__init__("Add driver", parent)
        self.service, self.node = service, node
        self.driver_id = None
        self.layout_box.addWidget(label(f"Starting location · {place(node)}", "status"))
        self.name = QLineEdit()
        self.name.setPlaceholderText("Leave blank for an automatic ID")
        self.vehicle = QComboBox()
        self.vehicle.addItem("Assign a free vehicle or create one", None)
        drivers, vehicles = service.fleet()
        used = {d["plate"] for d in drivers}
        for v in vehicles:
            if v["plate"] not in used:
                self.vehicle.addItem(f"{v['model']} · {v['plate']}", v["plate"])
        form = QFormLayout()
        form.addRow("Driver ID (optional)", self.name)
        form.addRow("Vehicle", self.vehicle)
        self.layout_box.addLayout(form)
        self.layout_box.addWidget(self.error)
        self.layout_box.addWidget(button("Add driver here", self.save, True))

    def save(self):
        try:
            self.driver_id = self.service.add_driver(
                self.node, self.name.text(), self.vehicle.currentData()
            )
        except (ValueError, PermissionError, sqlite3.Error) as exc:
            self.fail(str(exc))
        else:
            self.accept()


class Reports(Sheet):
    def __init__(self, service, parent=None):
        super().__init__("Trip reports", parent)
        self.resize(700, 440)
        report = service.reports()
        trips = report["trips"]
        summary = (
            f"{len(trips)} completed trips   ·   {report['total_km']:.1f} km driven"
        )
        if trips:
            summary += f"   ·   {sum(t['minutes'] for t in trips) / len(trips):.1f} min average"
        self.layout_box.addWidget(label(summary, "status"))
        tabs = QTabWidget()
        self.layout_box.addWidget(tabs)
        self.trips = table(
            ["Trip", "Driver", "Trip time (min)", "Distance (km)"],
            [
                (t["id"], t["driver"], f"{t['minutes']:g}", f"{t['km']:g}")
                for t in trips
            ],
        )
        tabs.addTab(self.trips, "Completed trips")
        tabs.addTab(
            table(
                [
                    "Driver",
                    "Busy (min)",
                    "On shift (min)",
                    "Time in use",
                    "Distance (km)",
                ],
                [
                    (
                        d["name"],
                        f"{d['busy_min']:g}",
                        f"{d['service_min']:g}",
                        f"{d['utilization']:.0f}%",
                        f"{d['km']:g}",
                    )
                    for d in report["fleet"]
                ],
            ),
            "Driver use",
        )
        self.layout_box.addWidget(
            label(
                "Trip time starts when the order is placed. Driver use is busy time divided by time on shift.",
                "muted",
            )
        )


class RouteDetails(Sheet):
    def __init__(self, order, parent=None):
        super().__init__(f"Route details · Trip #{order['id']}", parent)
        self.resize(660, 430)
        tabs = QTabWidget()
        self.layout_box.addWidget(tabs)
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(
            label(
                "Both searches plan the same pickup-to-drop-off trip using current traffic. Fewer intersections checked means less search work.",
                "muted",
            )
        )
        self.comparison = table(
            ["Search", "Trip (min)", "Intersections checked", "Search time (µs)"],
            [
                (
                    "A*" if r["algorithm"] == "astar" else "Dijkstra",
                    f"{r['minutes']:g}",
                    r["expanded"],
                    f"{r['microseconds']:.1f}",
                )
                for r in order["comparison"]
            ],
        )
        layout.addWidget(self.comparison)
        layout.addWidget(
            label(
                f"Stops as entered: {order['input_min']:g} min. Nearest stop first: {order['optimized_min']:g} min. Search time is the median of five runs.",
                "muted",
            )
        )
        tabs.addTab(page, "Compare routes")
        paths = QPlainTextEdit()
        paths.setReadOnly(True)

        def directions(nodes):
            return "  →  ".join(place(n) for n in nodes)

        segments = []
        if order["status"] == "assigned":
            segments.extend(["Driver to pickup", directions(order["pickup_path"]), ""])
        for result in order["comparison"]:
            name = "A*" if result["algorithm"] == "astar" else "Dijkstra"
            segments.extend(
                [
                    f"{name} · Pickup through all drop-offs · {result['minutes']:g} min",
                    directions(result["node_ids"]),
                    "",
                ]
            )
        paths.setPlainText("\n".join(segments))
        tabs.addTab(paths, "Route directions")
        history = QPlainTextEdit()
        history.setReadOnly(True)

        def description(event):
            if event.startswith("Repositioned to "):
                return "Driver moved to " + place(
                    event.removeprefix("Repositioned to ")
                )
            if event.startswith("Reached "):
                return "Reached " + place(event.split(" ", 1)[1])
            return event

        history.setPlainText(
            "\n".join(
                f"Minute {e['minute']:g}   {description(e['event'])}"
                for e in order["logs"]
            )
        )
        tabs.addTab(history, "Trip history")
