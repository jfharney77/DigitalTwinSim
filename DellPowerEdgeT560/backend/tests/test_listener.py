"""DCI-120: Dell's sound power carried through distance and a room to a
chair. The formulas, the check against Dell's own table, and the promise that
the office-day answer did not move."""

from __future__ import annotations

import math

import pytest
from pydantic import ValidationError

from app import acoustics
from app.acoustics import (
    box_surface,
    critical_distance,
    direct_term,
    energy_sum,
    lp_free,
    lp_reverberant,
    lp_room,
    reverberant_term,
    room_constant,
)
from app.engine import (
    _ACOUSTICS,
    _BYSTANDER_WARM,
    ALPHA_HARD,
    ALPHA_TREATED,
    BYSTANDER_EXCEPTIONS,
    CHECK_TOLERANCE_DB,
    TRACE_COLUMN,
    bystander_check,
    listen,
    room_model,
    simulate,
)
from app.models import DayState, Listener, ListenerStep
from twinkit.testing import assert_deterministic, assert_engine_is_pure

SURFACE = box_surface(5.0, 4.0, 2.7)


# --- the formulas --------------------------------------------------------------

def test_free_field_offset_at_one_metre_is_ten_log_two_pi():
    assert lp_free(0.0, 1.0) == pytest.approx(-10 * math.log10(2 * math.pi))
    assert lp_free(0.0, 1.0) == pytest.approx(-7.98, abs=0.005)
    # The spec's acceptance figure: 4.3 bels is 35.0 dB at 1 m.
    assert round(lp_free(43.0, 1.0), 1) == 35.0


def test_free_field_loses_six_decibels_per_doubling():
    assert lp_free(50.0, 1.0) - lp_free(50.0, 2.0) == pytest.approx(6.02, abs=0.005)


def test_room_tends_to_free_field_as_absorption_tends_to_one():
    gaps = [
        lp_room(50.0, 2.0, SURFACE, a) - lp_free(50.0, 2.0)
        for a in (0.5, 0.9, 0.99, 0.9999)
    ]
    assert gaps == sorted(gaps, reverse=True)
    assert all(g > 0 for g in gaps)          # a room never makes it quieter
    assert gaps[-1] < 0.01


def test_direct_and_reverberant_parts_are_equal_at_the_critical_distance():
    for alpha in (ALPHA_HARD, ALPHA_TREATED):
        rc = critical_distance(SURFACE, alpha)
        assert direct_term(rc) == pytest.approx(reverberant_term(SURFACE, alpha))
        # Equal parts sum to 3 dB above either.
        assert lp_room(50.0, rc, SURFACE, alpha) - lp_free(50.0, rc) == pytest.approx(3.01, abs=0.005)


def test_room_level_is_the_energy_sum_of_its_two_parts():
    for r in (0.5, 1.0, 3.0, 6.0):
        parts = [lp_free(47.0, r), lp_reverberant(47.0, SURFACE, ALPHA_HARD)]
        assert energy_sum(parts) == pytest.approx(lp_room(47.0, r, SURFACE, ALPHA_HARD))


def test_two_equal_sources_add_three_decibels():
    assert energy_sum([40.0, 40.0]) - 40.0 == pytest.approx(3.01, abs=0.005)
    assert energy_sum([40.0]) == pytest.approx(40.0)


def test_the_formulas_refuse_inputs_they_have_no_answer_for():
    with pytest.raises(ValueError):
        lp_free(40.0, 0.0)
    with pytest.raises(ValueError):
        room_constant(SURFACE, 1.0)
    with pytest.raises(ValueError):
        room_constant(SURFACE, 0.0)
    with pytest.raises(ValueError):
        energy_sum([])


def test_the_spec_room_table():
    """DCI-120's table for the illustrative office, to the figures it prints."""
    hard, treated = room_model("hard"), room_model("treated")
    assert hard.surface_m2 == 88.6
    assert (hard.room_constant_m2, hard.critical_distance_m) == (15.6, 0.79)
    assert (treated.room_constant_m2, treated.critical_distance_m) == (38.0, 1.23)
    assert [o.offset_db for o in hard.offsets] == [-3.8, -5.3, -5.6, -5.8]
    assert [o.offset_db for o in treated.offsets] == [-5.8, -8.4, -9.1, -9.5]
    free = room_model("free")
    assert free.room_constant_m2 is None and free.critical_distance_m is None
    assert free.offsets[0].offset_db == -8.0


# --- Dell's table against the formula ---------------------------------------------

def test_dells_table_fits_the_free_field_formula_except_the_named_cells():
    """Dell's sound power through lp_free at 1 m lands within 0.5 dB of Dell's
    bystander sound pressure on every cell except the documented list, and on
    those the gap is the documented one. A new misfit, or a listed cell that
    starts fitting, fails here."""
    rows = bystander_check()
    assert len(rows) == 4 * len(_ACOUSTICS) == 20
    misfits = {(r.column, r.state): r.difference_db for r in rows if not r.fits}
    assert set(misfits) == set(BYSTANDER_EXCEPTIONS)
    for cell, expected in BYSTANDER_EXCEPTIONS.items():
        assert misfits[cell] == pytest.approx(expected, abs=CHECK_TOLERANCE_DB)
    for r in rows:
        if r.fits:
            assert abs(r.difference_db) <= CHECK_TOLERANCE_DB
        assert r.free_field_dba == round(lp_free(r.sound_bels * 10, 1.0), 1)
    assert sum(r.fits for r in rows) == 11


def test_the_check_reads_the_same_table_the_twin_serves():
    by_cell = {(r.column, r.state): r for r in bystander_check()}
    for column, (idle, op, idle_dba, op_dba, warm, hot) in _ACOUSTICS.items():
        assert by_cell[column, "Idle"].dell_dba == idle_dba
        assert by_cell[column, "Operating"].dell_dba == op_dba
        assert by_cell[column, "Idle at 28 °C"].sound_bels == warm
        assert by_cell[column, "Maximum loading at 35 °C"].sound_bels == hot
    # The trace's warm step carries the same bystander figure as the table.
    warm_step = next(s for s in simulate() if s.phase == "warm")
    assert warm_step.sound_dba == _BYSTANDER_WARM[TRACE_COLUMN][0]


# --- the listener ----------------------------------------------------------------

def test_the_office_day_trace_is_untouched():
    """The listener is a separate answer. DayState gained no field, so
    /api/office is the bytes it was (test_golden pins them)."""
    assert "sound_at_listener_dba" not in DayState.model_fields
    before = [s.model_dump() for s in simulate()]
    listen(Listener(distance_m=3.0, room="treated", towers=2))
    assert [s.model_dump() for s in simulate()] == before


def test_listener_is_deterministic_and_pure():
    assert_deterministic(listen)
    assert_deterministic(lambda: listen(Listener(distance_m=2.0, room="free", towers=2)))
    assert_engine_is_pure(acoustics)


def test_every_step_with_a_dell_figure_gets_a_level_and_no_other_does():
    trace = simulate()
    for room in ("hard", "treated", "free"):
        out = listen(Listener(room=room))
        assert [s.step for s in out.steps] == [s.step for s in trace]
        for heard, s in zip(out.steps, trace):
            assert heard.sound_bels == s.sound_bels
            assert heard.dell_bystander_dba == s.sound_dba
            assert (heard.sound_at_listener_dba is None) == (s.sound_bels is None)
            assert (heard.direct_dba is None) == (s.sound_bels is None)
            if room == "free":
                assert heard.reverberant_dba is None
                assert heard.sound_at_listener_dba == heard.direct_dba


def test_free_field_at_one_metre_is_dells_bystander_figure_for_the_traced_column():
    for heard in listen(Listener(distance_m=1.0, room="free")).steps:
        if heard.sound_bels is not None:
            assert heard.sound_at_listener_dba == pytest.approx(heard.dell_bystander_dba, abs=0.5)


def test_the_level_is_the_energy_sum_of_the_parts_it_reports():
    for room in ("hard", "treated"):
        for d in (0.5, 1.0, 3.0, 6.0):
            for heard in listen(Listener(distance_m=d, room=room, towers=2)).steps:
                if heard.sound_bels is None:
                    continue
                total = energy_sum([heard.direct_dba, heard.reverberant_dba])
                assert total == pytest.approx(heard.sound_at_listener_dba, abs=0.11)


def test_the_hard_room_adds_about_four_decibels_at_the_bystander_position():
    idle = listen().steps[4]
    assert idle.phase == "idle" and idle.sound_bels == 4.3
    assert round(idle.sound_at_listener_dba) == 39       # the spec's "about 39 dB(A)"
    assert idle.sound_at_listener_dba - idle.dell_bystander_dba == pytest.approx(4.2, abs=0.05)
    assert round(listen(Listener(distance_m=3.0)).steps[4].sound_at_listener_dba) == 37


def test_stepping_back_buys_less_than_treating_the_room():
    """The lesson: in the hard room 1 m to 3 m is worth about 1.8 dB, and
    treating the room is worth 2.0 dB at 1 m and about 3.5 dB at 3 m."""
    hard = listen(Listener(distance_m=1.0, room="hard"))
    assert hard.step_back_gain_db == 1.8
    assert hard.treatment_gain_db == 2.0
    far = listen(Listener(distance_m=3.0, room="hard"))
    assert far.treatment_gain_db == 3.5
    assert far.step_back_gain_db == 1.8
    # The same gains show in the levels themselves, on every step with sound.
    for near_step, far_step in zip(hard.steps, far.steps):
        if near_step.sound_bels is not None:
            assert near_step.sound_at_listener_dba - far_step.sound_at_listener_dba == pytest.approx(1.8, abs=0.11)
    # With no room, the same walk is worth 9.5 dB: the room is what takes it away.
    assert listen(Listener(room="free")).step_back_gain_db == 9.5


def test_the_chair_is_past_the_critical_distance_in_the_hard_room():
    out = listen()
    assert out.room.critical_distance_m < 1.0
    idle = out.steps[4]
    assert idle.reverberant_dba > idle.direct_dba


def test_a_second_tower_adds_three_decibels_everywhere():
    for room in ("hard", "treated", "free"):
        for d in (0.5, 2.0, 6.0):
            one = listen(Listener(distance_m=d, room=room, towers=1))
            two = listen(Listener(distance_m=d, room=room, towers=2))
            assert two.second_tower_db == 3.0
            for a, b in zip(one.steps, two.steps):
                if a.sound_bels is not None:
                    assert b.sound_at_listener_dba - a.sound_at_listener_dba == pytest.approx(3.0, abs=0.11)
                    assert b.sound_bels == a.sound_bels    # Dell's figure is per tower


def test_the_comparison_table_is_the_same_step_heard_elsewhere():
    """Each table figure is what listen() answers for that room and distance."""
    out = listen(Listener(distance_m=1.5, room="treated", towers=2))
    for i, room in enumerate(out.rooms):
        for j, offset in enumerate(room.offsets):
            there = listen(Listener(distance_m=offset.distance_m, room=room.id, towers=2))
            for here, s in zip(out.steps, there.steps):
                if here.sound_bels is None:
                    assert here.table_dba == []
                else:
                    assert here.table_dba[i][j] == s.sound_at_listener_dba


def test_farther_is_never_louder_and_treated_is_never_louder():
    for room in ("hard", "treated", "free"):
        levels = [
            listen(Listener(distance_m=d, room=room)).steps[5].sound_at_listener_dba
            for d in (0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0)
        ]
        assert levels == sorted(levels, reverse=True)
    for d in (0.5, 1.0, 3.0, 6.0):
        hard = listen(Listener(distance_m=d, room="hard")).steps[5].sound_at_listener_dba
        treated = listen(Listener(distance_m=d, room="treated")).steps[5].sound_at_listener_dba
        free = listen(Listener(distance_m=d, room="free")).steps[5].sound_at_listener_dba
        assert hard > treated > free


def test_the_listener_request_is_bounded():
    for bad in ({"distance_m": 0.4}, {"distance_m": 6.5}, {"towers": 0}, {"towers": 3}, {"room": "cathedral"}):
        with pytest.raises(ValidationError):
            Listener(**bad)


def test_a_sound_pressure_is_never_given_a_category():
    """Dell's categories are limits on sound power. The listener's row has
    nowhere to put one."""
    assert not [f for f in ListenerStep.model_fields if "category" in f]


def test_the_answer_says_what_is_dells_and_what_is_illustrative():
    out = listen()
    text = " ".join(out.notes)
    assert "illustrative" in text and "Dell's" in text
    assert "not compared" in text
    for room in out.rooms:
        if room.id != "free":
            assert "Illustrative" in room.basis and "estimate" in room.basis
    assert len(out.sources) >= 3


def test_the_route_answers_and_refuses():
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    default = client.get("/api/listener").json()
    assert default["listener"] == {"distanceM": 1.0, "room": "hard", "towers": 1}
    assert default == client.get("/api/listener?distance_m=1&room=hard&towers=1").json()
    far = client.get("/api/listener?distance_m=3&room=treated&towers=2").json()
    assert far["steps"][4]["soundAtListenerDba"] == pytest.approx(36.9, abs=0.05)
    assert client.get("/api/listener?distance_m=9").status_code == 422
    assert client.get("/api/listener?room=cathedral").status_code == 422
    # The office day does not carry the listener's field.
    office = client.get("/api/office").json()
    assert all("soundAtListenerDba" not in s for s in office["trace"])
