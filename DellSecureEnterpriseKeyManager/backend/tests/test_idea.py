"""SEKM's one idea: without an answer the drives stay shut, for a thief and for you."""

from itertools import product

from app.engine import ACT_PHASE, WHAT_IF, opened, simulate
from app.facts import DRIVES


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _rows(s):
    return tuple(r.value for r in s.ledger.rows)


def _shown(s, region):
    return next(k for k in s.looks if k.region_id == region)


def test_the_steps_read_as_the_spec_has_them():
    assert [_rows(s) for s in _act()] == [(8, 0), (0, 8), (8, 0), (0, 8), (8, 0)]


def test_open_drives_lock_only_when_their_power_stops():
    for key_inside, answered in product((False, True), repeat=2):
        assert opened(True, True, key_inside, answered) == DRIVES
    assert opened(False, True, False, False) == 0


def test_a_cold_start_opens_them_if_and_only_if_a_key_comes():
    for was_open in (False, True):
        assert opened(False, was_open, False, True) == DRIVES and opened(False, was_open, False, False) == 0


def test_a_key_kept_in_the_server_opens_for_the_thief():
    assert opened(False, True, True, False) == DRIVES
    before = next(s for s in simulate() if s.label.startswith("The weak spot"))
    assert sum(c.count for c in _shown(before, "garage-drives").cells if c.tone == "on") == DRIVES


def test_an_outage_at_home_and_a_theft_look_alike_to_the_drives():
    theft, outage = _act()[1], _act()[3]
    assert _rows(theft) == _rows(outage)
    assert _shown(theft, "garage-drives").cells == _shown(outage, "drives").cells


def test_the_garage_has_no_line_to_the_office():
    for s in simulate():
        assert not any("garage" in a and "garage" not in b for n in s.lines for a, b in ((n.source, n.target), (n.target, n.source)))


def test_every_what_if_answer_says_whether_it_is_good_for_the_owner():
    places = WHAT_IF.knobs[0].options
    for c in WHAT_IF.cells:
        yours = "garage" not in places[int(c.key.split("-")[0])]
        assert (c.tone == "good") == ((c.ledger.rows[0].value > 0) == yours)
