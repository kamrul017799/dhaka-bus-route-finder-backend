"""Business logic for bus stops."""
import difflib

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.buses.models import RouteStop
from src.stops.models import Stop
from src.stops.schemas import StopCreate, StopUpdate


def list_stops(db: Session, q: str | None = None, limit: int = 100) -> list[Stop]:
    query = select(Stop).order_by(Stop.name_en).limit(limit)
    if q:
        pattern = f"%{q.strip()}%"
        query = query.where(Stop.name_en.ilike(pattern) | Stop.name_bn.ilike(pattern))
    return list(db.scalars(query))


def autocomplete(db: Session, q: str, limit: int = 8) -> list[Stop]:
    """Suggestions while typing: names that start with / contain the text first,
    then close spellings (so "farmget" still finds Farmgate)."""
    text = q.strip().lower()
    stops = list(db.scalars(select(Stop).order_by(Stop.name_en)))
    starts = [s for s in stops if s.name_en.lower().startswith(text) or (s.name_bn or "").startswith(q.strip())]
    contains = [s for s in stops if s not in starts and (text in s.name_en.lower() or q.strip() in (s.name_bn or ""))]
    results = starts + contains
    if len(results) < limit:
        by_name = {s.name_en.lower(): s for s in stops if s not in results}
        close = difflib.get_close_matches(text, list(by_name), n=limit, cutoff=0.6)
        results += [by_name[name] for name in close]
    return results[:limit]


def get_stop_or_404(db: Session, stop_id: int) -> Stop:
    stop = db.get(Stop, stop_id)
    if stop is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stop not found")
    return stop


def _check_name_free(db: Session, name: str, ignore_id: int | None = None) -> None:
    existing = db.scalar(select(Stop).where(func.lower(Stop.name_en) == name.lower()))
    if existing and existing.id != ignore_id:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"A stop named '{name}' already exists")


def create_stop(db: Session, data: StopCreate) -> Stop:
    _check_name_free(db, data.name_en)
    stop = Stop(**data.model_dump())
    db.add(stop)
    db.commit()
    db.refresh(stop)
    return stop


def update_stop(db: Session, stop: Stop, data: StopUpdate) -> Stop:
    changes = data.model_dump(exclude_unset=True)  # only the fields that were sent
    if "name_en" in changes:
        _check_name_free(db, changes["name_en"], ignore_id=stop.id)
    for key, value in changes.items():
        setattr(stop, key, value)
    db.commit()
    db.refresh(stop)
    return stop


def delete_stop(db: Session, stop: Stop) -> None:
    used_by = db.scalar(select(func.count()).select_from(RouteStop).where(RouteStop.stop_id == stop.id))
    if used_by:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"'{stop.name_en}' is used by {used_by} bus route stop(s). Remove it from those buses first.",
        )
    db.delete(stop)
    db.commit()