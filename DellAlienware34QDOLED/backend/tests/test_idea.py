"""The AW3426DW's one idea: put the three lamps in a row and a letter's edges go clean, with no pixel added."""

from app.anatomy import ANATOMY
from app.engine import ACT_PHASE, ROW, TRIANGLE, coloured, count, edges, nearest, picture, simulate
from app.facts import LETTERS, PER_INCH


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_80_edges_are_counted_from_the_letter():
    assert edges("E") == (52, 28)
    assert all(s.ledger.total == 80 for s in _act().values())
    assert len({sum(edges(k)) for k in LETTERS}) >= 4, "another letter has another outline"


def test_the_trace_is_what_the_lamps_say():
    assert [_rows(label) for label in _act()] == [[52, 28, 0], [52, 0, 28], [0, 28, 52], [0, 0, 80], [0, 0, 80]]


def test_the_colour_of_a_line_comes_from_the_places_of_the_lamps():
    # a white pixel above a letter has the letter below it, and the other way round
    assert set(nearest(TRIANGLE, "below")) == {"red", "blue"}, "magenta on top of a letter"
    assert nearest(TRIANGLE, "above") == ["green"], "green under it"
    assert len(nearest(ROW, "below")) == len(nearest(ROW, "above")) == 3, "in a row all three end together"


def test_sharpening_never_cleans_a_level_edge():
    for layout in ("triangle", "row", "row-reversed"):
        assert coloured(layout, True)[0] == coloured(layout, False)[0]


def test_only_a_row_that_starts_with_red_is_clean_for_every_letter():
    clean = [(lay, s) for lay in ("triangle", "row", "row-reversed") for s in (False, True) if all(sum(count(k, lay, s)[:2]) == 0 for k in LETTERS)]
    assert clean == [("row", True)]


def test_no_pixel_is_added():
    boxes = {r.id: r.grid for r in ANATOMY.regions}
    assert boxes["old-e"] == boxes["new-e"] and round(PER_INCH) == 110
    drawn = {sum(1 for tone, _ in picture(lay, s) if tone == "second") for lay in (TRIANGLE, ROW) for s in (False, True)}
    assert drawn == {sum(row.count("#") for row in LETTERS["E"])}


def test_the_strip_reads_what_the_ledger_says():
    for s in _act().values():
        said = {k.region_id: k.text for k in s.looks}["edge-count"]
        assert said == f"{s.ledger.rows[2].value:g} of 80 clean"
