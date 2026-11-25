"""Resolution of a map's `color=` tag to a terminal colour code.

The subject allows any single word, so the name is looked up in the
147 CSS3 names `webcolors` holds rather than in a short table of our
own; a `#rrggbb` literal is taken too. The 256-colour palette has 240
usable shades, so the answer is the nearest of those.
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
        """Build the code-to-RGB palette the matching runs against."""
        self._palette: dict[int, tuple[int, int, int]] = self._build()

    def _build(self) -> dict[int, tuple[int, int, int]]:
        """Return the RGB of every code the matching may choose.

        Codes 16 to 231 are the colour cube, 232 to 255 a grey ramp.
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

        Case does not matter, and `webcolors` raises `ValueError` on a
        word that names nothing, which is the None returned here.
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

        Closeness is the squared distance over the three channels.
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

        A word that is no colour comes back as None and prints plain.
        """
        rgb = self._rgb_of(text)
        if rgb is None:
            return None
        return self._nearest(rgb)

    def hex_for(self, text: str) -> str | None:
        """Return `text` as `#rrggbb`, or None if it names no colour.

        A window is not held to 240 shades, so this is the exact RGB.
        """
        rgb = self._rgb_of(text)
        if rgb is None:
            return None
        return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"
