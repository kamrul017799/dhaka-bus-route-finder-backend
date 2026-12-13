"""Loads the bus network from the database for the route search."""
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from src.buses.models import Bus, RouteStop
from src.search.graph import Network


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