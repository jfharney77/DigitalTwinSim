"""Full-trace invariants for the SL525 meeting engine: assert over the whole
simulate() trace, no HTTP layer. The test names state the claims.

The numbers on a state are computed by the engine from ``room.py`` and
``battery.py``; every test here recomputes them from Dell's figures and the
stated assumptions typed out again below, never from the value it is
checking.
"""

from __future__ import annotations

import hashlib
import inspect
import json
import math

import pytest

import app.engine as engine_module
from app import room
from app.anatomy import ANATOMY
from app.engine import figures, simulate
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = ["charged", "paired", "seated", "far-end", "double-talk", "moved", "day-end"]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY, region_fields=("flow_regions",))

# The assumed room and Dell's figures, typed out a second time.
L_, W_, H_, T60 = 6.0, 4.0, 2.7, 0.7
VOLUME = L_ * W_ * H_
SURFACE = 2 * (L_ * W_ + L_ * H_ + W_ * H_)
ABSORPTION = 0.161 * VOLUME / T60
ROOM_CONSTANT = ABSORPTION / (1 - ABSORPTION / SURFACE)
CRITICAL = math.sqrt(ROOM_CONSTANT / (16 * math.pi))
PICKUP_M = 2.5
PUCK_START, PUCK_MIDDLE = (1.8, 2.2), (3.0, 2.0)
SEATS = {"a": (1.8, 2.8), "b": (2.4, 1.4), "c": (3.0, 1.3), "d": (4.2, 2.9)}
TALK_HOURS = 12.0
RATED_WH = 3.2 * 3.7


def _drr(r: float) -> float:
    return -20 * math.log10(r / CRITICAL)


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    assert_engine_is_pure(engine_module, also_ban=("random",))


def test_the_default_trace_is_pinned():
    """Every number and id of the meeting, as a digest. Prose is left out so
    a copy edit does not move it; a change to any figure or lit region does."""
    rows = []
    for s in simulate():
        d = s.model_dump(by_alias=True)
        d.pop("description")
        rows.append(d)
    digest = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    assert digest == PINNED, digest


PINNED = "d33ce8fbd81d40cf796ac7fcaf5820f3f513999c510967c7de137c822226ffb4"


# --- the one idea ---------------------------------------------------------


def test_every_seat_is_in_range_and_none_is_inside_the_critical_distance():
    """The hero claim: the two counts differ by the whole table."""
    for s in simulate():
        if not s.seats:
            assert (s.seats_total, s.seats_inside_pickup_range, s.seats_inside_critical_distance) == (0, 0, 0)
            continue
        assert s.seats_total == 4
        assert s.seats_inside_pickup_range == 4
        assert s.seats_inside_critical_distance == 0


def test_the_hero_counter_is_counted_from_the_seats_not_typed():
    """Recount both counters from the seat coordinates and the room typed
    out above; then show the count moves when the seats do."""
    for s in simulate():
        puck = (s.puck_x, s.puck_y)
        d = [math.hypot(x.x - puck[0], x.y - puck[1]) for x in s.seats]
        assert s.seats_inside_critical_distance == sum(1 for r in d if r < CRITICAL)
        assert s.seats_inside_pickup_range == sum(1 for r in d if r <= PICKUP_M + 1e-9)
        assert s.critical_distance_m == pytest.approx(CRITICAL, abs=0.0006)
        for x, r in zip(s.seats, d):
            assert x.distance_m == pytest.approx(r, abs=0.0006)
            assert x.inside_critical_distance == (r < CRITICAL)
    near = (room.Seat("n", "N", PUCK_START[0] + 0.3, PUCK_START[1]),)
    assert room.seats_inside_critical_distance(room.UNTREATED, PUCK_START, near) == 1
    assert room.seats_inside_critical_distance(room.TREATED, PUCK_START, room.LAYOUTS[room.TREATED.id].seats) == 1


def test_no_counter_literal_sits_in_the_engines_simulate():
    """A guard on the guard: simulate() passes the room module's counts
    through and never an integer of its own."""
    src = inspect.getsource(engine_module.simulate)
    assert "seats_inside_critical_distance=room.seats_inside_critical_distance(" in src
    assert "seats_inside_pickup_range=room.seats_inside_pickup_range(" in src


def test_the_seats_are_at_the_specs_four_distances_and_their_ratios():
    seated = next(s for s in simulate() if s.phase == "seated")
    assert (seated.puck_x, seated.puck_y) == PUCK_START
    assert {x.id: (x.x, x.y) for x in seated.seats} == SEATS
    assert [x.distance_m for x in seated.seats] == [0.6, 1.0, 1.5, 2.5]
    for x in seated.seats:
        assert x.drr_db == pytest.approx(_drr(x.distance_m), abs=0.006)
    assert [round(x.drr_db, 1) for x in seated.seats] == [-0.2, -4.6, -8.1, -12.6]
    assert (seated.worst_seat_m, round(seated.worst_drr_db, 1)) == (2.5, -12.6)


def test_moving_the_puck_brings_the_worst_seat_from_two_and_a_half_metres_to_one_and_a_half():
    by = {s.phase: s for s in simulate()}
    before, after = by["double-talk"], by["moved"]
    assert (after.puck_x, after.puck_y) == PUCK_MIDDLE
    assert (before.worst_seat_m, after.worst_seat_m) == (2.5, 1.5)
    assert (round(before.worst_drr_db, 1), round(after.worst_drr_db, 1)) == (-12.6, -8.1)
    assert after.worst_drr_db - before.worst_drr_db == pytest.approx(20 * math.log10(2.5 / 1.5), abs=0.011)
    assert all(x.distance_m <= 1.5 for x in after.seats)
    assert after.seats_inside_critical_distance == 0
    assert {x.id: (x.x, x.y) for x in after.seats} == SEATS  # nobody changed seat


# --- the echo path ----------------------------------------------------------


def test_residual_echo_is_the_decay_outside_the_assumed_filters():
    for s in simulate():
        assert s.aec_tail_ms == 128
        assert s.residual_echo_db == pytest.approx(-60 * 0.128 / T60, abs=0.006)
        assert s.residual_echo_long_db == pytest.approx(-60 * 0.256 / T60, abs=0.006)
    s = simulate()[0]
    assert (round(s.residual_echo_db, 1), round(s.residual_echo_long_db, 1)) == (-11.0, -21.9)


def test_the_far_end_talks_only_in_the_two_echo_steps_and_the_loop_is_lit():
    trace = simulate()
    assert [s.phase for s in trace if s.far_end_talking] == ["far-end", "double-talk"]
    far = next(s for s in trace if s.phase == "far-end")
    assert {"speaker", "walls", "mics", "aec", "far-end"} <= set(far.flow_regions)


def test_double_talk_clipping_is_counted_once_and_never_falls():
    hold = (30 / 60 * T60 - 0.128) * 1000
    assert hold == pytest.approx(222)
    clipped = [s.double_talk_clipped_ms for s in simulate()]
    assert clipped == [0, 0, 0, 0, pytest.approx(6 * hold), pytest.approx(6 * hold), pytest.approx(6 * hold)]
    assert clipped[4] == 1332.0
    assert room.double_talk_clipped_ms(room.UNTREATED, 0.256) == pytest.approx(564)
    assert room.double_talk_clipped_ms(room.TREATED, 0.256) == 0


# --- the links --------------------------------------------------------------


def test_never_more_than_two_connections_or_eight_paired_devices():
    """Dell's limits. The trace sits at the connection limit from pairing on."""
    trace = simulate()
    assert all(s.connected_devices <= 2 and s.paired_devices <= 8 for s in trace)
    assert all(s.connected_devices <= s.paired_devices for s in trace)
    assert [s.connected_devices for s in trace] == [0, 2, 2, 2, 2, 2, 2]
    assert (engine_module.MAX_PAIRED, engine_module.MAX_CONNECTED) == (8, 2)
    paired = next(s for s in trace if s.phase == "paired")
    assert {"receiver", "laptop", "phone", "controller"} == set(paired.active_regions)


# --- the battery ------------------------------------------------------------


def test_the_battery_ledger_closes_and_never_rises_during_the_meeting():
    trace = simulate()
    for s in trace:
        assert s.rated_wh == pytest.approx(RATED_WH)
        assert s.battery_wh + s.used_wh == pytest.approx(s.rated_wh, abs=1e-9)
        assert s.used_wh == pytest.approx(RATED_WH / TALK_HOURS * s.call_hours, abs=1e-4)
        assert s.battery_pct == pytest.approx(100 * (1 - s.call_hours / TALK_HOURS), abs=0.006)
    for a, b in zip(trace, trace[1:]):
        assert b.battery_wh <= a.battery_wh and b.battery_pct <= a.battery_pct
        assert b.call_hours >= a.call_hours and b.elapsed_min > a.elapsed_min


def test_six_hours_of_calls_leave_half_the_charge():
    end = simulate()[-1]
    assert (end.phase, end.call_hours, end.battery_pct) == ("day-end", 6.0, 50.0)
    assert end.battery_wh == pytest.approx(5.92)
    assert [s.charging for s in simulate()] == [True, False, False, False, False, False, False]


# --- whose numbers ------------------------------------------------------------


def test_every_figure_says_whose_it_is_and_the_estimates_are_recomputed():
    by_id = {f.id: f for f in figures()}
    assert {f.basis for f in by_id.values()} == {"dell", "derived", "assumed"}
    assert by_id["pickup"].basis == "dell" and "98.40 in" in by_id["pickup"].value
    assert by_id["battery"].value.startswith('"3200", no unit')
    assert by_id["critical"].value == f"{CRITICAL:.2f} m" and by_id["critical"].basis == "assumed"
    assert by_id["drr"].value == f"{_drr(2.5):.1f} dB"
    assert by_id["residual"].value == "-11.0 dB at 128 ms, -21.9 dB at 256 ms"
    assert by_id["hold"].value == "222 ms"
    assert by_id["energy"].value == "11.84 Wh" and by_id["energy"].basis == "assumed"
    assert (by_id["talk-w"].value, by_id["music-w"].value, by_id["charge-w"].value) == ("0.99 W", "1.32 W", "4.74 W")
    for fid in ("room", "critical", "drr", "alcons", "tail", "residual", "hold", "energy", "talk-w", "music-w", "charge-w"):
        assert by_id[fid].basis == "assumed", fid
    assert by_id["day"].basis == "derived" and by_id["day"].value == "50 %"


def test_any_step_that_states_a_room_figure_says_it_is_an_estimate():
    from app.leveling import LEVELS, leveled

    for level in LEVELS:
        for s in simulate():
            text = leveled(s, level).description
            if "dB" in text or "decibel" in text:
                assert "estimate" in text or "assum" in text or "twin's" in text, (level, s.phase)


def test_the_longest_step_is_the_one_that_carries_the_idea():
    trace = simulate()
    assert max(trace, key=lambda s: s.cycle_cost).phase == "seated"
