from src.search.fare import ride_fare


def test_minimum_fare_for_short_rides():
    assert ride_fare(1.0, rate=2.70, minimum=10) == 10  # 2.70 would be below the minimum


def test_fare_is_distance_times_rate_rounded():
    assert ride_fare(10.0, rate=2.70, minimum=10) == 27
    assert ride_fare(5.9, rate=2.70, minimum=10) == 16  # 15.93 rounds to 16


def test_zero_distance_still_pays_minimum():
    assert ride_fare(0, rate=2.70, minimum=10) == 10