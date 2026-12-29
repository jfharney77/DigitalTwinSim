"""Property-based tests (future_enhancements/38): the chassis power balance
and heat balance are asserted in ``test_engine.py`` on a few authored
scenarios; here Hypothesis writes the scenarios and the same identities are
checked on every tick of each.

The strategies come from the ``Scenario`` model's own bounds
(``twinkit.proptest``). The model leaves three things unbounded: a sled's CPU
tier and a storage sled's owner slot (validated as rules), and the chassis
power cap (``ge=0`` with no ceiling); and it does not fix the sled list at
eight bays. ``DOMAIN`` states all of those. An event's payload has no bounds
at all, so ``ACTIONS`` gives each action the range of what it sets.
``test_anything_the_model_accepts_runs`` drops both and draws whatever the
model lets through.

Reproducible by construction: the profile is derandomised and keeps no
example database. A failure worth keeping goes in ``tests/regressions/``.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient
from hypothesis import Phase, given, settings
from hypothesis import strategies as st

from twinkit import air
from app.constants import value as C
from app.engine import simulate
from app.main import app
from app.models import (
    CPU_TDP_TIERS,
    FAN_COUNT,
    SLED_COUNT,
    ChassisConfig,
    Environment,
    Scenario,
    SimEvent,
    SledConfig,
    SledLoad,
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

# Long enough for the shared fans to settle (25 s sled time constant), a
# storage sled to warm (180 s) and a 30 s overcurrent trip; short enough that
# 200 chassis, each run twice, take seconds.
MAX_TICKS = 300

SLOT = st.integers(0, SLED_COUNT - 1)
OWNER = st.integers(1, SLED_COUNT)

SLED_FIELDS = {
    # One of the catalogue tiers; the model validates it as a rule.
    "SledConfig.cpu_tdp_w": st.sampled_from(CPU_TDP_TIERS),
    # A storage sled's owner is a bay number, or nobody.
    "SledConfig.owner_slot": st.one_of(st.none(), OWNER),
}

# Fields the model leaves unbounded.
DOMAIN = {
    **SLED_FIELDS,
    # The chassis has eight bays; the model's lists have no length.
    "ChassisConfig.sleds": st.lists(
        model_strategy(SledConfig, overrides=SLED_FIELDS),
        min_size=SLED_COUNT, max_size=SLED_COUNT,
    ),
    "Workload.loads": st.lists(
        model_strategy(SledLoad), min_size=SLED_COUNT, max_size=SLED_COUNT,
    ),
    # ge=0 with no ceiling. 0 is uncapped; a full chassis peaks near 8 kW.
    "ChassisConfig.power_cap_w": st.one_of(st.just(0), st.integers(300, 12_000)),
}

FAN = st.integers(0, FAN_COUNT - 1)
FEED = st.integers(0, 1)

# What each event sets, and so what range its payload has.
ACTIONS = {
    "set-sled-load": {"index": SLOT, "load": model_strategy(SledLoad)},
    "set-all-load": {"load": model_strategy(SledLoad)},
    "kill-fan": {"index": FAN},
    "restore-fan": {"index": FAN},
    "kill-psu": {},
    "lose-feed": {"index": FEED},
    "restore-feed": {"index": FEED},
    "set-inlet": {"value": like(Environment, "inlet_c")},
    "reassign-storage": {"index": SLOT, "value": OWNER.map(float)},
    "pull-sled": {"index": SLOT, "value": st.sampled_from([0.0, 1.0])},
    "insert-sled": {"index": SLOT},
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

# The shared wild draw keeps lists short, so it never fills more bays than
# the chassis has. This draw does: nine to twelve sleds of any kind, as a raw
# payload, because the model now refuses to build one.
MORE_BAYS_THAN_THE_CHASSIS = st.builds(
    lambda scenario, sleds: {
        **scenario.model_dump(by_alias=True),
        "config": {
            **scenario.config.model_dump(by_alias=True),
            "sleds": [s.model_dump(by_alias=True) for s in sleds],
        },
    },
    ANYTHING,
    st.lists(
        model_strategy(SledConfig, wild=True),
        min_size=SLED_COUNT + 1, max_size=SLED_COUNT + 4,
    ),
)

# Kept from when this property carried a finding: generate, do not shrink.
FIND_ONLY = settings(property_settings(), phases=(Phase.explicit, Phase.generate))

# Eight sled powers, fabric, management and fans are each rounded to 0.1 W
# independently of the total.
ROUND_TOL = 0.61


def _compute_sled_w(sled: SledConfig, load: SledLoad) -> float:
    """An unthrottled compute sled's draw, rebuilt from the constants."""
    tdp = float(sled.cpu_tdp_w)
    idle = C("cpu_idle_fraction") * tdp
    cpu = C("sled_sockets") * (
        idle + (tdp - idle) * (load.cpu_pct / 100.0) ** C("cpu_util_exponent")
    )
    dimm = sled.dimms * (
        C("dimm_idle_w") + (C("dimm_active_w") - C("dimm_idle_w")) * load.mem_pct / 100.0
    )
    drives = sled.drives * (
        C("local_drive_idle_w")
        + (C("local_drive_active_w") - C("local_drive_idle_w")) * load.storage_pct / 100.0
    )
    return cpu + dimm + drives + C("sled_base_w")


def _fixed_sled_w(sled: SledConfig, load: SledLoad) -> float:
    """The part of a compute sled's draw no throttle touches."""
    return _compute_sled_w(sled, load) - C("sled_sockets") * (
        C("cpu_idle_fraction") * sled.cpu_tdp_w
        + (1 - C("cpu_idle_fraction")) * sled.cpu_tdp_w
        * (load.cpu_pct / 100.0) ** C("cpu_util_exponent")
    )


def check_every_tick(scenario: Scenario) -> None:
    """Everything this engine promises, on every tick of one scenario."""
    trace, log, summary = assert_replays_identically(simulate, scenario)
    cfg = scenario.config

    assert_tick_clock(trace, clock="t", duration=scenario.duration_s)
    # Nothing here is a signed quantity: inlet air is 15 °C at the coldest and
    # no sled can be colder than the air that reaches it.
    assert_no_negatives(trace, clock="t")

    sleds = list(cfg.sleds)
    loads = list(scenario.workload.loads)
    events = sorted(scenario.events, key=lambda e: e.at_s)
    sleds += [SledConfig(kind="empty")] * (SLED_COUNT - len(sleds))
    pulled: dict[int, SledConfig] = {}
    ei = 0
    cp = C("air_cp")
    kg_per_cfm = C("cfm_to_m3s") * C("air_density")
    # DCI-320: on "ideal-gas" the density follows the tick's own inlet.
    ideal = scenario.environment.air_model == "ideal-gas"
    was_on = True
    prev = None
    for s in trace:
        t = s.t
        while ei < len(events) and events[ei].at_s <= t:
            ev = events[ei]
            ei += 1
            if ev.action == "set-sled-load":
                loads[ev.index] = ev.load
            elif ev.action == "set-all-load":
                loads = [ev.load] * SLED_COUNT
            elif ev.action == "reassign-storage" and sleds[ev.index].kind == "storage":
                sleds[ev.index] = sleds[ev.index].model_copy(
                    update={"owner_slot": int(ev.value)}
                )
            elif ev.action == "pull-sled":
                if sleds[ev.index].kind != "empty":
                    pulled[ev.index] = sleds[ev.index]
                sleds[ev.index] = SledConfig(kind="empty", blank=ev.value == 1)
            elif ev.action == "insert-sled" and ev.index in pulled:
                sleds[ev.index] = pulled.pop(ev.index)

        # THE identity: sled powers + fabric + management + fans = DC. The
        # shared fans are inside the sum, billed to the chassis.
        parts = sum(s.sled_power_w) + s.fabric_power_w + s.mgmt_power_w + s.fan_power_w
        assert_close(parts, s.dc_power_w, ROUND_TOL, "component powers vs DC total", at=t)

        # The fan bill is an allocation of exactly those fan watts: both
        # splits sum to the fan line whenever a bay is occupied, an empty
        # bay is never billed, and an empty chassis bills nobody.
        kinds = [x.kind for x in sleds]
        # Open bays' share of the air, rebuilt: conductance 1 per filled or
        # blanked bay, the open-bay figure per hole, none with the fans dark.
        holes = sum(1 for x in sleds if x.kind == "empty" and not x.blank)
        g = holes * C("open_bay_conductance")
        bypass = 100 * g / (g + SLED_COUNT - holes) if s.powered_on else 0.0
        assert_close(s.bypass_pct, bypass, 0.051, "bypass share", at=t)
        for bill, name in (
            (s.sled_fan_bill_w, "Shapley fan bill"),
            (s.sled_fan_bill_by_power_w, "by-power fan bill"),
        ):
            assert len(bill) == SLED_COUNT
            for i, kind in enumerate(kinds):
                if kind == "empty":
                    assert bill[i] == 0, f"t={t}: empty bay {i + 1} billed for fans"
            if any(k != "empty" for k in kinds):
                assert_close(sum(bill), s.fan_power_w, 0.1, f"{name} vs fan power", at=t)
            else:
                assert sum(bill) == 0, f"t={t}: fans billed with no sled to bill"
        for i, kind in enumerate(kinds):
            need = s.sled_fan_need_pct[i]
            if kind == "empty" or not s.powered_on:
                assert need == 0, f"t={t}: bay {i + 1} has a fan need with nothing running"
            else:
                assert C("fan_floor_pct") <= need <= 100, f"t={t}: need {need} out of range"

        computed = was_on and s.dc_power_w > 0
        if not was_on:
            # A chassis that was dark at the end of the last tick draws nothing.
            assert not s.powered_on, f"t={t}: power came back with no event that restores it"
        if not computed:
            assert s.dc_power_w == 0 and s.ac_power_w == 0, f"t={t}: a dark chassis draws power"
            assert s.delta_t_c == 0 and s.airflow_cfm == 0, f"t={t}: a dark chassis moves air"
            assert s.fan_rpm_pct == 0 and s.hottest_slot == 0, f"t={t}: a dark chassis runs fans"
            assert not s.powered_on and s.alive_psus == 0, f"t={t}: dark but reported on"
        else:
            # Wall power is DC over efficiency, and conversion always loses.
            assert 0 < s.psu_efficiency < 1, f"t={t}: efficiency {s.psu_efficiency}"
            assert_close(
                s.ac_power_w, s.dc_power_w / s.psu_efficiency, 1.0,
                "wall power vs DC / efficiency", at=t,
            )
            assert s.ac_power_w > s.dc_power_w, f"t={t}: no conversion loss"

            # Heat balance: every DC watt leaves in the air, so the exhaust
            # rise is DC over mass flow times cp. The tolerance is the
            # rounding of the reported airflow and power.
            cfm = max(s.airflow_cfm, 1.0)
            m_dot = cfm * (
                C("cfm_to_m3s") * air.density(0.0, s.inlet_c) if ideal else kg_per_cfm)
            rise = s.dc_power_w / (m_dot * cp)
            tol = 0.011 + 0.051 / (m_dot * cp) + (
                rise * 0.051 / cfm if s.airflow_cfm >= 1.0 else 0.0
            )
            assert_close(s.delta_t_c, rise, tol, "exhaust rise vs DC / (m_dot cp)", at=t)

            # The fan wall: this tick's airflow and fan watts come from the
            # speed the controller left at the end of the last tick.
            rpm = C("fan_floor_pct") if prev is None else prev.fan_rpm_pct
            assert_close(
                s.airflow_cfm, C("fan_cfm") * s.alive_fans * rpm / 100.0,
                0.051 + C("fan_cfm") * s.alive_fans * 0.0005,
                "airflow vs fans x speed", at=t,
            )
            assert_close(
                s.fan_power_w, s.alive_fans * C("fan_pmax_w") * (rpm / 100.0) ** 3,
                0.051 + s.alive_fans * C("fan_pmax_w") * 3 * (rpm / 100.0 + 0.001) ** 2 * 0.0005,
                "fan power vs fans x speed cubed", at=t,
            )
            assert C("fan_floor_pct") <= s.fan_rpm_pct <= 100, f"t={t}: fan speed {s.fan_rpm_pct}%"
            assert_close(s.fabric_power_w, 2 * C("fabric_iom_w"), 0.051, "fabric power", at=t)
            assert_close(s.mgmt_power_w, 2 * C("mgmt_module_w"), 0.051, "management power", at=t)

            # Per-sled powers, rebuilt from the configuration and the dials.
            for i, sled in enumerate(sleds):
                got = s.sled_power_w[i]
                if sled.kind == "empty":
                    assert got == 0, f"t={t}: empty bay {i + 1} draws {got} W"
                elif sled.kind == "storage":
                    # A storage sled follows its owner's storage dial.
                    owner = sled.owner_slot
                    pct = 0.0
                    if owner is not None and sleds[owner - 1].kind == "compute":
                        pct = float(loads[owner - 1].storage_pct)
                    want = C("storage_sled_base_w") + C("storage_sled_drives") * (
                        C("sas_drive_idle_w")
                        + (C("sas_drive_active_w") - C("sas_drive_idle_w")) * pct / 100.0
                    )
                    assert_close(got, want, 0.051, f"storage sled {i + 1} vs its owner's dial", at=t)
                else:
                    full = _compute_sled_w(sled, loads[i])
                    clamped = prev is not None and (
                        prev.sled_throttling[i] or prev.chassis_capped
                    )
                    if not clamped:
                        assert_close(got, full, 0.051, f"compute sled {i + 1} vs its dials", at=t)
                    else:
                        # A throttle cuts CPU watts only, and never adds any.
                        assert _fixed_sled_w(sled, loads[i]) - 0.051 <= got <= full + 0.051, (
                            f"t={t}: throttled sled {i + 1} draws {got} W outside "
                            f"[{_fixed_sled_w(sled, loads[i])}, {full}]"
                        )

            # The shared controller follows the hottest occupied sled.
            occupied = [i for i, sled in enumerate(sleds) if sled.kind != "empty"]
            if s.powered_on and occupied:
                assert s.hottest_slot - 1 in occupied, f"t={t}: hottest slot {s.hottest_slot} is empty"
                assert s.sled_temp_c[s.hottest_slot - 1] >= max(
                    s.sled_temp_c[i] for i in occupied
                ), f"t={t}: slot {s.hottest_slot} is not the hottest"
            elif s.powered_on:
                assert s.hottest_slot == 0

        if s.powered_on:
            assert 0 < s.alive_psus <= cfg.psu_count, f"t={t}: {s.alive_psus} PSUs alive"
            assert_close(
                s.psu_load_pct, 100.0 * s.dc_power_w / (s.alive_psus * C("psu_capacity_w")),
                0.051 + 100.0 * 0.05 / (s.alive_psus * C("psu_capacity_w")),
                "PSU load vs DC / pool capacity", at=t,
            )
        assert_close(s.exhaust_c, s.inlet_c + s.delta_t_c, 0.021, "exhaust vs inlet + rise", at=t)
        assert 0 <= s.alive_fans <= FAN_COUNT, f"t={t}: {s.alive_fans} fans"
        assert len(s.sled_power_w) == len(s.sled_temp_c) == len(s.sled_throttling) == SLED_COUNT
        for i, sled in enumerate(sleds):
            if sled.kind != "compute":
                assert not s.sled_throttling[i], f"t={t}: bay {i + 1} throttles with no CPU"
        was_on = s.powered_on
        prev = s

    # The summary is the trace, summarised.
    last = trace[-1]
    assert_close(summary.peak_dc_w, max(s.dc_power_w for s in trace), 0.11, "peak DC")
    assert_close(summary.peak_ac_w, max(s.ac_power_w for s in trace), 0.11, "peak AC")
    assert summary.steady_dc_w == last.dc_power_w
    assert summary.steady_fan_w == last.fan_power_w
    assert summary.hottest_sled_c == max(last.sled_temp_c)
    assert summary.throttle_seconds == sum(
        1 for s in trace if any(s.sled_throttling) or s.chassis_capped
    )
    assert summary.shutdown == (not last.powered_on)
    assert bool(summary.shutdown_reason) == summary.shutdown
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


@FIND_ONLY
@known_failures(__file__, "accepted-runs", Scenario)
@given(ANYTHING)
def test_anything_the_model_accepts_runs(scenario):
    """Whatever passes validation must not crash the engine: the HTTP edge
    hands the engine every scenario the model accepts."""
    describe(scenario)
    simulate(scenario)


@property_settings(25)
@given(MORE_BAYS_THAN_THE_CHASSIS)
def test_more_sleds_than_bays_is_a_validation_error(payload):
    """Finding 2026-12-05: the sled list had no maximum length and a ninth
    sled indexed past the engine's eight-bay lists (IndexError, a 500).
    The model bounds the list now, so the edge answers 422."""
    with pytest.raises(ValidationError):
        Scenario.model_validate(payload)
    assert CLIENT.post("/api/simulate", json=payload).status_code == 422


@pytest.mark.parametrize("payload", regression_params(__file__, "more-bays"))
def test_saved_more_bays_regressions(payload):
    with pytest.raises(ValidationError):
        Scenario.model_validate(payload)


@pytest.mark.parametrize("payload", regression_params(__file__, "every-tick"))
def test_saved_every_tick_regressions(payload):
    check_every_tick(Scenario.model_validate(payload))


@pytest.mark.parametrize("payload", regression_params(__file__, "accepted-runs"))
def test_saved_accepted_runs_regressions(payload):
    simulate(Scenario.model_validate(payload))
