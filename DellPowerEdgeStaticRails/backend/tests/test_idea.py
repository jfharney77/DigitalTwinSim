"""The static rails' one idea: they fit everywhere, and no server on them can be opened in its rack."""

from app.engine import ACT_PHASE, RANGES, WHAT_IF, fits, opens_in_place, simulate, tally
from app.facts import DEEP_MM, SERVERS, SHALLOW_MM


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_twelve_servers_on_every_step():
    assert all(s.ledger.total == SERVERS == 12 for s in _act().values())


def test_the_story():
    assert _rows("Sliding rails for all twelve") == [8, 0, 4]
    assert _rows("Static rails for all twelve") == _rows("In the deep rack a fan fails") == [0, 12, 0]
    assert _rows("Sliding rails go back into the deep rack") == [8, 4, 0]
    assert _rows("A third kind for the shallow rack") == [10, 2, 0]


def test_on_two_posts_only_static_rails_hold():
    assert [r for r in RANGES if fits(r, None)] == ["static"]


def test_nothing_on_static_rails_opens_in_place():
    assert not opens_in_place("static") and tally({"deep": "static", "shallow": "static", "two-post": "static"})[0] == 0


def test_a_rail_fits_only_within_its_range():
    for rail, (low, high) in RANGES.items():
        assert fits(rail, low) and fits(rail, high) and not fits(rail, low - 1) and not fits(rail, high + 1)
    assert not fits("sliding", SHALLOW_MM) and fits("combo", SHALLOW_MM) and all(fits(r, DEEP_MM) for r in RANGES)


def test_in_the_panel_a_drive_never_makes_a_server_come_out():
    assert all(c.ledger.total == SERVERS for c in WHAT_IF.cells)
    assert not any(c.ledger.rows[1].value for c in WHAT_IF.cells if c.key.endswith("-1")) and any(c.ledger.rows[1].value for c in WHAT_IF.cells)


def test_one_server_stops_for_a_fan_on_static_rails_and_none_on_sliding_ones():
    said = {s.label: s.readouts[0].value for s in _act().values()}
    assert said["In the deep rack a fan fails"] == "11 of 12" and said["Sliding rails go back into the deep rack"] == "12 of 12"
    assert len(WHAT_IF.cells) == 5 * 5 * 2
