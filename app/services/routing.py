"""Shortest-time routing on a weighted, undirected city graph."""

from dataclasses import dataclass
from heapq import heappop, heappush
from math import hypot, inf
from statistics import median
from time import perf_counter_ns


@dataclass
class Result:
    reachable: bool
    node_ids: list
    distance_km: float | None
    travel_minutes: float | None
    expanded_ids: list


class Router:
    def __init__(self, city):
        self.city = city
        self.neighbors = {node: [] for node in city.nodes}
        bounds = []
        for edge in city.roads:
            a, b = edge.from_id, edge.to_id
            self.neighbors[a].append((b, edge))
            self.neighbors[b].append((a, edge))
            span = self.straight(a, b)
            if span:
                bounds.append(edge.travel_minutes / span)
        # Consistent lower bound, even if schematic coordinates differ from road length.
        self.min_per_unit = min(bounds, default=0)

    def straight(self, a, b):
        a, b = self.city.nodes[a], self.city.nodes[b]
        return hypot(a.x_km - b.x_km, a.y_km - b.y_km)

    def route(self, start, goal, algorithm="astar"):
        if start not in self.neighbors or goal not in self.neighbors:
            raise ValueError("Choose intersections on the city map.")
        if algorithm not in ("astar", "dijkstra"):
            raise ValueError("Unknown search algorithm.")
        queue = [(0, 0, start)]
        costs, parent, expanded = {start: 0}, {}, []
        while queue:
            _, negative_cost, node = heappop(queue)
            cost = -negative_cost
            if cost != costs[node]:
                continue
            expanded.append(node)
            if node == goal:
                path, distance = [node], 0.0
                while node != start:
                    node, length = parent[node]
                    distance += length
                    path.append(node)
                return Result(True, path[::-1], distance, cost, expanded)
            for neighbor, edge in self.neighbors[node]:
                new = cost + edge.travel_minutes
                if new < costs.get(neighbor, inf):
                    costs[neighbor] = new
                    parent[neighbor] = (node, edge.distance_km)
                    h = (
                        self.min_per_unit * self.straight(neighbor, goal)
                        if algorithm == "astar"
                        else 0
                    )
                    heappush(queue, (new + h, -new, neighbor))
        return Result(False, [], None, None, expanded)

    def through(self, start, stops, nearest=False, algorithm="astar"):
        remaining = list(stops)
        path, order, explored = [start], [], []
        minutes = km = 0.0
        while remaining:
            candidates = remaining if nearest else remaining[:1]
            legs = [
                (self.route(path[-1], stop, algorithm), stop) for stop in candidates
            ]
            feasible = [(r.travel_minutes, stop, r) for r, stop in legs if r.reachable]
            if not feasible:
                raise ValueError("A requested stop is unreachable.")
            _, stop, leg = min(feasible, key=lambda entry: entry[:2])
            path.extend(leg.node_ids[1:])
            minutes += leg.travel_minutes
            km += leg.distance_km
            explored.extend(leg.expanded_ids)
            order.append(stop)
            remaining.remove(stop)
        return order, Result(True, path, km, minutes, explored)

    def compare(self, start, stops):
        """Measure both searches on the same stop order and frozen graph."""
        rows = []
        for algorithm in ("dijkstra", "astar"):
            samples = []
            for _ in range(5):
                begin = perf_counter_ns()
                _, result = self.through(start, stops, algorithm=algorithm)
                samples.append((perf_counter_ns() - begin) / 1000)
            rows.append(
                dict(
                    algorithm=algorithm,
                    minutes=result.travel_minutes,
                    expanded=len(result.expanded_ids),
                    microseconds=median(samples),
                    expanded_ids=list(dict.fromkeys(result.expanded_ids)),
                    node_ids=result.node_ids,
                )
            )
        return rows


def route(city, start, goal, algorithm="astar"):
    return Router(city).route(start, goal, algorithm)
