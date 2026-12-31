"""The N1108EP-ON's one idea: it lives off its cable, feeds itself first and others with what is left."""

from app.engine import ACT_PHASE, ALL_W, WHAT_IF, served, simulate, split
from app.facts import BUDGET_W, CAMERA_W, PHONE_W, RADIO_W, SELF_W


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_two_cables_worth_of_power_is_the_total_on_every_step():
    assert all(s.ledger.total == ALL_W == 120 for s in _act().values())


def test_the_specs_numbers():
    assert _rows("On the wall, without a cable") == [0, 0, 0, 120] == _rows("The cabinet loses its power")
    assert _rows("One cable, and it wakes") == [19.5, 0, 40.5, 60]
    assert _rows("Two devices run, with no socket anywhere") == [19.5, 25, 15.5, 60]
    assert _rows("The camera needs a second cable") == [19.5, 37, 63.5, 0]


def test_devices_never_get_more_than_the_sheet_allows():
    for feeds, budget in BUDGET_W.items():
        for wants in ([RADIO_W] * 8, [PHONE_W] * 8, [CAMERA_W] * 8, [RADIO_W, PHONE_W, CAMERA_W]):
            itself, given, unused, absent = split(feeds, wants)
            assert given <= budget and min(itself, given, unused, absent) >= 0
            assert itself + given + unused + absent == ALL_W


def test_the_camera_does_not_fit_on_one_cable():
    assert served(BUDGET_W[1], [RADIO_W, PHONE_W, CAMERA_W]) == [RADIO_W, PHONE_W]
    assert len(served(BUDGET_W[2], [RADIO_W, PHONE_W, CAMERA_W])) == 3


def test_the_second_cable_brings_twice_what_the_first_did():
    assert BUDGET_W[2] - BUDGET_W[1] == 2 * BUDGET_W[1]


def test_without_a_cable_and_without_the_adapter_nothing_runs():
    dark = [c for c in WHAT_IF.cells if c.key.startswith("0-0-")]
    assert dark and all(c.tone == "off" and c.ledger.rows[0].value == c.ledger.rows[1].value == 0 for c in dark)


def test_the_switch_serves_itself_first():
    for c in WHAT_IF.cells:
        assert c.ledger.rows[1].value == 0 or c.ledger.rows[0].value == SELF_W


def test_the_bar_is_the_ledger_and_the_camera_fits_only_with_the_second_cable():
    for s in _act().values():
        (b,) = s.bars
        rows = [r.value for r in s.ledger.rows]
        by_tone = [sum(p.share for p in b.parts if p.tone == t) * ALL_W for t in ("on", "second", "good")]
        assert all(abs(x - y) < 1e-6 for x, y in zip(by_tone, rows)), s.label
    one, two = (_act()[k].bars[0] for k in ("Two devices run, with no socket anywhere", "The camera needs a second cable"))
    (camera,) = one.outlines
    assert camera.start + camera.share > one.marks[1].at and "camera" in camera.label
    assert not two.outlines and any("camera" in p.label for p in two.parts)
