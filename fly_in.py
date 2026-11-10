import sys

from error import ParseError, UnsolvableMapError
from graph import Graph
from map_parser import Hub, MapParser, build


class Simulation:
    def __init__(self, data: MapParser) -> None:
        if data.nb_drones is None or data.start is None or data.end is None:
            raise ParseError(
                "incomplete map: drone count, start hub or end hub missing"
            )
        self.nb_drones: int = data.nb_drones
        self.start: Hub = data.start
        self.end: Hub = data.end
        self.graph: Graph = Graph(data.all_hubs(), data.connections)

    def check_solvable(self) -> None:
        if not self.graph.is_reachable(self.start.name, self.end.name):
            raise UnsolvableMapError(
                f"no path connects '{self.start.name}' to "
                f"'{self.end.name}'"
            )

    def run(self) -> None:
        self.check_solvable()
        print(
            f"map loaded: {len(self.graph.hubs)} hubs, "
            f"{self.nb_drones} drones, "
            f"'{self.start.name}' -> '{self.end.name}'"
        )


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: python3 fly_in.py <map_file>")
        sys.exit(1)

    try:
        simulation = Simulation(build(sys.argv[1]))
        simulation.run()
    except (ParseError, UnsolvableMapError) as exc:
        print("Error:", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
