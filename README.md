# RouteDispatch

UCP AI Project 8 · Delivery and Ride Route Optimization System. A Python desktop app with a schematic city, driver assignment, live traffic and multi-stop planning.

## Start on Windows

Extract the project into a permanent folder such as C:\VS Code\RouteDispatch-Fresh. Double-click **Start_RouteDispatch.cmd**, or open that folder in VS Code and run:

```powershell
.\Start_RouteDispatch.cmd
```

The launcher uses Python 3.11, installs packages into .venv on the first run and opens the desktop app. The first install needs internet access. The simulation runs locally. The app creates the SQLite city on startup and keeps trips when you reopen it.

## Try your first trip

1. Choose **Run the dispatch demo**. The first trip starts at Campus Gate and ends at Model Town. Mint shows the driver's path to pickup. Gold shows the delivery route.
2. Select **Start simulation** or **Step 1 minute**. On a fresh city the driver picks up at minute 4 and delivers at minute 10.
3. Select **New trip**, choose a pickup and a drop-off, then **Book trip**. **Add another drop-off** lets you build a multi-stop trip. An available driver is chosen by the shortest road time to pickup.
4. Use **View route details** for Dijkstra and A* results, search times, stop-order comparison and trip history. **Map options** includes explored intersections, optional driver animation, fit-to-city and offline interactive Plotly export.
5. Open **Manage** for road traffic, drivers and vehicles, or trip reports. Use a multiplier of 2 to double the travel time of a road. An occupied driver keeps the current edge's travel time and replans at the next intersection. Reports show elapsed order time, actual distance, and busy time as a share of time on shift.

### Edit the city on the map

- **Traffic:** click any road segment, including one under a highlighted route. Both ends appear by name. Choose Normal, Moderate or Heavy, or set an exact multiplier between 1× and 20×. The editor shows the minutes before and after. Select **Update road** to apply it. Bronze and red roads indicate congestion.
- **Add a driver:** select **Add driver** above the map, then click their starting location. Select **Add driver here** to generate an ID and use a free vehicle. If all vehicles are assigned, the app registers a simulated car. Enter a custom ID or choose a specific free vehicle if desired.
- **Move a driver:** drag a car or its label to another location. The preview shows the nearest named intersection. Release to save the new position. The clock pauses for editing. Active trips keep their driver, recalculate their route and record the move in trip history. A manual move adds no simulated driving time or distance. Press **Start simulation** to continue.
- **Read the routes:** use **Show route** to switch between the live driver route, A* and Dijkstra. The two algorithm previews cover pickup through all drop-offs at current traffic weights. Open **View route details → Route directions** for the named intersections in order. Map options still includes the explored-node overlay and optional driver animation.

Choose **Book as a customer** to create rides or deliveries and follow your own trips. With an admin running the clock in a second window the customer screen updates automatically.

| Local demo account | Password | Role |
|---|---|---|
| admin | DispatchDemo8! | Run the city and manage the fleet |
| customer | CampusDemo8! | Book and track personal trips |

The two demo buttons sign in to these seeded accounts. **Use another account** opens the username and password form. Passwords are hashed in SQLite.

## Team and code

| Member | Responsibility | Where to start |
|---|---|---|
| Umer | Python desktop interface, simulation controls, integration and optional animation | main.py and app/ui |
| Aliyan | Dijkstra, A*, nearest-neighbour routing and comparison | app/services/routing.py and tests/test_routing.py |
| Ryaan | SQLite, login, orders, fleet, dispatch, traffic, reports and API | app/models, app/services/dispatch.py, app/api and seed.py |

## Manual setup and tests

```powershell
py -3.11 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
& $py seed.py
& $py -m pytest -q
& $py main.py
```

On Linux or macOS use python3 -m venv .venv and .venv/bin/python. To start a fresh demo without losing your trips, set ROUTEDISPATCH_DB in .env to a new SQLite filename and reopen the app. Use File > Open Folder in VS Code and select .venv as the Python interpreter if you use its Run button.

## Optional local API

The Flask API uses the same Python services and SQLite database. Start it with python -m flask --app app:create_app run. Use HTTP Basic authentication with a demo account on localhost. GET /api/orders lists visible orders. POST /api/orders accepts {"kind":"Ride","pickup":"2-2","stops":["6-0","4-3"]}. GET /api/orders/1042 shows a trip snapshot. Admins may POST /api/clock with {"minutes":1}, POST /api/traffic with {"from_id":"0-0","to_id":"1-0","multiplier":2}, and GET /api/reports. GET /api/demo returns the original demo fixture.
