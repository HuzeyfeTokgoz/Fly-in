"""Turn-by-turn planning of drone routes over the graph.

Each drone searches the graph in *time*: a search state is a hub plus
the turn the drone stands in it, so waiting is just another transition.
Every route found is written into the reservation table, and the next
drone sees those bookings as occupied space.
"""

import heapq
from dataclasses import dataclass, field

from src.error import UnsolvableMapError
from src.graph import Edge, Graph

State = tuple[str, int]

Origin = tuple[State, Edge | None] | None


@dataclass
class Step:
    """One entry of the output: where a drone is on a given turn."""

    turn: int
    place: str


@dataclass
class Plan:
    """The route of a single drone: printed steps, plus hub-turn pairs."""

    steps: list[Step] = field(default_factory=list)
    route: list[tuple[str, int]] = field(default_factory=list)


class ReservationTable:
    """Who occupies what, turn by turn."""

    def __init__(self, graph: Graph) -> None:
        """Open an empty ledger over the hubs and links of `graph`."""
        self.graph = graph
        self._hub_loads: dict[State, int] = {}
        self._link_loads: dict[tuple[str, int], int] = {}

    def hub_has_room(self, hub: str, turn: int) -> bool:
        """Tell whether one more drone fits in `hub` on `turn`."""
        load = self._hub_loads.get((hub, turn), 0)
        return self.graph.hubs[hub].can_accept(load)

    def link_has_room(self, edge: Edge, turn: int) -> bool:
        """Tell whether one more drone fits on `edge` on `turn`."""
        load = self._link_loads.get((edge.edge_name(), turn), 0)
        return load < edge.max_link_capacity

    def book_hub(self, hub: str, turn: int) -> None:
        """Record one drone standing in `hub` at the end of `turn`."""
        self._hub_loads[(hub, turn)] = self._hub_loads.get((hub, turn), 0) + 1

    def book_plan(self, plan: Plan) -> None:
        """Book every hub-turn and link-turn `plan` relies on."""
        route = plan.route
        for index, (hub, turn) in enumerate(route):
            if index + 1 == len(route):
                self.book_hub(hub, turn)
                return
            target, arrival = route[index + 1]
            departure = arrival - (self.graph.move_cost(target) - 1)
            for held in range(turn, departure):
                self.book_hub(hub, held)
            edge = self.graph.edge_between(hub, target)
            key = (edge.edge_name(), departure)
            self._link_loads[key] = self._link_loads.get(key, 0) + 1


class PathFinder:
    """Plans drones one by one over a shared reservation table."""

    def __init__(self, graph: Graph) -> None:
        """Prepare a planner over `graph` with an empty ledger."""
        self.graph = graph
        self.reservations = ReservationTable(graph)
        self.max_turn = self.horizon(1)

    def horizon(self, nb_drones: int) -> int:
        """Return the turn at which the search gives up.

        A drone may have to let the whole fleet through ahead of it, and
        crossing the map costs at most two turns per hub, so no schedule
        can reach 2 * (drones + hubs). The margin keeps the bound clear
        of that exact figure.
        """
        return 2 * (nb_drones + len(self.graph.hubs)) + 10

    def plan_all(self, nb_drones: int, start: str, end: str) -> list[Plan]:
        """Plan every drone in turn, booking each route as it is found."""
        if end not in self.graph.reachable_from(start):
            raise UnsolvableMapError(
                f"no route joins '{start}' to '{end}': the map is "
                "disconnected, or every route through it is blocked")

        self.max_turn = self.horizon(nb_drones)
        plans: list[Plan] = []
        for drone_id in range(1, nb_drones + 1):
            plan = self.plan_one(start, end)
            if plan is None:
                raise UnsolvableMapError(
                    f"drone D{drone_id} cannot reach '{end}' within "
                    f"{self.max_turn} turns")
            self.reservations.book_plan(plan)
            plans.append(plan)
        return plans

    def plan_one(self, start: str, end: str) -> Plan | None:
        """Search the earliest route from `start` to `end`, or None.

        The frontier is ordered by arrival turn first, so the first route
        that reaches `end` is the earliest one available to this drone.
        `plain_zones` counts the zones of the route that are *not*
        priority ones. It only breaks ties between routes arriving on
        the same turn, which is how a priority zone is preferred without
        ever costing a turn.
        """
        frontier: list[tuple[int, int, str]] = [(0, 0, start)]
        origin: dict[State, Origin] = {(start, 0): None}
        best_plain: dict[State, int] = {(start, 0): 0}

        while frontier:
            turn, plain_zones, hub = heapq.heappop(frontier)
            state = (hub, turn)
            if plain_zones > best_plain[state]:
                continue
            if hub == end:
                return self._build_plan(origin, state)
            if turn >= self.max_turn:
                continue

            if self.reservations.hub_has_room(hub, turn + 1):
                waited = (hub, turn + 1)
                known = best_plain.get(waited)
                if known is None or plain_zones < known:
                    best_plain[waited] = plain_zones
                    origin[waited] = (state, None)
                    heapq.heappush(frontier, (turn + 1, plain_zones, hub))

            for edge in self.graph.adjacency[hub]:
                arrival = self._arrival_turn(state, edge)
                if arrival is None:
                    continue
                target = edge.other(hub)
                landed = (target, arrival)
                plain = plain_zones + self._plain_cost(target)
                known = best_plain.get(landed)
                if known is None or plain < known:
                    best_plain[landed] = plain
                    origin[landed] = (state, edge)
                    heapq.heappush(frontier, (arrival, plain, target))

        return None

    def _plain_cost(self, name: str) -> int:
        """Return 0 for a priority zone and 1 for every other zone.

        Counting the zones that are *not* priority is what lets the
        search keep preferring the smaller number, as it does for turns.
        """
        if self.graph.is_priority(name):
            return 0
        return 1

    def _arrival_turn(self, state: State, edge: Edge) -> int | None:
        """Return the turn a drone lands on after crossing `edge`.

        None when the move is not allowed at all: the far hub is blocked,
        the link is full on the departure turn, or the hub has no room on
        the arrival turn.
        """
        hub, turn = state
        target = edge.other(hub)
        if self.graph.is_blocked(target):
            return None
        departure = turn + 1
        arrival = turn + self.graph.move_cost(target)
        if not self.reservations.link_has_room(edge, departure):
            return None
        if not self.reservations.hub_has_room(target, arrival):
            return None
        return arrival

    def _build_plan(self, origin: dict[State, Origin], end: State) -> Plan:
        """Walk the origin chain back from `end` and build the plan.

        Only the turns the drone actually moves become steps. A move into
        a restricted zone spans two turns and so yields two: the
        connection on the departure turn, then the hub on arrival.
        """
        chain: list[tuple[State, Edge | None]] = []
        state: State | None = end
        while state is not None:
            came_from = origin[state]
            chain.append((state, came_from[1] if came_from else None))
            state = came_from[0] if came_from else None
        chain.reverse()

        plan = Plan()
        for reached, edge in chain:
            hub, turn = reached
            if edge is None:
                if not plan.route:
                    plan.route.append((hub, turn))
                continue
            plan.route.append((hub, turn))
            if self.graph.move_cost(hub) > 1:
                plan.steps.append(Step(turn - 1, edge.edge_name()))
            plan.steps.append(Step(turn, hub))
        return plan
