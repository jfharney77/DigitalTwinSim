"""Property-based tests (future_enhancements/38): the identities in
``test_engine.py`` hold on a few authored scenarios; here Hypothesis writes
the scenarios and the same identities are asserted on every tick of each.

The strategies come from the ``Scenario`` model's own bounds
(``twinkit.proptest``). The model leaves five configuration fields without
bounds and checks them as validation rules instead, so their domains are
stated in ``DOMAIN`` below; and an event's ``value`` has no bounds at all, so
``ACTIONS`` gives each action the range of the field it sets.
``test_anything_the_model_accepts_runs`` drops both and draws whatever the
model lets through.

Reproducible by construction: the profile is derandomised and keeps no
example database. A failure worth keeping goes in ``tests/regressions/``.
"""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient
from hypothesis import Phase, given, settings
from hypothesis import strategies as st

from app.constants import POSTURE_RULES, value as C
from app.engine import CPU_FLOOR_W, simulate, sink_available_w, thermal_budget_w
from app.main import app
from app.models import (
    BATTERY_WH,
    CHARGER_W,
    DESKTOP_CPU_PL1,
    DESKTOP_GPU_TGP,
    DESKTOP_PSU_W,
    LAPTOP_CPU_PL1,
    LAPTOP_GPU_TGP,
    Environment,
    Scenario,
    SimEvent,
    Workload,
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
    model_strategy,
    property_settings,
    regression_params,
    scenarios,
)

# Long enough to see the PL2 window close, the skin governor engage and a
# PSU trip; short enough that 200 scenarios, each run twice, take seconds.
MAX_TICKS = 400

# Fields the model leaves unbounded and validates as rules instead. The
# rules tie a tier to the form factor; the engine does not, so each field
# draws from both form factors' tiers and a laptop can get a desktop part.
DOMAIN = {
    "DeviceConfig.cpu_pl1_w": st.sampled_from(sorted(set(LAPTOP_CPU_PL1 + DESKTOP_CPU_PL1))),
    "DeviceConfig.gpu_tgp_w": st.sampled_from(sorted(set(LAPTOP_GPU_TGP + DESKTOP_GPU_TGP))),
    "DeviceConfig.battery_wh": st.sampled_from(BATTERY_WH),
    "DeviceConfig.charger_w": st.sampled_from(CHARGER_W),
    "DeviceConfig.psu_capacity_w": st.sampled_from(DESKTOP_PSU_W + [160, 240]),
    # DCI-162: unset on every earlier machine, so draw unset as often as not.
    "DeviceConfig.cpu_pl2_w": st.sampled_from([None, None, 121, 95]),
    "DeviceConfig.panel_w": st.sampled_from([0, 0, 15]),
}

# What each event sets, and so what range its payload has.
ACTIONS = {
    "set-workload": {"workload": model_strategy(Workload)},
    "unplug": {},
    "plug-in": {},
    "set-ambient": {"value": like(Environment, "ambient_c")},
    "set-on-lap": {"value": st.sampled_from([0.0, 1.0])},
    "set-mode": {"mode": like(Environment, "perf_mode")},
    "set-charger": {"value": st.sampled_from(CHARGER_W).map(float)},
    "clean-filter": {},
    "set-posture": {"posture": st.sampled_from(sorted(POSTURE_RULES))},
}

SCENARIOS = scenarios(
    Scenario, duration="duration_s", max_ticks=MAX_TICKS,
    event_model=SimEvent, at="at_s", actions=ACTIONS, overrides=DOMAIN,
)
ANYTHING = scenarios(
    Scenario, duration="duration_s", max_ticks=MAX_TICKS,
    event_model=SimEvent, at="at_s", wild=True,
)
INVALID = invalid_payloads(Scenario, SCENARIOS)


def _dying(scenario: Scenario) -> Scenario:
    """The same scenario as a laptop that starts unplugged at 1% charge: it
    powers off on its first tick, which is the tick the balance below is
    about."""
    return scenario.model_copy(update={
        "config": scenario.config.model_copy(update={"form_factor": "laptop"}),
        "environment": scenario.environment.model_copy(
            update={"plugged_in": False, "start_charge_pct": 1}
        ),
    })


DYING = SCENARIOS.map(_dying)

# Five component powers are each rounded to 0.1 W independently of the total.
ROUND_TOL = 0.3
RATE = {"cpu": "tokps_cpu", "gpu": "tokps_gpu", "npu": "tokps_npu"}


# For a property that is a known, saved finding: enough draws to fail, and no
# shrinking, because the shrunk example is already in tests/regressions/.
KNOWN_FINDING = settings(
    property_settings(25), phases=[Phase.explicit, Phase.generate],
)


def _parts(s) -> float:
    return (s.cpu_power_w + s.gpu_power_w + s.npu_power_w + s.base_power_w
            + s.fan_power_w + (s.panel_power_w or 0.0))


def check_every_tick(scenario: Scenario) -> None:
    """Everything this engine promises, on every tick of one scenario."""
    trace, log, summary = assert_replays_identically(simulate, scenario)
    cfg = scenario.config
    laptop = cfg.form_factor == "laptop"
    tgp = float(cfg.gpu_tgp_w)
    pl2 = cfg.cpu_pl2_w if cfg.cpu_pl2_w is not None else cfg.cpu_pl1_w * C("pl2_multiplier")
    npu_max = C("npu_max_w") if cfg.npu else 0.0
    capacity_wh = cfg.battery_wh * cfg.battery_health_pct / 100.0
    eta = C("discharge_efficiency")

    assert_tick_clock(trace, clock="t", duration=scenario.duration_s)
    # Nothing here is a signed quantity: ambient air is 10 °C at the coldest
    # and every temperature starts there and is heated.
    assert_no_negatives(trace, clock="t")

    # Replay the dials the checks need and the trace does not carry.
    events = sorted(scenario.events, key=lambda e: e.at_s)
    ei = 0
    env = scenario.environment.model_copy()
    plugged = env.plugged_in
    posture_run = env.posture is not None or any(e.action == "set-posture" for e in events)
    if posture_run and env.posture is None:
        env.posture = "lap" if env.on_lap else "desk"
    if env.posture is not None:
        env.on_lap = env.posture == "lap"
    charger_w = float(cfg.charger_w)
    has_sink = cfg.sink_min_w is not None or cfg.sink_max_w is not None
    was_on = True
    prev_pct = float(env.start_charge_pct) if laptop else 100.0
    for s in trace:
        while ei < len(events) and events[ei].at_s <= s.t:
            ev = events[ei]
            ei += 1
            if ev.action == "unplug":
                plugged = False
            elif ev.action == "plug-in":
                plugged = True
            elif ev.action == "set-on-lap" and ev.value is not None:
                env.on_lap = ev.value >= 1
                if posture_run:
                    env.posture = "lap" if env.on_lap else "desk"
            elif ev.action == "set-posture" and ev.posture is not None:
                env.posture = ev.posture
                env.on_lap = ev.posture == "lap"
            elif ev.action == "set-charger" and ev.value is not None:
                charger_w = ev.value
            elif ev.action == "set-mode" and ev.mode is not None:
                env.perf_mode = ev.mode
            elif ev.action == "clean-filter":
                env.dust_pct = 0

        # Airflow (TI-031): fan speed times (1 - dust), and never more.
        if scenario.environment.dust_pct > 0:
            assert_close(s.airflow_pct, s.fan_rpm_pct * (1 - env.dust_pct / 100), 0.1,
                         "airflow vs speed × (1 − dust)", at=s.t)
        else:
            assert s.airflow_pct is None

        if not was_on:
            # A machine that was dark at the end of the last tick draws nothing.
            assert not s.powered_on, f"t={s.t}: power came back with no event that restores it"
            assert s.system_power_w == 0 and s.ac_input_w == 0, f"t={s.t}: a dark machine draws power"
            assert _parts(s) == 0 and s.charge_w == 0 and s.battery_discharge_w == 0, f"t={s.t}: dark but busy"
            assert s.fps_proxy == 0 and s.tokens_per_s == 0 and s.fan_rpm_pct == 0, f"t={s.t}: dark but working"
            assert s.battery_pct == prev_pct, f"t={s.t}: a dark machine's battery moved"
            assert s.pl_state == "idle"
            continue

        if s.powered_on:
            # The component powers sum to the system total. (The tick on
            # which the machine powers off is checked on its own below.)
            assert_close(_parts(s), s.system_power_w, ROUND_TOL, "component powers vs system total", at=s.t)

        # THE identity: adapter DC + battery discharge = system + charge, in
        # every regime: plugged, unplugged and the undersized-charger hybrid.
        assert 0 < s.psu_efficiency <= 1, f"t={s.t}: efficiency {s.psu_efficiency}"
        adapter_dc = s.ac_input_w * s.psu_efficiency
        assert_close(
            adapter_dc + s.battery_discharge_w, s.system_power_w + s.charge_w,
            0.2 + 0.05 + s.ac_input_w * 5.1e-5,
            "adapter DC + battery vs system + charge", at=s.t,
        )
        assert s.ac_input_w >= adapter_dc, f"t={s.t}: conversion gained energy"
        assert not (s.charge_w > 0 and s.battery_discharge_w > 0), f"t={s.t}: charging and discharging at once"
        if laptop:
            if not plugged:
                assert s.ac_input_w == 0 and s.charge_w == 0, f"t={s.t}: wall power while unplugged"
                assert_close(s.battery_discharge_w, s.system_power_w, 0.11, "battery carries the system", at=s.t)
            # Battery ledger: the charge moves by exactly what went in or
            # out, the latter over the discharge efficiency. Skipped only at
            # the two clamps (a full pack, an empty one).
            assert 0 <= s.battery_pct <= 100, f"t={s.t}: battery {s.battery_pct}%"
            if 0 < s.battery_pct < 100:
                step = 100.0 / capacity_wh / 3600.0
                assert_close(
                    s.battery_pct - prev_pct,
                    step * (s.charge_w - s.battery_discharge_w / eta),
                    0.0101 + step * 0.05 * (1 + 1 / eta),
                    "battery % step vs charge − discharge / η", at=s.t,
                )
        else:
            assert s.battery_pct == 100 and s.battery_discharge_w == 0 and s.charge_w == 0, (
                f"t={s.t}: a desktop with a battery"
            )
            if s.system_power_w > 0:
                assert s.ac_input_w > s.system_power_w, f"t={s.t}: no conversion loss"
        prev_pct = s.battery_pct

        # Each part stays under its own limit, and all three under the
        # chassis's shared thermal budget. The allocator never starves the
        # CPU below its floor, so the budget can be exceeded by that floor.
        assert s.cpu_power_w <= pl2 + 0.051, f"t={s.t}: CPU {s.cpu_power_w} W over PL2 {pl2}"
        assert s.gpu_power_w <= tgp * C("gpu_boost_multiplier") + 0.051, f"t={s.t}: GPU over boosted TGP"
        assert s.npu_power_w <= npu_max + 0.051, f"t={s.t}: NPU over its maximum"
        budget = thermal_budget_w(cfg, env)
        assert s.cpu_power_w + s.gpu_power_w + s.npu_power_w <= budget + CPU_FLOOR_W + 0.16, (
            f"t={s.t}: silicon draws past the {budget:.1f} W thermal budget"
        )

        # Fan and noise.
        ceiling = C("quiet_fan_cap_pct") if (env.perf_mode == "quiet" and laptop) else 100.0
        assert C("fan_floor_pct") <= s.fan_rpm_pct <= ceiling, f"t={s.t}: fan {s.fan_rpm_pct}% (cap {ceiling})"
        # Fan law plus the room, added as energy (DCI-064). The tolerance is
        # the trace's rounding: 0.05 dB on the noise and 0.05 % on the speed,
        # the latter through the fan term's slope K / (s·ln 10) per unit s.
        s_frac = s.fan_rpm_pct / 100.0
        room = env.room_dba if env.room_dba is not None else C("room_dba")
        l_fan = C("fan_noise_max_dba") + C("fan_noise_k_db") * math.log10(s_frac)
        assert_close(
            s.noise_dba,
            10 * math.log10(10 ** (l_fan / 10) + 10 ** (room / 10)),
            0.051 + C("fan_noise_k_db") / (s_frac * math.log(10)) * 0.00051,
            "noise vs fan law + room", at=s.t,
        )
        assert s.noise_dba >= room - 0.051, f"t={s.t}: quieter than the room"

        # What the hand feels (DCI-105): between skin and surface, the long
        # contact equal to the surface, and absent with no material stated.
        assert s.skin_contact_long_c == s.skin_temp_c
        touched = cfg.shell.underside if (env.on_lap and laptop) else cfg.shell.palm_rest
        assert s.on_lap == (env.on_lap and laptop)
        if posture_run and laptop:
            # DCI-317: the posture names the surface, and the budget it leaves.
            rule = POSTURE_RULES[env.posture]
            touched = {"palmrest": cfg.shell.palm_rest, "bottom": cfg.shell.underside}.get(
                rule.touched_surface, "not-stated")
            assert s.posture == env.posture
            assert s.touched_material == (None if touched == "not-stated" else touched)
            assert_close(s.posture_budget_w, budget, 0.0051, "posture budget", at=s.t)
            assert s.governing_limit in {
                "off", "skin-cap", "junction", "adapter", "posture-budget",
                "chassis-budget", "turbo", "base-power", "workload",
            }
            if s.governing_limit == "posture-budget":
                assert rule.budget_factor < 1 and s.pl_state == "budget-limited"
        else:
            assert s.posture is None and s.governing_limit is None
        # DCI-292: a capped clock is never above its ceiling.
        if cfg.gpu_cores is None:
            assert s.gpu_clock_pct is None and s.render_rate_pct is None
        else:
            assert 0 <= s.gpu_clock_pct <= 100
            assert s.render_rate_pct <= 100 * cfg.gpu_cores / C("gpu_ref_cores") + 0.051
        # DCI-287: the laptop never takes more than its ceiling from the
        # charger, and nothing from one under its floor.
        if has_sink and laptop:
            took = sink_available_w(cfg, charger_w) if plugged else 0.0
            assert_close(s.adapter_available_w, took, 0.051, "what the laptop takes", at=s.t)
            assert adapter_dc <= took + 0.2 + s.ac_input_w * 5.1e-5, f"t={s.t}: over the charging window"
            if cfg.sink_max_w is not None:
                assert took <= cfg.sink_max_w
            if cfg.sink_min_w is not None and charger_w < cfg.sink_min_w:
                assert took == 0 and s.ac_input_w == 0
        else:
            assert s.adapter_available_w is None
        if touched == "not-stated":
            assert s.skin_contact_c is None
        else:
            lo, hi = sorted((C("skin_ref_c"), s.skin_temp_c))
            assert lo - 0.011 <= s.skin_contact_c <= hi + 0.011, f"t={s.t}: contact outside skin..surface"

        # Output.
        assert s.fps_proxy <= C("fps_ref") * C("gpu_boost_multiplier") ** C("fps_exponent") + 0.051
        if s.active_engine is None:
            assert s.tokens_per_s == 0 and s.tokens_per_joule == 0, f"t={s.t}: tokens from no engine"
        else:
            assert s.tokens_per_s <= C(RATE[s.active_engine]) + 0.0051, f"t={s.t}: tokens over the engine's rate"
            assert s.active_engine != "npu" or cfg.npu, f"t={s.t}: NPU result with no NPU fitted"
            assert s.active_engine != "gpu" or tgp > 0, f"t={s.t}: GPU result with no GPU fitted"
            assert s.fps_proxy == 0, f"t={s.t}: frames while inferring"
        # The system spends at least the engine's watts on the same tokens.
        assert s.system_tokens_per_joule <= s.tokens_per_joule + 1.1e-4, f"t={s.t}: system J cheaper than engine J"
        if tgp == 0:
            assert s.gpu_power_w == 0 and s.fps_proxy == 0, f"t={s.t}: GPU output with no GPU"
        was_on = s.powered_on

    # The summary is the trace, summarised.
    last = trace[-1]
    assert_close(summary.peak_system_w, max(s.system_power_w for s in trace), 0.051, "peak system W")
    assert summary.steady_system_w == last.system_power_w
    assert summary.fps_minute_1 == trace[min(60, len(trace) - 1)].fps_proxy
    assert summary.fps_minute_15 == trace[min(900, len(trace) - 1)].fps_proxy
    floor_pct = min(s.battery_pct for s in trace) if laptop else 100.0
    assert_close(summary.min_battery_pct, min(floor_pct, 100.0), 0.056, "minimum battery %")
    assert summary.throttle_seconds == sum(
        1 for s in trace
        if s.powered_on and (s.cpu_throttling or s.gpu_throttling or s.pl_state == "skin-limited")
    )
    assert summary.shutdown == (not last.powered_on)
    assert bool(summary.shutdown_reason) == summary.shutdown
    assert all(0 <= e.t <= scenario.duration_s for e in log)


def check_power_off_tick_balances(scenario: Scenario) -> None:
    """On the tick the machine powers off it still drew power for that tick,
    and the component powers must still sum to the system total."""
    trace, _, _ = simulate(scenario)
    was_on = True
    for s in trace:
        if was_on and not s.powered_on:
            assert_close(
                _parts(s), s.system_power_w, ROUND_TOL,
                "component powers vs system total on the power-off tick", at=s.t,
            )
        was_on = s.powered_on


@property_settings()
@given(SCENARIOS)
def test_identities_hold_on_every_tick_of_every_generated_scenario(scenario):
    describe(scenario)
    check_every_tick(scenario)


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason=(
        "finding 2026-12-05: on the tick the machine powers off, the engine "
        "reports base_power_w as 0 while system_power_w still includes the "
        "base load, so the component powers do not sum to the total on that "
        "one tick. Saved as regressions/power-off-tick-drops-base.json. The "
        "engine is not this test's to change."
    ),
)
@KNOWN_FINDING
@given(DYING)
def test_power_balance_holds_on_the_power_off_tick(scenario):
    describe(scenario)
    check_power_off_tick_balances(scenario)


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
        "finding 2026-12-05: DeviceConfig.battery_wh is unbounded in the "
        "model, and 0 Wh on a laptop divides by zero capacity in the "
        "engine's battery-percent readout. Saved as regressions/battery- "
        "capacity-zero.json. The engine is not this test's to change; "
        "remove the mark when the model bounds the field. "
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


@pytest.mark.parametrize("payload", regression_params(__file__, "power-off-tick"))
def test_saved_power_off_tick_regressions(payload):
    check_power_off_tick_balances(Scenario.model_validate(payload))


@pytest.mark.parametrize("payload", regression_params(__file__, "accepted-runs"))
def test_saved_accepted_runs_regressions(payload):
    simulate(Scenario.model_validate(payload))
