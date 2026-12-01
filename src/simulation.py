"""One run of the simulation, from a parsed map to the printed schedule."""

from src.error import ParseError, UnsolvableMapError
from src.graph import Graph
from src.map_parser import MapParser
from src.models import Hub
from src.path_finder import PathFinder
from src.reporter import Reporter


class Simulation:
    """One run of the simulation over one parsed map."""

    def __init__(self, data: MapParser) -> None:
        """Build the graph the planner works on."""
        if data.nb_drones is None or data.start is None or data.end is None:
            raise ParseError(
                "incomplete map: drone count, start hub or end hub missing"
            )
        self.nb_drones: int = data.nb_drones
        self.start: Hub = data.start
        self.end: Hub = data.end
        self.graph: Graph = Graph(data.hubs, data.connections)

    def run(self) -> None:
        """Plan every drone, then print the schedule."""
        finder = PathFinder(self.graph)
        plans = finder.plan_all(
            self.nb_drones, self.start.name, self.end.name)
        Reporter(self.graph).report(plans)

    @classmethod
    def main(cls, argv: list[str]) -> None:
        """Run one simulation over the map named on the command line."""
        if len(argv) != 2:
            print("Usage: python3 fly_in.py <map_file>")
            return
        try:
            cls(MapParser.build(argv[1])).run()
        except (ParseError, UnsolvableMapError) as exc:
            print("Error:", exc)
