"""Launcher: puts the project root on the import path, calls `src.main`."""

import sys

from src import main

if __name__ == "__main__":
    main(sys.argv)
