"""Printing of the planner's result, one line per turn."""

from src.colors import Palette
from src.graph import Graph
from src.path_finder import Plan
from src.schedule import Schedule

RESET = "\033[0m"


class Reporter:
    """Prints a set of plans as the turn-by-turn simulation output."""

    def __init__(self, graph: Graph) -> None:
        """Store the map the zone colours are read from."""
        self.graph = graph
        self.palette = Palette()

    def _code_of(self, place: str) -> int | None:
        """Return the ANSI colour code of `place`, None if it has none.

        A connection name is not a hub and so has no colour of its own.
        """
        hub = self.graph.hubs.get(place)
        if hub is None or hub.color is None:
            return None
        return self.palette.code_for(hub.color)

    def _colorize(self, place: str) -> str:
        """Return `place` wrapped in its zone colour, or unchanged."""
        code = self._code_of(place)
        if code is None:
            return place
        return f"\033[38;5;{code}m{place}{RESET}"

    def report(self, plans: list[Plan]) -> None:
        """Print one line per turn, from turn 1 to the last arrival."""
        schedule = Schedule(plans)
        for turn in range(1, schedule.last_turn + 1):
            moves = schedule.moves_on(turn)
            if not moves:
                continue
            print(" ".join(
                f"D{drone_id}-{self._colorize(place)}"
                for drone_id, place in moves
            ))
