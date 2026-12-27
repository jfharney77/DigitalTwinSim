"""Line art (future_enhancements/08): redrawn service views, never a vendor's figure."""

import ast
import pathlib
import re

import app.line_art as line_art
from app.anatomy import ANATOMY, LINE_ART

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
REGIONS = {r.id for r in ANATOMY.regions}


def test_the_twin_ships_a_front_and_a_rear_drawing():
    assert [a.id for a in ANATOMY.line_art] == ["front", "rear"]
    assert ANATOMY.line_art == LINE_ART
    assert len({a.label for a in LINE_ART}) == len(LINE_ART)


def test_every_drawing_says_it_is_a_redraw_and_cites_its_manual():
    for art in LINE_ART:
        fig = line_art.FIGURES[art.id]
        assert art.credit.startswith("Redrawn for this teaching tool from Figure "), art.id
        assert fig.figure in art.credit and f"page {fig.page}" in art.credit
        assert line_art.MANUAL_TITLE in art.credit and "Rev. A13" in art.credit
        assert art.credit.endswith("Not a Dell drawing.")
        assert art.source_url == line_art.MANUAL_URL and art.source_url.startswith("https://")
        assert art.caption.strip() and art.source_label.strip()


def test_the_file_on_disk_is_the_generated_drawing_and_embeds_nothing():
    """The SVG is this repo's own vector drawing: byte-identical to what
    ``render_svg`` returns, with no raster, no embedded image, no link out."""
    for art in LINE_ART:
        fig = line_art.FIGURES[art.id]
        assert art.url == f"/{fig.file}" and art.url.startswith("/lineart/") and art.url.endswith(".svg")
        svg = (PUBLIC / fig.file).read_text(encoding="utf-8")
        assert svg == line_art.render_svg(fig), (
            f"{fig.file} is stale: run .venv/bin/python -m app.line_art in backend/")
        for banned in ("<image", "href", "data:", "<foreignObject", "<script", "url("):
            assert banned not in svg, f"{fig.file} contains {banned!r}"
        # The redraw statement is in the drawing itself, so it survives being saved or shared.
        assert re.search(r"Redrawn from Figure \d+ of the Dell PowerStore Hardware Information Guide", svg)
        assert "Not a Dell drawing." in svg
    assert sorted(p.name for p in (PUBLIC / "lineart").iterdir()) == sorted(
        pathlib.Path(f.file).name for f in line_art.FIGURES.values()
    ), "a file in lineart/ that no figure generates"


def test_hotspots_are_the_drawn_shapes_and_name_real_regions():
    for art in LINE_ART:
        fig = line_art.FIGURES[art.id]
        got = [(h.region_id, [tuple(p) for p in h.points]) for h in art.hotspots]
        assert got == line_art.hotspots(fig)
        seen = set()
        for region_id, points in got:
            assert region_id in REGIONS, f"{art.id}: no region {region_id!r}"
            assert region_id not in seen, f"{art.id}: {region_id!r} has two hotspots"
            seen.add(region_id)
            assert len(points) >= 3
            for x, y in points:
                assert 0.0 <= x <= 1.0 and 0.0 <= y <= 1.0, (region_id, x, y)
    rear = {h.region_id for h in LINE_ART[1].hotspots}
    node_a = {r for r in rear if r.endswith("-a") or "-a" in r[-3:]}
    assert node_a and {r.replace("-a", "-b") for r in node_a} == rear - node_a, (
        "node A and node B carry the same parts")


def test_the_rear_drawing_puts_node_b_above_node_a_in_opposite_order():
    """Figure 5 and its Table 3: node B on top, PSU first; node A below, PSU last."""
    rear = {h.region_id: h.points for h in LINE_ART[1].hotspots}
    left = lambda r: rear[r][0][0]   # noqa: E731
    top = lambda r: rear[r][0][1]    # noqa: E731
    assert top("psu-b") < top("psu-a")
    assert left("psu-b") < left("iomod-b2") < left("iomod-b1") < left("embedded-b")
    assert left("embedded-a") < left("iomod-a1") < left("iomod-a2") < left("psu-a")


def test_the_front_drawing_gives_the_last_four_slots_to_nvram():
    front = {h.region_id: h.points for h in LINE_ART[0].hotspots}
    width = lambda r: front[r][1][0] - front[r][0][0]   # noqa: E731
    assert front["drive-bay"][1][0] == front["nvram"][0][0], "the two runs of slots meet"
    assert abs(width("drive-bay") / width("nvram") - 21 / 4) < 0.01


def test_line_art_is_camel_case_on_the_wire():
    wire = ANATOMY.model_dump(by_alias=True)["lineArt"][0]
    assert set(wire) == {"id", "label", "url", "caption", "credit", "sourceLabel", "sourceUrl", "hotspots"}


def test_the_drawing_module_is_pure():
    tree = ast.parse(pathlib.Path(line_art.__file__).read_text(encoding="utf-8"))
    top = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
    assert [getattr(n, "module", None) or n.names[0].name for n in top] == ["__future__", "typing"]
