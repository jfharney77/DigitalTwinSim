"""The F210's one idea: the set-aside is one box's worth, however many boxes there are, up to nine."""

import pytest

from app.engine import ACT_PHASE, FULL_RACK_TB, per_box, possible, share, simulate, split
from app.facts import NODE_TB, TABLE_ONE, TABLE_TWO


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_rack_is_480_tb_on_every_step():
    assert all(s.ledger.total == FULL_RACK_TB == 480 for s in _act().values())


def test_the_set_aside_is_one_box_from_three_to_nine_and_grows_at_ten():
    assert all(split(n)[1] == NODE_TB for n in range(3, 10))
    assert split(10)[1] > NODE_TB


def test_the_rule_gives_dell_s_own_table():
    for n, percent in TABLE_ONE.items():
        assert abs(100 * share(n, 1) - percent) <= 0.5, n
    for n, percent in TABLE_TWO.items():
        assert abs(100 * share(n, 2) - percent) <= 0.5, n


def test_two_failures_are_refused_below_five_boxes():
    assert not possible(3, 2) and not possible(4, 2) and possible(5, 2)
    with pytest.raises(ValueError):
        share(4, 2)


def test_the_trace_is_the_spec_s_table():
    assert _rows("Three boxes, the smallest cluster") == _rows("One of the three fails") == [120, 60, 300]
    assert _rows("A fourth box comes in") == [180, 60, 240]
    assert _rows("A fifth, and the same again") == [240, 60, 180]
    assert _rows("Now two boxes may fail") == [180, 120, 180]
    assert _rows("Back to one, and the rack is full") == [420, 60, 0]


def test_the_yellow_squares_on_the_map_add_to_the_ledger():
    assert per_box(8, 60) == [8, 8, 8, 8, 7, 7, 7, 7]
    for label, s in _act().items():
        if "fails" in label:
            continue
        drawn = sum(c.count for k in s.looks if k.region_id.startswith("box-") for c in k.cells if c.tone == "on")
        assert drawn == s.ledger.rows[1].value


def test_one_failed_box_never_loses_a_file():
    failed = _act()["One of the three fails"]
    assert next(k for k in failed.looks if k.region_id == "files").text == "all there"
