"""The monitor's one idea: a VGA cable does not say where a point begins, so a wrong guess blurs the picture."""

from app.engine import ACT_PHASE, bands, blurred, simulate
from app.facts import BEATS, EDGE, LINES, PARTS, POINTS, WRONG_BEATS


def _blurred():
    return {s.label: s.ledger.rows[1].value for s in simulate() if s.phase == ACT_PHASE}


def test_a_line_has_2200_beats_and_a_picture_1125_lines():
    assert (BEATS, LINES) == (2200, 1125) and BEATS * LINES * 60 == 148_500_000


def test_every_step_accounts_for_1920_points():
    assert all(s.ledger.total == POINTS for s in simulate() if s.phase == ACT_PHASE)


def test_the_five_steps():
    assert list(_blurred().values()) == [0, 552, POINTS, POINTS, 0]


def test_two_beats_too_many_make_two_bands():
    marks = blurred(WRONG_BEATS, 0)
    assert bands(marks) == 2 and marks == blurred(WRONG_BEATS, 0, EDGE)


def test_the_number_of_bands_follows_the_error_in_the_count():
    for error in range(1, 13):
        for beats in (BEATS + error, BEATS - error):
            assert abs(bands(blurred(beats, 0)) - error * POINTS / BEATS) <= 1


def test_a_wrong_moment_alone_makes_every_point_alike():
    for late in range(PARTS):
        assert len(set(blurred(BEATS, late))) == 1


def test_over_a_digital_cable_neither_setting_matters():
    for beats in (2190, BEATS, 2210):
        for late in (0, PARTS // 2):
            assert not any(blurred(beats, late, digital=True))
