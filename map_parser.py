from error import ParseError
from dataclasses import dataclass
from enum import Enum

HUB_KEYS = ["start_hub", "end_hub", "hub"]
HUB_META_KEYS = ["zone", "color", "max_drones"]
CONN_META_KEYS = ["max_link_capacity"]


class ZoneType(Enum):
    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


@dataclass
class Hub:
    name: str
    x: int
    y: int
    zone: ZoneType = ZoneType.NORMAL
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
                text = config_file.read()
        except (OSError, UnicodeDecodeError) as e:
            raise ParseError(f"Can't read file '{self.path}': {e}")
        self.parse_line(text)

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
                self._parse_connection(line_nb, key, value)
            else:
                raise ParseError(f"line {line_nb}: unknown key '{key}'")

        if self.start is None:
            raise ParseError("no 'start_hub' defined")
        if self.end is None:
            raise ParseError("no 'end_hub' defined")

    def _parse_hub(self, line_nb: int, key: str, value: str) -> None:
        hub_text, bracket, meta_text = value.partition('[')

        data = hub_text.split()
        if len(data) != 3:
            raise ParseError(
                f"line {line_nb}: '{key}'='<name> <x> <y>' was expected"
            )
        if '-' in data[0]:
            raise ParseError(
                f"line {line_nb}: '-' is not allowed in hub name"
            )

        try:
            x = int(data[1])
            y = int(data[2])
        except ValueError:
            raise ParseError(
                f"line {line_nb}: coordinates must be integers, "
                f"got '{data[1]}' and '{data[2]}'"
            )

        meta_data: dict = {}
        if bracket:
            meta_data = self._parse_metadata(
                line_nb, meta_text, meta_data, key)

        zone_str = meta_data.get("zone")
        zone = ZoneType.NORMAL
        if zone_str:
            try:
                zone = ZoneType(zone_str)
            except ValueError:
                allowed = ", ".join(z.value for z in ZoneType)
                raise ParseError(
                    f"line {line_nb}: invalid zone type '{zone_str}', "
                    f"expected one of: {allowed}"
                )

        max_drones = 1
        if key == "hub":
            max_drones = int(meta_data.get("max_drones", 1))

        hub = Hub(data[0], x, y, zone, meta_data.get("color"), max_drones)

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
                f"line {line_nb}: '{key}' is defined more than once")
        self._hub_names.add(hub.name)

    def _parse_metadata(
        self, line_nb: int, meta_text: str, meta_data: dict, key: str
    ) -> dict:
        if not meta_text.endswith(']'):
            raise ParseError(
                f"line {line_nb}: metadata block is missing "
                "closing ']'"
            )
        meta_tokens = meta_text[:-1].split()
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
            allowed = CONN_META_KEYS if key == "connection" else HUB_META_KEYS
            if meta_key not in allowed:
                raise ParseError(
                    f"line {line_nb}: unknown metadata key '{meta_key}', "
                    f"expected one of: {', '.join(allowed)}"
                )
            if meta_key in meta_data:
                raise ParseError(
                    f"line {line_nb}: metadata key '{meta_key}' "
                    "is defined more than once"
                )
            if key == "hub" and meta_key == "max_drones":
                try:
                    max_drones = int(meta_value)
                except ValueError:
                    max_drones = 0
                if max_drones <= 0:
                    raise ParseError(
                        f"line {line_nb}: 'max_drones' must be a "
                        f"positive integer, got '{meta_value}'"
                    )
            meta_data[meta_key] = meta_value

        return meta_data

    def _parse_connection(self, line_nb: int, key: str, value: str) -> None:
        conn_text, bracket, meta_text = value.partition('[')
        conn_data = conn_text.strip().split('-')

        if len(conn_data) != 2 or not all(n.strip() for n in conn_data):
            raise ParseError(f"line {line_nb}: invalid connection "
                             "format or '-' used in zone name")

        a = conn_data[0].strip()
        b = conn_data[1].strip()

        if a not in self._hub_names or b not in self._hub_names:
            raise ParseError(
                f"line {line_nb}: connection references undefined hubs "
                f"('{a}' or '{b}')")

        if a == b:
            raise ParseError(
                f"line {line_nb}: a hub cannot connect to itself ('{a}')")

        pair = frozenset([a, b])
        if pair in self._conn_keys:
            raise ParseError(
                f"line {line_nb}: duplicate connection '{a}-{b}'")
        self._conn_keys.add(pair)

        hub_metadata: dict[str, str] = {}
        if bracket:
            hub_metadata = self._parse_metadata(
                line_nb, meta_text, hub_metadata, key)

        raw = hub_metadata.get("max_link_capacity", "1")
        try:
            capacity = int(raw)
        except ValueError:
            capacity = 0
        if capacity <= 0:
            raise ParseError(
                f"line {line_nb}: 'max_link_capacity' must be a positive "
                f"integer, got '{raw}'")
        self.connections.append(Connection(a, b, capacity))


def build(path: str) -> MapParser:
    parser = MapParser(path)
    parser.read_config()
    return parser
