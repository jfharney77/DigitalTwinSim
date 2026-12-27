"""Full-trace invariants for the WL7024 day engine: assert over the whole
simulate() trace, no HTTP layer. The test names state the claims.

The numbers on a state are computed by the engine from ``battery.py``; every
test here recomputes them from Dell's figures typed out again below, never
from the value it is checking.
"""

from __future__ import annotations

import hashlib
import json

import pytest

from app.anatomy import ANATOMY
from app.engine import LOADS_ALL, figures, simulate
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "undocked", "morning-music", "first-call", "focus", "lunch", "afternoon-call",
    "between-calls", "second-call", "wrap-up", "dock", "evening",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY, region_fields=("flow_regions",))

# Dell's figures, typed out a second time.
RATED = 750.0
MA = {("listen", False): RATED / 80, ("listen", True): RATED / 60,
      ("talk", False): RATED / 28, ("talk", True): RATED / 26}
QUICK_MAH = 12 * RATED / 80


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


def test_the_default_trace_is_pinned():
    """Every number and id of the default day, as a digest. Prose is left
    out so a copy edit does not move it; a change to any figure or lit region
    does."""
    rows = []
    for s in simulate():
        d = s.model_dump(by_alias=True)
        d.pop("description")
        rows.append(d)
    digest = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    assert digest == PINNED, digest


PINNED = "920fc2c36e5b03c1cea72338d5544739735d7b12424285ae34912b29d5a16cc2"


# --- the one idea ---------------------------------------------------------


def test_the_ledger_gap_is_zero_on_every_step():
    """The hero claim, recomputed here from the hours on each state."""
    charge = RATED
    for s in simulate():
        assert s.ledger_gap_mah == 0
        if s.activity in ("listen", "talk"):
            charge -= MA[(s.activity, s.anc)] * s.duration_min / 60
        elif s.activity == "dock":
            charge += QUICK_MAH * s.duration_min / 15
        assert s.charge_mah == pytest.approx(charge, abs=2e-3), s.step


def test_the_ledger_closes_on_every_step():
    for s in simulate():
        assert s.supplied_mah == pytest.approx(s.rated_mah + s.docked_mah, abs=1e-9)
        assert s.charge_mah + s.listen_mah + s.talk_mah == pytest.approx(s.supplied_mah, abs=1e-9)
        assert s.used_mah == pytest.approx(s.listen_mah + s.talk_mah, abs=1e-9)
        assert s.charge_pct == pytest.approx(100 * s.charge_mah / RATED, abs=0.006)


def test_the_first_call_hour_costs_more_than_twice_the_music_hour():
    by_phase = {s.phase: s for s in simulate()}
    music, call = by_phase["morning-music"], by_phase["first-call"]
    assert music.duration_min == call.duration_min == 60
    assert music.step_mah == pytest.approx(RATED / 60, abs=1e-3) == pytest.approx(12.5)
    assert call.step_mah == pytest.approx(RATED / 26, abs=1e-3)
    assert call.step_mah > 2 * music.step_mah
    # The call's extra is about five times what ANC adds.
    anc = RATED / 60 - RATED / 80
    assert (call.step_mah - music.step_mah) / anc > 5
    assert "mics" in call.flow_regions and "mics" not in music.flow_regions
    assert call.label == "A one-hour call takes 28.8 mAh where music took 12.5"


def test_every_step_draws_dells_capacity_over_dells_hours():
    for s in simulate():
        if s.activity in ("listen", "talk"):
            assert s.current_ma == pytest.approx(MA[(s.activity, s.anc)], abs=1e-3), s.step
            assert s.step_mah == pytest.approx(s.current_ma * s.duration_min / 60, abs=2e-3)
        else:
            assert s.current_ma == 0


def test_the_dock_step_adds_112_5_mah_in_fifteen_minutes():
    trace = simulate()
    dock = next(s for s in trace if s.phase == "dock")
    before = trace[dock.step - 1]
    assert dock.duration_min == 15 and dock.charging
    assert dock.step_mah == -112.5
    assert dock.charge_mah - before.charge_mah == pytest.approx(112.5, abs=1e-9)
    assert dock.docked_mah == 112.5 and before.docked_mah == 0
    assert [s.charging for s in trace].count(True) == 1
    assert dock.charge_mah <= RATED  # the pack is never over-filled
    assert set(dock.flow_regions) == {"dock", "pack"}


def test_the_worn_day_is_eight_hours_with_four_of_calls_and_uses_165_4_mah():
    wrap = next(s for s in simulate() if s.phase == "wrap-up")
    assert (wrap.talk_h, wrap.listen_h) == (4.0, 4.0)
    assert wrap.clock == "17:00"
    assert wrap.used_mah == pytest.approx(4 * RATED / 26 + 4 * RATED / 60, abs=2e-3)
    assert round(wrap.used_mah, 1) == 165.4
    assert "165.4 mAh" in wrap.label


def test_the_clock_runs_from_0800_to_1815():
    trace = simulate()
    assert [s.clock for s in trace] == [
        "08:00", "09:00", "10:00", "12:00", "13:00", "14:30", "15:00", "16:30", "17:00", "17:15", "18:15",
    ]
    assert trace[-1].elapsed_min == sum(s.duration_min for s in trace) == 615


def test_lunch_moves_nothing_and_says_whose_assumption_that_is():
    trace = simulate()
    lunch = next(s for s in trace if s.phase == "lunch")
    assert lunch.step_mah == 0 and lunch.charge_mah == trace[lunch.step - 1].charge_mah
    assert lunch.flow_regions == []
    assert "assumption" in lunch.description


def test_three_of_dells_four_modes_appear_and_the_busy_light_never_lights():
    trace = simulate()
    modes = {(s.activity, s.anc) for s in trace if s.activity in ("listen", "talk")}
    assert modes == {("listen", True), ("talk", True), ("listen", False)}
    assert all("busy-light" not in s.active_regions for s in trace)
    assert "busy-light" in LOADS_ALL


def test_hours_left_are_the_charge_over_dells_anc_on_currents():
    for s in simulate():
        assert s.listen_left_h == pytest.approx(s.charge_mah / (RATED / 60), abs=0.006)
        assert s.talk_left_h == pytest.approx(s.charge_mah / (RATED / 26), abs=0.006)
    first = simulate()[0]
    assert (first.listen_left_h, first.talk_left_h) == (60.0, 26.0)


def test_the_longest_step_is_the_first_call():
    trace = simulate()
    longest = max(trace, key=lambda s: s.cycle_cost)
    assert longest.phase == "first-call"
    assert sum(1 for s in trace if s.cycle_cost == longest.cycle_cost) == 1


def test_steps_that_state_an_estimate_say_so():
    """The days per charge, the efficiency and the rounding range are the
    twin's; the steps that state them say whose they are, at every level."""
    from app.leveling import LEVELS, leveled

    for level in LEVELS:
        for s in simulate():
            text = leveled(s, level).description
            if "days" in text and "charge" in text and "4.5" in text or "four and a half" in text:
                assert "estimate" in text or "assum" in text, (level, s.step)
            if "67 %" in text or "two thirds of the 2.5" in text:
                assert "assum" in text or "estimate" in text, (level, s.step)


def test_figures_carry_all_three_bases_and_dells_are_dells():
    fs = {f.id: f for f in figures()}
    assert {f.basis for f in fs.values()} == {"dell", "derived", "assumed"}
    assert fs["capacity"].value == "750 mAh" and fs["capacity"].basis == "dell"
    assert fs["ma-talk-on"].value == f"{RATED / 26:.2f} mA" and fs["ma-talk-on"].basis == "derived"
    assert fs["quick-mah"].value == "112.5 mAh" and fs["quick-mah"].basis == "derived"
    assert fs["days-per-charge"].basis == "assumed" and fs["day-mah"].value == "165.4 mAh"
    assert fs["off-draw"].basis == "assumed"
