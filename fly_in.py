"""Launcher of the drone routing simulation.

The program lives in the `src` package; this file only exists so that
`python3 fly_in.py <map_file>` works from the root of the project,
which is what puts that root on the import path. It holds no logic of
its own, so that nothing here needs testing or explaining.
"""

import sys

from src.simulation import Simulation

if __name__ == "__main__":
    Simulation.main(sys.argv)
