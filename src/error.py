"""The two failures the program reports to the user."""


class ParseError(Exception):
    """Raised when the map file is malformed or cannot be read."""


class UnsolvableMapError(Exception):
    """Raised when a well-formed map admits no schedule."""
