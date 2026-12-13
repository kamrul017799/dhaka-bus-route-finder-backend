from pydantic import BaseModel

from src.stops.schemas import StopOut


class RideOut(BaseModel):
    """One bus ride inside a route."""

    bus_id: int
    bus_name: str
    route_label: str
    from_stop: str
    to_stop: str
    distance_km: float
    fare: int
    stops: list[StopOut]  # every stop on this ride, in order (for the map)


class RouteOption(BaseModel):
    rank: int
    transfers: int
    transfer_stops: list[str]
    total_distance_km: float
    total_fare: int
    rides: list[RideOut]


class SearchResponse(BaseModel):
    from_stop: StopOut
    to_stop: StopOut
    count: int
    message: str
    routes: list[RouteOption]