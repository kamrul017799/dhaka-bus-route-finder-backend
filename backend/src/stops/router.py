from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.core.dependencies import require_admin
from src.stops import service
from src.stops.schemas import StopCreate, StopOut, StopUpdate

router = APIRouter(prefix="/stops", tags=["Stops"])


@router.get("", response_model=list[StopOut])
def list_stops(
    q: str | None = Query(default=None, description="Part of a stop name, English or Bangla"),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """List stops, optionally filtered by name. Public."""
    return service.list_stops(db, q, limit)


@router.get("/search", response_model=list[StopOut])
def autocomplete(
    q: str = Query(min_length=2, description="At least 2 letters, English or Bangla; small typos are OK"),
    limit: int = Query(default=8, ge=1, le=20),
    db: Session = Depends(get_db),
):
    """Stop suggestions for the search box. Public."""
    return service.autocomplete(db, q, limit)


# Must stay BELOW /search, otherwise "search" would be read as a stop id
@router.get("/{stop_id}", response_model=StopOut)
def get_stop(stop_id: int, db: Session = Depends(get_db)):
    """Get one stop. Public."""
    return service.get_stop_or_404(db, stop_id)


@router.post("", response_model=StopOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)])
def create_stop(data: StopCreate, db: Session = Depends(get_db)):
    """Add a stop. Admin only."""
    return service.create_stop(db, data)


@router.put("/{stop_id}", response_model=StopOut, dependencies=[Depends(require_admin)])
def update_stop(stop_id: int, data: StopUpdate, db: Session = Depends(get_db)):
    """Change a stop (send only the fields to change). Admin only."""
    return service.update_stop(db, service.get_stop_or_404(db, stop_id), data)


@router.delete("/{stop_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_admin)])
def delete_stop(stop_id: int, db: Session = Depends(get_db)):
    """Delete a stop that no bus uses. Admin only."""
    service.delete_stop(db, service.get_stop_or_404(db, stop_id))