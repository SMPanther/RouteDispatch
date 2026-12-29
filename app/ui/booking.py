import sqlite3
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)
from app.services.dispatch import Dispatch
from app.ui.widgets import Sheet, button, label, locations


class Login(Sheet):
    def __init__(self, path):
        super().__init__("RouteDispatch")
        self.path = path
        self.session = None
        self.setMinimumWidth(420)
        self.layout_box.addWidget(label("Choose how to explore the demo."))
        self.layout_box.addWidget(
            button(
                "Run the dispatch demo",
                lambda: self.authenticate("admin", "DispatchDemo8!"),
                True,
            )
        )
        self.layout_box.addWidget(
            button(
                "Book as a customer",
                lambda: self.authenticate("customer", "CampusDemo8!"),
            )
        )
        self.form_box = QWidget()
        form = QFormLayout(self.form_box)
        self.user = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("Username", self.user)
        form.addRow("Password", self.password)
        form.addRow(
            button(
                "Sign in",
                lambda: self.authenticate(
                    self.user.text().strip(), self.password.text()
                ),
            )
        )
        self.layout_box.addWidget(
            button(
                "Use another account",
                lambda: self.form_box.setVisible(self.form_box.isHidden()),
            )
        )
        self.layout_box.addWidget(self.form_box)
        self.form_box.hide()
        self.layout_box.addWidget(self.error)

    def authenticate(self, user, password):
        try:
            self.session = Dispatch.login(self.path, user, password)
        except (ValueError, sqlite3.Error) as exc:
            self.fail(str(exc))
        else:
            self.accept()


class Booking(Sheet):
    def __init__(self, service, city, parent=None):
        super().__init__("New trip", parent)
        self.service, self.city = service, city
        self.order_id = None
        self.setMinimumWidth(450)
        form = QFormLayout()
        self.kind = QComboBox()
        self.kind.addItems(["Delivery", "Ride"])
        self.pickup = locations(city, "2-2")
        self.dropoff = locations(city, "6-0")
        form.addRow("Service", self.kind)
        form.addRow("Pickup", self.pickup)
        form.addRow("Drop-off", self.dropoff)
        self.layout_box.addLayout(form)
        self.stops = []
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setMaximumHeight(135)
        content = QWidget()
        self.list_layout = QVBoxLayout(content)
        area.setWidget(content)
        self.area = area
        self.layout_box.addWidget(area)
        area.hide()
        self.add = button("Add another drop-off", self.add_stop)
        self.layout_box.addWidget(self.add)
        self.layout_box.addWidget(
            label(
                "A driver is assigned automatically. For several drop-offs, the nearest stop is visited first.",
                "muted",
            )
        )
        self.layout_box.addWidget(self.error)
        self.layout_box.addWidget(button("Book trip", self.submit, True))

    def add_stop(self):
        row = QWidget()
        layout = QHBoxLayout(row)
        used = {
            self.pickup.currentData(),
            self.dropoff.currentData(),
            *[w.currentData() for w in self.stops],
        }
        value = next(n for n in self.city.nodes if n not in used)
        combo = locations(self.city, value)
        self.stops.append(combo)
        layout.addWidget(combo)

        def remove():
            self.stops.remove(combo)
            row.deleteLater()
            self.area.setVisible(bool(self.stops))
            self.add.setEnabled(True)

        layout.addWidget(button("Remove", remove))
        self.list_layout.addWidget(row)
        self.area.show()
        self.add.setEnabled(len(self.stops) < 9)

    def submit(self):
        stops = [self.dropoff.currentData()] + [w.currentData() for w in self.stops]
        try:
            self.order_id = self.service.place(
                self.pickup.currentData(), stops, self.kind.currentText()
            )
        except (ValueError, sqlite3.Error) as exc:
            self.fail(str(exc))
        else:
            self.accept()
