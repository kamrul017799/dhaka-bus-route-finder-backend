from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

import src.models  # noqa: F401  (loads every model)
from src.auth.router import router as auth_router
from src.buses.router import router as buses_router
from src.core.config import settings
from src.core.database import get_db
from src.search.router import router as search_router
from src.stops.router import router as stops_router
from src.users.router import router as users_router

app = FastAPI(
    title=settings.app_name,
    description="Find buses, transfers and fares between stops in Dhaka.",
    version="0.4.0",
)

app.include_router(auth_router, prefix="/api")
app.include_router(users_router, prefix="/api")
app.include_router(stops_router, prefix="/api")
app.include_router(buses_router, prefix="/api")
app.include_router(search_router, prefix="/api")


@app.get("/api/health", tags=["Health"])
def health_check():
    """Simple check that the server is running."""
    return {"status": "ok", "message": "Dhaka Bus Route Finder API is running"}


@app.get("/api/health/db", tags=["Health"])
def database_check(db: Session = Depends(get_db)):
    """Check that the API can reach PostgreSQL."""
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="Database connection failed")
    return {"status": "ok", "database": "connected"}