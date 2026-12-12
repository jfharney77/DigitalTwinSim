#!/usr/bin/env python3
"""Static contrast check for text the diagrams paint on their own fills (DCI-035).

    python3 e2e/check_diagram_contrast.py            # print every pair, fail on any below WCAG AA
    python3 e2e/check_diagram_contrast.py --check    # the same, quiet unless something fails

No browser. It reads two kinds of colour source and computes the WCAG 2 ratio
``(L1 + 0.05) / (L2 + 0.05)`` (relative luminance from linearised sRGB) for
every label colour against every fill it can be drawn on:

* twin-ui's region palette (``packages/twin-ui/src/components/legend/palette.json``):
  each family's ``text`` on its resting ``fill`` and its lit ``activeFill``.
* the local activity ramps registered in ``e2e/diagram_contrast.json``: a
  constant in a frontend source file that holds the ramp's stops, the label
  colours drawn on it, and the translucent plate under the labels if there is
  one. Each ramp is sampled at 11 points from 0 to 1, interpolated the way the
  views do (per channel in sRGB, rounded).

Text under 18.66 px equivalent needs 4.5:1; ``"large": true`` on a ramp entry
lowers that to 3:1. ``ink`` in a ramp entry names two colours of which the view
draws whichever contrasts more with the fill (the ``inkFor`` helper in those
views); the check takes the better of the two at every sample, as the view does.
``outlines`` in the registry are non-text marks held to WCAG 1.4.11 (3:1): the
still outline a lit region wears under reduced motion (DCI-115), against the
canvas and every family's lit fill, and unlike every family's resting outline.
An ``allow`` entry silences one pair and must say why.

The rendered pass in ``e2e/svg_contrast.ts`` (part of the smoke spec) catches
what this registry cannot see: labels over a neighbour, plates it does not
know, colours computed at run time. The same formula and test vectors live in
both files (``e2e/test_diagram_contrast.py``, ``e2e/svg_contrast.test.ts``).
"""

from __future__ import annotations

import json
import pathlib
import re
import sys
from dataclasses import dataclass

ROOT = pathlib.Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "e2e" / "diagram_contrast.json"
PALETTE = ROOT / "packages" / "twin-ui" / "src" / "components" / "legend" / "palette.json"
SAMPLES = 11

RGB = tuple[float, float, float]


# --- WCAG -------------------------------------------------------------------

def hex_rgb(h: str) -> RGB:
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c + c for c in h)
    if len(h) != 6:
        raise ValueError(f"not a #rrggbb colour: #{h}")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def luminance(c: RGB) -> float:
    def lin(v: float) -> float:
        s = v / 255
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4
    r, g, b = c
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast(a: RGB | str, b: RGB | str) -> float:
    if isinstance(a, str):
        a = hex_rgb(a)
    if isinstance(b, str):
        b = hex_rgb(b)
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def over(top: RGB, alpha: float, under: RGB) -> RGB:
    """``top`` at ``alpha`` painted on an opaque ``under`` (source-over, sRGB)."""
    return tuple(alpha * t + (1 - alpha) * u for t, u in zip(top, under))  # type: ignore[return-value]


def to_hex(c: RGB) -> str:
    return "#" + "".join(f"{round(v):02x}" for v in c)


def lerp(a: str, b: str, f: float) -> str:
    pa, pb = hex_rgb(a), hex_rgb(b)
    return to_hex(tuple(round(x + (y - x) * f) for x, y in zip(pa, pb)))  # type: ignore[arg-type]


def sample_ramp(stops: list[tuple[float, str]], n: int = SAMPLES) -> list[tuple[float, str]]:
    out = []
    for i in range(n):
        f = i / (n - 1)
        colour = stops[-1][1]
        for (f0, c0), (f1, c1) in zip(stops, stops[1:]):
            if f <= f1:
                colour = lerp(c0, c1, (f - f0) / (f1 - f0) if f1 > f0 else 0)
                break
        out.append((f, colour))
    return out


# --- Reading constants out of a frontend source file ------------------------

def _const_text(src: str, name: str) -> str:
    m = re.search(rf"\b(?:export\s+)?const\s+{re.escape(name)}\b[^=]*=\s*", src)
    if not m:
        raise KeyError(name)
    # Up to the statement's end: the first ';' at bracket depth 0, or a blank line.
    depth, i = 0, m.end()
    while i < len(src):
        ch = src[i]
        if ch in "[({":
            depth += 1
        elif ch in "])}":
            depth -= 1
        elif ch == ";" and depth == 0:
            break
        elif ch == "\n" and depth == 0 and src[m.end():i].strip():
            break
        i += 1
    return src[m.end():i]


def read_colour(src: str, ref: str) -> str:
    if ref.startswith("#"):
        return ref
    m = re.search(r"#[0-9a-fA-F]{6}\b", _const_text(src, ref))
    if not m:
        raise ValueError(f"{ref} holds no #rrggbb colour")
    return m.group(0)


def read_stops(src: str, ref: str) -> list[tuple[float, str]]:
    body = _const_text(src, ref)
    pairs = re.findall(r"\[\s*([0-9.]+)\s*,\s*\"(#[0-9a-fA-F]{6})\"\s*\]", body)
    if pairs:
        return [(float(f), c) for f, c in pairs]
    colours = re.findall(r"#[0-9a-fA-F]{6}\b", body)
    if len(colours) < 2:
        raise ValueError(f"{ref} is not a ramp")
    return [(i / (len(colours) - 1), c) for i, c in enumerate(colours)]


def read_number_list(src: str, ref: str) -> list[float]:
    return [float(x) for x in re.findall(r"-?[0-9.]+", _const_text(src, ref))]


# --- The check ----------------------------------------------------------------

@dataclass
class Pair:
    source: str
    text: str
    on: str
    behind: str
    ratio: float
    required: float
    allowed: str | None = None

    @property
    def ok(self) -> bool:
        return self.ratio + 1e-9 >= self.required or self.allowed is not None


def palette_pairs(palette: dict) -> list[Pair]:
    out = []
    for fam, c in palette["families"].items():
        if fam == "ghost":
            continue  # drawn as a dotted outline on the canvas, not a fill
        for which in ("fill", "activeFill"):
            out.append(Pair(f"twin-ui palette: {fam}.{which}", c["text"], c[which], c[which],
                            contrast(c["text"], c[which]), 4.5))
    return out


def ramp_pairs(entry: dict) -> list[Pair]:
    path = ROOT / entry["file"]
    src = path.read_text()
    stops = read_stops(src, entry["stops"])
    fills = [(f"{entry['stops']}@{f:.1f}", c) for f, c in sample_ramp(stops)]
    fills += [(ref, read_colour(src, ref)) for ref in entry.get("fills", [])]
    required = 3.0 if entry.get("large") else 4.5
    plate = entry.get("plate")
    if plate:
        prgb = tuple(read_number_list(src, plate["rgb"])[:3]) if not plate["rgb"].startswith("#") \
            else hex_rgb(plate["rgb"])
        palpha = read_number_list(src, plate["alpha"])[0] if isinstance(plate["alpha"], str) else plate["alpha"]
    out = []
    label = f"{entry['component']}: {entry['file'].split('/')[-1]}"
    for where, fill in fills:
        behind = to_hex(over(prgb, palpha, hex_rgb(fill))) if plate else fill  # type: ignore[arg-type]
        for t in entry.get("text", []):
            colour = read_colour(src, t)
            out.append(Pair(f"{label} {t} on {where}", colour, fill, behind, contrast(colour, behind), required))
        if "ink" in entry:
            inks = [read_colour(src, t) for t in entry["ink"]]
            best = max(inks, key=lambda c: contrast(c, behind))
            out.append(Pair(f"{label} ink({'|'.join(entry['ink'])}) on {where}", best, fill, behind,
                            contrast(best, behind), required))
    return out


def read_token(path: pathlib.Path, prop: str) -> str:
    """A custom property's first ``:root`` value in a stylesheet (``--accent: #ffd23f;``)."""
    m = re.search(rf"{re.escape(prop)}\s*:\s*(#[0-9a-fA-F]{{3,6}})\b", path.read_text())
    if not m:
        raise ValueError(f"{path}: no hex value for {prop}")
    return m.group(1).lower()


def outline_pairs(entry: dict, palette: dict) -> list[Pair]:
    """A non-text outline (WCAG 1.4.11, 3:1) against the canvas and each family's
    fills, and a check that it is not the same colour as the unlit outline."""
    colour = read_token(ROOT / entry["tokens"], entry["colour"])
    required = entry.get("required", 3.0)
    out = []
    for key in entry.get("against", []):
        if key == "background":
            bg = palette["background"]
            out.append(Pair(f"outline {entry['colour']} on canvas ({entry['name']})", colour, bg, bg,
                            contrast(colour, bg), required))
            continue
        for fam, c in palette["families"].items():
            out.append(Pair(f"outline {entry['colour']} on {fam}.{key} ({entry['name']})", colour, c[key], c[key],
                            contrast(colour, c[key]), required))
    unlike = entry.get("unlike")
    if unlike:
        for fam, c in palette["families"].items():
            same = c[unlike].lower() == colour
            # Distinct from the unlit outline: a different colour (ratio > 1).
            out.append(Pair(f"outline {entry['colour']} unlike {fam}.{unlike} ({entry['name']})", colour,
                            c[unlike], c[unlike], 1.0 if same else max(contrast(colour, c[unlike]), 1.0 + 1e-6),
                            1.0 + 1e-6))
    return out


def run(registry: dict | None = None) -> list[Pair]:
    registry = registry if registry is not None else json.loads(REGISTRY.read_text())
    palette = json.loads(PALETTE.read_text())
    pairs = palette_pairs(palette)
    for entry in registry.get("ramps", []):
        pairs += ramp_pairs(entry)
    for entry in registry.get("outlines", []):
        pairs += outline_pairs(entry, palette)
    allow = registry.get("allow", [])
    for a in allow:
        if len(a.get("reason", "").strip()) < 10:
            raise ValueError(f"allow-list entry {a!r} needs a reason")
    for p in pairs:
        for a in allow:
            if re.search(a["source"], p.source):
                p.allowed = a["reason"]
    return pairs


def main(argv: list[str]) -> int:
    quiet = "--check" in argv
    pairs = run()
    bad = [p for p in pairs if not p.ok]
    for p in pairs:
        if quiet and p.ok:
            continue
        mark = "ok  " if p.ok else "FAIL"
        extra = f" (allowed: {p.allowed})" if p.allowed and p.ratio < p.required else ""
        plate = f" via plate {p.behind}" if p.behind != p.on else ""
        print(f"{mark} {p.ratio:5.2f}:1 (needs {p.required}) {p.text} on {p.on}{plate}  {p.source}{extra}")
    print(f"{len(pairs)} pairs, {len(bad)} below WCAG AA")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
