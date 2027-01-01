"""The WH527's one idea: between the electronics and the cushion is a gap, and speech lies in it."""

import pytest

from app.engine import ACT_PHASE, ON, WHAT_IF, book, cushion_db, electronics_db, heard, owner, share, simulate
from app.facts import BANDS, CUSHION_POINTS, ELECTRONICS, FAN, VOICE


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_eight_bands_are_the_total_on_every_step():
    assert all(s.ledger.total == len(BANDS) == 8 for s in _act().values())


def test_the_cushion_passes_through_its_two_measured_points():
    for hz, db in CUSHION_POINTS:
        assert cushion_db(hz) == pytest.approx(db)
    values = [cushion_db(b) for b in BANDS]
    assert values == sorted(values) and values[0] == 0


def test_a_band_belongs_to_whoever_takes_off_enough():
    for b in BANDS:
        total = electronics_db(b, ON) + cushion_db(b)
        assert (owner(b, ON) == "through") == (total < 10)
    assert share(ON) == {"electronics": 4, "cushion": 2, "through": 2}
    assert share(ON, 15) == share(ON)


def test_the_fan_goes_and_the_voice_stays_with_nothing_changed():
    assert _rows("The fan in the ceiling") == _rows("The colleague at the next desk") == [4, 2, 2]
    assert heard(FAN, ON) == [] and heard(VOICE, ON) == [1000, 2000]


def test_the_bands_that_matter_most_for_words_are_in_the_gap():
    for peak in (1370, 1600):
        band = next(b for b in BANDS if b / 2 ** 0.5 <= peak < b * 2 ** 0.5)
        assert owner(band, ON) == "through"


def test_none_of_the_measured_electronics_silences_a_voice():
    assert all(heard(VOICE, m) for m in ELECTRONICS)


def test_without_the_cable_the_electronics_have_no_band():
    assert _rows("The cable is pulled out") == _rows("Put on, with cancelling off") == [0, 2, 6]


def test_the_kind_of_noise_never_changes_the_ledger():
    cells = {c.key: c.ledger for c in WHAT_IF.cells}
    for key, ledger in cells.items():
        assert ledger == cells["0-" + key.split("-", 1)[1]]
    assert book(ON).total == 8
