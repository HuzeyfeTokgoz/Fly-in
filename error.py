"""The two failures the program reports to the user.

They are told apart because they mean different things: a `ParseError`
says the map file is wrong, a `UnsolvableMapError` says the map is fine
but no schedule satisfies it.
"""


class ParseError(Exception):
    """Raised when the map file is malformed or cannot be read."""


class UnsolvableMapError(Exception):
    """Raised when a well-formed map admits no schedule."""
