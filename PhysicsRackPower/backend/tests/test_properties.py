"""Property-based tests (future_enhancements/38): the identities in
``test_engine.py`` hold on a few authored scenarios; here Hypothesis writes
the scenarios and the same identities are asserted on every tick of each.

The strategies come from the ``Scenario`` model's own bounds
(``twinkit.proptest``). The model leaves the breaker and UPS sizes without
bounds and checks them as validation rules instead, so their domains are
stated in ``DOMAIN`` below; and an event's payload has no bounds at all, so
``ACTIONS`` gives each action the range of the thing it sets.
``test_anything_the_model_accepts_runs`` drops both and draws whatever the
model lets through.

Reproducible by construction: the profile is derandomised and keeps no
example database. A failure worth keeping goes in ``tests/regressions/``.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from hypothesis import given
from hypothesis import strategies as st

from app.constants import value as C
from app.engine import RUNTIME_CAP_MIN, battery_capacity_fraction, simulate
from app.main import app
from app.models import (
    BREAKER_AMP_TIERS,
    FEED_AMP_TIERS,
    LOAD_SLOTS,
    UPS_WH_TIERS,
    RackLoad,
    Scenario,
    SimEvent,
)
from twinkit.proptest import (
    assert_close,
    assert_http_rejects,
    assert_no_negatives,
    assert_rejected,
    assert_replays_identically,
    assert_tick_clock,
    describe,
    invalid_payloads,
    known_failures,
    like,
    property_settings,
    regression_params,
    scenarios,
)

# Long enough for a faded pack to run flat and for an I2t trip to build;
# short enough that 200 scenarios, each run twice, take seconds.
MAX_TICKS = 600

# Fields the model leaves unbounded and validates as rules instead.
DOMAIN = {
    "RackConfig.breaker_amps": st.sampled_from(BREAKER_AMP_TIERS),
    "RackConfig.ups_nameplate_wh": st.sampled_from(UPS_WH_TIERS),
    # A free-text name; it only appears in log lines.
    "RackLoad.label": st.sampled_from(["Server", "Storage node", "Switch"]),
    # The Wh ledger and the wall/battery identities below are the linear
    # battery's; the kinetic battery and the generator have their own property
    # tests in test_battery.py. Harmonics and the thermal breaker are drawn.
    "RackConfig.battery_model": st.just("linear"),
    "RackConfig.generator": st.none(),
    # DCI-389: the feed breaker's rating is validated as a rule, like the
    # phase breakers'.
    "FeedBreaker.amps": st.sampled_from(FEED_AMP_TIERS),
}

SLOT = st.integers(0, LOAD_SLOTS - 1)

# What each event sets, and so what range its payload has.
ACTIONS = {
    "utility-fail": {},
    "utility-restore": {},
    "move-load": {"index": SLOT, "phase": like(RackLoad, "phase")},
    "set-load": {"index": SLOT, "value": like(RackLoad, "power_w")},
    "self-test": {},
    "fail-feed": {"feed": like(SimEvent, "feed")},
    "restore-feed": {"feed": like(SimEvent, "feed")},
    "short": {"index": SLOT},
}

SCENARIOS = scenarios(
    Scenario, duration="duration_s", max_ticks=MAX_TICKS,
    event_model=SimEvent, at="at_s", actions=ACTIONS, overrides=DOMAIN,
)
ANYTHING = scenarios(
    Scenario, duration="duration_s", max_ticks=MAX_TICKS,
    event_model=SimEvent, at="at_s", overrides=DOMAIN, wild=True,
)
INVALID = invalid_payloads(Scenario, SCENARIOS)

# Every reported watt is rounded to 0.1 W on its own, so a sum of n rounded
# terms against a rounded total may be off by (n + 1) x 0.05 W.
HALF = 0.05
WH = 0.05  # battery_wh_remaining is rounded to 0.1 Wh


def check_every_tick(scenario: Scenario) -> None:
    """Everything this engine promises, on every tick of one scenario."""
    trace, log, summary = assert_replays_identically(simulate, scenario)
    cfg = scenario.config

    assert_tick_clock(trace, clock="t", duration=scenario.duration_s)
    # Nothing here is signed: watts, amps, watt-hours and minutes only, and
    # the inverter loss is input minus output of a converter below 100%.
    assert_no_negatives(trace, clock="t")

    volts_pf = C("phase_voltage_v") * C("power_factor")
    inv = C("inverter_efficiency")
    passthrough = C("ups_pass_efficiency")
    fraction = battery_capacity_fraction(cfg, scenario.environment.room_temp_c)
    assert C("battery_capacity_floor") <= fraction <= 1.0
    effective_wh = cfg.ups_nameplate_wh * fraction
    self_test_ticks = {e.at_s for e in scenario.events if e.action == "self-test"}

    prev = None
    for s in trace:
        phase_w = {"A": s.phase_a_w, "B": s.phase_b_w, "C": s.phase_c_w}
        phase_a = {"A": s.phase_a_amps, "B": s.phase_b_amps, "C": s.phase_c_amps}
        phase_pct = {"A": s.phase_a_pct, "B": s.phase_b_pct, "C": s.phase_c_pct}

        # TI-046: with two PDUs, the UPS carries PDU A only.
        if cfg.second_feed:
            ups_w, bypass_w = s.feeds["A"].input_w, s.feeds["B"].input_w
            assert_close(ups_w + bypass_w, s.pdu_input_w, 3 * HALF + 1e-6,
                         "PDU A + PDU B vs input", at=s.t)
        else:
            assert s.feeds is None
            ups_w, bypass_w = s.pdu_input_w, 0.0

        # Power conservation: outlets -> phases -> PDU input.
        outlets = sum(s.region_watts[f"load-{i + 1}"] for i in range(LOAD_SLOTS))
        assert_close(outlets, s.pdu_input_w, (LOAD_SLOTS + 1) * HALF + 1e-6,
                     "outlet watts vs PDU input", at=s.t)
        assert_close(sum(phase_w.values()), s.pdu_input_w, 4 * HALF + 1e-6,
                     "phase watts vs PDU input", at=s.t)
        for p in "ABC":
            assert_close(s.region_watts[f"pdu-{p.lower()}"], phase_w[p], 1e-9,
                         f"map watts vs phase {p}", at=s.t)
            # Amps and percent of rating are the watts, restated.
            amps = phase_w[p] / volts_pf
            assert_close(phase_a[p], amps, 0.005 + HALF / volts_pf + 1e-9,
                         f"phase {p} amps vs W / (V pf)", at=s.t)
            if not cfg.second_feed:
                assert_close(
                    phase_pct[p], 100.0 * amps / cfg.breaker_amps,
                    HALF + 100.0 * HALF / volts_pf / cfg.breaker_amps + 1e-9,
                    f"phase {p} % of rating", at=s.t,
                )
            else:
                for f in "AB":
                    if p in s.feeds[f].tripped_phases:
                        assert s.feeds[f].phase_w[p] == 0, f"t={s.t}: PDU {f} {p}"
                assert phase_pct[p] == max(s.feeds[f].phase_pct[p] for f in "AB")
            if p in s.tripped_phases and not cfg.second_feed:
                # Nothing flows through an open breaker.
                assert phase_w[p] == 0, f"t={s.t}: {phase_w[p]} W through tripped phase {p}"
            else:
                # A closed breaker is below the instantaneous-trip current.
                assert phase_pct[p] < 100.0 * C("breaker_magnetic_multiple") + HALF, (
                    f"t={s.t}: phase {p} at {phase_pct[p]}% with its breaker closed"
                )
        if prev is not None:
            # Nothing resets a breaker.
            assert set(prev.tripped_phases) <= set(s.tripped_phases), (
                f"t={s.t}: a tripped breaker closed itself"
            )

        # The UPS: wall draw on utility, battery draw off it.
        if s.utility_on:
            assert s.battery_output_w == 0 and not s.on_battery, (
                f"t={s.t}: battery discharging with utility present"
            )
            assert_close(
                s.ac_input_w, ups_w / passthrough + bypass_w + s.charge_draw_w,
                HALF + HALF / passthrough + 2 * HALF + 1e-6,
                "wall draw vs PDU / pass-through + charger", at=s.t,
            )
            assert_close(
                s.inverter_loss_w, s.ac_input_w - s.charge_draw_w - s.pdu_input_w,
                4 * HALF + 1e-6, "pass-through loss", at=s.t,
            )
            assert s.charge_draw_w in (0.0, C("charge_power_w")), (
                f"t={s.t}: charger draws {s.charge_draw_w} W"
            )
        else:
            assert s.ac_input_w == 0 and s.charge_draw_w == 0, (
                f"t={s.t}: drawing from a dead utility"
            )
            assert_close(
                s.battery_output_w * inv, s.pdu_input_w, HALF * inv + HALF + 1e-6,
                "battery output x inverter efficiency vs PDU input", at=s.t,
            )
            assert_close(
                s.inverter_loss_w, s.battery_output_w - s.pdu_input_w,
                3 * HALF + 1e-6, "inverter loss", at=s.t,
            )
            assert bypass_w == 0, f"t={s.t}: PDU B live without the utility"
            assert s.on_battery == (s.rack_powered and s.pdu_input_w > 0) or (
                s.pdu_input_w <= HALF
            ), f"t={s.t}: on_battery flag disagrees with the load"
        assert_close(s.region_watts["battery"], s.battery_output_w, 1e-9,
                     "map battery watts", at=s.t)
        if not s.rack_powered:
            assert s.pdu_input_w == 0 and s.battery_output_w == 0, (
                f"t={s.t}: a dark rack carries load"
            )

        # The battery's energy ledger.
        assert s.battery_wh_remaining <= effective_wh + WH + 1e-9, (
            f"t={s.t}: {s.battery_wh_remaining} Wh in a {effective_wh} Wh pack"
        )
        assert 0 <= s.charge_pct <= 100, f"t={s.t}: charge {s.charge_pct}%"
        assert_close(
            s.charge_pct, 100.0 * s.battery_wh_remaining / effective_wh,
            HALF + 100.0 * WH / effective_wh + 1e-6,
            "charge % vs Wh remaining / true capacity", at=s.t,
        )
        if prev is not None:
            delta = s.battery_wh_remaining - prev.battery_wh_remaining
            tested = s.t in self_test_ticks  # a self-test costs a sliver
            if s.utility_on:
                gain = s.charge_draw_w * C("charge_efficiency") / 3600.0
                assert delta <= gain + 2 * WH + 1e-9, (
                    f"t={s.t}: battery gained {delta} Wh from a {s.charge_draw_w} W charger"
                )
                if not tested:
                    assert delta >= -2 * WH - 1e-9, (
                        f"t={s.t}: battery lost {-delta} Wh on utility"
                    )
                    if s.charge_draw_w and s.battery_wh_remaining < effective_wh - WH:
                        assert_close(delta, gain, 2 * WH + 1e-9,
                                     "charge gained vs charger x efficiency", at=s.t)
            elif s.rack_powered:
                spent = s.battery_output_w / 3600.0
                if tested:
                    assert -delta >= spent - 2 * WH - HALF / 3600.0 - 1e-9
                else:
                    assert_close(-delta, spent, 2 * WH + HALF / 3600.0 + 1e-9,
                                 "Wh drawn vs battery output x 1 s", at=s.t)
            else:
                assert delta <= 2 * WH + 1e-9, f"t={s.t}: a dark rack's battery gained charge"

        # The runtime gap: belief is nameplate until a self-test, truth is faded.
        if ups_w >= 1.0 and s.actual_runtime_min < RUNTIME_CAP_MIN:
            actual = s.battery_wh_remaining * inv / ups_w * 60.0
            assert_close(
                s.actual_runtime_min, actual,
                HALF + 60.0 * inv * WH / ups_w
                + actual * HALF / ups_w + 1e-6,
                "actual runtime vs Wh x efficiency / load", at=s.t,
            )
            if s.predicted_runtime_min < RUNTIME_CAP_MIN:
                believed = 1.0 if s.self_tested else fraction
                assert_close(
                    s.predicted_runtime_min * believed, s.actual_runtime_min,
                    2 * HALF + 1e-6, "predicted x capacity fraction vs actual", at=s.t,
                )
        assert s.predicted_runtime_min >= s.actual_runtime_min - 2 * HALF, (
            f"t={s.t}: the panel predicts less than the battery can do"
        )
        if prev is not None:
            assert s.self_tested or not prev.self_tested, f"t={s.t}: self-test forgotten"

        # Imbalance is the worst deviation from the phase average.
        avg = s.pdu_input_w / 3.0
        if avg >= 10.0:
            imbalance = 100.0 * max(abs(w - avg) for w in phase_w.values()) / avg
            assert_close(
                s.imbalance_pct, imbalance,
                HALF + (100.0 * 0.07 + imbalance * 0.02) / avg + 1e-6,
                "imbalance vs max deviation / average", at=s.t,
            )
        prev = s

    # The summary is the trace, summarised.
    assert_close(summary.peak_input_w, max(s.pdu_input_w for s in trace), 1e-9, "peak input")
    assert_close(summary.worst_imbalance_pct, max(s.imbalance_pct for s in trace),
                 1e-9, "worst imbalance")
    assert_close(summary.battery_capacity_fraction, fraction, 0.0005 + 1e-9, "capacity fraction")
    assert summary.tripped_phases == trace[-1].tripped_phases
    assert summary.rack_went_dark == (not trace[-1].rack_powered)
    exhausted = sum(1 for e in log if e.message.startswith("Battery exhausted"))
    on_battery = sum(1 for s in trace if s.on_battery)
    survived_s = summary.actual_runtime_min_survived * 60.0
    assert on_battery - 3.001 <= survived_s <= on_battery + exhausted + 3.001, (
        f"survived {survived_s} s on battery; the trace shows {on_battery} "
        f"ticks and {exhausted} exhaustions"
    )
    assert all(0 <= e.t <= scenario.duration_s for e in log)


@property_settings()
@given(SCENARIOS)
def test_identities_hold_on_every_tick_of_every_generated_scenario(scenario):
    describe(scenario)
    check_every_tick(scenario)


@property_settings()
@given(INVALID)
def test_an_invalid_scenario_is_a_validation_error(case):
    payload, label = case
    assert_rejected(Scenario, payload, label)


CLIENT = TestClient(app)


@property_settings(25)
@given(INVALID)
def test_the_http_edge_answers_an_invalid_scenario_with_422(case):
    payload, label = case
    assert_http_rejects(CLIENT, "/api/simulate", payload, label)


@pytest.mark.xfail(
    strict=True,
    raises=ZeroDivisionError,
    reason=(
        "finding 2026-12-05: RackConfig.breaker_amps is unbounded in the "
        "model, and 0 A divides by a zero breaker rating in the engine "
        "(engine.py, the per-phase percent of rating). Saved as "
        "regressions/breaker-amps-zero.json. The engine is not this test's "
        "to change; remove the mark when the model bounds the field."
    ),
)
@property_settings()
@known_failures(__file__, "accepted-runs", Scenario)
@given(ANYTHING)
def test_anything_the_model_accepts_runs(scenario):
    """Whatever passes validation must not crash the engine: the HTTP edge
    hands the engine every scenario the model accepts."""
    describe(scenario)
    simulate(scenario)


@pytest.mark.parametrize("payload", regression_params(__file__, "every-tick"))
def test_saved_every_tick_regressions(payload):
    check_every_tick(Scenario.model_validate(payload))


@pytest.mark.parametrize("payload", regression_params(__file__, "accepted-runs"))
def test_saved_accepted_runs_regressions(payload):
    simulate(Scenario.model_validate(payload))
