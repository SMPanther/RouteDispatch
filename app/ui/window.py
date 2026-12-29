from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFrame, QGridLayout, QHBoxLayout,
                               QLabel, QMainWindow, QPushButton, QVBoxLayout, QWidget)

from app.ui.city_map import CityMap

STYLE = """
QWidget {background: #101923; color: #e7eef3; font: 14px "Segoe UI", sans-serif;}
QFrame#panel {background: #17232e; border: 1px solid #30404d; border-radius: 8px;}
QFrame#panel QLabel, QFrame#panel QCheckBox {background: transparent;}
QLabel#title {font-size: 26px; font-weight: bold;}
QLabel#section {font-size: 18px; font-weight: bold;}
QLabel#muted {color: #9cafba;}
QLabel#status {color: #75e4b7; font-weight: bold;}
QPushButton, QComboBox {background: #233240; border: 1px solid #405260; padding: 6px 12px; border-radius: 5px;}
QPushButton:hover {background: #304454;}
QPushButton:disabled {color: #82919b; background: #192430;}
QPushButton#primary {color: #12202a; background: #ffc15b; font-weight: bold;}
QLabel#active {color: #ffc15b; font-weight: bold;}
QGraphicsView {border: 0;}
"""


def label(text, style=None):
    widget = QLabel(text)
    if style:
        widget.setObjectName(style)
    return widget


def panel():
    box = QFrame()
    box.setObjectName("panel")
    return box, QVBoxLayout(box)


class Window(QMainWindow):
    def __init__(self, sim):
        super().__init__()
        self.sim = sim
        self.setWindowTitle("RouteDispatch | Delivery and Ride Route Optimization")
        self.setStyleSheet(STYLE)
        self.resize(1180, 720)
        self.setMinimumSize(840, 550)
        root = QWidget()
        self.setCentralWidget(root)
        column = QVBoxLayout(root)
        column.setContentsMargins(18, 14, 18, 14)
        column.setSpacing(12)
        header = QHBoxLayout()
        header.addWidget(label("RouteDispatch", "title"))
        header.addSpacing(24)
        header.addWidget(label("Simulation", "active"))
        header.addStretch()
        self.state = label("", "status")
        header.addWidget(self.state)
        column.addLayout(header)
        middle = QHBoxLayout()
        column.addLayout(middle, 1)
        map_box, map_layout = panel()
        middle.addWidget(map_box, 7)
        map_header = QHBoxLayout()
        map_header.addWidget(label("City map", "section"))
        map_header.addStretch()
        intersections = QCheckBox("Intersections")
        intersections.setChecked(True)
        map_header.addWidget(intersections)
        map_layout.addLayout(map_header)
        self.map = CityMap(sim)
        map_layout.addWidget(self.map, 1)
        intersections.toggled.connect(self.map.set_intersections)
        legend = label("Mint   Driver to pickup      /      Amber   Pickup to drop-off", "muted")
        map_layout.addWidget(legend)
        sidebar = QVBoxLayout()
        middle.addLayout(sidebar, 3)
        info, info_layout = panel()
        sidebar.addWidget(info)
        info_layout.addWidget(label("Order #" + sim.trip.order_id, "section"))
        self.order_status = label("", "active")
        info_layout.addWidget(self.order_status)
        rows = QGridLayout()
        info_layout.addLayout(rows)
        self.fields = {}
        for i, name in enumerate(("Pickup", "Drop-off", "Driver", "Pickup ETA", "Delivery ETA")):
            rows.addWidget(label(name, "muted"), i, 0)
            self.fields[name] = label("")
            rows.addWidget(self.fields[name], i, 1)
        comparison, comp = panel()
        sidebar.addWidget(comparison)
        comp.addWidget(label("Algorithm comparison", "section"))
        comp.addWidget(label("Pickup to drop-off", "muted"))
        grid = QGridLayout()
        comp.addLayout(grid)
        for row, items in enumerate([("Search", "Time", "Explored"), ("Dijkstra", "—", "—"), ("A*", "—", "—")]):
            for col, item in enumerate(items):
                grid.addWidget(label(item, "muted" if row == 0 else None), row, col)
        note = label("Results appear when the routing service is connected.", "muted")
        note.setWordWrap(True)
        comp.addWidget(note)
        sidebar.addStretch()
        controls = QHBoxLayout()
        column.addLayout(controls)
        self.run = QPushButton("Run")
        self.run.setObjectName("primary")
        self.step_button = QPushButton("Step")
        self.reset = QPushButton("Reset")
        self.speed = QComboBox()
        self.speed.addItems(["1×", "2×", "4×"])
        self.clock = label("", "section")
        for widget in (self.run, self.step_button, self.reset, self.speed):
            controls.addWidget(widget)
        controls.addSpacing(12)
        controls.addWidget(self.clock)
        controls.addStretch()
        controls.addWidget(label("Simulation clock", "muted"))
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.step)
        self.run.clicked.connect(self.toggle_run)
        self.step_button.clicked.connect(self.step)
        self.reset.clicked.connect(self.restart)
        self.speed.currentIndexChanged.connect(self.set_speed)
        self.set_speed(0)
        self.refresh()

    def set_speed(self, index):
        self.timer.setInterval([1000, 500, 250][index])

    def toggle_run(self):
        if self.timer.isActive():
            self.timer.stop()
        elif self.sim.status != "delivered":
            self.timer.start()
        self.refresh()

    def step(self):
        self.sim.advance()
        if self.sim.status == "delivered":
            self.timer.stop()
        self.refresh()

    def restart(self):
        self.timer.stop()
        self.sim.minute = 0
        self.refresh()

    def refresh(self):
        data = self.sim.snapshot()
        self.fields["Pickup"].setText(self.sim.trip.pickup_label)
        self.fields["Drop-off"].setText(self.sim.trip.dropoff_label)
        self.fields["Driver"].setText(self.sim.trip.driver_id)
        for field, key in [("Pickup ETA", "pickup_eta_min"), ("Delivery ETA", "delivery_eta_min")]:
            self.fields[field].setText(f"{data[key]:g} min")
        self.order_status.setText(self.sim.status.replace("_", " ").title())
        self.clock.setText(f"{int(self.sim.minute):02d}:00")
        active, done = self.timer.isActive(), self.sim.status == "delivered"
        self.run.setText("Pause" if active else "Run")
        self.run.setEnabled(not done)
        self.step_button.setEnabled(not done and not active)
        self.state.setText("Complete" if done else "Running" if active else "Paused")
        self.map.update_driver()
