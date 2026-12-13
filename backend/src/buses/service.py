"""Business logic for buses and their ordered stop lists."""
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.buses.models import Bus, RouteStop
from src.buses.schemas import BusCreate, BusUpdate
from src.core.geo import haversine_km
from src.stops.models import Stop


def list_buses(db: Session) -> list[Bus]:
    return list(db.scalars(select(Bus).order_by(Bus.name)))


def get_bus_or_404(db: Session, bus_id: int) -> Bus:
    bus = db.get(Bus, bus_id)
    if bus is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bus not found")
    return bus


def create_bus(db: Session, data: BusCreate) -> Bus:
    bus = Bus(**data.model_dump())
    db.add(bus)
    db.commit()
    db.refresh(bus)
    return bus


def update_bus(db: Session, bus: Bus, data: BusUpdate) -> Bus:
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(bus, key, value)
    db.commit()
    db.refresh(bus)
    return bus


def delete_bus(db: Session, bus: Bus) -> None:
    db.delete(bus)  # its route_stops are deleted too (cascade)
    db.commit()


def set_bus_stops(db: Session, bus: Bus, stop_ids: list[int]) -> Bus:
    """Replace the bus's stop list and recalculate distances between neighbours."""
    for prev, nxt in zip(stop_ids, stop_ids[1:]):
        if prev == nxt:
            raise HTTPException(status_code=422, detail=f"Stop {prev} is repeated twice in a row")

    stops = {stop.id: stop for stop in db.scalars(select(Stop).where(Stop.id.in_(stop_ids)))}
    missing = sorted(set(stop_ids) - set(stops))
    if missing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Stop id(s) not found: {missing}")

    bus.route_stops.clear()
    db.flush()  # remove the old list before adding the new one
    for seq, stop_id in enumerate(stop_ids, start=1):
        distance = None
        if seq < len(stop_ids):
            a, b = stops[stop_id], stops[stop_ids[seq]]
            distance = round(haversine_km(a.latitude, a.longitude, b.latitude, b.longitude), 3)
        bus.route_stops.append(RouteStop(stop_id=stop_id, sequence=seq, distance_to_next_km=distance))
    db.commit()
    db.refresh(bus)
    return bus