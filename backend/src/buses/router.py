from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from src.buses import service
from src.buses.schemas import BusCreate, BusDetail, BusOut, BusStopsUpdate, BusUpdate
from src.core.database import get_db
from src.core.dependencies import require_admin

router = APIRouter(prefix="/buses", tags=["Buses"])


@router.get("", response_model=list[BusOut])
def list_buses(db: Session = Depends(get_db)):
    """List all buses. Public."""
    return service.list_buses(db)


@router.get("/{bus_id}", response_model=BusDetail)
def get_bus(bus_id: int, db: Session = Depends(get_db)):
    """Get one bus with its stops in order. Public."""
    return service.get_bus_or_404(db, bus_id)


@router.post("", response_model=BusOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)])
def create_bus(data: BusCreate, db: Session = Depends(get_db)):
    """Add a bus (then set its stops with PUT /buses/{id}/stops). Admin only."""
    return service.create_bus(db, data)


@router.put("/{bus_id}", response_model=BusOut, dependencies=[Depends(require_admin)])
def update_bus(bus_id: int, data: BusUpdate, db: Session = Depends(get_db)):
    """Change a bus's details. Admin only."""
    return service.update_bus(db, service.get_bus_or_404(db, bus_id), data)


@router.delete("/{bus_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_admin)])
def delete_bus(bus_id: int, db: Session = Depends(get_db)):
    """Delete a bus and its stop list. Admin only."""
    service.delete_bus(db, service.get_bus_or_404(db, bus_id))


@router.put("/{bus_id}/stops", response_model=BusDetail, dependencies=[Depends(require_admin)])
def set_bus_stops(bus_id: int, data: BusStopsUpdate, db: Session = Depends(get_db)):
    """Replace the bus's stop list (stop ids in travel order). Admin only."""
    return service.set_bus_stops(db, service.get_bus_or_404(db, bus_id), data.stop_ids)