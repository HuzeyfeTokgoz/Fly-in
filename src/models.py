"""What a map describes: its kinds of zone, its hubs and its links.

These carry no parsing and no rules of their own. The parser builds
them once a line has been checked, and every later module reads them
as settled facts, which is why they live apart from the reader.
"""

from dataclasses import dataclass
from enum import Enum


class ZoneType(Enum):
    """The kinds of zone a hub may be, as the `zone=` tag spells them."""

    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


@dataclass
class Hub:
    """One zone of the map, with its place and its limits.

    `max_drones` is None for the start and end zones, which hold any
    number of drones, and 1 by default for every other hub.
    """

    name: str
    x: int
    y: int
    zone: ZoneType = ZoneType.NORMAL
    color: str | None = None
    max_drones: int | None = 1

    def can_accept(self, occupancy: int) -> bool:
        """Tell whether one more drone fits beside `occupancy` others."""
        if self.max_drones is None or occupancy < self.max_drones:
            return True
        return False


@dataclass
class Connection:
    """A bidirectional link between two hubs, as the file names them."""

    name1: str
    name2: str
    max_link_capacity: int = 1
