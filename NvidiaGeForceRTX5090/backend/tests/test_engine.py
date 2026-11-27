"""Full-trace invariants for the GeForce RTX 5090 power engine: assert over
the whole simulate() trace, no HTTP layer."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.anatomy import ANATOMY
from app.engine import (
    CARD_TGP_W,
    CONNECTOR_LIMIT_W,
    FITTED_SENSE,
    PIN_RATING_A,
    PINS_MONITORED_INDIVIDUALLY,
    POWER_PINS,
    RAIL_VOLTS,
    SENSE_STATES,
    SHARING_CASES,
    SLOT_LIMIT_W,
    above_limit,
    capped_card_watts,
    even_share_amps,
    pin_currents,
    pin_margin,
    sense_row,
    sense_table,
    sharing_table,
    simulate,
    split,
)
from app.models import PowerState
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "seated", "cabled", "power", "sense", "boot", "idle", "ramp", "full",
    "sustained", "done",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
KIND = {r.id: r.kind for r in ANATOMY.regions}
SENSE = SENSE_STATES[FITTED_SENSE]


def _at(phase: str) -> PowerState:
    return next(s for s in simulate() if s.phase == phase)


def _kinds(state) -> set[str]:
    return {KIND[r] for r in state.active_regions}


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle — and deterministic."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)
    assert_deterministic(sense_table)
    assert_deterministic(sharing_table)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- the hero counter -------------------------------------------------------

def test_nothing_is_drawn_above_the_sensed_limit_on_any_step():
    """The hero counter. On no step does the connector carry more than the
    limit in force — which is zero until the sense pins have been read."""
    for s in simulate():
        assert s.watts_drawn_above_sensed_limit == 0, f"step {s.step} ({s.phase})"
        assert s.connector_watts <= s.active_limit_watts, s.step


def test_the_counter_is_the_ledgers_subtraction():
    for s in simulate():
        assert s.watts_drawn_above_sensed_limit == above_limit(
            s.connector_watts, s.active_limit_watts
        )
        assert s.headroom_watts == s.active_limit_watts - s.connector_watts >= 0


def test_the_model_refuses_an_over_limit_state():
    """Zero is a constraint of the wire model as well as a test."""
    good = simulate()[0].model_dump()
    with pytest.raises(ValidationError):
        PowerState(**{**good, "watts_drawn_above_sensed_limit": 1})


def test_the_counter_is_computed_not_typed():
    """The same subtraction is positive when the same connector draw meets a
    smaller sense code, so the zero in the trace is a result."""
    full = _at("full")
    for sid in ("open-ground", "ground-open", "shorted", "open-open"):
        limit = SENSE_STATES[sid].sustained_w
        assert above_limit(full.connector_watts, limit) == full.connector_watts - limit > 0
    assert above_limit(full.connector_watts, SENSE.sustained_w) == 0


# --- the limit exists before the load ---------------------------------------

def test_the_limit_is_read_before_the_connector_carries_anything():
    """The one idea as an ordering: the sense pins are read on a step where
    connector current is zero, and no earlier step carries any."""
    trace = simulate()
    first_read = next(s for s in trace if s.sense_pins_read)
    assert first_read.phase == "sense"
    assert first_read.connector_watts == 0
    first_current = next(s for s in trace if s.connector_watts > 0)
    assert first_current.step > first_read.step
    for s in trace:
        if s.step < first_read.step:
            assert s.connector_watts == 0 and s.active_limit_watts == 0
            assert s.sensed_limit_watts == 0 and s.sense_code == "unread"


def test_once_read_the_sense_code_never_changes():
    read = [s for s in simulate() if s.sense_pins_read]
    assert {s.sense_code for s in read} == {SENSE.code}
    assert {s.sensed_limit_watts for s in read} == {SENSE.sustained_w} == {CONNECTOR_LIMIT_W}
    flags = [s.sense_pins_read for s in simulate()]
    assert flags == sorted(flags), "sense, once read, stays read"


def test_boot_runs_under_the_lower_power_up_limit():
    """Two figures per sense code: the initial one applies from the read
    until software configuration (the driver, in this twin), the sustained
    one after. The limit in force only ever rises."""
    assert _at("sense").active_limit_watts == SENSE.initial_w
    assert _at("boot").active_limit_watts == SENSE.initial_w < SENSE.sustained_w
    assert _at("boot").connector_watts <= SENSE.initial_w
    for phase in ("idle", "ramp", "full", "sustained", "done"):
        assert _at(phase).active_limit_watts == SENSE.sustained_w
    limits = [s.active_limit_watts for s in simulate()]
    assert limits == sorted(limits)


def test_the_slot_wakes_the_card_first():
    power = _at("power")
    assert power.slot_watts > 0 and power.connector_watts == 0
    assert not power.sense_pins_read


# --- the ledgers close ------------------------------------------------------

def test_card_power_is_slot_plus_connector_on_every_step():
    for s in simulate():
        assert s.card_watts == s.slot_watts + s.connector_watts, s.step


def test_the_same_watts_are_all_spent_on_every_step():
    """Power in equals power out, exactly: GPU + memory + regulator loss +
    rest is the card's power. All of it ends as heat."""
    for s in simulate():
        spent = s.gpu_watts + s.memory_watts + s.regulator_loss_watts + s.rest_watts
        assert spent == s.card_watts, s.step
        assert min(s.gpu_watts, s.memory_watts, s.regulator_loss_watts, s.rest_watts) >= 0


def test_no_feed_exceeds_its_specified_limit():
    for s in simulate():
        assert 0 <= s.slot_watts <= SLOT_LIMIT_W, s.step
        assert 0 <= s.connector_watts <= CONNECTOR_LIMIT_W, s.step
        assert s.card_watts <= CARD_TGP_W, s.step


def test_full_power_is_nvidias_figure_and_mostly_the_connector():
    full = _at("full")
    assert full.card_watts == CARD_TGP_W == 575
    assert (full.slot_watts, full.connector_watts) == split(CARD_TGP_W)
    assert full.connector_watts > 0.95 * full.card_watts
    assert full.headroom_watts == SENSE.sustained_w - full.connector_watts > 0


def test_one_connector_carries_the_card():
    """The slot could not run this card: at full power the connector alone
    carries more than seven times the slot's whole limit."""
    full = _at("full")
    assert full.card_watts > SLOT_LIMIT_W
    assert full.connector_watts > 7 * SLOT_LIMIT_W


def test_power_rises_from_idle_to_full():
    loads = [_at(p).card_watts for p in ("idle", "ramp", "full")]
    assert loads == sorted(loads) and len(set(loads)) == 3


def test_the_load_is_held_and_then_ends_at_idle_draw():
    full, held = _at("full"), _at("sustained")
    assert (held.slot_watts, held.connector_watts) == (full.slot_watts, full.connector_watts)
    assert held.elapsed_seconds - full.elapsed_seconds >= 3600
    assert _at("done").card_watts == _at("idle").card_watts


def test_headroom_is_smallest_at_full_power_and_while_it_is_held():
    trace = [s for s in simulate() if s.sense_pins_read]
    low = min(s.headroom_watts for s in trace)
    assert [s.phase for s in trace if s.headroom_watts == low] == ["full", "sustained"]


# --- the pins: the honest half ----------------------------------------------

def test_pin_arithmetic_on_every_step():
    for s in simulate():
        assert s.connector_amps == round(s.connector_watts / RAIL_VOLTS, 2)
        assert s.even_share_pin_amps == even_share_amps(s.connector_watts)
        assert s.pin_margin == pin_margin(s.connector_watts)
        assert s.pin_rating_amps == PIN_RATING_A


def test_an_even_share_is_inside_the_pin_rating_with_little_to_spare():
    """Even sharing keeps every pin under its rating on every step, and at
    full power the margin is thin: between 1.1 and 1.3."""
    for s in simulate():
        assert s.even_share_pin_amps < PIN_RATING_A, s.step
    full = _at("full")
    assert 1.1 < full.pin_margin < 1.3
    assert PIN_RATING_A == 9.2  # Intel ATX 3.1 design guide, 5.2.2.4.3
    assert full.pin_margin == 1.18
    assert pin_margin(CONNECTOR_LIMIT_W) == 1.1


def test_no_pin_is_measured_individually_on_any_step():
    """A limitation carried as a counter: zero of six."""
    assert {s.pins_monitored_individually for s in simulate()} == {0}
    assert PINS_MONITORED_INDIVIDUALLY < POWER_PINS


def test_the_current_divider_conserves_the_total():
    for _, _, _, ohms in SHARING_CASES:
        for watts in (22, 318, 563, 600):
            amps = pin_currents(watts, ohms)
            assert len(amps) == POWER_PINS
            assert abs(sum(amps) - watts / RAIL_VOLTS) <= 0.03


def test_equal_contacts_share_equally():
    amps = pin_currents(563, (4.0,) * POWER_PINS)
    assert len(set(amps)) == 1 and amps[0] == even_share_amps(563)


def test_an_uneven_share_overloads_pins_while_the_counter_stays_zero():
    """Both halves. With uneven contacts the total, the limit and therefore
    the hero counter are exactly what they are in the even case — and two
    pins are far over their rating. And the card cannot tell the rows apart."""
    even, uneven = sharing_table()
    assert (even.id, uneven.id) == ("even", "uneven")
    assert even.connector_watts == uneven.connector_watts == _at("full").connector_watts
    assert even.above_sensed_limit_watts == uneven.above_sensed_limit_watts == 0
    assert even.pins_over_rating == 0 and even.max_pin_amps < PIN_RATING_A
    assert uneven.pins_over_rating == 2
    assert uneven.max_pin_amps > 2 * PIN_RATING_A
    assert min(uneven.pin_amps) < 2.5
    assert not even.visible_to_the_card and not uneven.visible_to_the_card


# --- the sense table --------------------------------------------------------

def test_the_sense_table_is_the_specifications():
    got = {r.id: (r.initial_limit_watts, r.sustained_limit_watts) for r in sense_table()}
    assert got == {
        "ground-ground": (375, 600),
        "open-ground": (225, 450),
        "ground-open": (150, 300),
        "shorted": (100, 150),
        "open-open": (0, 0),
    }
    for r in sense_table():
        assert r.initial_limit_watts <= r.sustained_limit_watts


def test_an_obedient_card_is_never_above_any_code_and_an_ignoring_one_is():
    for r in sense_table():
        assert r.card_watts == capped_card_watts(r.sustained_limit_watts)
        assert r.card_watts == r.slot_watts + r.connector_watts
        assert r.above_limit_watts == 0
        assert r.ignored_connector_watts == _at("full").connector_watts
        assert r.ignored_above_limit_watts == max(
            0, r.ignored_connector_watts - r.sustained_limit_watts
        )
        assert r.full_power == (r.card_watts == CARD_TGP_W)
        assert r.powers_on == (r.sustained_limit_watts > 0)
        assert r.basis.strip()
    by_id = {r.id: r for r in sense_table()}
    assert by_id["open-ground"].ignored_above_limit_watts == 113
    assert not by_id["open-open"].powers_on and by_id["open-open"].card_watts == 0


def test_only_the_600_watt_code_gives_full_power_and_it_is_the_fitted_one():
    rows = sense_table()
    assert [r.id for r in rows if r.full_power] == [FITTED_SENSE]
    assert [r.id for r in rows if r.fitted] == [FITTED_SENSE]
    fitted = sense_row(FITTED_SENSE)
    assert fitted.connector_watts == _at("full").connector_watts
    assert fitted.ignored_above_limit_watts == 0


def test_a_larger_code_never_permits_less():
    rows = sorted(sense_table(), key=lambda r: r.sustained_limit_watts)
    cards = [r.card_watts for r in rows]
    assert cards == sorted(cards)


# --- the long stage ---------------------------------------------------------

def test_the_sustained_load_is_the_unique_longest_stage():
    """The limit is read in an instant; the load is held for hours across
    six unobserved contacts. That is the stage the playback dwells on."""
    trace = simulate()
    costs = [s.cycle_cost for s in trace]
    top = max(costs)
    assert costs.count(top) == 1
    assert trace[costs.index(top)].phase == "sustained"
    spans = [b.elapsed_seconds - a.elapsed_seconds for a, b in zip(trace, trace[1:])]
    assert max(spans) == spans[costs.index(top) - 1]


# --- what is lit ------------------------------------------------------------

def test_nothing_is_lit_or_drawn_before_the_cable():
    seated = _at("seated")
    assert seated.active_regions == [] and seated.card_watts == 0


def test_the_power_pins_and_the_plane_light_exactly_when_the_connector_carries():
    for s in simulate():
        carrying = s.connector_watts > 0
        lit = {r for r in s.active_regions if KIND[r] == "powerpin"}
        assert (len(lit) == POWER_PINS) == carrying, s.step
        assert len(lit) in (0, POWER_PINS), "the six pins light together"
        assert ("merge" in _kinds(s)) == carrying, s.step


def test_the_sense_pins_are_lit_from_the_cable_on():
    for s in simulate():
        assert ("sense" in _kinds(s)) == (s.phase in ("cabled",) or s.sense_pins_read), s.step


def test_the_slot_and_supply_are_lit_whenever_the_card_draws():
    for s in simulate():
        if s.card_watts > 0:
            assert {"supply", "board", "slot", "controller"} <= _kinds(s), s.step


def test_the_cooler_runs_under_load():
    for s in simulate():
        assert ("cooling" in _kinds(s)) == (s.card_watts > 100), s.step
