from error import ParseError
from typing import Any
from dataclasses import dataclass, field
from enum import Enum

HUB_KEYS = ["start_hub", "hub", "end_hub"]

class ZoneType(Enum):
    Normal = "normal"
    Blocked = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


@dataclass
class Hub:
    name: str
    x: int
    y: int
    Zone: ZoneType = ZoneType.Normal
    color: str | None = None
    max_drones: int = 1


class MapParser:
    def __init__(self, path: str):
        self.nb_drones: int | None = None
        self.start: Hub | None = None
        self.end: Hub | None = None
        self.hubs: dict[str, Hub] = {}
        self.connections: list[Connection] = []
        self._conn_keys: set[frozenset[str]] = set()

    def read_config(self, path: str):
        try:
            with open(path, encoding="utf-8") as file:
                return self.parse_line(file.read())

        except OSError as e:
            raise ParseError(f"Can't file opened:", e)

    def parse_line(self, text: str):
        for line_nb, line in enumerate(text.splitlines(), start=1):
            line = line.strip()
    
            if not line or line.startswith('#'):
                continue
    
            if ':' not in line:
                raise ParseError(f"line {line_nb}: missing ':'")
    
            key, value = line.split(':', 1)
            key = key.strip()
            value = value.strip()
            
            if self.nb_drones is None and key != "nb_drones":
                raise ParseError(f"The first line should be 'nb_drones'")
            elif self.nb_drones is not None and key == "nb_drones":
                raise ParseError(f"'nb_drones' has been defined more than once")

            if key == "nb_drones":
                self.nb_drones = value
            elif key in HUB_KEYS:
                self._parse_hub(line_nb, key, value)
            elif key in "connection":
                self._parse_connection(line_nb, value)
            else:
                raise ParseError(f"line {line_nb}: unknown key '{key}'")

    def _parse_hub(self, line_nb, key, value):
        if self.start is

    def _parse_connection(self, line_nb, value):
        pass