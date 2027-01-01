"""The PN526's one idea: every screen listens for one kind of signal, and this pen sends five."""

from app.engine import ACT_PHASE, FIVE, OLDER, SINGLE, count, life, simulate, writes
from app.facts import AES, MPP, OFFICE, USI, WGP


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_office_has_thirty_laptops_on_every_step():
    assert all(s.ledger.total == sum(OFFICE.values()) == 30 for s in _act().values())


def test_the_counts_of_the_story():
    assert [tuple(r.value for r in s.ledger.rows) for s in _act().values()] == [(12, 18), (12, 18), (24, 6), (30, 0), (18, 12)]


def test_a_pen_writes_only_when_it_sends_the_kind_the_screen_listens_for():
    for pen in (SINGLE, OLDER, FIVE):
        for screen in (AES, MPP, USI, WGP):
            assert writes(pen, screen) == (screen in pen.sends)
            assert writes(pen, screen, switched=True) == (screen in pen.knows)


def test_no_button_adds_a_kind_the_pen_does_not_know():
    assert not writes(OLDER, USI, switched=True) and not writes(SINGLE, MPP, switched=True)


def test_only_mpp_shortens_the_battery():
    assert [life(k) for k in (AES, WGP, USI, MPP)] == [12, 12, 12, 8]
    assert writes(FIVE, MPP, months=8) and not writes(FIVE, MPP, months=9) and writes(FIVE, AES, months=9)


def test_where_all_laptops_are_alike_the_simple_pen_does_as_well():
    assert count(SINGLE, {AES: 30}) == count(FIVE, {AES: 30}) == (30, 0)


def test_the_empty_pens_are_the_ones_on_mpp():
    assert _rows("Nine months later")[1] == OFFICE[MPP]
