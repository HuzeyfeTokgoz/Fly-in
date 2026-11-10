from collections import deque
from dataclasses import dataclass

from map_parser import Connection, Hub, ZoneType


@dataclass
class Edge:
    source: str
    target: str
    max_link_capacity: int = 1

    def name(self) -> str:
        return f"{self.source}-{self.target}"

    def link_id(self) -> tuple[str, str]:
        # Sorted, so a link used in both directions counts as one.
        return min(self.source, self.target), max(self.source, self.target)

    def other(self, name: str) -> str:
        return self.target if name == self.source else self.source


class Graph:
    def __init__(
        self, hubs: dict[str, Hub], connections: list[Connection]
    ) -> None:
        self.hubs: dict[str, Hub] = dict(hubs)
        self.adjacency: dict[str, list[Edge]] = {
            name: [] for name in self.hubs
        }
        # Both hubs share one Edge object, so a capacity is one number.
        for conn in connections:
            edge = Edge(conn.name1, conn.name2, conn.max_link_capacity)
            self.adjacency[conn.name1].append(edge)
            self.adjacency[conn.name2].append(edge)

    def is_blocked(self, name: str) -> bool:
        return self.hubs[name].zone is ZoneType.BLOCKED

    def move_cost(self, name: str) -> int:
        if self.hubs[name].zone is ZoneType.RESTRICTED:
            return 2
        return 1

    def is_reachable(self, start: str, end: str) -> bool:
        seen = {start}
        queue = deque([start])
        while queue:
            current = queue.popleft()
            if current == end:
                return True
            for edge in self.adjacency[current]:
                neighbour = edge.other(current)
                if neighbour in seen or self.is_blocked(neighbour):
                    continue
                seen.add(neighbour)
                queue.append(neighbour)
        return False
