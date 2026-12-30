# RouteDispatch team starter

UCP Artificial Intelligence, Project 8. This branch starts with a working Python desktop map, a weighted SQLite city, a simulation clock and ten tests. The first delivery reaches Campus Gate at minute 4 and Model Town at minute 10.

## Start on Windows

Extract or clone into a permanent folder. Open the folder in VS Code and run in PowerShell:

```powershell
.\Start_RouteDispatch.cmd
```

The launcher sets up Python 3.11. Once it has run, use `.\.venv\Scripts\python.exe -m pytest -q` to test the starter.

## Team workflow

Fork SMPanther/RouteDispatch into your own GitHub account. Fetch the latest `main` from SMPanther/RouteDispatch before starting your feature branch. Aliyan and Ryaan push to their own forks. Umer can push a feature branch to the group repo. For each pull request choose **SMPanther/RouteDispatch → main** as the base. The [completed app](https://github.com/SMPanther/RouteDispatch/tree/reference/complete) is saved on `reference/complete`.

| Merge order | Owner | Feature branch | Work |
|---|---|---|---|
| 1 | Aliyan | feat/ai-routing | Python Dijkstra and A*, nearest-neighbour multi-stop routing, ordered paths, performance comparisons and tests |
| 2 | Ryaan | feat/dispatch-data | SQLite, roles, driver and vehicle assignment, traffic, relocation, trip events, API and reports |
| 3 | Umer | feat/map-desktop | Desktop integration, road picking, adding and dragging drivers, map overlays, route directions, optional animation and offline export |

Aliyan can start immediately. Ryaan bases the dispatch integration on the routing merge. Umer integrates the desktop after both service modules land. The personal handoff ZIPs include the exact files and PowerShell commands for each stage. Review and test changes on your own account. The final submissions and commit history are the team's responsibility.
