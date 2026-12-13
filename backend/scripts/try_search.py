"""Try the route search from the terminal.

Run from the backend folder, with the venv active:
    python -m scripts.try_search "Mirpur 10" "Mohakhali"
"""
import sys

from sqlalchemy import select

import src.models  # noqa: F401
from src.core.database import SessionLocal
from src.search.graph import find_direct, find_fewest_transfers, find_routes, find_shortest_distance
from src.search.service import load_network
from src.stops.models import Stop


def describe(journey, names) -> str:
    parts = [
        f"{ride.line.bus_name}: {names[ride.from_stop]} -> {names[ride.to_stop]} ({ride.distance_km:.1f} km)"
        for ride in journey.rides
    ]
    return " | change | ".join(parts) + f"   = {journey.distance_km:.1f} km, {journey.transfers} change(s)"


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit('Usage: python -m scripts.try_search "FROM STOP" "TO STOP"')
    db = SessionLocal()
    try:
        names = {s.id: s.name_en for s in db.scalars(select(Stop))}
        ids = {name.lower(): stop_id for stop_id, name in names.items()}
        start, end = ids.get(sys.argv[1].lower()), ids.get(sys.argv[2].lower())
        if start is None or end is None:
            sys.exit("Unknown stop name. Check the spelling (see stops.csv).")
        net = load_network(db)
        print(f"\nNetwork: {len(net.lines)} lines (each bus counted once per direction)\n")

        print("1) Direct buses:")
        for j in find_direct(net, start, end) or []:
            print("   ", describe(j, names))
        print("2) BFS - fewest buses:")
        for j in find_fewest_transfers(net, start, end):
            print("   ", describe(j, names))
        print("3) Dijkstra - shortest distance:")
        shortest = find_shortest_distance(net, start, end)
        print("   ", describe(shortest, names) if shortest else "none")
        print("\nFINAL RESULTS (what the app will show):")
        results = find_routes(net, start, end)
        for n, j in enumerate(results, start=1):
            print(f"  {n}. {describe(j, names)}")
        if not results:
            print("  No route found.")
    finally:
        db.close()


if __name__ == "__main__":
    main()