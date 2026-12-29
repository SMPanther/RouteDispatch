"""Road picking, intersection placement and drag-to-move on the simulation map."""

from math import hypot
from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import QGraphicsSimpleTextItem
from app.ui.city_map import CityMap, pen, point
from app.ui.names import place


class DispatchMap(CityMap):
    road_clicked = Signal(str, str)
    location_clicked = Signal(str)
    driver_dropped = Signal(str, str)
    editing_started = Signal()
    placement_cancelled = Signal()

    def __init__(self, city, editable):
        super().__init__(city)
        self.editable = editable
        self.placing = False
        self.dragging = None
        self.pressed = None
        self.driver_items = {}
        self.fleet_items = []
        self.target = self.canvas.addEllipse(
            -8, -8, 16, 16, pen("#ffffff", 2), QBrush(QColor("#4a9580"))
        )
        self.target.setZValue(9)
        self.target.hide()
        self.target_text = self.marker_label(
            self.target, "", "#ffffff", QPointF(9, -19)
        )
        self.setMouseTracking(True)
        self.focus_road = None
        self.highlight = self.canvas.addLine(0, 0, 0, 0, pen("#fe9d69", 9))
        self.highlight.setOpacity(0.72)
        self.highlight.setZValue(2.5)
        self.highlight.hide()

    @staticmethod
    def marker_label(parent, text, color, offset):
        caption = QGraphicsSimpleTextItem(text, parent)
        caption.setFont(QFont("Segoe UI", 9))
        caption.setBrush(QColor(color))
        caption.setPos(offset)
        return caption

    def set_placing(self, enabled):
        self.placing = enabled
        self.target.hide()
        self.viewport().setCursor(
            Qt.CursorShape.CrossCursor if enabled else Qt.CursorShape.ArrowCursor
        )
        if enabled:
            self.setFocus()

    def set_fleet(self, drivers, order):
        for item in self.fleet_items:
            self.canvas.removeItem(item)
        self.fleet_items.clear()
        self.driver_items.clear()
        if not self.editable:
            return
        selected = (
            order["driver"]
            if order and order["status"] in ("assigned", "picked_up")
            else None
        )
        if not selected:
            self.car.hide()
        occupied = {}
        # Keep the active trip marker at the actual location; fan out other cars sharing it.
        for row in sorted(drivers, key=lambda d: d["name"] != selected):
            name = row["name"]
            pos = point(row["x"], row["y"])
            key = (round(pos.x(), 2), round(pos.y(), 2))
            index = occupied.get(key, 0)
            occupied[key] = index + 1
            if name == selected:
                marker = self.car
            else:
                marker = self.canvas.addRect(
                    -8,
                    -6,
                    16,
                    12,
                    pen("#202e39", 2),
                    QBrush(QColor("#93caff" if row["online"] else "#aaa9a6")),
                )
                marker.setPos(pos + QPointF((index % 4) * 18, -(index // 4) * 21))
                marker.setZValue(4)
                self.marker_label(marker, name, "#e0f2ff", QPointF(-10, 6))
                self.fleet_items.append(marker)
            marker.setToolTip(f"{name} · {row['plate']} · Drag to move")
            self.driver_items[name] = marker

    def nearest_node(self, p):
        return min(
            self.city.nodes,
            key=lambda n: hypot(self.coord(n).x() - p.x(), self.coord(n).y() - p.y()),
        )

    def road_at(self, p):
        best = None
        limit = 9 / max(0.4, self.transform().m11())
        for (a, b), line in self.road_lines.items():
            segment = line.line()
            length = segment.length()
            if not length:
                continue
            delta = p - segment.p1()
            t = max(
                0,
                min(
                    1, (delta.x() * segment.dx() + delta.y() * segment.dy()) / length**2
                ),
            )
            here = segment.pointAt(t) - p
            distance = hypot(here.x(), here.y())
            if distance < limit:
                best = (a, b)
                limit = distance
        return best

    def driver_at(self, pos):
        # Test only our marker shapes, including the name underneath each car.
        scene_pos = self.mapToScene(pos)
        for name, marker in reversed(self.driver_items.items()):
            if not marker.isVisible():
                continue
            local = marker.mapFromScene(scene_pos)
            if marker.contains(local) or marker.childrenBoundingRect().contains(local):
                return name
        return None

    def mark_road(self, road):
        if self.focus_road == road:
            return
        self.focus_road = road
        if road:
            self.highlight.setLine(self.road_lines[road].line())
        self.highlight.setVisible(road is not None)

    def keyPressEvent(self, event):
        if self.placing and event.key() == Qt.Key.Key_Escape:
            self.placement_cancelled.emit()
            return
        super().keyPressEvent(event)

    def mousePressEvent(self, event):
        if self.editable and event.button() == Qt.MouseButton.LeftButton:
            pos = event.position().toPoint()
            self.pressed = pos
            if self.placing:
                event.accept()
                return
            self.dragging = self.driver_at(pos)
            if self.dragging:
                self.editing_started.emit()
                self.animation.stop()
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        p = self.mapToScene(event.position().toPoint())
        if self.editable and (self.placing or self.dragging):
            self.mark_road(None)
            if self.canvas.sceneRect().contains(p):
                node = self.nearest_node(p)
                self.target.setPos(self.coord(node))
                self.target_text.setText(place(node))
                self.target.show()
            else:
                self.target.hide()
            if self.dragging:
                self.driver_items[self.dragging].setPos(p)
            event.accept()
            return
        if self.editable and not event.buttons():
            name = self.driver_at(event.position().toPoint())
            road = None if name else self.road_at(p)
            self.mark_road(road)
            self.viewport().setCursor(
                Qt.CursorShape.OpenHandCursor
                if name
                else Qt.CursorShape.PointingHandCursor
                if road
                else Qt.CursorShape.ArrowCursor
            )
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        self.mark_road(None)
        self.target.hide()
        super().leaveEvent(event)

    def mouseReleaseEvent(self, event):
        pos = event.position().toPoint()
        p = self.mapToScene(pos)
        start = self.pressed
        self.pressed = None
        if (
            self.editable
            and event.button() == Qt.MouseButton.LeftButton
            and start is not None
        ):
            if self.placing:
                if self.canvas.sceneRect().contains(p):
                    self.location_clicked.emit(self.nearest_node(p))
                event.accept()
                return
            if self.dragging:
                name = self.dragging
                self.dragging = None
                self.target.hide()
                moved = (pos - start).manhattanLength() >= 4
                node = (
                    self.nearest_node(p)
                    if moved and self.canvas.sceneRect().contains(p)
                    else ""
                )
                self.driver_dropped.emit(name, node)
                event.accept()
                return
            if (pos - start).manhattanLength() < 4:
                road = self.road_at(p)
                if road:
                    super().mouseReleaseEvent(event)
                    self.mark_road(road)
                    self.road_clicked.emit(*road)
                    self.mark_road(None)
                    return
        super().mouseReleaseEvent(event)
