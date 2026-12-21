"""The angle model (DCI-272): where each panel's pixel is one arc minute."""

from __future__ import annotations

import math

import pytest

from app import acuity
from app.catalog import FIFTY_TWO, FOUR_K, PANELS, THIS
from app.engine import BACK_MM, DESK_MM, NEAR_MM, panel_table
from twinkit.testing import assert_engine_is_pure

ROWS = {r.id: r for r in panel_table()}


def test_the_module_is_pure():
    assert_engine_is_pure(acuity)


# DCI-272's table, on Dell's own pixel pitches: D* mm, D* in, ppd at 500 / 635 / 760 mm.
@pytest.mark.parametrize("pid, vanish_mm, vanish_in, near, desk, back", [
    ("u3224kb", 390, 15.3, 77.0, 97.7, 117.0),
    ("u3225qe", 624, 24.6, 48.1, 61.0, 73.0),
    ("u5226kw", 675, 26.6, 44.4, 56.4, 67.5),
])
def test_the_table(pid, vanish_mm, vanish_in, near, desk, back):
    row = ROWS[pid]
    assert round(row.vanish_mm) == vanish_mm and row.vanish_in == vanish_in
    assert (row.ppd_near, row.ppd_desk, row.ppd_back) == pytest.approx((near, desk, back), abs=0.051)


def test_vanish_distance_is_pitch_over_tan_one_arc_minute():
    for p in PANELS:
        expected = p.pitch_mm / math.tan(math.radians(1 / 60))
        assert acuity.vanish_distance_mm(p.pitch_mm) == pytest.approx(expected, abs=1e-9)
        assert abs(ROWS[p.id].vanish_mm - expected) < 1.0
        # At that distance the pixel is one arc minute and the density is 60.
        assert acuity.arcmin_per_pixel(p.pitch_mm, expected) == pytest.approx(1.0, abs=1e-6)
        assert acuity.pixels_per_degree(p.pitch_mm, expected) == pytest.approx(60.0, abs=1e-4)


def test_the_52_inch_row_differs_from_the_specs_because_dell_prints_the_pitch():
    """DCI-272 derived the U5226KW's pitch from 129 ppi (0.1969 mm) and got
    677 mm and 44.3 / 56.3 / 67.4. Dell's page prints 0.19644 mm."""
    from_ppi = 25.4 / 129
    assert round(acuity.vanish_distance_mm(from_ppi)) == 677
    assert [round(acuity.pixels_per_degree(from_ppi, d), 1) for d in (500, 635, 760)] == [44.3, 56.3, 67.4]
    assert FIFTY_TWO.pitch_mm == 0.19644 and round(ROWS["u5226kw"].vanish_mm) == 675


def test_the_small_angle_form_agrees_to_a_part_in_a_million():
    for p in PANELS:
        for d in (300, NEAR_MM, DESK_MM, BACK_MM, 900):
            assert acuity.angle_rad(p.pitch_mm, d) == pytest.approx(p.pitch_mm / d, rel=1e-6)


def test_density_rises_with_distance_and_falls_with_pitch():
    for p in PANELS:
        ppd = [acuity.pixels_per_degree(p.pitch_mm, d) for d in (300, 390, 500, 635, 760, 900)]
        assert ppd == sorted(ppd)
    for d in (300, 635, 900):
        assert (acuity.pixels_per_degree(THIS.pitch_mm, d) > acuity.pixels_per_degree(FOUR_K.pitch_mm, d)
                > acuity.pixels_per_degree(FIFTY_TWO.pitch_mm, d))


def test_resolvable_flips_at_the_vanish_distance():
    for p in PANELS:
        d = acuity.vanish_distance_mm(p.pitch_mm)
        assert acuity.resolvable(p.pitch_mm, d - 1) and not acuity.resolvable(p.pitch_mm, d + 1)


def test_bad_inputs_are_refused():
    with pytest.raises(ValueError):
        acuity.angle_rad(0, 500)
    with pytest.raises(ValueError):
        acuity.angle_rad(0.1, 0)


def test_dells_ppi_and_pitch_agree():
    for p in PANELS:
        assert abs(25.4 / p.pitch_mm - p.ppi) < 1.0, p.id
