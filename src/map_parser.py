"""Reading of the map file into validated hubs and connections.

The parser is the only place that trusts nothing: every line is
checked as it is read, and a `ParseError` names the line and the
cause. Whatever comes out of here is sound enough that the rest of
the program never has to re-check the map.
"""

from dataclasses import dataclass
from enum import Enum

from src.error import ParseError

START_KEY = "start_hub"
END_KEY = "end_hub"
HUB_KEY = "hub"
CONNECTION_KEY = "connection"
DRONES_KEY = "nb_drones"

HUB_KEYS = (START_KEY, END_KEY, HUB_KEY)
TERMINAL_KEYS = (START_KEY, END_KEY)
HUB_META_KEYS = ("zone", "color", "max_drones")
CONN_META_KEYS = ("max_link_capacity",)


class ZoneType(Enum):
    """The kinds of zone a hub may be, as the `zone=` tag spells them."""

    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


@dataclass
class Hub:
    """One zone of the map, with its place and its limits.

    `max_drones` is None for the start and end zones, which hold any
    number of drones, and 1 by default for every other hub.
    """

    name: str
    x: int
    y: int
    zone: ZoneType = ZoneType.NORMAL
    color: str | None = None
    max_drones: int | None = 1

    def can_accept(self, occupancy: int) -> bool:
        """Tell whether one more drone fits beside `occupancy` others."""
        if self.max_drones is None or occupancy < self.max_drones:
            return True
        return False


@dataclass
class Connection:
    """A bidirectional link between two hubs, as the file names them."""

    name1: str
    name2: str
    max_link_capacity: int = 1


class MapParser:
    """Reads one map file and holds what it describes.

    The fields start empty and are filled as the lines are read, so
    an instance is only meaningful once `read_config` has run.
    """

    def __init__(self, path: str) -> None:
        """Prepare an empty parser for the map at `path`.

        Args:
            path: the map file to read when `read_config` is called.
        """
        self.path = path
        self.nb_drones: int | None = None
        self.start: Hub | None = None
        self.end: Hub | None = None
        self.hubs: dict[str, Hub] = {}
        self.connections: list[Connection] = []
        self._conn_keys: set[tuple[str, str]] = set()

    @classmethod
    def build(cls, path: str) -> "MapParser":
        """Return a parser that has already read the map at `path`.

        Raises:
            ParseError: if the file cannot be read or is malformed.
        """
        parser = cls(path)
        parser.read_config()
        return parser

    def read_config(self) -> None:
        """Read the whole map file and parse it.

        Raises:
            ParseError: if the file cannot be read or is malformed.
        """
        try:
            with open(self.path, encoding="utf-8") as config_file:
                text = config_file.read()
        except (OSError, UnicodeDecodeError) as e:
            raise ParseError(
                f"Can't read file '{self.path}': {e}") from e
        self.parse_line(text)

    def parse_line(self, text: str) -> None:
        """Parse every line of `text` and check the map is complete.

        Blank lines and comments are skipped. The drone count has to
        come first, and a start and an end hub must both turn up.

        Raises:
            ParseError: on any malformed or missing declaration.
        """
        for line_nb, line in enumerate(text.splitlines(), start=1):
            line = line.strip()

            if not line or line.startswith('#'):
                continue

            if ':' not in line:
                raise ParseError(f"line {line_nb}: missing ':'")

            key, value = line.split(':', 1)
            key = key.strip()
            value = value.strip()

            if self.nb_drones is None and key != DRONES_KEY:
                raise ParseError(
                    f"line {line_nb}: the first line should be "
                    f"'{DRONES_KEY}'"
                )
            elif self.nb_drones is not None and key == DRONES_KEY:
                raise ParseError(
                    f"line {line_nb}: '{DRONES_KEY}' has been defined "
                    "more than once"
                )

            if key == DRONES_KEY:
                self.nb_drones = self._parse_nb_drones(line_nb, value)
            elif key in HUB_KEYS:
                self._parse_hub(line_nb, key, value)
            elif key == CONNECTION_KEY:
                self._parse_connection(line_nb, key, value)
            else:
                raise ParseError(f"line {line_nb}: unknown key '{key}'")

        if self.nb_drones is None:
            raise ParseError(f"no '{DRONES_KEY}' defined")
        if self.start is None:
            raise ParseError(f"no '{START_KEY}' defined")
        if self.end is None:
            raise ParseError(f"no '{END_KEY}' defined")

    def _parse_nb_drones(self, line_nb: int, value: str) -> int:
        """Return the fleet size `value` holds.

        Raises:
            ParseError: unless it is a positive integer.
        """
        try:
            nb_drones = int(value)
        except ValueError:
            nb_drones = 0
        if nb_drones <= 0:
            raise ParseError(
                f"line {line_nb}: '{DRONES_KEY}' must be a positive "
                f"integer, got '{value}'"
            )
        return nb_drones

    def _parse_hub(self, line_nb: int, key: str, value: str) -> None:
        """Parse one hub declaration and record the hub.

        `key` says which of the three hub keywords introduced the
        line, which is what decides whether the hub is a terminal.
        A terminal keeps no capacity, since any number of drones may
        wait in the start zone or be delivered to the end one.

        Raises:
            ParseError: on a malformed line, a duplicate name, a
                blocked terminal or a second start or end hub.
        """
        hub_text, bracket, meta_text = value.partition('[')

        data = hub_text.split()
        if len(data) != 3:
            raise ParseError(
                f"line {line_nb}: '{key}'='<name> <x> <y>' was expected"
            )
        name = data[0]
        if '-' in name:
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

        meta_data: dict[str, str] = {}
        if bracket:
            meta_data = self._parse_metadata(line_nb, meta_text, key)

        zone = self._parse_zone_type(line_nb, meta_data.get("zone"))
        if key in TERMINAL_KEYS and zone is ZoneType.BLOCKED:
            raise ParseError(
                f"line {line_nb}: '{key}' cannot be a blocked zone"
            )

        max_drones: int | None = None
        if key == HUB_KEY:
            max_drones = self._parse_capacity(
                line_nb, "max_drones", meta_data.get("max_drones", "1"))

        hub = Hub(
            name=name, x=x, y=y, zone=zone,
            color=meta_data.get("color"), max_drones=max_drones,
        )

        if hub.name in self.hubs:
            raise ParseError(
                f"line {line_nb}: zone name '{hub.name}' is already used"
            )

        if key == START_KEY:
            if self.start is not None:
                raise ParseError(
                    f"line {line_nb}: '{key}' is defined more than once")
            self.start = hub
        elif key == END_KEY:
            if self.end is not None:
                raise ParseError(
                    f"line {line_nb}: '{key}' is defined more than once")
            self.end = hub
        self.hubs[hub.name] = hub

    def _parse_zone_type(
        self, line_nb: int, zone_str: str | None
    ) -> ZoneType:
        """Return the zone type `zone_str` names, NORMAL if it is None.

        Raises:
            ParseError: if the name is not a known zone type.
        """
        if not zone_str:
            return ZoneType.NORMAL
        try:
            return ZoneType(zone_str)
        except ValueError:
            allowed = ", ".join(z.value for z in ZoneType)
            raise ParseError(
                f"line {line_nb}: invalid zone type '{zone_str}', "
                f"expected one of: {allowed}"
            )

    def _parse_metadata(
        self, line_nb: int, meta_text: str, key: str
    ) -> dict[str, str]:
        """Return the `key=value` tags of one metadata block.

        Which keys are allowed depends on `key`, since a connection
        and a hub accept different tags.

        Raises:
            ParseError: on a missing bracket, a malformed tag, an
                unknown key or a key given twice.
        """
        meta_data: dict[str, str] = {}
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
            allowed: tuple[str, ...]
            if key == CONNECTION_KEY:
                allowed = CONN_META_KEYS
            else:
                allowed = HUB_META_KEYS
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
            meta_data[meta_key] = meta_value

        return meta_data

    def _parse_capacity(self, line_nb: int, meta_key: str, raw: str) -> int:
        """Return the capacity `raw` holds.

        Raises:
            ParseError: unless it is a positive integer.
        """
        try:
            capacity = int(raw)
        except ValueError:
            capacity = 0
        if capacity <= 0:
            raise ParseError(
                f"line {line_nb}: '{meta_key}' must be a positive "
                f"integer, got '{raw}'"
            )
        return capacity

    def _parse_connection(self, line_nb: int, key: str, value: str) -> None:
        """Parse one connection declaration and record the link.

        Both hubs must already be known, so a map always defines its
        zones before the links between them.

        Raises:
            ParseError: on a malformed pair, an unknown hub, a hub
                linked to itself or a link declared twice.
        """
        conn_text, bracket, meta_text = value.partition('[')
        conn_data = conn_text.strip().split('-')

        if len(conn_data) != 2 or not all(n.strip() for n in conn_data):
            raise ParseError(f"line {line_nb}: invalid connection "
                             "format or '-' used in zone name")

        a = conn_data[0].strip()
        b = conn_data[1].strip()

        if a not in self.hubs or b not in self.hubs:
            raise ParseError(
                f"line {line_nb}: connection references undefined hubs "
                f"('{a}' or '{b}')")

        if a == b:
            raise ParseError(
                f"line {line_nb}: a hub cannot connect to itself ('{a}')")

        pair = (a, b) if a < b else (b, a)
        if pair in self._conn_keys:
            raise ParseError(
                f"line {line_nb}: duplicate connection '{a}-{b}'")
        self._conn_keys.add(pair)

        link_metadata: dict[str, str] = {}
        if bracket:
            link_metadata = self._parse_metadata(line_nb, meta_text, key)

        raw = link_metadata.get("max_link_capacity", "1")
        capacity = self._parse_capacity(line_nb, "max_link_capacity", raw)
        self.connections.append(Connection(a, b, capacity))
