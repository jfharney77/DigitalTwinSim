#!/usr/bin/env python3
"""Write each gallery card's miniature and basis bar from its page (DCI-331).

A setup page holds one diagram ``<svg>`` and a block table whose rows carry a
basis tag (sourced, inferred or representative). This script copies both onto
the page's card in ``index.html``, between ``<!-- thumb:<Folder> -->`` and
``<!-- /thumb:<Folder> -->``:

* **the miniature**: the page's own diagram, shapes only. ``rect``, ``line``,
  ``path``, ``polyline``, ``polygon``, ``circle`` and ``ellipse`` keep their
  geometry, fill, stroke, dash pattern, opacity and transform; text, titles,
  ``data-*`` and event attributes are dropped. The ``viewBox`` is the page's,
  and the page's own accent colours (the ``:root`` custom properties in its
  ``<style>``) travel with it on the ``<svg>`` element, so no colour is typed
  here. A block the page draws dashed stays dashed.
* **the basis bar**: three segments sized by the page's tag counts, and the
  counts in words under it. The words carry the meaning.

Two adjustments keep a 1060-unit drawing legible at about 300 px (0.28 scale):
every stroke is at least ``MIN_STROKE`` page units wide, and dash patterns are
multiplied by ``DASH_SCALE``. Both are constants below.

Standard library only, like ``photo_strip.py`` and ``cards.py``.

    python3 CustomerSetup/scripts/thumbs.py            # rewrite index.html
    python3 CustomerSetup/scripts/thumbs.py --check    # fail if it would change
"""

from __future__ import annotations

import html
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

SETUP_DIR = Path(__file__).resolve().parents[1]
INDEX = SETUP_DIR / "index.html"

THUMB_WIDTH = 300   # the width attribute; the stylesheet lets it fill the card
MIN_STROKE = 3.0    # page units: 0.85 px at 300 px wide
DASH_SCALE = 2.0    # "6 4" on the page reads as dashes, not dots, as "12 8"

BASES = ("sourced", "inferred", "representative")

SHAPES = {
    "rect": ("x", "y", "width", "height", "rx", "ry"),
    "line": ("x1", "y1", "x2", "y2"),
    "path": ("d",),
    "polyline": ("points",),
    "polygon": ("points",),
    "circle": ("cx", "cy", "r"),
    "ellipse": ("cx", "cy", "rx", "ry"),
}
# Presentation a shape or a group may carry, kept in this order.
PAINT = ("fill", "stroke", "stroke-width", "stroke-dasharray", "stroke-linecap",
         "stroke-linejoin", "opacity", "fill-opacity", "stroke-opacity", "transform")
# Elements that draw words, dropped with everything inside them.
WORDS = {"text", "tspan", "title", "desc"}
SVG_ATTRS = {"viewbox": "viewBox"}  # html.parser lowercases attribute names


class DiagramError(ValueError):
    """A page this script cannot turn into a miniature. Always names the page."""


def _num(value: float) -> str:
    return f"{value:.2f}".rstrip("0").rstrip(".")


def _stroke_width(value: str) -> str:
    try:
        return _num(max(MIN_STROKE, float(value)))
    except ValueError:
        return _num(MIN_STROKE)


def _dashes(value: str) -> str:
    parts = re.split(r"[\s,]+", value.strip())
    try:
        return " ".join(_num(float(p) * DASH_SCALE) for p in parts if p)
    except ValueError:
        return value.strip()


def _paint(attrs: dict[str, str]) -> list[tuple[str, str]]:
    out = []
    for name in PAINT:
        if name not in attrs:
            continue
        value = " ".join(attrs[name].split())
        if name == "stroke-width":
            value = _stroke_width(value)
        elif name == "stroke-dasharray":
            value = _dashes(value)
        out.append((name, value))
    return out


def _tag(name: str, attrs: list[tuple[str, str]], close: bool) -> str:
    body = "".join(f' {k}="{html.escape(v, quote=True)}"' for k, v in attrs)
    return f"<{name}{body}{'/' if close else ''}>"


class _Diagrams(HTMLParser):
    """Collects every ``<svg>`` in a page as (attributes, shape markup)."""

    def __init__(self, where: str):
        super().__init__(convert_charrefs=True)
        self.where = where
        self.found: list[tuple[dict[str, str], list[str]]] = []
        self._svg: tuple[dict[str, str], list[str]] | None = None
        self._groups: list[int] = []   # index in the output where each open <g> starts
        self._words = 0                # depth inside a dropped text element

    def handle_starttag(self, tag, attrs):
        self._open(tag, dict((k, v or "") for k, v in attrs), selfclosing=False)

    def handle_startendtag(self, tag, attrs):
        self._open(tag, dict((k, v or "") for k, v in attrs), selfclosing=True)

    def _open(self, tag, attrs, selfclosing):
        if tag == "svg":
            if self._svg is not None:
                raise DiagramError(f"{self.where}: an <svg> inside an <svg>")
            self._svg = (attrs, [])
            return
        if self._svg is None:
            return
        out = self._svg[1]
        if self._words or tag in WORDS:
            if not selfclosing:
                self._words += 1
            return
        if tag == "g":
            if not selfclosing:
                self._groups.append(len(out))
                out.append(_tag("g", _paint(attrs), close=False))
            return
        if tag in SHAPES:
            geometry = [(k, " ".join(attrs[k].split())) for k in SHAPES[tag] if k in attrs]
            out.append(_tag(tag, geometry + _paint(attrs), close=True))
            return
        raise DiagramError(
            f"{self.where}: the diagram uses <{tag}>, which thumbs.py does not know how to "
            "draw small. Teach SHAPES or WORDS about it.")

    def handle_endtag(self, tag):
        if self._svg is None:
            return
        if tag == "svg":
            self.found.append(self._svg)
            self._svg = None
            return
        if self._words:
            if tag in WORDS:
                self._words -= 1
            return
        if tag == "g" and self._groups:
            start = self._groups.pop()
            out = self._svg[1]
            if len(out) == start + 1:
                del out[start:]          # a group that held only words
            else:
                out.append("</g>")


def page_accents(page_html: str) -> list[tuple[str, str]]:
    """The custom properties a page declares on ``:root`` in its own <style>."""
    found: dict[str, str] = {}
    for style in re.findall(r"<style[^>]*>(.*?)</style>", page_html, re.S):
        for block in re.findall(r":root\s*\{([^}]*)\}", style):
            for name, value in re.findall(r"(--[A-Za-z0-9_-]+)\s*:\s*([^;]+);?", block):
                found[name] = value.strip()
    return list(found.items())


def page_basis(page_html: str) -> dict[str, int]:
    """How many block-table rows carry each basis tag."""
    tags = re.findall(r'<span class="basis ([a-z]+)"', page_html)
    odd = sorted(set(tags) - set(BASES))
    if odd:
        raise DiagramError(f"unknown basis tag {', '.join(odd)}")
    return {b: tags.count(b) for b in BASES}


def page_thumb(page_html: str, where: str) -> str:
    """The miniature ``<svg>`` for one page."""
    parser = _Diagrams(where)
    parser.feed(page_html)
    diagrams = [(a, shapes) for a, shapes in parser.found
                if a.get("role") == "img" and "diagram" in a.get("aria-label", "").lower()]
    if len(diagrams) != 1:
        raise DiagramError(
            f'{where}: wanted exactly one <svg role="img"> whose aria-label says "diagram", '
            f"found {len(diagrams)}")
    attrs, shapes = diagrams[0]
    box = attrs.get("viewbox", "").split()
    if len(box) != 4 or box[:2] != ["0", "0"]:
        raise DiagramError(f"{where}: the diagram needs a viewBox starting at 0 0")
    if not shapes:
        raise DiagramError(f"{where}: the diagram holds no shapes")
    used = set(re.findall(r"var\((--[A-Za-z0-9_-]+)\)", "".join(shapes)))
    accents = [(k, v) for k, v in page_accents(page_html) if k in used]
    svg = [
        ("viewBox", " ".join(box)),
        ("width", str(THUMB_WIDTH)),
        ("height", _num(THUMB_WIDTH * float(box[3]) / float(box[2]))),
        ("stroke-width", _num(MIN_STROKE)),
        ("aria-hidden", "true"),
        ("focusable", "false"),
    ]
    if accents:
        svg.append(("style", "; ".join(f"{k}: {v}" for k, v in accents)))
    return _tag("svg", svg, close=False) + "".join(shapes) + "</svg>"


def basis_words(counts: dict[str, int]) -> str:
    return " · ".join(f"{counts[b]} {b}" for b in BASES)


def card_block(folder: str, page_html: str) -> str:
    """Everything between one card's markers."""
    counts = page_basis(page_html)
    if not sum(counts.values()):
        raise DiagramError(f"{folder}: the block table carries no basis tags")
    segments = "".join(
        f'<span class="{b}" style="flex-grow: {counts[b]}"></span>' for b in BASES if counts[b])
    return (
        f'<div class="thumb">{page_thumb(page_html, folder)}</div>\n'
        f'      <div class="basis-bar" aria-hidden="true">{segments}</div>\n'
        f'      <div class="basis-line">Blocks: {basis_words(counts)}</div>'
    )


def render_index(text: str, pages: dict[str, str]) -> str:
    """``index.html`` with every card's miniature and basis bar taken from its page."""
    marked = re.findall(r"<!-- thumb:([^ ]+) -->", text)
    if sorted(marked) != sorted(pages):
        odd = sorted(set(marked) ^ set(pages)) or "a repeated marker"
        raise DiagramError(f"index.html: thumb markers and setup folders differ: {odd}")
    for folder, page_html in pages.items():
        start, end = f"<!-- thumb:{folder} -->", f"<!-- /thumb:{folder} -->"
        block = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
        new = f"{start}{card_block(folder, page_html)}{end}"
        text, count = block.subn(lambda _: new, text)
        if count != 1:
            raise DiagramError(f"index.html: no closing marker for {folder}")
    return text


def read_pages() -> dict[str, str]:
    return {p.parent.name: p.read_text(encoding="utf-8") for p in sorted(SETUP_DIR.glob("*/setup.html"))}


def main(argv: list[str]) -> int:
    check = "--check" in argv
    before = INDEX.read_text(encoding="utf-8")
    try:
        after = render_index(before, read_pages())
    except DiagramError as e:
        print(e)
        return 1
    if after == before:
        return 0
    if check:
        print("index.html: a card's miniature or basis bar differs from its setup page")
        return 1
    INDEX.write_text(after, encoding="utf-8")
    print("wrote index.html")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
