from itertools import permutations
import pytest
from app.models.city import City, Node, Road
from app.services.routing import Router


def graph(delay=1):
    nodes = {
        key: Node(key, x, y)
        for key, x, y in [
            ("A", 0, 0),
            ("B", 1, 0),
            ("C", 0, 1),
            ("D", 1, 1),
            ("E", 2, 2),
        ]
    }
    edges = [
        Road("A", "B", 2, 60),
        Road("B", "D", 2, 60, delay),
        Road("A", "C", 3, 60),
        Road("C", "D", 3, 60),
    ]
    return Router(City(nodes, edges))


@pytest.mark.parametrize("algorithm", ["astar", "dijkstra"])
def test_best_route_and_reconstruction(algorithm):
    result = graph().route("A", "D", algorithm)
    assert result.node_ids == ["A", "B", "D"]
    assert (result.travel_minutes, result.distance_km) == (4, 4)


def test_traffic_reroutes():
    assert graph(4).route("A", "D").node_ids == ["A", "C", "D"]


def test_unreachable_and_zero_length():
    assert not graph().route("A", "E").reachable
    assert graph().route("A", "A").travel_minutes == 0


def test_equal_time_for_every_connected_pair():
    router = graph(3)
    for start, end in permutations("ABCD", 2):
        assert (
            router.route(start, end, "dijkstra").travel_minutes
            == router.route(start, end).travel_minutes
        )


def test_nearest_neighbor_improves_input_order():
    router = graph()
    order, tour = router.through("A", ["D", "B"], nearest=True)
    assert order == ["B", "D"]
    assert tour.node_ids == ["A", "B", "D"]
    assert tour.travel_minutes < router.through("A", ["D", "B"])[1].travel_minutes
    compare = router.compare("A", order)
    assert all(
        r["minutes"] == 4 and r["expanded"] >= 2 and r["microseconds"] >= 0
        for r in compare
    )


def test_unreachable_multi_stop():
    with pytest.raises(ValueError):
        graph().through("A", ["E", "D"], nearest=True)
