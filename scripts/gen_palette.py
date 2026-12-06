#!/usr/bin/env python3
"""Publish the one palette for region kinds, and prove it survives colour blindness.

    python3 scripts/gen_palette.py            # write packages/twin-ui/src/components/legend/palette.json
    python3 scripts/gen_palette.py --check    # fail if it is stale or the palette is not safe
    python3 scripts/gen_palette.py --report   # which kinds fall back to neutral, and in which twins

There is one kind-to-family mapping in the repo and it is not here: it is
``scripts/gen_thumbnails.py`` (``family``, ``PALETTE``, ``DASHED_KINDS``), which
the landing page's thumbnails already use. This script reads every frontend's
``RegionKind`` union, asks that mapping for each kind's family, derives the
dark-diagram shades of each family colour, and writes the result as data the
frontends import (``@twinsim/twin-ui``: ``kindStyles``, ``familyOf``,
``Legend``). A kind the mapping does not know is ``other`` (neutral) and is
listed under ``unknown`` in the file and by ``--report``.

The validator: every pair of the nine family colours is compared as a reader
with normal vision, deuteranopia and protanopia would see it (Machado, Oliveira
and Fernandes 2009, severity 1.0, applied in linear RGB), and the CIE76
distance in L*a*b* must be at least ``MIN_DISTANCE`` in all three. All pairs
are checked, not only neighbours on a wheel: any two families can sit side by
side on a map.
"""

from __future__ import annotations

import itertools
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import gen_thumbnails as thumbs  # noqa: E402  (the single source of the mapping)

OUT = ROOT / "packages/twin-ui/src/components/legend/palette.json"

#: The diagram background the shades are mixed toward (the maps' panel colour).
DIAGRAM_BACKGROUND = "#0d1420"
#: The smallest CIE76 distance allowed between two families, in any vision.
MIN_DISTANCE = 18.0
#: Readable names for the legend.
LABELS = {
    "compute": "Compute",
    "memory": "Memory",
    "storage": "Storage",
    "network": "Network",
    "power": "Power",
    "cooling": "Cooling",
    "management": "Management",
    "security": "Security",
    "ghost": "Absent or not built",
    "other": "Structure and other",
}
#: Legend order.
ORDER = ("compute", "memory", "storage", "network", "power", "cooling", "management", "security",
         "other", "ghost")

VISION = {
    "normal": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    "deuteranopia": ((0.367322, 0.860646, -0.227968),
                     (0.280085, 0.672501, 0.047413),
                     (-0.011820, 0.042940, 0.968881)),
    "protanopia": ((0.152286, 1.052583, -0.204868),
                   (0.114503, 0.786281, 0.099216),
                   (-0.003882, -0.048116, 1.051998)),
}


def _rgb(colour: str) -> tuple[int, int, int]:
    c = colour.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def _linear(channel: int) -> float:
    v = channel / 255
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def seen_as(colour: str, vision: str) -> tuple[float, float, float]:
    """The colour in linear RGB as a reader with this vision sees it."""
    lin = [_linear(c) for c in _rgb(colour)]
    return tuple(min(1.0, max(0.0, sum(m * v for m, v in zip(row, lin)))) for row in VISION[vision])


def _lab(lin: tuple[float, float, float]) -> tuple[float, float, float]:
    r, g, b = lin
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t: float) -> float:
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116

    return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))


def distance(a: str, b: str, vision: str) -> float:
    la, lb = _lab(seen_as(a, vision)), _lab(seen_as(b, vision))
    return sum((p - q) ** 2 for p, q in zip(la, lb)) ** 0.5


def validate(palette: dict[str, str], minimum: float = MIN_DISTANCE) -> list[str]:
    """Every pair of families too close in some vision, as readable lines."""
    problems = []
    for a, b in itertools.combinations(sorted(palette), 2):
        for vision in VISION:
            d = distance(palette[a], palette[b], vision)
            if d < minimum:
                problems.append(f"{a} {palette[a]} and {b} {palette[b]}: {d:.1f} under {vision} "
                                f"(minimum {minimum:g})")
    return problems


def mix(colour: str, toward: str, share: float) -> str:
    """`share` of `colour`, the rest `toward`."""
    a, b = _rgb(colour), _rgb(toward)
    return "#" + "".join(f"{round(p * share + q * (1 - share)):02x}" for p, q in zip(a, b))


def shades(base: str) -> dict[str, str]:
    return {
        "base": base,
        "fill": mix(base, DIAGRAM_BACKGROUND, 0.20),
        # 0.36, not 0.42: with the lightened text below, a family's label reads at
        # 5.3:1 or better on its own lit fill (e2e/check_diagram_contrast.py).
        "activeFill": mix(base, DIAGRAM_BACKGROUND, 0.36),
        "stroke": mix(base, DIAGRAM_BACKGROUND, 0.62),
        "text": mix(base, "#ffffff", 0.60),
    }


def kinds_by_twin() -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for types in sorted(ROOT.glob("*/frontend/src/types.ts")):
        m = re.search(r"export type RegionKind\s*=([^;]*);", types.read_text())
        if m:
            out[types.parts[len(ROOT.parts)]] = re.findall(r'"([^"]+)"', m.group(1))
    return out


def build() -> dict:
    families = {name: {"label": LABELS[name], **shades(thumbs.PALETTE[name])}
                for name in ORDER if name not in ("ghost",)}
    neutral = thumbs.PALETTE["other"]
    light = mix(neutral, "#ffffff", 0.55)
    families["other"]["text"] = light
    families["other"]["stroke"] = mix(neutral, "#ffffff", 0.85)
    # Absent things have no fill of their own: an outline in dots, in neutral.
    families["ghost"] = {"label": LABELS["ghost"], "base": neutral, "fill": DIAGRAM_BACKGROUND,
                         "activeFill": mix(neutral, DIAGRAM_BACKGROUND, 0.35),
                         "stroke": mix(neutral, "#ffffff", 0.7), "text": light}
    kinds: dict[str, str] = {}
    for twin_kinds in kinds_by_twin().values():
        for kind in twin_kinds:
            kinds[kind] = thumbs.family(kind)
    ghost = sorted(k for k in kinds if k.lower() in thumbs.DASHED_KINDS)
    return {
        "generatedBy": "scripts/gen_palette.py (mapping: scripts/gen_thumbnails.py)",
        "background": DIAGRAM_BACKGROUND,
        "order": list(ORDER),
        "families": {name: families[name] for name in ORDER},
        "ghostKinds": ghost,
        "kinds": dict(sorted(kinds.items())),
        "unknown": sorted(k for k, f in kinds.items() if f == "other" and k not in ghost),
    }


def render() -> str:
    return json.dumps(build(), indent=2) + "\n"


def report() -> str:
    by_twin = kinds_by_twin()
    lines = []
    total = unknown = 0
    for twin, kinds in by_twin.items():
        neutral = [k for k in kinds if thumbs.family(k) == "other" and k.lower() not in thumbs.DASHED_KINDS]
        total += len(kinds)
        unknown += len(neutral)
        if neutral:
            lines.append(f"{twin}: {len(neutral)} of {len(kinds)} kinds neutral: {', '.join(neutral)}")
    lines.append(f"{unknown} of {total} kind uses across {len(by_twin)} frontends fall back to neutral")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    problems = validate(thumbs.PALETTE)
    for p in problems:
        print("palette: " + p)
    if "--report" in argv:
        print(report())
        return 1 if problems else 0
    text = render()
    if "--check" in argv:
        if problems:
            return 1
        if not OUT.exists() or OUT.read_text() != text:
            print(f"{OUT.relative_to(ROOT)} is stale: run python3 scripts/gen_palette.py")
            return 1
        print(f"palette ok: {len(thumbs.PALETTE)} families, every pair at least {MIN_DISTANCE:g} apart "
              "in normal vision, deuteranopia and protanopia")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text)
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
