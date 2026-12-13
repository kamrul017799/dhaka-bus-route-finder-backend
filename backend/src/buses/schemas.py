from typing import Literal

from pydantic import BaseModel, Field

from src.stops.schemas import StopOut


class BusCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    route_label: str = Field(min_length=2, max_length=200, examples=["Mirpur 10 - Motijheel"])
    transport_type: Literal["bus", "metro"] = "bus"
    is_bidirectional: bool = True
    is_active: bool = True


class BusUpdate(BaseModel):
    """All fields optional: send only what changes."""

    name: str | None = Field(default=None, min_length=2, max_length=100)
    route_label: str | None = Field(default=None, min_length=2, max_length=200)
    transport_type: Literal["bus", "metro"] | None = None
    is_bidirectional: bool | None = None
    is_active: bool | None = None


class BusOut(BaseModel):
    id: int
    name: str
    route_label: str
    transport_type: str
    is_bidirectional: bool
    is_active: bool

    model_config = {"from_attributes": True}


class RouteStopOut(BaseModel):
    sequence: int
    distance_to_next_km: float | None
    stop: StopOut

    model_config = {"from_attributes": True}


class BusDetail(BusOut):
    """A bus with its stops in order."""

    route_stops: list[RouteStopOut]


class BusStopsUpdate(BaseModel):
    """The bus's full stop list, in travel order."""

    stop_ids: list[int] = Field(min_length=2, examples=[[1, 2, 3, 5]])