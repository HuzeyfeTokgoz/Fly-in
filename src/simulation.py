"""One run of the simulation, from a parsed map to the printed schedule.

Reading the map, planning the fleet and printing the schedule each live
in their own module; this one only wires them together and turns a
failure into a message on stdout. `fly_in.py` at the root of the
project is the launcher that calls into it.
"""

from src.error import ParseError, UnsolvableMapError
from src.graph import Graph
from src.map_parser import MapParser
from src.models import Hub
from src.path_finder import PathFinder
from src.reporter import Reporter


class Simulation:
    """One run of the simulation over one parsed map."""

    def __init__(self, data: MapParser) -> None:
        """Build the graph the planner works on.

        Args:
            data: a parser that has already read its map file.

        Raises:
            ParseError: if the map left out the fleet size or either
                terminal, which the planner cannot do without.
        """
        if data.nb_drones is None or data.start is None or data.end is None:
            raise ParseError(
                "incomplete map: drone count, start hub or end hub missing"
            )
        self.nb_drones: int = data.nb_drones
        self.start: Hub = data.start
        self.end: Hub = data.end
        self.graph: Graph = Graph(data.hubs, data.connections)

    def run(self) -> None:
        """Plan every drone and print the schedule it produced.

        Raises:
            UnsolvableMapError: if the map admits no schedule.
        """
        finder = PathFinder(self.graph)
        plans = finder.plan_all(
            self.nb_drones, self.start.name, self.end.name)
        reporter = Reporter(self.graph)
        reporter.report(plans)

    @classmethod
    def main(cls, argv: list[str]) -> None:
        """Run one simulation over the map named on the command line.

        Every failure the program knows about is caught and printed as
        a plain message, so a bad map never shows a traceback. Nothing
        here exits the process, which is what keeps this method
        callable from other code.

        Args:
            argv: `sys.argv`, the program name included.
        """
        if len(argv) != 2:
            print("Usage: python3 fly_in.py <map_file>")
            return
        try:
            cls(MapParser.build(argv[1])).run()
        except (ParseError, UnsolvableMapError) as exc:
            print("Error:", exc)
