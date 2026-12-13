"""Fare rules (Dhaka city buses). The rate and minimum come from .env via settings."""
from src.core.config import settings
from src.search.graph import Journey, Ride


def ride_fare(distance_km: float, rate: float | None = None, minimum: int | None = None) -> int:
    """Fare for one bus ride: distance x rate, rounded to the nearest taka, never below the minimum."""
    rate = settings.fare_per_km if rate is None else rate
    minimum = settings.min_fare if minimum is None else minimum
    return max(minimum, round(distance_km * rate))


def journey_fare(journey: Journey) -> int:
    """Each bus charges separately, so a trip with a change pays two fares."""
    return sum(ride_fare(ride.distance_km) for ride in journey.rides)


def fare_for(ride: Ride) -> int:
    return ride_fare(ride.distance_km)