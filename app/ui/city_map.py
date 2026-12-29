from random import Random
from app.ui.names import place

from PySide6.QtCore import QPointF, QRectF, Qt, QVariantAnimation
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QGraphicsScene, QGraphicsView

MINT = "#72e7b9"
AMBER = "#ffc15b"


def point(x, y):
    return QPointF(45 + 107 * x, 48 + 94 * y)


def pen(color, width=1):
    return QPen(
        QColor(color),
        width,
        Qt.PenStyle.SolidLine,
        Qt.PenCapStyle.RoundCap,
        Qt.PenJoinStyle.RoundJoin,
    )


class CityMap(QGraphicsView):
    def __init__(self, city):
        super().__init__()
        self.city = city
        self.canvas = QGraphicsScene(self)
        self.setScene(self.canvas)
        self.canvas.setSceneRect(0, 0, 736, 471)
        self.setBackgroundBrush(QColor("#17212b"))
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.zoom_level = 0
        self.draw_blocks()
        self.road_lines = {}
        for road in city.roads:
            self.road_lines[(road.from_id, road.to_id)] = self.street(
                road.from_id, road.to_id, "#354352", 10
            )
            self.street(road.from_id, road.to_id, "#72808d", 1, dashed=True)
        self.dots = []
        for node in city.nodes.values():
            p = point(node.x_km, node.y_km)
            self.dots.append(self.disc(p, 2.3, "#8ca4a8"))
        self.overlays = []
        self.animation = QVariantAnimation(self)
        self.animation.setDuration(220)
        self.animation.valueChanged.connect(lambda p: self.car.setPos(p))
        self.last_order = None
        self.car = self.canvas.addRect(
            -8, -5, 16, 10, pen("#14292a", 2), QBrush(QColor(MINT))
        )
        self.car.setZValue(3)
        self.car_window = self.canvas.addRect(
            -2, -3, 5, 6, pen("#204a48"), QBrush(QColor("#204a48"))
        )
        self.car_window.setParentItem(self.car)
        self.car_label = self.label(QPointF(-10, 7), "", 9, MINT)
        self.car_label.setParentItem(self.car)
        self.car.hide()

    def draw_blocks(self):
        rng = Random(8)
        for y in range(4):
            for x in range(6):
                p = point(x, y)
                if (x, y) in {(0, 1), (4, 3)}:
                    self.canvas.addRect(
                        p.x() + 9,
                        p.y() + 9,
                        89,
                        76,
                        pen("#364c44"),
                        QBrush(QColor("#273b36")),
                    )
                    for _ in range(17):
                        self.disc(
                            p + QPointF(rng.randint(14, 90), rng.randint(15, 74)),
                            3,
                            "#426454",
                        )
                    offset = QPointF(12, 28) if x == 0 else QPointF(36, 48)
                    area = self.label(
                        p + offset,
                        "University" if x == 0 else "Civic Park",
                        9,
                        "#d3e5d3",
                    )
                    area.setZValue(1)
                    continue
                for col in range(2):
                    for row in range(2):
                        rect = QRectF(
                            p.x() + 10 + col * 46,
                            p.y() + 11 + row * 39,
                            rng.randrange(24, 42),
                            rng.randrange(18, 34),
                        )
                        shade = rng.choice(["#374552", "#414d58", "#32404b"])
                        self.canvas.addRect(rect, pen("#4b5965"), QBrush(QColor(shade)))
        canal = QPainterPath(QPointF(355, 480))
        canal.cubicTo(410, 384, 565, 345, 747, 175)
        self.canvas.addPath(canal, pen("#36575c", 20))
        self.canvas.addPath(canal, pen("#234551", 13))

    def coord(self, node_id):
        n = self.city.nodes[node_id]
        return point(n.x_km, n.y_km)

    def street(self, a, b, color, width, dashed=False):
        start, end = self.coord(a), self.coord(b)
        stroke = pen(color, width)
        if dashed:
            stroke.setDashPattern([5, 7])
        return self.canvas.addLine(start.x(), start.y(), end.x(), end.y(), stroke)

    def disc(self, p, radius, color):
        return self.canvas.addEllipse(
            p.x() - radius,
            p.y() - radius,
            2 * radius,
            2 * radius,
            Qt.PenStyle.NoPen,
            QBrush(QColor(color)),
        )

    def label(self, p, text, size, color):
        item = self.canvas.addSimpleText(text, QFont("Segoe UI", size))
        item.setBrush(QColor(color))
        item.setPos(p)
        return item

    def pin(self, node_id, label, color):
        p = self.coord(node_id)
        outer = self.disc(p, 7, color)
        inner = self.disc(p, 3.5, "#15242c")
        text = self.label(QPointF(), label, 10, "#f1f5f5")
        bounds = text.boundingRect()
        left = min(p.x() - 8, self.canvas.sceneRect().right() - bounds.width() - 15)
        top = p.y() - bounds.height() - 13
        box = self.canvas.addRect(
            left - 4,
            top - 2,
            bounds.width() + 8,
            bounds.height() + 4,
            pen(color),
            QBrush(QColor("#15212a")),
        )
        text.setPos(left, top)
        text.setZValue(2)
        box.setZValue(1)

        return [outer, inner, box, text]

    def display(self, order, explored, animate, stepping=False):
        for item in self.overlays:
            self.canvas.removeItem(item)
        self.overlays = []
        self.animation.stop()
        if order is None:
            self.car.hide()
            self.last_order = None
            return
        for node_id in explored:
            self.overlays.append(self.disc(self.coord(node_id), 4, "#977cc3"))
        for path, color in [
            (order["pickup_path"], MINT),
            (order["delivery_path"], AMBER),
        ]:
            for a, b in zip(path, path[1:]):
                self.overlays.append(self.street(a, b, color, 4))
        self.overlays.extend(
            self.pin(order["pickup"], "A  ·  " + place(order["pickup"]), MINT)
        )
        for i, stop in enumerate(order["planned"]):
            self.overlays.extend(self.pin(stop, f"{i + 1}  ·  {place(stop)}", AMBER))
        if order["position"] is None:
            self.car.hide()
        else:
            destination = point(*order["position"])
            self.car_label.setText(order["driver"])
            self.car.setToolTip("Driver " + order["driver"])
            if (
                animate
                and stepping
                and self.last_order == order["id"]
                and self.car.isVisible()
            ):
                self.animation.setStartValue(self.car.pos())
                self.animation.setEndValue(destination)
                self.animation.start()
            else:
                self.car.setPos(destination)
            self.car.show()
        self.last_order = order["id"]

    def set_traffic(self, roads):
        for road in roads:
            item = self.road_lines[(road.from_id, road.to_id)]
            item.setPen(
                pen(
                    "#ed7767"
                    if road.traffic_multiplier >= 3
                    else "#b2895b"
                    if road.traffic_multiplier > 1
                    else "#354352",
                    10,
                )
            )
            item.setToolTip(
                f"{place(road.from_id)} ↔ {place(road.to_id)} · {road.traffic_multiplier:g}× traffic · {road.travel_minutes:g} min"
            )

    def fit_city(self):
        self.zoom_level = 0
        self.fitInView(self.canvas.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.zoom_level == 0:
            self.fit_city()

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        level = max(0, min(5, self.zoom_level + (1 if delta > 0 else -1)))
        if delta and level != self.zoom_level:
            if level == 0:
                self.fit_city()
            else:
                factor = 1.25 ** (level - self.zoom_level)
                self.zoom_level = level
                self.scale(factor, factor)
        event.accept()
