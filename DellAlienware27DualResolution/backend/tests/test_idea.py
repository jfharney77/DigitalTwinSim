"""The AW2725QF's one idea: a quarter of the dots at twice the rate is half the drawing, and no relief for the processor."""

from app.engine import ACT_PHASE, DOTS, FAST, FIELDS, FOUR_K, dots, drawn, patch, pictures, second_picture, simulate, tenth
from app.facts import PROCESSOR_MS, TOP_HZ


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _said(label):
    return {r.label: r.value for r in _act()[label].readouts}


def test_the_panel_never_gains_or_loses_a_dot():
    assert DOTS == 8_294_400 and all(s.ledger.total == DOTS for s in _act().values())


def test_in_the_fast_mode_three_dots_repeat_each_one():
    own, repeated = dots(FAST)
    assert (own, repeated) == (2_073_600, 6_220_800) and repeated == 3 * own
    assert dots(FOUR_K) == (DOTS, 0)
    assert sum(n for tone, n in patch(FAST) if tone == "on") * 4 == 64


def test_twice_the_pictures_is_half_the_drawing():
    assert drawn(FAST, 360) * 2 == drawn(FOUR_K, 180)
    assert _said("Twice the pictures")["dots drawn a second"] == "746 M" and _said("A beautiful game in 4K")["dots drawn a second"] == "1,493 M"


def test_a_second_picture_is_refused_in_the_fast_mode():
    assert second_picture(FOUR_K) and not second_picture(FAST)
    for s in _act().values():
        joined = any(n.source == "second-computer" for n in s.lines)
        assert not (joined and s.ledger.rows[1].value), s.label


def test_no_setting_on_the_monitor_beats_the_processor():
    assert max(pictures(hz, PROCESSOR_MS) for pair in TOP_HZ.values() for hz in pair) == 250
    assert _said("The processor can't keep up")["new pictures a second"] == "250"


def test_the_strip_shows_a_tenth_of_the_rate():
    for rate in (180, 250, 360):
        assert sum(n for tone, n in tenth(rate) if tone == "good") == rate // 10 and len(tenth(rate)) == FIELDS
