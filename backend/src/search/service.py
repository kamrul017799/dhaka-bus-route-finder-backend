"""Route search: load the network, find routes, add fares, log the search."""
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from src.buses.models import Bus
from src.search.fare import fare_for, journey_fare
from src.search.graph import Network, find_routes
from src.search.models import SearchLog
from src.search.schemas import RideOut, RouteOption, SearchResponse
from src.stops.models import Stop
from src.stops.schemas import StopOut


def load_network(db: Session) -> Network:
    """Read every active bus with its ordered stops and build the search graph."""
    buses = db.scalars(
        select(Bus).where(Bus.is_active.is_(True)).options(selectinload(Bus.route_stops))
    ).all()
    return Network.from_buses(
        [
            {
                "id": bus.id,
                "name": bus.name,
                "route_label": bus.route_label,
                "is_bidirectional": bus.is_bidirectional,
                "stops": [(rs.stop_id, rs.distance_to_next_km) for rs in bus.route_stops],
            }
            for bus in buses
        ]
    )


def search_routes(db: Session, from_stop_id: int, to_stop_id: int) -> SearchResponse:
    if from_stop_id == to_stop_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Choose two different stops")
    stops = {s.id: s for s in db.scalars(select(Stop))}
    for stop_id in (from_stop_id, to_stop_id):
        if stop_id not in stops:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Stop {stop_id} not found")

    journeys = find_routes(load_network(db), from_stop_id, to_stop_id)

    db.add(SearchLog(from_stop_id=from_stop_id, to_stop_id=to_stop_id))  # for the admin dashboard
    db.commit()

    routes = []
    for rank, journey in enumerate(journeys, start=1):
        rides = [
            RideOut(
                bus_id=ride.line.bus_id,
                bus_name=ride.line.bus_name,
                route_label=ride.line.route_label,
                from_stop=stops[ride.from_stop].name_en,
                to_stop=stops[ride.to_stop].name_en,
                distance_km=round(ride.distance_km, 1),
                fare=fare_for(ride),
                stops=[StopOut.model_validate(stops[sid]) for sid in ride.stop_ids],
            )
            for ride in journey.rides
        ]
        routes.append(
            RouteOption(
                rank=rank,
                transfers=journey.transfers,
                transfer_stops=[stops[r.to_stop].name_en for r in journey.rides[:-1]],
                total_distance_km=round(journey.distance_km, 1),
                total_fare=journey_fare(journey),
                rides=rides,
            )
        )

    if not routes:
        message = "No bus route found between these stops yet."
    elif routes[0].transfers == 0:
        message = f"{len(routes)} route(s) found. Direct bus available."
    else:
        message = f"{len(routes)} route(s) found. No direct bus: change at {', '.join(routes[0].transfer_stops)}."

    return SearchResponse(
        from_stop=StopOut.model_validate(stops[from_stop_id]),
        to_stop=StopOut.model_validate(stops[to_stop_id]),
        count=len(routes),
        message=message,
        routes=routes,
    )