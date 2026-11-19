"""Graph model built on top of the parsed hubs and connections."""

from dataclasses import dataclass

from src.map_parser import Connection, Hub, ZoneType


@dataclass
class Edge:
    """An undirected link between two hubs.

    The source/target order is only the order the map was read in and
    carries no meaning.
    """

    source: str
    target: str
    max_link_capacity: int = 1

    def edge_name(self) -> str:
        """Return the printable link name, as used in the output format."""
        return f"{self.source}-{self.target}"

    def other(self, name: str) -> str:
        """Return the end of the link that is not `name`.

        Raises:
            ValueError: if `name` is not one of the two ends.
        """
        if name == self.source:
            return self.target
        if name == self.target:
            return self.source
        raise ValueError(
            f"'{name}' is not an end of {self.source}-{self.target}")


class Graph:
    """Hubs indexed by name, plus the edges touching each hub.

    `adjacency` maps a hub name to its edges, so neighbours are found
    without scanning the whole connection list::

        adjacency = {
            "A": [e1, e2],
            "B": [e1, e3],   # e1 is the very same object as in "A"
            "C": [e2, e3],
        }
    """

    def __init__(
        self, hubs: dict[str, Hub], connections: list[Connection]
    ) -> None:
        """Index `connections` by hub name.

        Args:
            hubs: every hub of the map, keyed by name.
            connections: the links between them, as parsed.
        """
        self.hubs: dict[str, Hub] = dict(hubs)
        self.adjacency: dict[str, list[Edge]] = {
            name: [] for name in self.hubs
        }
        for conn in connections:
            edge = Edge(conn.name1, conn.name2, conn.max_link_capacity)
            self.adjacency[conn.name1].append(edge)
            self.adjacency[conn.name2].append(edge)

    def is_blocked(self, name: str) -> bool:
        """Tell whether the hub may not be entered or crossed."""
        return self.hubs[name].zone is ZoneType.BLOCKED

    def is_priority(self, name: str) -> bool:
        """Tell whether the hub is a preferred zone."""
        return self.hubs[name].zone is ZoneType.PRIORITY

    def edge_between(self, name1: str, name2: str) -> Edge:
        """Return the link joining the two hubs.

        Raises:
            ValueError: if no connection joins them.
        """
        for edge in self.adjacency[name1]:
            if edge.other(name1) == name2:
                return edge
        raise ValueError(
            f"no connection between '{name1}' and '{name2}'")

    def reachable_from(self, name: str) -> set[str]:
        """Return every hub reachable from `name`, blocked ones aside.

        The walk ignores turns and capacities, so it answers only
        whether the map joins two hubs at all. A map may well be
        connected and still be unsolvable for other reasons.
        """
        seen = {name}
        pending = [name]
        while pending:
            current = pending.pop()
            for edge in self.adjacency[current]:
                neighbour = edge.other(current)
                if neighbour in seen or self.is_blocked(neighbour):
                    continue
                seen.add(neighbour)
                pending.append(neighbour)
        return seen

    def move_cost(self, name: str) -> int:
        """Return how many turns moving into the hub takes."""
        if self.hubs[name].zone is ZoneType.RESTRICTED:
            return 2
        return 1
