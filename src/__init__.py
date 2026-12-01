"""The drone routing simulation: parser, graph, planner and report."""

from . import error
from .simulation import Simulation

main = Simulation.main

__all__ = ["error", "main"]
