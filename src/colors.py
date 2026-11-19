"""Resolution of a map's `color=` tag to a terminal colour code.

The subject puts no fixed list on the tag: any single word is valid.
Rather than keep a table of the handful of names the shipped maps use
and print every other word plain, the name is resolved through
`webcolors`, which holds the 147 names of the CSS3 palette. A
`#rrggbb` literal is accepted too, since it is a single word and
leaves nothing to guess.

The terminal is addressed in 256-colour mode, which every terminal
reporting `xterm-256color` supports. That palette holds 240 usable
shades, so a name resolves to the nearest one rather than to its exact
RGB; on a zone name the difference does not show.
"""

import webcolors


class Palette:
    """Turns a colour name or `#rrggbb` literal into an ANSI code.

    `CUBE_LEVELS` holds the six values each channel takes in the 6x6x6
    colour cube of the 256-colour palette. Codes 0 to 15 are left out
    of the matching: a terminal may remap those, so what they show is
    not knowable here.
    """

    CUBE_LEVELS = (0, 95, 135, 175, 215, 255)

    def __init__(self) -> None:
        """Build the code-to-RGB palette the matching runs against.

        The answer is cached per name, since one map uses a handful of
        colours but prints them on thousands of lines.
        """
        self._palette: dict[int, tuple[int, int, int]] = self._build()
        self._cache: dict[str, int | None] = {}

    def _build(self) -> dict[int, tuple[int, int, int]]:
        """Return the RGB of every code the matching may choose.

        Codes 16 to 231 are the colour cube, one entry per combination
        of `CUBE_LEVELS`. Codes 232 to 255 are a grey ramp, each step
        ten lighter than the one before, starting at 8.
        """
        palette: dict[int, tuple[int, int, int]] = {}
        for r, red in enumerate(self.CUBE_LEVELS):
            for g, green in enumerate(self.CUBE_LEVELS):
                for b, blue in enumerate(self.CUBE_LEVELS):
                    palette[16 + 36 * r + 6 * g + b] = (red, green, blue)
        for step in range(24):
            level = 8 + 10 * step
            palette[232 + step] = (level, level, level)
        return palette

    def _rgb_of(self, text: str) -> tuple[int, int, int] | None:
        """Return the RGB `text` names, or None if it names no colour.

        A `#rrggbb` literal goes through `webcolors.hex_to_rgb`, any
        other word through `webcolors.name_to_rgb`, which matches
        without regard to case. Both raise `ValueError` on a word that
        names no colour, and that is the None this returns.
        """
        try:
            if text.startswith("#"):
                red, green, blue = webcolors.hex_to_rgb(text)
            else:
                red, green, blue = webcolors.name_to_rgb(text)
        except ValueError:
            return None
        return (int(red), int(green), int(blue))

    def _nearest(self, rgb: tuple[int, int, int]) -> int:
        """Return the code of the palette entry closest to `rgb`.

        Closeness is the squared distance over the three channels,
        which needs no square root to be compared.
        """
        best_code = 16
        best_gap: int | None = None
        for code, candidate in self._palette.items():
            gap = sum((a - b) ** 2 for a, b in zip(candidate, rgb))
            if best_gap is None or gap < best_gap:
                best_code, best_gap = code, gap
        return best_code

    def code_for(self, text: str) -> int | None:
        """Return the ANSI code for `text`, or None if it names none.

        A word that is no colour at all comes back as None and is
        printed plain, which is what the subject's "any single word"
        rule leaves open.
        """
        if text not in self._cache:
            rgb = self._rgb_of(text)
            self._cache[text] = None if rgb is None else self._nearest(rgb)
        return self._cache[text]
