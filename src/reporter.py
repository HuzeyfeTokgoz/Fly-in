"""Printing of the planner's result, one line per turn.

The planner works per drone: one `Plan` is one drone's whole route. The
output format works per turn: one line lists every drone that moved on
that turn. This module turns the first into the second.
"""

from src.colors import Palette
from src.graph import Graph
from src.path_finder import Plan

RESET = "\033[0m"


class Reporter:
    """Prints a set of plans as the turn-by-turn simulation output."""

    def __init__(self, graph: Graph, use_color: bool = True) -> None:
        """Store the map and whether zone names are coloured.

        Args:
            graph: the map, read for the colour of each zone.
            use_color: False prints plain names, which is what a pipe
                or a file wants.
        """
        self.graph = graph
        self.use_color = use_color
        self.palette = Palette()

    def _code_of(self, place: str) -> int | None:
        """Return the ANSI colour code of `place`, None if it has none.

        None covers every case that has to print plain: colour is off,
        the name is a connection rather than a hub, the hub carries no
        `color=` tag, or the tag is no colour name at all.
        """
        if not self.use_color:
            return None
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

    def _by_turn(self, plans: list[Plan]) -> dict[int, list[tuple[int, str]]]:
        """Group every step of every plan by the turn it happens on.

        A drone's id is its plan's position in `plans`, counted from 1,
        and one entry of a turn is the pair `(id, place)`.

        The pair is left unformatted on purpose: printing wants the
        text `D<id>-<place>`, while a drawing wants the two halves
        apart, and both read this same grouping.
        """
        turns: dict[int, list[tuple[int, str]]] = {}
        for drone_id, plan in enumerate(plans, start=1):
            for step in plan.steps:
                turns.setdefault(step.turn, []).append(
                    (drone_id, step.place))
        return turns

    def report(self, plans: list[Plan]) -> None:
        """Print one line per turn, from turn 1 to the last arrival.

        Walked turn by turn rather than over the dict, so the lines come
        out in order even if a turn holds no movement at all.
        """
        turns = self._by_turn(plans)
        if not turns:
            return
        for turn in range(1, max(turns) + 1):
            if turn not in turns:
                continue
            moves = [
                f"D{drone_id}-{self._colorize(place)}"
                for drone_id, place in turns[turn]
            ]
            print(" ".join(moves))
