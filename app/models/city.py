from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Node:
    id: str
    x_km: float
    y_km: float


@dataclass(frozen=True)
class Road:
    """A two-way road. Time is in simulated minutes."""
    from_id: str
    to_id: str
    distance_km: float
    speed_kmh: float
    traffic_multiplier: float = 1.0

    def __post_init__(self):
        values = (self.distance_km, self.speed_kmh, self.traffic_multiplier)
        if not all(isfinite(v) and v > 0 for v in values) or self.traffic_multiplier < 1:
            raise ValueError("Roads require positive distance and speed, and traffic >= 1.")

    @property
    def travel_minutes(self):
        return 60 * self.distance_km / self.speed_kmh * self.traffic_multiplier


@dataclass
class City:
    nodes: dict[str, Node]
    roads: list[Road]

    def road_between(self, start, end):
        for road in self.roads:
            if {start, end} == {road.from_id, road.to_id}:
                return road
        raise ValueError(f"No road connects {start} and {end}")
