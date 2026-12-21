"""Property-based tests (future_enhancements/38): the identities in
``test_engine.py`` hold on a few authored scenarios; here Hypothesis writes
the scenarios and the same identities are asserted on every tick of each.

The strategies come from the ``Scenario`` model's own bounds
(``twinkit.proptest``). Every configuration field of this model is bounded,
so nothing needs a stated domain; an event's ``value`` has no bounds, so
``ACTIONS`` gives each action the range of the field it sets.
``test_anything_the_model_accepts_runs`` drops that and draws whatever the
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
from app.engine import DOWNSTREAM_PORTS, class_value, simulate
from app.main import app
from app.models import DisplayConfig, Scenario, SimEvent
from twinkit.proptest import (
    assert_close,
    assert_http_rejects,
    assert_monotone,
    assert_no_negatives,
    assert_rejected,
    assert_replays_identically,
    assert_tick_clock,
    describe,
    invalid_payloads,
    like,
    property_settings,
    regression_params,
    scenarios,
)

# Nothing in this engine has a time constant: a state is a function of the
# dials at that tick. The run only needs to be long enough for several events
# and for the energy integral to accumulate.
MAX_TICKS = 300

# Every configuration field is bounded in the model; the downstream-port map
# (DCI-062) is a dict, so its strategy is stated here.
DOMAIN: dict = {
    "DisplayConfig.downstream_w": st.none() | st.dictionaries(
        st.sampled_from(["tb4", "usbc1", "usbc2", "usba-bc", "usba"]),
        st.floats(0, 100, allow_nan=False), max_size=5),
}

# What each event sets, and so what range its payload has.
ACTIONS = {
    "set-brightness": {"value": like(DisplayConfig, "brightness_pct").map(float)},
    "set-content": {"content": like(DisplayConfig, "content")},
    "set-dimming": {"value": st.sampled_from([0.0, 1.0])},
    "hub-plug": {"value": like(DisplayConfig, "hub_laptop_w").map(float)},
    "hub-unplug": {},
    "standby": {},
    "wake": {},
    "set-ambient": {"value": like(DisplayConfig, "ambient_lux").map(lambda v: float(v or 0))},
    "set-auto-brightness": {"value": st.sampled_from([0.0, 1.0])},
    "set-seat": {"value": st.floats(30, 200, allow_nan=False)},  # DCI-312
}

SCENARIOS = scenarios(
    Scenario, duration="duration_s", max_ticks=MAX_TICKS,
    event_model=SimEvent, at="at_s", actions=ACTIONS, overrides=DOMAIN,
)
ANYTHING = scenarios(
    Scenario, duration="duration_s", max_ticks=MAX_TICKS,
    event_model=SimEvent, at="at_s", wild=True, overrides=DOMAIN,
)
INVALID = invalid_payloads(Scenario, SCENARIOS)

# Every reported watt figure is rounded to 0.01 W on its own.
HALF = 0.005


def check_every_tick(scenario: Scenario) -> None:
    """Everything this engine promises, on every tick of one scenario."""
    trace, log, summary = assert_replays_identically(simulate, scenario)
    cfg = scenario.config
    mini = cfg.model == "miniled-32"
    psu_eff = C("psu_efficiency")
    hub_eff = C("hub_efficiency")
    full_bl = class_value(cfg.model, "backlight")
    max_bl = full_bl * max(1.0, class_value(cfg.model, "hdr"))
    hub_max = class_value(cfg.model, "hub")
    port_max = sum(C(k) for k in DOWNSTREAM_PORTS[cfg.model].values())

    assert_tick_clock(trace, clock="t", duration=scenario.duration_s)
    # Watts, fractions, zone counts and watt-hours: nothing here is signed.
    assert_no_negatives(trace, clock="t")
    assert_monotone(trace, ["cumulative_wh"], clock="t")

    wall_wh = 0.0
    for n, s in enumerate(trace, start=1):
        # THE identity: the four component powers sum to the DC total.
        ds = s.downstream_w or 0.0
        parts = s.electronics_w + s.backlight_w + s.hub_out_w + ds + s.hub_loss_w
        assert_close(parts, s.dc_power_w, 6 * HALF + 1e-9, "component powers vs DC total", at=s.t)
        # Heat is DC minus what leaves over the USB-C cable and the ports.
        assert_close(s.heat_w, s.dc_power_w - s.hub_out_w - ds, 4 * HALF + 1e-9,
                     "heat vs DC - hub delivery", at=s.t)
        # The hub's conversion loss is the delivery over efficiency, minus it.
        passed = s.hub_out_w + ds
        assert_close(s.hub_loss_w, passed / hub_eff - passed,
                     2 * HALF + 2 * HALF * (1 / hub_eff - 1) + 1e-9,
                     "hub loss vs delivery", at=s.t)
        assert s.hub_out_w <= hub_max, f"t={s.t}: hub delivers {s.hub_out_w} W"
        assert ds <= port_max + HALF, f"t={s.t}: ports deliver {ds} W"

        if s.on:
            # Wall power is DC over PSU efficiency, and conversion loses.
            assert_close(s.ac_power_w, s.dc_power_w / psu_eff, HALF + HALF / psu_eff + 1e-9,
                         "wall power vs DC / efficiency", at=s.t)
            assert s.ac_power_w > s.dc_power_w, f"t={s.t}: no conversion loss"
            assert s.electronics_w > 0, f"t={s.t}: the electronics floor is gone"
            assert s.backlight_w <= max_bl + HALF, f"t={s.t}: backlight {s.backlight_w} W"
            # TI-032: and never past the class's ceiling.
            ceiling = class_value(cfg.model, "ceiling")
            assert s.backlight_w <= ceiling + HALF, f"t={s.t}: {s.backlight_w} W > ceiling"
            assert (s.peak_nits is None) == (s.limited is None), f"t={s.t}"
            if s.limited:
                assert s.content == "hdr" and s.peak_nits < class_value(cfg.model, "nits")
            # The backlight is max watts x drive x lit fraction, so with the
            # field fully lit and SDR content it is exactly the slider.
            if s.content != "hdr" and s.lit_fraction == 1.0 and s.auto_brightness_pct is not None:
                # The sensor set the drive (DCI-132): exact, not truncated.
                assert_close(s.backlight_w, full_bl * s.auto_brightness_pct / 100,
                             HALF + full_bl * 0.005 / 100 + 1e-9,
                             "backlight vs sensor brightness", at=s.t)
            elif s.content != "hdr" and s.lit_fraction == 1.0:
                full = full_bl
                # brightness_pct is truncated to an int for display.
                assert full * s.brightness_pct / 100 - HALF <= s.backlight_w
                assert s.backlight_w < full * (s.brightness_pct + 1) / 100 + HALF
            if mini:
                assert C("zone_floor_fraction") <= s.lit_fraction <= 1.0
                assert s.zones_lit == round(C("mini_zones") * s.lit_fraction) or abs(
                    s.zones_lit - C("mini_zones") * s.lit_fraction
                ) <= 0.5 + C("mini_zones") * 5e-5, f"t={s.t}: zones {s.zones_lit}"
            else:
                # One strip: the whole field is driven and there are no zones.
                assert s.lit_fraction == 1.0 and s.zones_lit == 0, f"t={s.t}"
        else:
            # Standby: the wall draws the standby figure and nothing else runs.
            assert s.ac_power_w == class_value(cfg.model, "standby"), (
                f"t={s.t}: standby draws {s.ac_power_w}")
            assert s.dc_power_w == 0 and s.heat_w == 0, f"t={s.t}: a sleeping panel draws DC"
            assert s.backlight_w == 0 and s.electronics_w == 0, f"t={s.t}"
            assert s.hub_out_w == 0 and s.hub_loss_w == 0, f"t={s.t}"
            assert s.lit_fraction == 0 and s.zones_lit == 0, f"t={s.t}"

        assert 0 <= s.brightness_pct <= 100, f"t={s.t}: brightness {s.brightness_pct}%"

        # Energy ledger: cumulative Wh is the wall power integrated so far.
        wall_wh += s.ac_power_w / 3600.0
        assert_close(s.cumulative_wh, wall_wh, 5.1e-5 + n * HALF / 3600.0,
                     "cumulative Wh vs integrated wall power", at=s.t)

    # The summary is the trace, summarised.
    assert summary.peak_ac_w == max(s.ac_power_w for s in trace)
    on_states = [s for s in trace if s.on]
    assert summary.steady_ac_w == (on_states[-1] if on_states else trace[-1]).ac_power_w
    assert summary.standby_w == class_value(cfg.model, "standby")
    c = summary.carbon
    # Carbon closure: embodied + use == lifetime, and the shares sum to 100.
    assert_close(c.embodied_kg + c.use_kg, c.lifetime_kg, 0.11, "embodied + use vs lifetime")
    assert_close(c.embodied_pct + c.use_pct, 100.0, 0.11, "carbon shares vs 100")
    assert c.embodied_kg > 0 and c.use_kg >= 0 and c.annual_kwh >= 0
    if on_states:
        avg = sum(s.ac_power_w for s in on_states) / len(on_states)
        assert_close(c.avg_on_power_w, avg, 0.051, "average on power")
    else:
        assert c.avg_on_power_w == 0
    # Use-phase carbon is the annual energy times years times grid intensity.
    life = scenario.lifecycle
    assert_close(
        c.use_kg, c.annual_kwh * life.service_years * life.grid_kgco2_per_kwh,
        0.051 + 0.05 * life.service_years * life.grid_kgco2_per_kwh,
        "use carbon vs annual kWh x years x grid",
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


@property_settings()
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
