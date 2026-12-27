"""What 4:2:2 costs, on a few pixels (TI-005). Pure arithmetic.

A strip of RGB pixels is turned into brightness (Y') and two colour
differences (Cb, Cr) with the BT.709 matrix, each horizontal pair of pixels is
given one shared Cb and Cr, and the result is turned back into RGB. No image
files, no IO.

Three choices here are this twin's, not a description of any laptop:

* the shared colour sample is the **plain average** of the pair, one of several
  filters a source may use;
* the signal is **full range**, and Y', Cb and Cr are rounded to 10 bits, the
  depth of the table row;
* the source pixels are 8-bit, and the result is shown in 8 bits.

The coefficients are ITU-R BT.709-6's (``BT709_URL``, item 3).
"""

from __future__ import annotations

import math
from typing import Sequence

from .catalog import FACTS
from .leveling import L
from .models import ChromaResponse, ChromaStrip

BT709_URL = "https://www.itu.int/dms_pubrec/itu-r/rec/bt/R-REC-BT.709-6-201506-I!!PDF-E.pdf"

#: BT.709: Y' = KR R' + KG G' + KB B'.
KR = 0.2126
KG = 0.7152
KB = 0.0722
#: BT.709: Cb = (B' - Y') / 1.8556, Cr = (R' - Y') / 1.5748.
CB_DIVISOR = 1.8556
CR_DIVISOR = 1.5748

#: 8-bit source codes to the 10-bit signal (full range).
_TO_10 = 1023 / 255

Pixel = tuple[int, int, int]
Rows = list[list[Pixel]]


def luma(r: float, g: float, b: float) -> float:
    return KR * r + KG * g + KB * b


def to_ycbcr(pixel: Pixel) -> tuple[float, float, float]:
    r, _, b = pixel
    y = luma(*pixel)
    return y, (b - y) / CB_DIVISOR, (r - y) / CR_DIVISOR


def to_rgb(y: float, cb: float, cr: float) -> tuple[float, float, float]:
    """The inverse, **not** clipped to 0..255."""
    r = y + CR_DIVISOR * cr
    b = y + CB_DIVISOR * cb
    return r, (y - KR * r - KB * b) / KG, b


def _ten_bit(value: float) -> float:
    return round(value * _TO_10) / _TO_10


def round_trip_422(rows: Rows) -> list[list[tuple[int, int, int]]]:
    """Each row sent as 4:2:2 and rebuilt: RGB codes **before** clipping, so
    they may fall outside 0..255. Both pixels of a pair take the pair's one
    colour sample."""
    out = []
    for row in rows:
        if len(row) % 2:
            raise ValueError("a 4:2:2 row needs an even number of pixels")
        ycc = [to_ycbcr(p) for p in row]
        line = []
        for x in range(0, len(row), 2):
            cb = _ten_bit((ycc[x][1] + ycc[x + 1][1]) / 2)
            cr = _ten_bit((ycc[x][2] + ycc[x + 1][2]) / 2)
            for i in (x, x + 1):
                rgb = to_rgb(_ten_bit(ycc[i][0]), cb, cr)
                line.append(tuple(round(c) for c in rgb))
        out.append(line)
    return out


def clip(pixel: Sequence[int]) -> Pixel:
    r, g, b = (min(255, max(0, c)) for c in pixel)
    return r, g, b


def measure(rows: Rows) -> dict:
    """Source against received: per-pixel error (largest channel difference,
    codes out of 255) and how far brightness moved before and after clipping."""
    raw = round_trip_422(rows)
    received = [[clip(p) for p in row] for row in raw]
    flat = [p for row in rows for p in row]
    got = [p for row in received for p in row]
    unclipped = [p for row in raw for p in row]
    error = [max(abs(a - b) for a, b in zip(s, g)) for s, g in zip(flat, got)]
    return {
        "received": received,
        "error": error,
        "max_error": max(error),
        "changed": sum(1 for e in error if e),
        "luma_shift_unclipped": max(abs(luma(*u) - luma(*s)) for s, u in zip(flat, unclipped)),
        "luma_shift_clipped": max(abs(luma(*g) - luma(*s)) for s, g in zip(flat, got)),
    }


# --- the three strips -------------------------------------------------------

WIDTH = 24
HEIGHT = 9

#: A 3 x 5 face with one-pixel strokes.
_GLYPHS = {
    "H": ("101", "101", "111", "101", "101"),
    "E": ("111", "100", "111", "100", "111"),
    "L": ("100", "100", "100", "100", "111"),
    "O": ("111", "101", "101", "101", "111"),
}


def text_strip(ink: Pixel, paper: Pixel, word: str = "HELLO") -> Rows:
    rows = [[paper] * WIDTH for _ in range(HEIGHT)]
    for n, letter in enumerate(word):
        for y, bits in enumerate(_GLYPHS[letter]):
            for x, bit in enumerate(bits):
                if bit == "1":
                    rows[y + 2][2 + 4 * n + x] = ink
    return rows


#: Corner colours of the sunset: orange above, violet below, a slow drift across.
_SUNSET = ((255, 176, 84), (232, 150, 96), (150, 72, 132), (128, 60, 140))


def sunset_strip() -> Rows:
    tl, tr, bl, br = _SUNSET
    rows = []
    for y in range(HEIGHT):
        v = y / (HEIGHT - 1)
        row = []
        for x in range(WIDTH):
            u = x / (WIDTH - 1)
            row.append(tuple(
                round((1 - v) * ((1 - u) * tl[c] + u * tr[c]) + v * ((1 - u) * bl[c] + u * br[c]))
                for c in range(3)
            ))
        rows.append(row)
    return rows


RED, BLUE = (255, 0, 0), (0, 0, 255)
BLACK, WHITE = (0, 0, 0), (255, 255, 255)

STRIPS: tuple[tuple[str, str, Rows], ...] = (
    ("red-on-blue", "Red text on blue", text_strip(RED, BLUE)),
    ("black-on-white", "Black text on white", text_strip(BLACK, WHITE)),
    ("sunset", "Sunset gradient", sunset_strip()),
)


def _hex(pixel: Sequence[int]) -> str:
    return "#%02x%02x%02x" % tuple(pixel)


def _takeaway(sid: str, m: dict) -> str:
    worst, changed = m["max_error"], m["changed"]
    if sid == "red-on-blue":
        return L(
            standard=(
                f"A one-pixel red stroke shares its colour sample with the blue "
                f"beside it, so both come out wrong: {changed} of "
                f"{WIDTH * HEIGHT} pixels change, the worst by {worst} of 255. "
                f"Pure red on pure blue is close to the hardest case."
            ),
            novice=(
                f"Each thin red line has to share its colour with the blue dot "
                f"next to it, so neither comes out right. {changed} of the "
                f"{WIDTH * HEIGHT} dots change, some by as much as {worst} on a "
                f"scale that runs to 255. Red on blue was picked because it "
                f"shows the effect about as strongly as it can."
            ),
            expert=f"Cross-pair chroma edges: {changed}/{WIDTH * HEIGHT} px changed, peak {worst}/255.",
        )
    if sid == "black-on-white":
        return L(
            standard=(
                f"Black and white carry no colour, so there is none to lose: "
                f"{changed} pixels change and the worst error is {worst}. The "
                f"letter shapes live in brightness, which every pixel keeps."
            ),
            novice=(
                f"Black and white have no colour in them, only light and dark, "
                f"and every dot keeps its own light and dark. So nothing changes "
                f"here: {changed} dots differ and the largest difference is "
                f"{worst}. Ordinary black writing stays sharp."
            ),
            expert=f"Achromatic: Cb = Cr = 0; {changed} px changed, peak {worst}.",
        )
    return L(
        standard=(
            f"Neighbouring pixels in a smooth gradient are nearly the same "
            f"colour, so sharing one sample changes little: the worst pixel "
            f"moves by {worst} of 255. Film and photographs are mostly like this."
        ),
        novice=(
            f"In a smooth sunset, two dots side by side are almost the same "
            f"colour to begin with, so giving them one colour between them "
            f"changes very little: at most {worst} on a scale that runs to 255. "
            f"Films and photos are mostly like this."
        ),
        expert=f"Low chroma gradient: peak {worst}/255.",
    )


def _strip(sid: str, label: str, rows: Rows) -> ChromaStrip:
    m = measure(rows)
    return ChromaStrip(
        id=sid,
        label=label,
        width=WIDTH,
        height=HEIGHT,
        source=[_hex(p) for row in rows for p in row],
        received=[_hex(p) for row in m["received"] for p in row],
        error=m["error"],
        max_error=m["max_error"],
        changed_pixels=m["changed"],
        max_luma_shift_unclipped=round(m["luma_shift_unclipped"], 2),
        max_luma_shift_clipped=round(m["luma_shift_clipped"], 1),
        description=(
            f"{label}, {WIDTH} by {HEIGHT} pixels, as sent and as rebuilt from "
            f"4:2:2. {m['changed']} of {WIDTH * HEIGHT} pixels differ; the "
            f"largest channel error is {m['max_error']} of 255."
        ),
        takeaway=_takeaway(sid, m),
    )


def chroma_response() -> ChromaResponse:
    width = int(FACTS["width_px"].value)
    height = int(FACTS["height_px"].value)
    inches = float(FACTS["diagonal_inches"].value)
    ppi = math.hypot(width, height) / inches
    colour_width = width // 2
    colour_ppi = ppi * colour_width / width
    return ChromaResponse(
        strips=[_strip(*s) for s in STRIPS],
        luma_width=width,
        luma_height=height,
        chroma_width=colour_width,
        chroma_height=height,
        luma_ppi=round(ppi),
        chroma_ppi_horizontal=round(colour_ppi),
        summary=L(
            standard=(
                f"4:2:2 keeps brightness for every pixel and gives each pair "
                f"side by side one colour. Brightness stays {width} x {height} "
                f"({round(ppi)} per inch); colour becomes {colour_width} x "
                f"{height}, about {round(colour_ppi)} per inch across."
            ),
            novice=(
                f"This is how the fine colour is made to fit: every dot still "
                f"gets its own light and dark, but two dots side by side must "
                f"share one colour. Light and dark stay at {width} by {height} "
                f"({round(ppi)} dots per inch). Colour drops to {colour_width} "
                f"by {height}, about {round(colour_ppi)} per inch from left to "
                f"right."
            ),
            expert=(
                f"Y' {width}x{height} ({round(ppi)} ppi); Cb/Cr "
                f"{colour_width}x{height} (~{round(colour_ppi)} ppi horizontal)."
            ),
        ),
        offered=L(
            standard=(
                "Whether 4:2:2 is offered is for the laptop's graphics driver "
                "to decide; this page does not claim yours offers it. The "
                "S2725QS user's guide (p. 39) has an RGB or YCbCr setting but "
                "does not say which colour sampling DisplayPort or HDMI accepts "
                "at 120 Hz."
            ),
            novice=(
                "Your laptop's graphics software decides whether you can pick "
                "this at all, and this page does not promise that you can. "
                "Dell's guide has a setting for the two ways of sending colour "
                "(RGB or YCbCr), but does not say whether the screen takes this "
                "shared-colour form at 120 pictures a second."
            ),
            expert="Driver-dependent. Guide p. 39: RGB/YCbCr only; sampling at 120 Hz not stated.",
        ),
        method=L(
            standard=(
                "BT.709 matrix, with each pair's colour taken as the plain "
                "average. A real source may filter differently. Brightness "
                "arrives intact until a rebuilt colour falls outside the range "
                "and is cut off, which can move it too."
            ),
            novice=(
                "The sum used here is the standard one for high-definition "
                "video, and the shared colour is the simple average of the two "
                "dots. Your computer may mix them a little differently. Where "
                "the rebuilt colour is stronger than a screen can show, it is "
                "cut off, and then the dot can also look lighter or darker."
            ),
            expert="BT.709, box filter, full range, 10-bit Y'CbCr. RGB clipping can shift luma.",
        ),
        display_note=L(
            standard=(
                "The grid is magnified, which overstates what shows at desk "
                "distance. The screen you are reading this on may also share "
                "colour between pixels."
            ),
            novice=(
                "The squares are drawn much bigger than real dots, so the "
                "damage looks worse than it would from your chair. The screen "
                "you are reading this on might be sharing colour too."
            ),
            expert="Magnified; your own display chain may subsample.",
        ),
    )


CHROMA = chroma_response()
