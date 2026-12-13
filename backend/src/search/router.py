from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.search import service
from src.search.schemas import SearchResponse

router = APIRouter(prefix="/search", tags=["Search"])


@router.get("", response_model=SearchResponse)
def search(
    from_stop: int = Query(description="Start stop id", examples=[1]),
    to_stop: int = Query(description="Destination stop id", examples=[14]),
    db: Session = Depends(get_db),
):
    """Find buses between two stops: direct first, then routes with 1-2 changes. Public."""
    return service.search_routes(db, from_stop, to_stop)