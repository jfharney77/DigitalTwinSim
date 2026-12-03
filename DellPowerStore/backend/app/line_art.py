"""Service-view line drawings of the PowerStore base enclosure.

These are this repo's own drawings, redrawn in the house style from two
figures of Dell's hardware guide. The guide was opened and read (the PDF, Rev.
A13, on 2026-12-03); no part of a Dell figure is copied, traced or embedded.
What is taken from the figures is the functional layout — which part sits
where — and nothing else:

* Figure 1, "Base enclosure front view" (page 7): 25 drive slots in one row,
  slots 0-20 for NVMe SSD or SCM drives, slots 21-24 for NVMe NVRAM drives,
  the enclosure power LED on the left ear.
* Figure 5, "Base enclosure rear view with hardware component locations"
  (page 10) and its Table 3: node B above node A; on node B, left to right,
  the power supply module, I/O module slots 0 and 1, the embedded module;
  node A carries the same parts in the opposite order.

What the figures do not settle is left out, and each caption says so: Figure 5
labels the two I/O module slots as a pair, so the drawing does not number
them, and the ports of the embedded module are not placed.

One geometry serves both outputs. ``FIGURES`` holds each drawing's boxes;
``render_svg`` turns them into the file under ``frontend/public/lineart/`` and
``hotspots`` into the 0-1 polygons ``PhotoKey`` outlines, so a hotspot cannot
drift from the shape it outlines. ``tests/test_line_art.py`` fails if a file on
disk is not what ``render_svg`` returns. Rewrite the files with::

    cd DellPowerStore/backend && .venv/bin/python -m app.line_art

Pure: this module imports nothing but ``typing``.
"""

from __future__ import annotations

from typing import NamedTuple

MANUAL_TITLE = (
    "Dell PowerStore Hardware Information Guide for PowerStore 1000, 1200, 3000, "
    "3200, 5000, 5200, 7000, 9000, and 9200"
)
MANUAL_REVISION = "Version 5.x, October 2026, Rev. A13"
MANUAL_URL = "https://dl.dell.com/topicspdf/pwrstr-hwg_en-us.pdf"

# House style: the dark diagram panel, one line colour, monospace labels.
_BG = "#0b1220"
_LINE = "#c9d4e5"
_DIM = "#6f819c"
_TEXT = "#dbe4f3"
_FONT = "ui-monospace, 'SF Mono', Menlo, Consolas, monospace"


class Box(NamedTuple):
    """A rectangle in the drawing's own units; ``region`` names the anatomy region it is."""

    x: float
    y: float
    w: float
    h: float
    region: str | None = None


class Figure(NamedTuple):
    id: str
    file: str          # under frontend/public
    width: int
    height: int
    title: str         # the SVG's accessible name
    figure: str        # the figure it is redrawn from
    page: int
    parts: tuple[Box, ...]


# --- front view -------------------------------------------------------------

_FW, _FH = 1000, 300
_F_TOP, _F_BOT = 70.0, 210.0            # the enclosure's face
_F_X0, _F_X1 = 64.0, 936.0              # the drive row, between the two ears
_SLOT_W = (_F_X1 - _F_X0) / 25


def _slot_x(n: int) -> float:
    return _F_X0 + n * _SLOT_W


_FRONT = Figure(
    id="front",
    file="lineart/powerstore-front.svg",
    width=_FW,
    height=_FH,
    title="PowerStore base enclosure, front view: 25 drive slots in one row",
    figure="Figure 1. Base enclosure front view",
    page=7,
    parts=(
        Box(_slot_x(0), _F_TOP, _SLOT_W * 21, _F_BOT - _F_TOP, "drive-bay"),
        Box(_slot_x(21), _F_TOP, _SLOT_W * 4, _F_BOT - _F_TOP, "nvram"),
    ),
)

# --- rear view --------------------------------------------------------------

_RW, _RH = 1000, 400
_R_X0, _R_X1 = 20.0, 980.0
_R_B = (60.0, 180.0)                    # node B, the upper canister (top, bottom)
_R_A = (180.0, 300.0)                   # node A, the lower canister
_PAD = 8.0
# Left-to-right shares of a canister's width, read from Figure 5's callouts:
# power supply, the two I/O module slots, embedded module. Node A is the same
# canister turned over, so its order is the reverse.
_PSU, _IO = 0.25, 0.28


def _row(top: float, bottom: float, order: str, node: str) -> tuple[Box, ...]:
    w = _R_X1 - _R_X0
    psu_w, io_w = w * _PSU, w * _IO / 2
    emb_w = w - psu_w - 2 * io_w
    y, h = top + _PAD, bottom - top - 2 * _PAD
    if order == "psu-first":            # node B: PSU · slot 1 · slot 0 · embedded
        cells = (("psu", psu_w), ("iomod2", io_w), ("iomod1", io_w), ("embedded", emb_w))
    else:                               # node A: embedded · slot 0 · slot 1 · PSU
        cells = (("embedded", emb_w), ("iomod1", io_w), ("iomod2", io_w), ("psu", psu_w))
    out, x = [], _R_X0
    for name, cw in cells:
        region = f"iomod-{node}{name[-1]}" if name.startswith("iomod") else f"{name}-{node}"
        out.append(Box(x + _PAD / 2, y, cw - _PAD, h, region))
        x += cw
    return tuple(out)


_REAR = Figure(
    id="rear",
    file="lineart/powerstore-rear.svg",
    width=_RW,
    height=_RH,
    title="PowerStore base enclosure, rear view: node B above node A",
    figure="Figure 5. Base enclosure rear view with hardware component locations",
    page=10,
    parts=_row(*_R_B, "psu-first", "b") + _row(*_R_A, "embedded-first", "a"),
)

FIGURES: dict[str, Figure] = {f.id: f for f in (_FRONT, _REAR)}


def credit(fig: Figure) -> str:
    """The line rendered beside the drawing. It always says it is a redraw."""
    return (
        f"Redrawn for this teaching tool from {fig.figure} (page {fig.page}), "
        f"{MANUAL_TITLE}, {MANUAL_REVISION}. Not a Dell drawing."
    )


def hotspots(fig: Figure) -> list[tuple[str, list[tuple[float, float]]]]:
    """``(region id, polygon)`` for every part that is an anatomy region, in 0-1 coordinates."""
    out = []
    for b in fig.parts:
        if b.region is None:
            continue
        x0, y0 = round(b.x / fig.width, 4), round(b.y / fig.height, 4)
        x1, y1 = round((b.x + b.w) / fig.width, 4), round((b.y + b.h) / fig.height, 4)
        out.append((b.region, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]))
    return out


# --- drawing ----------------------------------------------------------------


def _n(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def _rect(x: float, y: float, w: float, h: float, *, stroke: str = _LINE, sw: float = 1.5,
          rx: float = 2, dash: str = "") -> str:
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<rect x="{_n(x)}" y="{_n(y)}" width="{_n(w)}" height="{_n(h)}" rx="{_n(rx)}" '
            f'fill="none" stroke="{stroke}" stroke-width="{_n(sw)}"{d}/>')


def _line(x0: float, y0: float, x1: float, y1: float, *, stroke: str = _LINE, sw: float = 1.5) -> str:
    return (f'<line x1="{_n(x0)}" y1="{_n(y0)}" x2="{_n(x1)}" y2="{_n(y1)}" '
            f'stroke="{stroke}" stroke-width="{_n(sw)}"/>')


def _text(x: float, y: float, s: str, *, size: int = 24, fill: str = _TEXT, anchor: str = "middle") -> str:
    s = s.replace("&", "&amp;").replace("<", "&lt;")
    return (f'<text x="{_n(x)}" y="{_n(y)}" font-family="{_FONT}" font-size="{size}" '
            f'fill="{fill}" text-anchor="{anchor}">{s}</text>')


def _bracket(x0: float, x1: float, y: float, tick: float) -> str:
    return (f'<path d="M{_n(x0)} {_n(y + tick)}V{_n(y)}H{_n(x1)}V{_n(y + tick)}" fill="none" '
            f'stroke="{_DIM}" stroke-width="1.5"/>')


def _front_body() -> list[str]:
    out = [
        _rect(20, _F_TOP - 6, 960, _F_BOT - _F_TOP + 12, sw=2, rx=3),            # the enclosure
        _line(_F_X0 - 6, _F_TOP - 6, _F_X0 - 6, _F_BOT + 6),                     # left ear
        _line(_F_X1 + 6, _F_TOP - 6, _F_X1 + 6, _F_BOT + 6),                     # right ear
        _rect(34, _F_TOP + 14, 8, 62, rx=4),                                     # enclosure power LED
    ]
    for n in range(25):
        x = _slot_x(n) + 3
        w = _SLOT_W - 6
        out.append(_rect(x, _F_TOP + 4, w, _F_BOT - _F_TOP - 8))                 # the carrier
        out.append(_rect(x + w * 0.3, _F_TOP + 16, w * 0.4, 58, stroke=_DIM, sw=1, rx=1))   # its label
        if n <= 20:                                                              # SSD / SCM: one latch
            out.append(_rect(x + 4, _F_BOT - 46, w - 8, 22, rx=1))
        else:                                                                    # NVRAM: a split latch
            out.append(_rect(x + 4, _F_BOT - 46, w - 8, 9, rx=1))
            out.append(_rect(x + 4, _F_BOT - 33, w - 8, 9, rx=1))
        out.append(_rect(x + w / 2 - 5, _F_BOT - 16, 4, 4, stroke=_DIM, sw=1, rx=0))        # activity LED
        out.append(_rect(x + w / 2 + 1, _F_BOT - 16, 4, 4, stroke=_DIM, sw=1, rx=0))        # fault LED
    out += [
        _bracket(_slot_x(0) + 3, _slot_x(21) - 3, 44, 12),
        _text((_slot_x(0) + _slot_x(21)) / 2, 34, "slots 0-20: NVMe SSD or SCM drives"),
        _bracket(_slot_x(21) + 3, _slot_x(25) - 3, _F_BOT + 30, -12),
        _text(_slot_x(25) - 3, _F_BOT + 56, "slots 21-24: NVMe NVRAM drives", anchor="end"),
        _text(20, _F_BOT + 30, "power LED", size=16, fill=_DIM, anchor="start"),
    ]
    return out


def _io_module(b: Box, upside_down: bool) -> list[str]:
    """A 4-port I/O module: ports 0-3 and a fault LED, as Figure 5 numbers them."""
    out = [_rect(b.x, b.y, b.w, b.h)]
    pw, ph = (b.w - 40) / 4 - 6, 26
    py = b.y + (10 if upside_down else b.h - ph - 10)
    ty = b.y + (ph + 26 if upside_down else b.h - ph - 16)
    for i in range(4):
        slot = 3 - i if upside_down else i
        # Upside down the LED is at the left and the ports count down to the right.
        px = b.x + (32 if upside_down else 8) + i * (pw + 6)
        out.append(_rect(px, py, pw, ph, sw=1.2, rx=1))
        out.append(_text(px + pw / 2, ty, str(slot), size=16, fill=_DIM))
    lx = b.x + (14 if upside_down else b.w - 14)
    out.append(f'<circle cx="{_n(lx)}" cy="{_n(py + ph / 2)}" r="4" fill="none" stroke="{_DIM}" stroke-width="1.2"/>')
    return out


def _rear_body() -> list[str]:
    out = [
        _rect(_R_X0, _R_B[0], _R_X1 - _R_X0, _R_A[1] - _R_B[0], sw=2, rx=3),     # the enclosure
        _line(_R_X0, _R_B[1], _R_X1, _R_B[1], stroke=_DIM),                      # between the nodes
    ]
    names = {"psu": "power supply", "embedded": "embedded module"}
    for b in _REAR.parts:
        kind, node = b.region.split("-", 1)
        top = node.startswith("b")
        if kind.startswith("iomod"):
            out += _io_module(b, upside_down=top)
            continue
        out.append(_rect(b.x, b.y, b.w, b.h))
        out.append(_text(b.x + b.w / 2, b.y + b.h / 2 + 4, names[kind]))
        if kind == "psu":                                                        # the AC inlet
            ix = b.x + (b.w - 54 if top else 14)
            out.append(_rect(ix, b.y + b.h - 32, 40, 22, sw=1.2))
    # The two I/O module slots are labelled as a pair, as the figure labels them.
    for row, y, tick, ty in ((_R_B, _R_B[0] - 16, 10, _R_B[0] - 24), (_R_A, _R_A[1] + 16, -10, _R_A[1] + 42)):
        io = [b for b in _REAR.parts if b.region.startswith("iomod") and (b.y < _R_B[1]) == (row is _R_B)]
        x0, x1 = min(b.x for b in io), max(b.x + b.w for b in io)
        out.append(_bracket(x0, x1, y, tick))
        out.append(_text((x0 + x1) / 2, ty, "I/O module slots 0 and 1"))
    out += [
        _text(_R_X1, _R_B[0] - 24, "node B", anchor="end"),
        _text(_R_X0, _R_A[1] + 42, "node A", anchor="start"),
    ]
    return out


def render_svg(fig: Figure) -> str:
    """The whole file, byte for byte. No ``<image>``: nothing is embedded."""
    body = _front_body() if fig.id == "front" else _rear_body()
    number = fig.figure.split(".")[0]
    note = f"Redrawn from {number} of the Dell PowerStore Hardware Information Guide (Rev. A13). Not a Dell drawing."
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {fig.width} {fig.height}" '
        f'role="img" aria-labelledby="t d">',
        f"<title id=\"t\">{fig.title}</title>",
        f"<desc id=\"d\">{credit(fig)}</desc>",
        f'<rect width="{fig.width}" height="{fig.height}" fill="{_BG}"/>',
        *body,
        _text(fig.width / 2, fig.height - 14, note, size=15, fill=_DIM),
        "</svg>",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":  # pragma: no cover - a one-line writer, checked by the test
    import pathlib

    public = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
    for figure in FIGURES.values():
        path = public / figure.file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_svg(figure), encoding="utf-8")
        print(f"wrote {path.relative_to(public.parents[1])}")
