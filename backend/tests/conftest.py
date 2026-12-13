"""Shared test setup: a fresh in-memory database for every test, never your real one."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import src.models  # noqa: F401
from src.buses.models import Bus, RouteStop
from src.core.database import Base, get_db
from src.core.security import hash_password
from src.main import app
from src.stops.models import Stop
from src.users.models import User


@pytest.fixture
def db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()


@pytest.fixture
def client(db):
    """API client that uses the test database instead of PostgreSQL."""
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def sample_data(db):
    """A tiny network: Bus A  1-2-3-4,  Bus B  5-2-3,  Bus C  6-3 (one-way).  Stop 7 has no bus."""
    coords = {1: (23.80, 90.36), 2: (23.79, 90.37), 3: (23.78, 90.38), 4: (23.77, 90.39),
              5: (23.81, 90.40), 6: (23.76, 90.41), 7: (23.70, 90.45)}
    names = {1: "Mirpur 10", 2: "Farmgate", 3: "Shahbag", 4: "Motijheel", 5: "Mohakhali", 6: "Science Lab", 7: "Lonely Stop"}
    for sid, (lat, lng) in coords.items():
        db.add(Stop(id=sid, name_en=names[sid], latitude=lat, longitude=lng))
    buses = [(1, "Bus A", [1, 2, 3, 4], True), (2, "Bus B", [5, 2, 3], True), (3, "Bus C", [6, 3], False)]
    for bid, name, stop_ids, both_ways in buses:
        db.add(Bus(id=bid, name=name, route_label=f"{name} route", is_bidirectional=both_ways))
        for seq, sid in enumerate(stop_ids, start=1):
            db.add(RouteStop(bus_id=bid, stop_id=sid, sequence=seq, distance_to_next_km=2.0 if seq < len(stop_ids) else None))
    db.commit()
    return names


@pytest.fixture
def admin_headers(client, db):
    db.add(User(name="Admin", email="admin@test.com", hashed_password=hash_password("adminpass123"), role="admin"))
    db.commit()
    token = client.post("/api/auth/login", data={"username": "admin@test.com", "password": "adminpass123"}).json()
    return {"Authorization": f"Bearer {token['access_token']}"}