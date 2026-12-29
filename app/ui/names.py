"""Display names for the demonstration city. Node IDs stay stable in SQLite."""

PLACES = [
    [
        "North Market",
        "Rose Garden",
        "Clock Tower",
        "Library",
        "Hill Road",
        "Museum",
        "Model Town",
    ],
    [
        "College Road",
        "University Hall",
        "Bookshop",
        "Town Hall",
        "West Bridge",
        "Canal Road",
        "East Bridge",
    ],
    [
        "Station Road",
        "Campus West",
        "Campus Gate",
        "Central Market",
        "Main Square",
        "Bakery",
        "East Market",
    ],
    [
        "Old Station",
        "Sports Hall",
        "College Park",
        "Garden Road",
        "Civic Park",
        "Post Office",
        "Clinic",
    ],
    [
        "West Depot",
        "South Gate",
        "Theatre",
        "Lake Road",
        "Park South",
        "Bus Station",
        "East Depot",
    ],
]
NAMES = {f"{x}-{y}": name for y, row in enumerate(PLACES) for x, name in enumerate(row)}


def place(node):
    return NAMES.get(node, str(node))


def status_text(order):
    if order["status"] == "pending":
        return "Waiting for a driver"
    if order["status"] == "assigned":
        return "Driver heading to pickup"
    if order["status"] == "picked_up":
        return "On the way to drop-off"
    return "Trip complete"
