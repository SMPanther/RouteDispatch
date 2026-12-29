"""Umer's clock follows a supplied plan. Aliyan supplies computed paths later."""
from dataclasses import dataclass
from math import isfinite

from app.models.city import City


@dataclass(frozen=True)
class Trip:
    order_id: str
    driver_id: str
    pickup_label: str
    dropoff_label: str
    pickup_path: tuple[str, ...]
    delivery_path: tuple[str, ...]


DEMO_TRIP = Trip("1042", "D-03", "Campus Gate", "Model Town",
                 ("0-4", "1-4", "1-3", "1-2", "2-2"),
                 ("2-2", "3-2", "4-2", "5-2", "5-1", "5-0", "6-0"))


class Simulation:
    def __init__(self, city: City, trip: Trip):
        if not trip.pickup_path or not trip.delivery_path or trip.pickup_path[-1] != trip.delivery_path[0]:
            raise ValueError("Both legs must meet at the pickup.")
        self.city = city
        self.trip = trip
        self.path = trip.pickup_path + trip.delivery_path[1:]
        if any(node not in city.nodes for node in self.path):
            raise ValueError("Trip includes an unknown intersection.")
        self.roads = [city.road_between(a, b) for a, b in zip(self.path, self.path[1:])]
        self.pickup_at = sum(r.travel_minutes for r in self.roads[:len(trip.pickup_path) - 1])
        self.finish_at = sum(r.travel_minutes for r in self.roads)
        self.minute = 0.0

    def advance(self, minutes=1):
        if not isfinite(minutes) or minutes < 0:
            raise ValueError("Advance by a finite, nonnegative number of minutes.")
        self.minute = min(self.finish_at, self.minute + minutes)

    @property
    def status(self):
        if self.minute >= self.finish_at:
            return "delivered"
        return "picked_up" if self.minute >= self.pickup_at else "assigned"

    def position(self):
        remaining = self.minute
        for i, road in enumerate(self.roads):
            if remaining < road.travel_minutes:
                a, b = (self.city.nodes[k] for k in self.path[i:i + 2])
                t = remaining / road.travel_minutes
                return a.x_km + (b.x_km - a.x_km) * t, a.y_km + (b.y_km - a.y_km) * t
            remaining -= road.travel_minutes
        node = self.city.nodes[self.path[-1]]
        return node.x_km, node.y_km

    def snapshot(self):
        return dict(order_id=self.trip.order_id, driver_id=self.trip.driver_id, status=self.status,
                    minute=self.minute, position_km=self.position(),
                    pickup_eta_min=max(0, self.pickup_at - self.minute),
                    delivery_eta_min=max(0, self.finish_at - self.minute))
