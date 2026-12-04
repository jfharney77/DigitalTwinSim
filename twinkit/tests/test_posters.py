"""Printable posters (future_enhancements/19): the page, without a browser.

``scripts/gen_posters.py`` builds each poster from a backend's own data. The
two acceptance checks that need a browser (exactly one PDF page, no text under
9 pt as printed) run in ``scripts/posters_pdf.mjs`` whenever posters are
built. What can be held without one is held here: the page is self-contained,
it carries the five things a poster is for, its map is in the print palette,
and no type size it declares is under the floor.
"""

from __future__ import annotations

import importlib.util
import pathlib
import re
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]

_spec = importlib.util.spec_from_file_location("gen_posters", ROOT / "scripts" / "gen_posters.py")
posters = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("gen_posters", posters)
_spec.loader.exec_module(posters)

SAMPLE = ["DellPowerStore", "PhysicsCDU", "NvidiaDLSS"]


@pytest.fixture(scope="module")
def pages() -> dict[str, tuple[dict, str]]:
    out = {}
    for c in posters.thumbs.targets(SAMPLE):
        data = posters.gather(c, 3)
        out[c["name"]] = (data, posters.render(data))
    return out


def test_a_poster_carries_the_map_the_idea_the_phases_the_sources_and_its_address(pages):
    data, page = pages["DellPowerStore"]
    assert '<svg class="map"' in page
    assert data["idea"] and posters.html.escape(data["idea"]) in page
    assert data["phases"] and f'{data["stepCount"]} steps in {len(data["phases"])} phases' in page
    assert data["sources"] and "<h2>Sources</h2>" in page
    assert f'localhost:{data["frontendPort"]}' in page
    assert "Reading level 3 (Standard)" in page


def test_the_hero_counter_is_the_trace_s_own_number(pages):
    data, page = pages["NvidiaDLSS"]
    if data["hero"] is None:
        pytest.skip("NvidiaDLSS declares no hero counter in its trace's viz")
    assert "The count that matters" in page
    assert posters.html.escape(data["hero"]["label"]) in page


def test_an_app_with_no_fixed_trace_lists_its_scenarios(pages):
    data, page = pages["PhysicsCDU"]
    assert data["phases"] == [] and data["scenarios"]
    assert "Guided scenarios" in page


def test_a_poster_is_self_contained(pages):
    for _data, page in pages.values():
        assert not re.search(r'(?:src|href)="(?:https?:)?//', page), "a poster must not load anything"
        assert "<script" not in page and "@import" not in page


def test_the_map_is_drawn_in_the_print_palette_not_the_screen_one(pages):
    screen = {c.lower() for c in posters.thumbs.PALETTE.values()} | {posters.thumbs.BACKGROUND.lower()}
    allowed = ({c.lower() for pair in posters.PRINT_PALETTE.values() for c in pair}
               | {"#fff", "none", posters.INK.lower(), posters.RULE.lower()})
    for _data, page in pages.values():
        svg = page[page.index("<svg"):page.index("</svg>")]
        used = {c.lower() for c in re.findall(r'(?:fill|stroke)="([^"]+)"', svg)}
        assert used <= allowed, used - allowed
        assert not used & screen


def test_no_declared_type_size_is_under_nine_points(pages):
    sizes = [float(s) for s in re.findall(r"font-size:\s*([0-9.]+)pt", posters.CSS)]
    assert sizes and min(sizes) >= posters.MIN_PT
    assert not re.search(r"font-size:\s*[0-9.]+(px|em|rem|%)", posters.CSS), "sizes are stated in points"
    # Map labels: user units, scaled by the map's own mm-per-unit.
    for data, page in pages.values():
        amap = data["map"]
        scale = min(posters.MAP_W / amap["width"], posters.MAP_H / amap["height"])
        for size in re.findall(r'<text [^>]*font-size="([0-9.]+)"', page):
            assert float(size) * scale * posters.PT_PER_MM >= posters.MIN_PT


def test_a_label_that_cannot_fit_is_left_off_not_shrunk():
    amap = {"width": 100.0, "height": 50.0, "regions": [
        {"id": "big", "kind": "compute", "label": "Processor", "x": 5, "y": 5, "w": 60, "h": 30},
        {"id": "tiny", "kind": "power", "label": "A very long label for a sliver", "x": 80, "y": 5, "w": 2, "h": 2},
    ]}
    svg, labelled, total = posters.draw_map(amap, "t")
    assert (labelled, total) == (1, 2)
    assert "Processor" in svg and "sliver" not in svg


def test_every_tier_carries_no_more_than_the_one_before():
    tiers = posters.TIERS
    assert all(all(b <= a for a, b in zip(x, y)) for x, y in zip(tiers, tiers[1:]))
