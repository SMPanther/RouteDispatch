from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QHeaderView,
    QLabel,
    QMenu,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QToolButton,
    QVBoxLayout,
)

from app.ui.names import place
from app.ui.style import STYLE


def label(text="", style=""):
    w = QLabel(text)
    w.setTextFormat(Qt.TextFormat.PlainText)
    w.setObjectName(style)
    w.setWordWrap(True)
    return w


def button(text, callback, primary=False):
    w = QPushButton(text)
    if primary:
        w.setObjectName("primary")
    w.clicked.connect(lambda: callback())
    return w


def menu_button(text, actions):
    w = QToolButton()
    w.setText(text + "  ▾")
    menu = QMenu(w)
    for caption, action in actions:
        menu.addAction(caption, action)
    w.setMenu(menu)
    w.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
    return w


def locations(city, selected=None):
    w = QComboBox()
    for node in sorted(city.nodes, key=place):
        w.addItem(place(node), node)
    if selected is not None:
        w.setCurrentIndex(w.findData(selected))
    return w


def table(headers, rows=()):
    w = QTableWidget(0, len(headers))
    w.setHorizontalHeaderLabels(headers)
    w.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    w.verticalHeader().hide()
    w.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    w.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    populate(w, rows)
    return w


def populate(w, rows):
    w.setRowCount(len(rows))
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            w.setItem(i, j, QTableWidgetItem(str(val)))


class Sheet(QDialog):
    def __init__(self, title, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setStyleSheet(STYLE)
        self.layout_box = QVBoxLayout(self)
        self.layout_box.setContentsMargins(22, 20, 22, 20)
        self.layout_box.setSpacing(12)
        self.layout_box.addWidget(label(title, "heading"))
        self.error = label("", "error")
        self.error.hide()

    def fail(self, message):
        self.error.setText(message)
        self.error.show()
