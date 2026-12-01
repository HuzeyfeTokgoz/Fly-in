"""The planned flight, read turn by turn rather than drone by drone."""

from src.path_finder import Plan

Move = tuple[int, str]


class Schedule:
    """Every drone movement of a run, indexed by its turn.

    A move is the pair `(drone id, place)`: a hub name, or a connection
    name while the drone is in flight toward a restricted zone.
    """

    def __init__(self, plans: list[Plan]) -> None:
        """Group every step of every plan by its turn."""
        self._moves: dict[int, list[Move]] = self._group(plans)

    def _group(self, plans: list[Plan]) -> dict[int, list[Move]]:
        """Return every step of every plan, grouped by its turn."""
        moves: dict[int, list[Move]] = {}
        for drone_id, plan in enumerate(plans, start=1):
            for step in plan.steps:
                moves.setdefault(step.turn, []).append(
                    (drone_id, step.place))
        return moves

    @property
    def last_turn(self) -> int:
        """Return the turn the last drone arrives on, 0 if none moves."""
        if not self._moves:
            return 0
        return max(self._moves)

    def moves_on(self, turn: int) -> list[Move]:
        """Return the moves of `turn`, empty when nothing happens."""
        return self._moves.get(turn, [])
