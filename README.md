# RouteDispatch

AI Project 8 at UCP. A Python desktop simulator for delivery and ride route optimization.
This foundation loads a weighted city from SQLite and follows one predefined trip. The UI and Flask API share the same Python city and simulation services.

## Windows setup (PowerShell, Python 3.12)

Run these commands from the folder containing main.py. Using the virtual environment's interpreter directly also works when PowerShell script activation is disabled.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe seed.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py
```

On macOS or Linux use `python3.12 -m venv .venv`, `cp .env.example .env`, and `.venv/bin/python` in the remaining commands. Opening the desktop window requires a graphical desktop. Codespaces can run the tests and API without displaying the desktop window.

## Try order 1042

Select **Step** to advance one simulated minute. D-03 reaches Campus Gate at 04:00 and Model Town at 10:00. **Run/Pause** controls automatic stepping. **1×** advances one simulated minute per real second. Scroll to zoom, drag to pan and use **Reset** to replay. The map toggle shows city intersections. The routing comparison will display measured results once Aliyan connects it. The starter opens directly into the demo; user accounts arrive with Ryaan's branch.

To inspect the initial demo snapshot, run the seed first, then start the optional Flask API in a second terminal:

```powershell
.\.venv\Scripts\python.exe -m flask --app app:create_app run
```

Open http://127.0.0.1:5000/api/demo . This endpoint always returns the starting fixture. The desktop clock runs in its own process. Running the desktop app does not require starting Flask.

## Team handoff

| Member | Owns next | Shared starting point |
|---|---|---|
| Umer | Desktop UI, clock, integration and optional animations | main.py, app/ui/, app/services/simulation.py |
| Aliyan | Python Dijkstra, A*, nearest-neighbour multi-stop routing, benchmarks and tests | Add app/services/routing.py and multistop.py. Consume City from app/models/city.py. |
| Ryaan | Extend SQLite schema and seed, auth, vehicles, customers, orders, transactional driver assignment and trip reports | app/models/store.py, seed.py and new app/api/ and app/services/ modules |

The two-way road weight is 60 × distance_km / speed_kmh × traffic_multiplier. Coordinates are in km; y increases down the map. Preserve existing node IDs and seed behavior as you extend the city. Aliyan's interface is route(city, start, goal, algorithm) returning reachable, node_ids, distance_km, travel_minutes and expanded_ids. Ryaan uses the travel time for pickup assignment. Umer joins the computed pickup and delivery paths at the pickup node and supplies them to Simulation. The fixture is replaced at integration. Each contributor should add their own feature tests and commit from their own GitHub account.
