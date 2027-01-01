#!/usr/bin/env python3
"""One printable A3 poster per twin (future_enhancements/19).

    python3 scripts/gen_posters.py                    # every live twin -> site/posters/
    python3 scripts/gen_posters.py GPU DellIR7000     # just these
    python3 scripts/gen_posters.py --out /tmp/p       # somewhere else
    python3 scripts/gen_posters.py --html-only        # the pages, no PDFs, no browser
    python3 scripts/gen_posters.py --level 1          # prose at reading level 1 (default 3)
    python3 scripts/gen_posters.py --index A B        # write index.html even for a named subset

Each poster is one self-contained HTML page (inline CSS, inline SVG, no
network) and, unless ``--html-only``, one PDF made from it with Playwright's
``page.pdf()`` by ``scripts/posters_pdf.mjs``. That script also runs the two
acceptance checks in the browser and on the file, and this one fails if either
does: every poster is exactly one page, and no text on it is under 9 pt.

**Why a generated page and not a ``#poster`` route.** The spec asked for a
route in each twin. Every twin has its own bespoke ``App.tsx``, so a route is
109 hand edits and 109 pages to keep in step. A poster needs nothing a twin's
frontend computes: the map, the one idea, the phases and the sources are all
backend data. So the poster is built from that data directly, by importing
each backend in-process the way ``scripts/gen_thumbnails.py`` does and calling
its routes as plain functions (``twinkit.static_dispatch``):

    the map        GET /api/anatomy  (regions, labels, kinds), drawn here
    the one idea   components.json   ``description``
    the counter    the trace's ``viz.heroCounters`` where the twin declares one
    the phases     the trace endpoint named in components.json
    the sources    GET /api/tour ``sources``, else the twin's ``sources.json``

**The print palette.** The twins' diagrams are dark. A poster is ink on paper,
so the map is redrawn in ``PRINT_PALETTE`` below: one light fill and one dark
outline per kind family, the same nine families the thumbnails and the twins'
own maps use. It is a palette chosen for print, not the screen palette
inverted.

Output is generated and gitignored (``site/``). ``scripts/build_site.sh`` runs
this when ``SITE_POSTERS=1``.
"""

from __future__ import annotations

import html
import importlib
import json
import os
import pathlib
import re
import subprocess
import sys
import warnings
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import gen_thumbnails as thumbs  # noqa: E402  (the map loader and the kind families)

#: The smallest type on a poster, in points. The acceptance check is 9.
MIN_PT = 9.0
#: Map labels are set a little above the floor so rounding cannot dip under it.
LABEL_PT = 9.6

# A3 landscape, in millimetres, and the margin `@page` takes off each side.
PAGE_W, PAGE_H, MARGIN = 420.0, 297.0, 12.0
BODY_W, BODY_H = PAGE_W - 2 * MARGIN, PAGE_H - 2 * MARGIN
#: The box the map is fitted into (the left column).
MAP_W, MAP_H = 258.0, 178.0
PT_PER_MM = 72.0 / 25.4

#: family -> (fill, outline). Light fills that survive a mono laser printer as
#: distinct greys are not achievable for nine families; the outline weight and
#: the printed label carry the meaning, the tint groups.
PRINT_PALETTE: dict[str, tuple[str, str]] = {
    "compute": ("#d6e9fb", "#1c5fa5"),
    "memory": ("#e6dbfa", "#5b2fa8"),
    "storage": ("#f8eebf", "#7a6200"),
    "network": ("#d5f3de", "#1d6b38"),
    "power": ("#fbd9d6", "#a3271f"),
    "cooling": ("#d3effa", "#136783"),
    "management": ("#e6e9eb", "#4a545c"),
    "security": ("#f7d7ef", "#8f2475"),
    "other": ("#eef0f2", "#5a636e"),
}
INK = "#161616"
INK_MUTED = "#4a4a4a"
RULE = "#b8bcc2"

LEVEL_NAME = {1: "Novice", 2: "Plain", 3: "Standard", 4: "Technical", 5: "Expert"}


# --- reading one backend ------------------------------------------------------


def _get(app: Any, path: str, level: int) -> Any | None:
    """One GET, in-process. ``None`` when the twin has no such route."""
    from twinkit.static_dispatch import dispatch

    try:
        status, body = dispatch(app, "GET", path, {"level": str(level)}, None)
    except Exception:
        return None
    return body if status == 200 else None


def _steps(trace: Any) -> list[dict[str, Any]]:
    """The list of steps inside a trace response, whatever it is called."""
    if isinstance(trace, list):
        return [s for s in trace if isinstance(s, dict)]
    if isinstance(trace, dict):
        for key in ("trace", "steps", "states"):
            got = trace.get(key)
            if isinstance(got, list) and got and isinstance(got[0], dict):
                return got
    return []


def gather(component: dict[str, Any], level: int = 3) -> dict[str, Any]:
    """Everything one poster prints, as plain data."""
    directory = ROOT / component["directory"]
    backend = directory / "backend"
    data: dict[str, Any] = {
        "name": component["name"],
        "directory": component["directory"],
        "title": component["displayName"],
        "idea": component.get("description") or "",
        "family": component.get("family") or "",
        "frontendPort": component.get("frontendPort"),
        "level": level,
        "map": None,
        "hero": None,
        "phases": [],
        "stepCount": 0,
        "scenarios": [],
        "sources": [],
        "sourceTotal": 0,
        "overview": "",
        "notes": [],
    }
    anatomy = trace = tour = scenarios = None
    with thumbs._holding_app(backend), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            app = importlib.import_module("app.main").app
        except Exception as exc:  # a backend that will not import is stated, not hidden
            data["notes"].append(f"backend did not import ({type(exc).__name__})")
            app = None
        if app is not None:
            anatomy = _get(app, "/api/anatomy", level)
            if isinstance(anatomy, list):  # GPU serves a list of dies
                anatomy = anatomy[0] if anatomy else None
            endpoint = component.get("traceEndpoint")
            if endpoint:
                trace = _get(app, endpoint, level)
            tour = _get(app, "/api/tour", level)
            scenarios = _get(app, "/api/scenarios", level)

    # The map: the anatomy's own regions with their labels.
    regions = []
    if isinstance(anatomy, dict) and isinstance(anatomy.get("regions"), list):
        for r in anatomy["regions"]:
            try:
                x, y, w, h = (float(r[k]) for k in ("x", "y", "w", "h"))
            except (KeyError, TypeError, ValueError):
                continue
            if w > 0 and h > 0:
                regions.append({"id": str(r.get("id", "")), "kind": str(r.get("kind", "")),
                                "label": str(r.get("label") or ""), "x": x, "y": y, "w": w, "h": h})
        if regions:
            width = max(float(anatomy.get("width") or 0), max(r["x"] + r["w"] for r in regions))
            height = max(float(anatomy.get("height") or 0), max(r["y"] + r["h"] for r in regions))
            data["map"] = {"width": width, "height": height, "regions": regions}
        if isinstance(anatomy.get("overview"), str):
            data["overview"] = anatomy["overview"]
        name = str(anatomy.get("name") or "").split(" · ")[0].strip()
        if name:
            data["title"] = name
    if data["map"] is None:
        # No labelled anatomy over the API: fall back to whatever the thumbnail
        # generator can find in app.anatomy (unlabelled), or say there is none.
        try:
            width, height, plain = thumbs.load_map(directory)
            data["map"] = {"width": width, "height": height,
                           "regions": [dict(r, label="") for r in plain]}
        except thumbs.NoMap as exc:
            data["notes"].append(f"no anatomy map ({exc})")

    # The phases, and the hero counter where the twin declares one.
    steps = _steps(trace)
    data["stepCount"] = len(steps)
    seen: dict[str, dict[str, Any]] = {}
    for s in steps:
        phase = s.get("phase")
        if isinstance(phase, str) and phase:
            entry = seen.setdefault(phase, {"phase": phase, "label": str(s.get("label") or ""), "steps": 0})
            entry["steps"] += 1
    data["phases"] = list(seen.values())
    viz = trace.get("viz") if isinstance(trace, dict) else None
    heroes = (viz or {}).get("heroCounters") or []
    if heroes and steps:
        hero = heroes[0]
        value = steps[-1].get(hero.get("field"))
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            data["hero"] = {"label": hero.get("label", ""), "value": value,
                            "unit": hero.get("unit", ""), "meaning": hero.get("meaning", "")}
    if not data["phases"] and isinstance(scenarios, list):
        data["scenarios"] = [str(s.get("title") or s.get("id")) for s in scenarios if isinstance(s, dict)]

    # Sources: the tour's own list, else the labelled entries of sources.json.
    sources: list[dict[str, str]] = []
    if isinstance(tour, dict):
        inner = tour.get("tour") if isinstance(tour.get("tour"), dict) else tour
        for s in inner.get("sources") or []:
            if isinstance(s, dict) and s.get("url"):
                sources.append({"label": str(s.get("label") or s["url"]), "url": str(s["url"])})
    if not sources:
        path = directory / "sources.json"
        if path.exists():
            for s in json.loads(path.read_text()):
                if s.get("label") and s.get("url", "").startswith("http"):
                    sources.append({"label": str(s["label"]), "url": str(s["url"])})
    data["sourceTotal"] = len(sources)
    data["sources"] = sources
    return data


# --- drawing the map ----------------------------------------------------------


def _n(value: float) -> str:
    s = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _wrap(label: str, max_chars: int) -> list[str] | None:
    """Break a label into at most three lines of ``max_chars``; None if it cannot be."""
    if max_chars < 3:
        return None
    lines: list[str] = []
    current = ""
    for word in label.split():
        if len(word) > max_chars:
            return None
        trial = f"{current} {word}".strip()
        if len(trial) <= max_chars:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines if 0 < len(lines) <= 3 else None


def draw_map(amap: dict[str, Any], title: str) -> tuple[str, int, int]:
    """``(svg, labelled, total)``: the map in the print palette, sized in mm.

    A label is printed only where its region can hold it at ``LABEL_PT``; a
    label that would not fit is left off rather than shrunk under the floor.
    Containers (regions with others inside) carry theirs along the top edge.
    """
    width, height, regions = amap["width"], amap["height"], amap["regions"]
    scale = min(MAP_W / width, MAP_H / height)  # mm per map unit
    w_mm, h_mm = width * scale, height * scale
    font = (LABEL_PT / PT_PER_MM) / scale  # map units
    char = font * 0.56
    line = font * 1.18
    pad = font * 0.35

    ordered = sorted(regions, key=lambda r: (-(r["w"] * r["h"]), r["y"], r["x"], r["id"]))
    out = [
        f'<svg class="map" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {_n(width)} {_n(height)}" '
        f'width="{_n(w_mm)}mm" height="{_n(h_mm)}mm" role="img" aria-label="{html.escape(title)} anatomy map">',
        f'<rect width="{_n(width)}" height="{_n(height)}" fill="#fff" stroke="{RULE}" stroke-width="{_n(0.25 / scale)}"/>',
    ]
    texts: list[str] = []
    placed: list[tuple[float, float, float, float]] = []
    labelled = 0

    def inside(a: dict[str, Any], b: dict[str, Any]) -> bool:
        return (a is not b and a["x"] >= b["x"] - 1e-6 and a["y"] >= b["y"] - 1e-6
                and a["x"] + a["w"] <= b["x"] + b["w"] + 1e-6 and a["y"] + a["h"] <= b["y"] + b["h"] + 1e-6)

    def overlaps(box: tuple[float, float, float, float], r: dict[str, Any]) -> bool:
        x0, y0, x1, y1 = box
        return x0 < r["x"] + r["w"] and x1 > r["x"] and y0 < r["y"] + r["h"] and y1 > r["y"]

    for i, r in enumerate(ordered):
        fam = thumbs.family(r["kind"])
        fill, edge = PRINT_PALETTE[fam]
        dashed = r["kind"].lower() in thumbs.DASHED_KINDS
        out.append(
            f'<rect x="{_n(r["x"])}" y="{_n(r["y"])}" width="{_n(r["w"])}" height="{_n(r["h"])}" '
            f'rx="{_n(min(0.6 / scale, r["w"] / 4, r["h"] / 4))}" '
            f'fill="{"none" if dashed else fill}" stroke="{edge}" stroke-width="{_n(0.3 / scale)}"'
            + (f' stroke-dasharray="{_n(1.2 / scale)} {_n(0.9 / scale)}"' if dashed else "") + "/>"
        )
        label = " ".join(r["label"].split())
        if not label:
            continue
        children = [o for o in ordered[i + 1:] if inside(o, r)]
        lines = _wrap(label, int((r["w"] - 2 * pad) / char))
        if lines is None:
            continue
        block_h = len(lines) * line
        if block_h + pad > r["h"]:
            continue
        block_w = max(len(s) for s in lines) * char
        if children:
            x0, y0 = r["x"] + pad, r["y"] + pad * 0.6
            anchor, tx = "start", x0
        else:
            x0, y0 = r["x"] + (r["w"] - block_w) / 2, r["y"] + (r["h"] - block_h) / 2
            anchor, tx = "middle", r["x"] + r["w"] / 2
        box = (x0, y0, x0 + block_w, y0 + block_h)
        # Not over a part drawn later (smaller, so on top), not over another label.
        if any(overlaps(box, o) for o in ordered[i + 1:] if not inside(r, o)):
            continue
        if any(box[0] < p[2] and box[2] > p[0] and box[1] < p[3] and box[3] > p[1] for p in placed):
            continue
        placed.append(box)
        labelled += 1
        for j, text in enumerate(lines):
            texts.append(
                f'<text x="{_n(tx)}" y="{_n(y0 + font * 0.92 + j * line)}" text-anchor="{anchor}" '
                f'font-size="{_n(font)}" fill="{INK}">{html.escape(text)}</text>'
            )
    out.extend(texts)
    out.append("</svg>")
    return "\n".join(out), labelled, len([r for r in regions if r["label"]])


# --- the page -----------------------------------------------------------------

CSS = f"""
@page {{ size: A3 landscape; margin: {MARGIN:g}mm; }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; background: #fff; color: {INK}; }}
body {{ font-family: "Roboto", "Helvetica Neue", Arial, sans-serif; font-size: 11pt; line-height: 1.4;
  -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.poster {{ width: {BODY_W:g}mm; height: {BODY_H:g}mm; display: grid; overflow: hidden;
  grid-template-columns: {MAP_W:g}mm minmax(0, 1fr); grid-template-rows: auto minmax(0, 1fr) auto;
  column-gap: 10mm; row-gap: 5mm; }}
@media screen {{ body {{ background: #e9ebee; }} .poster {{ margin: 8mm auto; padding: 0; background: #fff;
  outline: {MARGIN:g}mm solid #fff; }} }}
header {{ grid-column: 1 / -1; }}
h1 {{ margin: 0; font-size: 30pt; font-weight: 300; line-height: 1.1; }}
.idea {{ margin: 3mm 0 0; font-size: 17pt; font-weight: 400; line-height: 1.28; max-width: 330mm; }}
.mapbox {{ display: flex; flex-direction: column; align-items: flex-start; gap: 3mm; min-height: 0; }}
.map {{ display: block; flex: none; }}
.map text {{ font-family: "Roboto", "Helvetica Neue", Arial, sans-serif; }}
.key {{ display: flex; flex-wrap: wrap; gap: 1.5mm 5mm; font-size: 9.5pt; color: {INK_MUTED}; margin: 0; padding: 0; list-style: none; }}
.key i {{ display: inline-block; width: 4mm; height: 3mm; margin-right: 1.5mm; vertical-align: -0.4mm; border: 0.3mm solid; }}
.overview {{ font-size: 11pt; line-height: 1.45; margin: 1mm 0 0; max-width: 235mm; }}
.note {{ font-size: 9.5pt; color: {INK_MUTED}; margin: 0; }}
aside {{ display: flex; flex-direction: column; gap: 5mm; min-height: 0; }}
h2 {{ margin: 0 0 1.5mm; font-size: 13pt; font-weight: 700; }}
.hero-value {{ font-size: 34pt; font-weight: 300; line-height: 1; }}
.hero-label {{ font-size: 12pt; font-weight: 500; }}
.hero-meaning {{ font-size: 10pt; color: {INK_MUTED}; margin: 1mm 0 0; }}
ol, ul {{ margin: 0; padding: 0; list-style: none; }}
.phases li {{ display: flex; gap: 3mm; font-size: 10.5pt; padding: 0.6mm 0; }}
.phases b {{ flex: 0 0 34mm; font-weight: 700; overflow-wrap: anywhere; }}
.phases span {{ flex: 1; min-width: 0; }}
.sources li {{ font-size: 9.5pt; padding: 0.7mm 0; overflow-wrap: anywhere; }}
.sources .url {{ color: {INK_MUTED}; display: block; }}
footer {{ grid-column: 1 / -1; display: flex; justify-content: space-between; gap: 10mm;
  font-size: 9.5pt; color: {INK_MUTED}; }}
"""


def _clip(text: str, limit: int) -> str:
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(",;:—-( ")
    return cut + "…"


def _number(value: float) -> str:
    return f"{int(value):,}" if float(value).is_integer() else f"{value:,.2f}".rstrip("0").rstrip(".")


def address(data: dict[str, Any]) -> str:
    """The short address printed on the poster.

    With SITE_BASE_URL set (the hosted site) it is that site's page for the
    twin; otherwise it is how to open it locally.
    """
    base = os.environ.get("SITE_BASE_URL", "").rstrip("/")
    if base:
        return f"{re.sub(r'^https?://', '', base)}/{data['directory']}/"
    if data.get("frontendPort"):
        return f"scripts/dev.sh {data['name']}  →  localhost:{data['frontendPort']}"
    return data["name"]


#: How much a poster carries, loosest first: (overview characters, phases,
#: sources). A poster that spills out of its page at one tier is redrawn at the
#: next; the check that decides is the browser's, in scripts/posters_pdf.mjs.
TIERS: tuple[tuple[int, int, int], ...] = ((620, 12, 5), (320, 10, 4), (0, 9, 3), (0, 7, 2))


def render(data: dict[str, Any], tier: int = 0) -> str:
    esc = html.escape
    max_overview, max_phases, max_sources = TIERS[tier]
    parts: list[str] = []
    parts.append(f"<header><h1>{esc(_clip(data['title'], 70))}</h1>"
                 f"<p class=\"idea\">{esc(_clip(data['idea'], 300))}</p></header>")

    # Left: the map.
    left = ['<section class="mapbox">']
    if data["map"]:
        svg, labelled, total = draw_map(data["map"], data["title"])
        left.append(svg)
        families = []
        for r in data["map"]["regions"]:
            fam = thumbs.family(r["kind"])
            if fam not in families:
                families.append(fam)
        left.append('<ul class="key">' + "".join(
            f'<li><i style="background:{PRINT_PALETTE[f][0]};border-color:{PRINT_PALETTE[f][1]}"></i>{esc(f)}</li>'
            for f in thumbs.PALETTE if f in families) + "</ul>")
        if total:
            left.append(f'<p class="note">A schematic drawn from the twin\'s own anatomy data, not to scale. '
                        f'{labelled} of {total} parts are labelled: a label is printed only where the part '
                        f'can hold {MIN_PT:g} pt type.</p>')
        else:
            left.append('<p class="note">A schematic drawn from the twin\'s own anatomy data, not to scale.</p>')
        if data["overview"] and max_overview:
            left.append(f'<p class="overview">{esc(_clip(data["overview"], max_overview))}</p>')
    else:
        left.append('<p class="note">This component has no anatomy map: it is a composition of other twins\' '
                    'engines, and its page is charts and seams rather than a floorplan.</p>')
    left.append("</section>")
    parts.append("\n".join(left))

    # Right: the counter, the phases, the sources.
    right = ["<aside>"]
    if data["hero"]:
        h = data["hero"]
        unit = f" {esc(h['unit'])}" if h["unit"] else ""
        right.append(f'<section><h2>The count that matters</h2>'
                     f'<div class="hero-value">{_number(h["value"])}{unit}</div>'
                     f'<div class="hero-label">{esc(h["label"])}</div>'
                     f'<p class="hero-meaning">At the end of the trace. Any other reading would mean '
                     f'{esc(_clip(h["meaning"], 160))}.</p></section>')
    if data["phases"]:
        shown = data["phases"][:max_phases]
        rows = "".join(f"<li><b>{esc(p['phase'])}</b><span>{esc(_clip(p['label'], 70))}</span></li>" for p in shown)
        more = len(data["phases"]) - len(shown)
        tail = f'<p class="note">and {more} more.</p>' if more > 0 else ""
        right.append(f'<section><h2>The trace: {data["stepCount"]} steps in {len(data["phases"])} phases</h2>'
                     f'<ol class="phases">{rows}</ol>{tail}</section>')
    elif data["scenarios"]:
        shown = data["scenarios"][:max_phases]
        rows = "".join(f"<li><span>{esc(_clip(s, 90))}</span></li>" for s in shown)
        right.append(f'<section><h2>Guided scenarios</h2><ol class="phases">{rows}</ol>'
                     f'<p class="note">This app simulates a scenario you set; it has no fixed trace of named phases.</p></section>')
    if data["sources"]:
        shown = data["sources"][:max_sources]
        rows = "".join(
            f"<li>{esc(_clip(s['label'], 110))}<span class=\"url\">{esc(_clip(re.sub(r'^https?://(www\\.)?', '', s['url']), 80))}</span></li>"
            for s in shown)
        more = data["sourceTotal"] - len(shown)
        tail = (f'<p class="note">and {more} more, listed in {esc(data["directory"])}/sources.json.</p>'
                if more > 0 else "")
        right.append(f'<section><h2>Sources</h2><ul class="sources">{rows}</ul>{tail}</section>')
    right.append("</aside>")
    parts.append("\n".join(right))

    level = data["level"]
    parts.append(f'<footer><span>{esc(address(data))}</span>'
                 f'<span>Reading level {level} ({LEVEL_NAME.get(level, "")}) · '
                 f'Figures are the twin\'s own and may be illustrative; see its page for which.</span></footer>')

    return (f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8">\n'
            f'<title>{esc(data["title"])} poster</title>\n<style>{CSS}</style></head>\n'
            f'<body><div class="poster" data-min-pt="{MIN_PT:g}">\n' + "\n".join(parts) + "\n</div></body></html>\n")


def index_page(rows: list[dict[str, Any]], pdfs: bool) -> str:
    esc = html.escape
    items = "".join(
        f'<li><a href="{esc(r["name"])}.{"pdf" if pdfs else "html"}">{esc(r["title"])}</a>'
        f' <span>{esc(r["idea"])}</span>'
        + (f' <a href="{esc(r["name"])}.html">page</a>' if pdfs else "") + "</li>"
        for r in rows)
    return ("<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\"><title>Twin posters</title>\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            "<style>body{font-family:Roboto,\"Helvetica Neue\",Arial,sans-serif;margin:32px;max-width:980px;"
            "color:#161616}h1{font-weight:300}li{margin:8px 0;line-height:1.4}span{color:#636363}"
            "a{color:#0672cb}</style></head>\n<body><h1>Twin posters</h1>\n"
            "<p>One A3 page per twin, for printing: the map, the one idea, the phases and the sources.</p>\n"
            f"<ul>{items}</ul></body></html>\n")


# --- the run ------------------------------------------------------------------


def main(argv: list[str]) -> int:
    args = list(argv)
    out = ROOT / "site" / "posters"
    level = 3
    html_only = False
    force_index = False
    names: list[str] = []
    while args:
        a = args.pop(0)
        if a == "--out":
            out = pathlib.Path(args.pop(0)).resolve()
        elif a == "--level":
            level = int(args.pop(0))
        elif a == "--html-only":
            html_only = True
        elif a == "--index":
            force_index = True
        elif a in ("-h", "--help"):
            print(__doc__)
            return 0
        elif a.startswith("-"):
            raise SystemExit(f"unknown option {a}")
        else:
            names.append(a)
    if level not in LEVEL_NAME:
        raise SystemExit("--level is 1 to 5")

    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for c in thumbs.targets(names or None):
        data = gather(c, level)
        (out / f"{c['name']}.html").write_text(render(data), encoding="utf-8")
        rows.append(data)
        for note in data["notes"]:
            print(f"  {c['name']}: {note}")
    print(f"{len(rows)} poster page(s) written to {out}")

    def print_and_check(which: list[str]) -> list[dict[str, Any]]:
        proc = subprocess.run(
            ["node", str(ROOT / "scripts" / "posters_pdf.mjs"), str(out), *which],
            cwd=ROOT, capture_output=True, text=True)
        if proc.returncode not in (0, 1) or not proc.stdout.strip():
            print(proc.stdout + proc.stderr)
            raise SystemExit("scripts/posters_pdf.mjs did not run")
        return json.loads(proc.stdout)

    failures: list[str] = []
    if not html_only:
        by_name = {r["name"]: r for r in rows}
        results = {r["name"]: r for r in print_and_check([r["name"] for r in rows])}
        # A poster that does not fit is redrawn carrying less, and checked again.
        for tier in range(1, len(TIERS)):
            crowded = [n for n, r in results.items() if any("spill" in p or "pages" in p for p in r["problems"])]
            if not crowded:
                break
            for n in crowded:
                (out / f"{n}.html").write_text(render(by_name[n], tier), encoding="utf-8")
            for r in print_and_check(crowded):
                results[r["name"]] = dict(r, tier=tier)
        report = [results[r["name"]] for r in rows]
        try:  # a second opinion on the page count, from a PDF parser, where there is one
            from pypdf import PdfReader
        except ImportError:
            PdfReader = None
        for r in report:
            problems = list(r["problems"])
            if PdfReader is not None and (out / f"{r['name']}.pdf").exists():
                pages = len(PdfReader(str(out / f"{r['name']}.pdf")).pages)
                if pages != 1:
                    problems.append(f"pypdf counts {pages} pages")
            if problems:
                failures.append(f"{r['name']}: " + "; ".join(problems))
        (out / "report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
        smallest = min((r["minPt"] for r in report if r.get("minPt")), default=0)
        print(f"{len(report)} PDF(s): {sum(1 for r in report if r['pages'] == 1)} are exactly one page; "
              f"smallest type on any poster is {smallest:.1f} pt (floor {MIN_PT:g})")
    if not names or force_index:
        (out / "index.html").write_text(index_page(rows, pdfs=not html_only), encoding="utf-8")
    for f in failures:
        print("FAIL " + f)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
