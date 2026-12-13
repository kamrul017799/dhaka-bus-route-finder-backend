"""Route finding on the bus network.

The network is a graph:
  - nodes = bus stops
  - a "ride" = getting on one bus at a stop and getting off at any later stop of that bus

Three searches:
  - find_direct:            one bus from A to B
  - find_fewest_transfers:  BFS - the smallest number of buses (max 3 buses = 2 changes)
  - find_shortest_distance: Dijkstra - the fewest kilometres (also max 3 buses)

This file has no database code, so it is easy to test.
"""
import heapq
import itertools
from collections import defaultdict
from dataclasses import dataclass

MAX_RIDES = 3  # at most 3 buses = at most 2 changes


@dataclass(frozen=True)
class Line:
    """One bus in ONE direction: its stops in order and the running distance."""

    bus_id: int
    bus_name: str
    route_label: str
    stop_ids: tuple[int, ...]
    cum_km: tuple[float, ...]  # cum_km[i] = km from the first stop to stop i


@dataclass(frozen=True)
class Ride:
    """Get on `line` at position `board`, get off at position `alight`."""

    line: Line
    board: int
    alight: int

    @property
    def from_stop(self) -> int:
        return self.line.stop_ids[self.board]

    @property
    def to_stop(self) -> int:
        return self.line.stop_ids[self.alight]

    @property
    def stop_ids(self) -> tuple[int, ...]:
        return self.line.stop_ids[self.board : self.alight + 1]

    @property
    def distance_km(self) -> float:
        return self.line.cum_km[self.alight] - self.line.cum_km[self.board]


@dataclass(frozen=True)
class Journey:
    """A full trip: one or more rides; the passenger changes bus between them."""

    rides: tuple[Ride, ...]

    @property
    def transfers(self) -> int:
        return len(self.rides) - 1

    @property
    def distance_km(self) -> float:
        return sum(ride.distance_km for ride in self.rides)

    @property
    def key(self) -> tuple:
        """Identifies a journey: which bus, from where, to where."""
        return tuple((r.line.bus_id, r.from_stop, r.to_stop) for r in self.rides)


class Network:
    """All bus lines, plus a quick index: which lines pass each stop?"""

    def __init__(self, lines: list[Line]):
        self.lines = lines
        self.at_stop: dict[int, list[tuple[Line, int]]] = defaultdict(list)
        for line in lines:
            for position, stop_id in enumerate(line.stop_ids):
                self.at_stop[stop_id].append((line, position))

    @classmethod
    def from_buses(cls, buses: list[dict]) -> "Network":
        """buses: [{"id", "name", "route_label", "is_bidirectional", "stops": [(stop_id, km_to_next), ...]}]"""
        lines = []
        for bus in buses:
            stop_ids = [stop_id for stop_id, _ in bus["stops"]]
            gaps = [km or 0.0 for _, km in bus["stops"][:-1]]  # km between neighbours
            if len(stop_ids) < 2:
                continue
            lines.append(_make_line(bus, stop_ids, gaps))
            if bus.get("is_bidirectional", True):  # the same road, the other way
                lines.append(_make_line(bus, stop_ids[::-1], gaps[::-1]))
        return cls(lines)

    def rides_from(self, stop_id: int):
        """Every possible ride starting at this stop."""
        for line, i in self.at_stop.get(stop_id, []):
            for j in range(i + 1, len(line.stop_ids)):
                yield Ride(line, i, j)


def _make_line(bus: dict, stop_ids: list[int], gaps: list[float]) -> Line:
    cum = [0.0]
    for km in gaps:
        cum.append(cum[-1] + km)
    return Line(bus["id"], bus["name"], bus["route_label"], tuple(stop_ids), tuple(cum))


# ---------- 1. Direct buses ----------

def find_direct(net: Network, start: int, end: int) -> list[Journey]:
    """Buses that pass `start` and later `end`, in that order."""
    journeys = []
    for line, i in net.at_stop.get(start, []):
        if end in line.stop_ids[i + 1 :]:
            j = line.stop_ids.index(end, i + 1)
            journeys.append(Journey((Ride(line, i, j),)))
    return journeys


# ---------- 2. BFS: fewest buses ----------

def find_fewest_transfers(net: Network, start: int, end: int, max_rides: int = MAX_RIDES) -> list[Journey]:
    """Breadth-first search, one level per bus taken.

    Level 1 = every stop reachable with 1 bus, level 2 = with 2 buses, ...
    Stops at the first level that reaches `end`, so the result always uses the fewest buses.
    """
    first_level = {start: 0}  # the level at which each stop was first reached
    frontier = [(start, ())]  # (stop we are at, rides so far)

    for level in range(1, max_rides + 1):
        found, next_frontier = [], []
        for stop, rides in frontier:
            last_bus = rides[-1].line.bus_id if rides else None
            for ride in net.rides_from(stop):
                if ride.line.bus_id == last_bus:  # "changing" to the same bus is not a change
                    continue
                if ride.to_stop == end:
                    found.append(Journey(rides + (ride,)))
                elif first_level.get(ride.to_stop, level) >= level:  # not reached earlier with fewer buses
                    first_level[ride.to_stop] = level
                    next_frontier.append((ride.to_stop, rides + (ride,)))
        if found:
            return found
        frontier = next_frontier
    return []


# ---------- 3. Dijkstra: shortest distance ----------

def find_shortest_distance(net: Network, start: int, end: int, max_rides: int = MAX_RIDES) -> Journey | None:
    """Dijkstra's algorithm: always expand the trip with the fewest km so far.

    The first time we take `end` out of the queue, no shorter trip can exist.
    """
    counter = itertools.count()  # tie-breaker so the heap never compares journeys
    queue = [(0.0, next(counter), start, ())]  # (km so far, tie, stop, rides)
    done = set()  # (stop, buses used) states already finished

    while queue:
        km, _, stop, rides = heapq.heappop(queue)
        if stop == end and rides:
            return Journey(rides)
        state = (stop, len(rides))
        if state in done:
            continue
        done.add(state)
        if len(rides) == max_rides:
            continue
        last_bus = rides[-1].line.bus_id if rides else None
        for ride in net.rides_from(stop):
            if ride.line.bus_id != last_bus:
                heapq.heappush(queue, (km + ride.distance_km, next(counter), ride.to_stop, rides + (ride,)))
    return None


# ---------- Put it together ----------

def find_routes(net: Network, start: int, end: int, max_results: int = 5) -> list[Journey]:
    """Direct buses first; search for transfers only when fewer than 3 direct buses exist."""
    if start == end:
        return []
    candidates = find_direct(net, start, end)
    if len(candidates) < 3:
        candidates += find_fewest_transfers(net, start, end)
        shortest = find_shortest_distance(net, start, end)
        if shortest:
            candidates.append(shortest)

    unique = {journey.key: journey for journey in candidates}.values()  # remove duplicates
    ranked = sorted(unique, key=lambda j: (j.transfers, j.distance_km))
    if ranked:  # drop silly detours: much longer than the best trip with the same number of changes
        best = {}
        for j in ranked:
            best.setdefault(j.transfers, j.distance_km)
        ranked = [j for j in ranked if j.distance_km <= best[j.transfers] * 1.5 + 0.5]
    return ranked[:max_results]