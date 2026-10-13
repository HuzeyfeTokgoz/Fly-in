from error import ParseError
from dataclasses import dataclass
from enum import Enum

HUB_KEYS = ["start_hub", "end_hub", "hub"]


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


@dataclass
class Connection:
    name1: str
    name2: str
    max_link_capacity: int = 1


class MapParser:
    def __init__(self, path: str):
        self.path = path
        self.nb_drones: int | None = None
        self.start: Hub | None = None
        self.end: Hub | None = None
        self.hubs: dict[str, Hub] = {}
        self.connections: list[Connection] = []
        self._conn_keys: set[frozenset[str]] = set()
        self._hub_names: set[str] = set()

    def read_config(self) -> None:
        try:
            with open(self.path, encoding="utf-8") as config_file:
                return self.parse_line(config_file.read())

        except OSError as e:
            raise ParseError(f"Can't open file '{self.path}': {e}")

    def parse_line(self, text: str) -> None:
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
                raise ParseError(
                    f"line {line_nb}: the first line should be 'nb_drones'"
                )
            elif self.nb_drones is not None and key == "nb_drones":
                raise ParseError(
                    f"line {line_nb}: 'nb_drones' has been defined "
                    "more than once"
                )

            if key == "nb_drones":
                try:
                    nb_drones = int(value)
                except ValueError:
                    raise ParseError(
                        f"line {line_nb}: 'nb_drones' must be a positive "
                        f"integer, got '{value}'"
                    )
                if nb_drones <= 0:
                    raise ParseError(
                        f"line {line_nb}: 'nb_drones' must be a positive "
                        f"integer, got '{value}'"
                    )
                self.nb_drones = nb_drones
            elif key in HUB_KEYS:
                self._parse_hub(line_nb, key, value)
            elif key == "connection":
                self._parse_connection(line_nb, value)
            else:
                raise ParseError(f"line {line_nb}: unknown key '{key}'")

        if self.start is None:
            raise ParseError("no 'start_hub' defined")
        if self.end is None:
            raise ParseError("no 'end_hub' defined")

    def _parse_hub(self, line_nb: int, key: str, value: str) -> None:
        try:
            hub_text, bracket, meta_text = value.partition('[')

            data = hub_text.strip().split(' ')
            if not data or len(data) != 3:
                raise ParseError(
                    f"line {line_nb}: '{key}'='<name> <x> <y>' was expected"
                )
            for token in data:
                if '-' in token:
                    raise ParseError(
                        f"line {line_nb}: '-' is not allowed in hub "
                        f"name/coordinates (found in '{token}')"
                    )

            meta_data: dict = {}
            if bracket:
                if not meta_text.endswith(']'):
                    raise ParseError(
                        f"line {line_nb}: metadata block is missing "
                        "closing ']'"
                    )
                meta_tokens = meta_text[:-1].split(' ')
                for meta_token in meta_tokens:
                    if '=' not in meta_token:
                        raise ParseError(
                            f"line {line_nb}: invalid metadata tag "
                            f"'{meta_token}', expected '<key>=<value>'"
                        )
                    meta_key, meta_value = meta_token.split('=', 1)
                    if not meta_key:
                        raise ParseError(
                            f"line {line_nb}: metadata tag '{meta_token}' "
                            "is missing a key"
                        )
                    if meta_key in meta_data:
                        raise ParseError(
                            f"line {line_nb}: metadata key '{meta_key}' "
                            "is defined more than once"
                        )
                    if key == "hub" and meta_key == "max_drones":
                        if int(meta_value) <= 0:
                            raise ParseError(
                                f"line {line_nb}: 'max_drones' must be a "
                                f"positive integer, got '{meta_value}'"
                            )
                    meta_data[meta_key] = meta_value

            zone_str = meta_data.get("zone")
            zone = ZoneType.Normal
            if zone_str:
                zone = ZoneType(zone_str)

            max_drones = 1
            if key == "hub":
                max_drones = int(meta_data.get("max_drones", 1))

            hub = Hub(
                    data[0], int(data[1]), int(data[2]),
                    zone,
                    meta_data.get("color"),
                    max_drones
            )

            if hub.name in self._hub_names:
                raise ParseError(
                    f"line {line_nb}: zone name '{hub.name}' is already used"
                )

            if not self.start and key == HUB_KEYS[0]:
                self.start = hub
            elif not self.end and key == HUB_KEYS[1]:
                self.end = hub
            elif key == HUB_KEYS[2]:
                self.hubs[hub.name] = hub
            else:
                raise ParseError(
                    f"line {line_nb}: '{key}' is defined more than once"
                )
            self._hub_names.add(hub.name)
        except (ValueError, TypeError, UnboundLocalError, NameError) as e:
            raise ParseError(
                f"line {line_nb}: invalid '{key}' definition - {e}"
            )

    def _parse_connection(self, line_nb: int, value: str) -> None:
        pass
