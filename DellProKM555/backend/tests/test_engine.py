"""Full-trace invariants for the KM555 desk engine: assert over the whole
simulate() trace, no HTTP layer. The test names state the claims.

The numbers on a state are computed by the closed forms in app/load.py, so
every test here rebuilds the quantity it checks by another route: by hand
from the constants, from the step before, or from the other side of a
ledger.
"""

from __future__ import annotations

import hashlib
import json

import pytest

from app import cells, load
from app.anatomy import ANATOMY
from app.engine import (
    KB_MONTHS,
    KB_PATH,
    KB_SLEEP_PATH,
    MOUSE_MONTHS,
    MOUSE_PATH,
    MOUSE_SLEEP_PATH,
    figures,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "unbox", "pair", "workday", "evening", "weekend", "months", "mouse-low", "keyboard-low",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
TRACE = simulate()
BY_PHASE = {s.phase: s for s in TRACE}  # the last step of each phase
WIRE = 2e-6  # the trace is served to six decimal places


def _kb_used(s) -> float:
    return s.kb_awake_mah + s.kb_asleep_mah + s.kb_keystroke_mah


def _mouse_used(s) -> float:
    return s.mouse_moving_mah + s.mouse_idle_mah + s.mouse_asleep_mah + s.mouse_boost_loss_mah


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


def test_the_default_trace_is_pinned():
    """Every number and id of the default trace, as a digest. Prose is left
    out so a copy edit does not move it; numbers are rounded to nine places
    so the digest does not depend on the last bit of a float."""
    rows = []
    for s in simulate():
        d = s.model_dump(by_alias=True)
        d.pop("description")
        d.pop("label")
        rows.append({k: round(v, 9) if isinstance(v, float) else v for k, v in d.items()})
    digest = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    assert digest == PINNED, digest


PINNED = "0b101be58ba774f8b0c10a0f38e210b050e1b5e8312a866d0726bc48aed823e0"


def test_the_story_is_the_specs_nine_steps():
    assert [s.phase for s in TRACE] == [
        "unbox", "pair", "workday", "evening", "weekend", "months", "months",
        "mouse-low", "keyboard-low",
    ]
    assert [round(s.month) for s in TRACE[5:7]] == [12, 24]


# --- the two ledgers ----------------------------------------------------------


def test_every_milliamp_hour_is_placed_on_every_step():
    for s in TRACE:
        assert _kb_used(s) + s.kb_remaining_mah == pytest.approx(s.kb_capacity_mah, abs=WIRE), s.step
        assert _mouse_used(s) + s.mouse_remaining_mah == pytest.approx(s.mouse_capacity_mah, abs=WIRE), s.step
        assert s.unaccounted_mah == 0.0, s.step


def test_the_capacities_are_the_packs():
    for s in TRACE:
        assert s.kb_capacity_mah == pytest.approx(cells.KEYBOARD_PACK.capacity_mah, abs=1e-9)
        assert s.mouse_capacity_mah == pytest.approx(cells.MOUSE_PACK.capacity_mah, abs=1e-9)
        # On the wire each total is exactly the sum of its bands, in page order.
        assert s.kb_capacity_mah == s.kb_awake_mah + s.kb_asleep_mah + s.kb_keystroke_mah + s.kb_remaining_mah
        assert s.mouse_capacity_mah == (s.mouse_moving_mah + s.mouse_idle_mah + s.mouse_asleep_mah
                                        + s.mouse_boost_loss_mah + s.mouse_remaining_mah)


def test_nothing_is_drawn_before_the_devices_are_switched_on():
    s = TRACE[0]
    assert _kb_used(s) == 0.0 and _mouse_used(s) == 0.0
    assert s.kb_remaining_pct == s.mouse_remaining_pct == 100.0
    assert (s.kb_mode, s.mouse_mode) == ("off", "off") and s.flow_regions == []


def test_each_ledger_only_grows_and_what_is_left_only_falls():
    for a, b in zip(TRACE, TRACE[1:]):
        for f in ("kb_awake_mah", "kb_asleep_mah", "kb_keystroke_mah", "mouse_moving_mah",
                  "mouse_idle_mah", "mouse_asleep_mah", "mouse_boost_loss_mah"):
            assert getattr(b, f) >= getattr(a, f) - WIRE, (b.step, f)
        assert b.kb_remaining_mah <= a.kb_remaining_mah and b.mouse_remaining_mah <= a.mouse_remaining_mah


def test_the_mouses_boost_loss_is_the_efficiency_applied_to_the_rest():
    for s in TRACE:
        ideal = s.mouse_moving_mah + s.mouse_idle_mah + s.mouse_asleep_mah
        assert s.mouse_boost_loss_mah == pytest.approx(ideal * (1 / load.BOOST_ETA - 1), abs=WIRE)


# --- the working day (the signature) ------------------------------------------


def test_eight_hours_awake_cost_the_keyboard_1_2_mah_and_10_000_keystrokes_a_thirtieth_of_one():
    s = BY_PHASE["workday"]
    assert s.day == pytest.approx(8 / 24, abs=1e-6)
    assert s.kb_awake_mah == pytest.approx(8 * 0.150)
    assert s.kb_keystroke_mah == pytest.approx(10_000 * 12e-6 / 3.6, abs=WIRE)
    assert s.kb_asleep_mah == 0.0
    assert s.kb_keystroke_share == pytest.approx(0.027, abs=0.0005)
    assert s.kb_awake_mah > 35 * s.kb_keystroke_mah


def test_the_mouse_draws_more_than_twice_the_keyboard_on_the_same_day():
    s = BY_PHASE["workday"]
    k = 3.0 / (1.5 * 0.85)
    assert _mouse_used(s) == pytest.approx(k * (0.5 * 1.8 + 7.5 * 0.05), abs=WIRE)
    assert _mouse_used(s) > 2 * _kb_used(s)
    # Half an hour of movement is most of it.
    assert s.mouse_moving_mah > 2 * s.mouse_idle_mah


def test_the_pairing_minute_is_the_first_of_the_eight_hours():
    pair, work = BY_PHASE["pair"], BY_PHASE["workday"]
    assert pair.elapsed_ms == 60_000
    assert _kb_used(pair) == pytest.approx(_kb_used(work) / 480, abs=WIRE)


def test_sixteen_hours_asleep_cost_a_fifteenth_of_the_eight_awake():
    work, evening = BY_PHASE["workday"], BY_PHASE["evening"]
    assert evening.day == 1.0
    assert evening.kb_asleep_mah == pytest.approx(16 * 0.005)
    assert evening.kb_awake_mah == work.kb_awake_mah
    assert evening.kb_keystroke_mah == work.kb_keystroke_mah
    assert _kb_used(work) / evening.kb_asleep_mah > 15
    assert _kb_used(evening) == pytest.approx(load.keyboard_day().total, abs=WIRE)
    assert _mouse_used(evening) == pytest.approx(load.mouse_day().total, abs=WIRE)


# --- the week and the months ---------------------------------------------------


def test_week_one_is_five_working_days_and_two_asleep():
    s = BY_PHASE["weekend"]
    assert s.day == 7.0
    assert _kb_used(s) == pytest.approx(5 * load.keyboard_day().total + 2 * 24 * 0.005, abs=WIRE)
    assert _mouse_used(s) == pytest.approx(
        5 * load.mouse_day().total + 2 * load.mouse_day(0.0, 0.0).total, abs=WIRE)
    assert s.kb_average_ua == pytest.approx(40.5, abs=0.05)
    assert s.mouse_average_ua == pytest.approx(98.2, abs=0.05)
    assert s.kb_keystroke_share == pytest.approx(load.keystroke_share(), abs=1e-6)


def test_the_weekly_averages_sit_either_side_of_what_36_months_allows():
    fig, s = figures(), BY_PHASE["weekend"]
    assert s.kb_average_ua < fig.kb_implied_ua
    assert s.mouse_average_ua > fig.mouse_implied_ua


def test_months_12_and_24_repeat_the_week():
    week = BY_PHASE["weekend"]
    for s in TRACE[5:7]:
        weeks = s.day / 7.0
        assert _kb_used(s) == pytest.approx(_kb_used(week) * weeks, rel=1e-6)
        assert _mouse_used(s) == pytest.approx(_mouse_used(week) * weeks, rel=1e-6)
        assert s.month == pytest.approx(s.day / 30.44, abs=1e-5)
    assert [round(s.kb_remaining_pct) for s in TRACE[5:7]] == [68, 35]
    assert [round(s.mouse_remaining_pct) for s in TRACE[5:7]] == [66, 31]


def test_months_left_plus_months_gone_is_the_life_at_the_default_week():
    for s in TRACE[4:]:
        assert s.month + s.kb_months_left == pytest.approx(KB_MONTHS, abs=1e-4), s.step
        if s.mouse_cell_number == 1:
            assert s.month + s.mouse_months_left == pytest.approx(MOUSE_MONTHS, abs=1e-4), s.step


# --- the two ends ---------------------------------------------------------------


def test_the_mouse_is_spent_at_34_8_months_with_the_keyboard_at_6_percent():
    s = BY_PHASE["mouse-low"]
    assert s.month == pytest.approx(34.8, abs=0.05) and s.month == pytest.approx(MOUSE_MONTHS, abs=1e-5)
    assert s.mouse_remaining_mah == 0.0 and s.mouse_mode == "spent"
    assert s.kb_remaining_pct == pytest.approx(6.3, abs=0.05)
    assert s.kb_months_left == pytest.approx(KB_MONTHS - MOUSE_MONTHS, abs=1e-4)
    assert s.month < load.CLAIM_MONTHS


def test_the_keyboard_is_spent_at_37_2_months_on_the_mouses_second_cell():
    s = BY_PHASE["keyboard-low"]
    assert s.month == pytest.approx(37.2, abs=0.05) and s.month == pytest.approx(KB_MONTHS, abs=1e-5)
    assert s.kb_remaining_mah == 0.0 and s.kb_mode == "spent"
    assert s.mouse_cell_number == 2 and s.mouse_mode == "awake"
    assert [t.mouse_cell_number for t in TRACE[:-1]] == [1] * 8
    assert s.month > load.CLAIM_MONTHS


def test_the_mouses_ledger_stops_with_its_first_cell():
    low, last = BY_PHASE["mouse-low"], BY_PHASE["keyboard-low"]
    for f in ("mouse_moving_mah", "mouse_idle_mah", "mouse_asleep_mah", "mouse_boost_loss_mah",
              "mouse_remaining_mah", "mouse_average_ua"):
        assert getattr(low, f) == getattr(last, f), f


def test_three_years_of_keystrokes_are_27_of_1100_mah():
    s = BY_PHASE["keyboard-low"]
    assert s.kb_keystroke_mah == pytest.approx(27, abs=0.5)
    assert s.kb_awake_mah == pytest.approx(970, abs=0.5)
    assert s.kb_asleep_mah == pytest.approx(103, abs=0.5)


def test_the_mouse_runs_out_first():
    assert MOUSE_MONTHS < KB_MONTHS
    assert BY_PHASE["mouse-low"].step < BY_PHASE["keyboard-low"].step


# --- what is lit ----------------------------------------------------------------


def test_awake_lights_the_whole_path_and_asleep_only_what_still_draws():
    assert set(BY_PHASE["workday"].flow_regions) == {*KB_PATH, *MOUSE_PATH}
    for phase in ("evening", "weekend"):
        s = BY_PHASE[phase]
        assert set(s.flow_regions) == set(s.active_regions) == {*KB_SLEEP_PATH, *MOUSE_SLEEP_PATH}
        assert (s.kb_mode, s.mouse_mode) == ("asleep", "asleep")
    assert "kb-keys" not in BY_PHASE["evening"].active_regions
    assert "mouse-sensor" not in BY_PHASE["evening"].active_regions


def test_a_spent_device_carries_no_flow():
    low, last = BY_PHASE["mouse-low"], BY_PHASE["keyboard-low"]
    assert set(low.flow_regions) == set(KB_PATH) and "mouse-cell" in low.active_regions
    assert set(last.flow_regions) == set(MOUSE_PATH) and "kb-cells" in last.active_regions
    for s in TRACE:
        assert set(s.flow_regions) <= set(s.active_regions), s.step


def test_both_computers_are_lit_only_when_the_pair_is_connected_to_both():
    assert [s.step for s in TRACE if "host-bt" in s.active_regions] == [1]
    assert all("host-rf" in s.active_regions for s in TRACE if s.kb_mode == "awake" or s.mouse_mode == "awake")


def test_the_longest_dwell_is_on_the_working_day():
    assert max(TRACE, key=lambda s: s.cycle_cost).phase == "workday"


# --- prose and figures -----------------------------------------------------------


def test_the_prose_quotes_the_runs_own_numbers():
    work, week, low, last = (BY_PHASE[p] for p in ("workday", "weekend", "mouse-low", "keyboard-low"))
    assert "1.20 mAh" in work.description and "0.033 mAh" in work.description
    assert "45,000 keystrokes" in work.description and "2.7%" in work.description
    assert "6.81 mAh" in week.description and "16.51 mAh" in week.description
    assert "27.7 months against 37.2" in week.description
    assert low.label == "Month 34.8: the mouse's AA is spent"
    assert "28 minutes" in low.description
    assert last.label == "Month 37.2: the keyboard's AAA pair is spent"
    assert "36.3 months" in last.description and "8.3 hours" in last.description


def test_estimates_are_called_estimates_on_every_step_that_states_a_current_or_capacity():
    for s in TRACE:
        assert "estimate" in s.description.lower(), s.step


def test_the_figures_block_is_the_models():
    fig = figures()
    assert fig.claim_months == 36.0 and (fig.kb_cells, fig.mouse_cells) == (2, 1)
    assert fig.kb_months == pytest.approx(load.keyboard_months())
    assert fig.mouse_months == pytest.approx(load.mouse_months())
    assert fig.keystroke_share_of_battery == pytest.approx(0.0245, abs=0.0005)
    assert fig.kb_implied_ua == pytest.approx(41.8, abs=0.05)
    assert fig.mouse_implied_ua == pytest.approx(95.1, abs=0.05)
    assert (fig.awake_h, fig.keystrokes, fig.move_h, fig.active_days) == (8.0, 10_000.0, 0.5, 5.0)
