"""Full-trace invariants for the client-device engine: the supply
identity, the burst-then-fade shape, the shared-budget allocator, the
skin cap, and the battery arithmetic — spec 07's mechanics as pytest."""

from __future__ import annotations

import math

from app.anatomy import map_for
from app.constants import value as C
from app.engine import DT, psu_efficiency, simulate, thermal_budget_w
from app.models import DeviceConfig, Environment, Scenario, SimEvent, Workload
from app.presets import (
    AAA,
    CONFIG_PRESETS,
    STATED_SHELLS,
    GUIDED_SCENARIOS,
    AW_DESKTOP,
    AW_LAPTOP,
    AW_LAPTOP_MAX,
    IDLE,
    LLM_CPU,
    LLM_GPU,
    LLM_NPU,
    PRO24_AIO,
    PROMAX_NPU,
    RENDER,
    STREAM,
    STRESS,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

ROUND_TOL = 0.5


def run(scenario: Scenario):
    return simulate(scenario)


# Scenario-driven: one state per tick and no narrative phases, which the
# profile says out loud. What it does check on every tick: the named clock
# advances, and the map-colouring field paints exactly the map's regions — no
# id the map does not draw, no region left grey.
# One profile per product, because each product has its own map.
def profile_for(config) -> TraceProfile:
    return TraceProfile(
        no_phases="per-tick physics trace: one state per timestep, no narrative phases",
        anatomy=map_for(config.product, config.form_factor),
        painted=("region_temps",),
        clock="t",
    )


PROFILED_SCENARIOS = [
    Scenario(config=AW_LAPTOP, workload=AAA),
    Scenario(config=AW_DESKTOP, workload=IDLE, duration_s=30),
    Scenario(config=PROMAX_NPU, workload=IDLE, duration_s=30),
    Scenario(config=PRO24_AIO, workload=IDLE, duration_s=30),
]


def test_trace_invariants():
    for s in PROFILED_SCENARIOS:
        assert_trace_invariants(run(s)[0], profile_for(s.config))
    assert_deterministic(lambda: run(PROFILED_SCENARIOS[0]))


def test_every_product_map_is_profiled():
    """The profile is per product: a product no scenario above reaches would
    have its engine-to-map contract unchecked."""
    maps = [map_for(s.config.product, s.config.form_factor) for s in PROFILED_SCENARIOS]
    assert len({id(m) for m in maps}) == 4


def test_power_balance_every_tick():
    """Component powers sum to the system total on every tick."""
    for cfg, wl in ((AW_LAPTOP, AAA), (AW_DESKTOP, STRESS), (PROMAX_NPU, LLM_NPU)):
        trace, _, _ = run(Scenario(config=cfg, workload=wl))
        for s in trace:
            parts = (
                s.cpu_power_w + s.gpu_power_w + s.npu_power_w
                + s.base_power_w + s.fan_power_w
            )
            assert abs(parts - s.system_power_w) <= ROUND_TOL, f"t={s.t}"


def test_supply_identity_every_tick():
    """THE identity (Alienware-twin style): adapter DC + battery
    discharge = system + charge, on every tick of every regime —
    plugged, unplugged, and the undersized-charger hybrid."""
    scenarios = [
        Scenario(config=AW_LAPTOP, workload=AAA),
        Scenario(config=AW_LAPTOP, workload=AAA,
                 environment=Environment(plugged_in=False)),
        Scenario(config=AW_LAPTOP_MAX, workload=STREAM,
                 events=[SimEvent(at_s=60, action="set-charger", value=180)]),
    ]
    for sc in scenarios:
        trace, _, _ = run(sc)
        for s in trace:
            if not s.powered_on:
                continue
            adapter_dc = s.ac_input_w * s.psu_efficiency
            supply = adapter_dc + s.battery_discharge_w
            demand = s.system_power_w + s.charge_w
            assert abs(supply - demand) <= 1.5, f"t={s.t}: {supply} vs {demand}"


def test_burst_then_fade():
    """PL2 → PL1: under sustained stress the CPU opens above PL1 and
    settles to (at most) PL1 once the boost window closes."""
    trace, _, _ = run(Scenario(config=AW_LAPTOP, workload=STRESS, duration_s=600))
    pl1 = AW_LAPTOP.cpu_pl1_w
    early = max(s.cpu_power_w for s in trace if s.t <= C("pl2_tau_s"))
    late = trace[-1].cpu_power_w
    assert early > pl1 * 1.1, "boost must exceed PL1"
    assert late <= pl1 * 1.01, "and settle to PL1 or below"


def test_fps_minute_1_beats_minute_15_under_stress():
    """The 10-minute benchmark lie, as a summary-level assertion: on the
    max build the skin zone (slow, τ ≈ 120 s) claws power back after the
    early minutes look great."""
    _, _, summary = run(
        Scenario(config=AW_LAPTOP_MAX, workload=STRESS, duration_s=1000)
    )
    assert summary.fps_minute_1 > summary.fps_minute_15


def test_shared_budget_binds_and_favors_gpu():
    """Max CPU + max GPU exceeds the laptop budget; the allocator clips
    the CPU first and the sum respects the ceiling."""
    env = Environment()
    budget = thermal_budget_w(AW_LAPTOP_MAX, env)
    trace, _, _ = run(
        Scenario(config=AW_LAPTOP_MAX, workload=STRESS, duration_s=600, environment=env)
    )
    s = trace[-1]
    assert s.pl_state in ("budget-limited", "skin-limited")
    assert s.cpu_power_w + s.gpu_power_w + s.npu_power_w <= budget + 1.0
    # GPU keeps most of its ask; the CPU is the one clipped.
    assert s.gpu_power_w > s.cpu_power_w
    assert s.cpu_power_w < AW_LAPTOP_MAX.cpu_pl1_w


def test_desktop_never_budget_limited():
    """The tower is the control group: separate coolers, no shared
    ceiling — the same stress load never enters budget-limited state."""
    trace, _, _ = run(Scenario(config=AW_DESKTOP, workload=STRESS, duration_s=600))
    assert all(s.pl_state != "budget-limited" for s in trace)
    assert all(s.pl_state != "skin-limited" for s in trace)


def test_skin_cap_is_enforced_on_lap():
    """On-lap AAA gaming crosses the contact cap; the skin governor
    engages and the skin temperature is pulled back near the cap."""
    trace, log, _ = run(
        Scenario(
            config=AW_LAPTOP_MAX, workload=AAA, duration_s=2400,
            environment=Environment(on_lap=True, perf_mode="performance"),
        )
    )
    assert any(s.pl_state == "skin-limited" for s in trace), (
        "the skin governor must engage on-lap at full tilt"
    )
    assert any("skin" in e.message.lower() for e in log)
    # The governor holds the line: skin may overshoot, not run away.
    assert max(s.skin_temp_c for s in trace) < C("skin_cap_c") + 4


def test_quiet_mode_trades_noise_for_fps():
    base = Scenario(config=AW_LAPTOP, workload=AAA, duration_s=1200)
    quiet = Scenario(
        config=AW_LAPTOP, workload=AAA, duration_s=1200,
        environment=Environment(perf_mode="quiet"),
    )
    b, _, _ = run(base)
    q, _, _ = run(quiet)
    # DCI-064, fan law: balanced settles near 50% fan and 37.2 dB(A), quiet
    # near 40% and 32.4, a 4.8 dB margin (the old quadratic gave 2.5). The
    # 2 dB floor is kept: it asks only that quiet is audibly quieter.
    assert q[-1].noise_dba < b[-1].noise_dba - 2, "quiet mode must be quieter"
    assert q[-1].fps_proxy < b[-1].fps_proxy, "and it must cost frames"
    assert q[-1].fan_rpm_pct <= C("quiet_fan_cap_pct") + 0.1


def test_undersized_charger_drains_battery_while_plugged():
    sc = Scenario(
        config=AW_LAPTOP_MAX.model_copy(update={"charger_w": 180}),
        workload=STREAM, duration_s=1200,
    )
    trace, _, summary = run(sc)
    s = trace[-1]
    assert s.powered_on
    assert s.battery_discharge_w > 0, "the pack must cover the deficit"
    assert s.ac_input_w > 0, "while the charger still contributes"
    assert summary.min_battery_pct < 99, "and the gauge must actually fall"


def test_battery_runtime_is_wh_over_watts():
    """Unplugged render: the runtime readout matches Wh × η ÷ W."""
    trace, _, _ = run(
        Scenario(
            config=PROMAX_NPU, workload=RENDER, duration_s=300,
            environment=Environment(plugged_in=False),
        )
    )
    s = trace[-1]
    capacity = PROMAX_NPU.battery_wh * PROMAX_NPU.battery_health_pct / 100
    remaining = capacity * s.battery_pct / 100
    expected = remaining * C("discharge_efficiency") / s.battery_discharge_w * 60
    assert abs(s.runtime_min - expected) / expected < 0.05
    assert s.runtime_min < 120, "a render on battery is an hour-class affair"


def test_battery_exhaustion_powers_off():
    trace, log, summary = run(
        Scenario(
            config=AW_LAPTOP, workload=STRESS, duration_s=14000,
            environment=Environment(plugged_in=False, start_charge_pct=20),
        )
    )
    assert summary.shutdown
    assert summary.shutdown_reason == "battery exhausted"
    assert trace[-1].system_power_w == 0
    assert any("exhausted" in e.message.lower() for e in log)


def test_npu_wins_tokens_per_joule():
    """The Pro Max Plus lesson: GPU fastest, NPU most efficient."""
    results = {}
    for name, wl in (("cpu", LLM_CPU), ("gpu", LLM_GPU), ("npu", LLM_NPU)):
        trace, _, _ = run(
            Scenario(config=PROMAX_NPU, workload=wl, duration_s=400)
        )
        s = trace[-1]
        assert s.active_engine == name
        results[name] = (s.tokens_per_s, s.tokens_per_joule)
    assert results["gpu"][0] > results["npu"][0] > results["cpu"][0], (
        "token rate: GPU > NPU > CPU"
    )
    assert results["npu"][1] > results["gpu"][1] > results["cpu"][1], (
        "tokens per joule: NPU > GPU > CPU — the product's whole argument"
    )


def test_npu_is_quieter_than_gpu_for_the_same_job():
    gpu, _, _ = run(Scenario(config=PROMAX_NPU, workload=LLM_GPU, duration_s=600))
    npu, _, _ = run(Scenario(config=PROMAX_NPU, workload=LLM_NPU, duration_s=600))
    assert npu[-1].noise_dba < gpu[-1].noise_dba
    assert npu[-1].system_power_w < gpu[-1].system_power_w


def test_desktop_psu_trip_on_oversubscription():
    cfg = AW_DESKTOP.model_copy(update={"psu_capacity_w": 750, "gpu_tgp_w": 450})
    trace, log, summary = run(Scenario(config=cfg, workload=STRESS, duration_s=300))
    if summary.shutdown:
        assert summary.shutdown_reason == "PSU overcurrent trip"
        assert any("overcurrent" in e.message.lower() for e in log)
    else:  # boost/throttle dynamics kept it under the trip line — the
        # wall must still have exceeded the rating at peak
        assert max(s.ac_input_w for s in trace) > 750


def test_desktop_wall_power_uses_the_psu_curve():
    trace, _, _ = run(Scenario(config=AW_DESKTOP, workload=AAA, duration_s=300))
    for s in trace:
        if s.powered_on and s.system_power_w > 0:
            assert abs(s.ac_input_w - s.system_power_w / s.psu_efficiency) <= 1.0
            assert s.ac_input_w > s.system_power_w


def test_efficiency_curve_shape():
    assert psu_efficiency(0.10) < psu_efficiency(0.50)
    assert psu_efficiency(1.00) < psu_efficiency(0.50)


def test_region_temps_match_map():
    """Engine ↔ map contract, per product/form factor."""
    for cfg in (AW_LAPTOP, AW_DESKTOP, PROMAX_NPU, PRO24_AIO):
        region_ids = {r.id for r in map_for(cfg.product, cfg.form_factor).regions}
        trace, _, _ = run(Scenario(config=cfg, workload=IDLE, duration_s=30))
        for s in trace:
            assert set(s.region_temps.keys()) == region_ids, cfg.product


def test_timestep_and_trace_length():
    trace, _, _ = run(Scenario(config=AW_LAPTOP, workload=IDLE, duration_s=120))
    assert len(trace) == int(120 / DT) + 1
    assert [x.t for x in trace] == sorted(x.t for x in trace)


def test_engine_is_pure():
    """No FastAPI/IO/randomness — same rule as every twin."""
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_a_game_reads_out_as_fps_and_an_llm_as_tokens():
    """Dials alone cannot tell a ray-traced game from GPU inference, so the
    workload says which it is: a game never reports tokens, an LLM never
    reports frames (browser QA found 45 tok/s on the AAA preset)."""
    game, _, _ = run(Scenario(config=PROMAX_NPU, workload=AAA, duration_s=120))
    assert all(s.active_engine is None and s.tokens_per_s == 0 for s in game)
    assert game[-1].fps_proxy > 0
    llm, _, _ = run(Scenario(config=PROMAX_NPU, workload=LLM_GPU, duration_s=120))
    assert all(s.fps_proxy == 0 for s in llm)
    assert llm[-1].active_engine == "gpu" and llm[-1].tokens_per_s > 0
    # NPU demand means inference even without the flag.
    npu, _, _ = run(Scenario(config=PROMAX_NPU,
                             workload=Workload(npu_pct=100), duration_s=120))
    assert npu[-1].active_engine == "npu"


# --- The three-engines scenario shows what its narration asks about --------

def _three_engines():
    from app.presets import GUIDED_SCENARIOS
    g = next(x for x in GUIDED_SCENARIOS if x.id == "three-engines")
    return g, run(g.scenario)


def test_three_engines_log_names_each_leg_and_each_fade():
    _, (trace, log, _) = _three_engines()
    messages = {e.t: e.message for e in log}
    assert messages[400] == "Workload changed: local LLM on the GPU"
    assert messages[800] == "Workload changed: local LLM on the NPU"
    fades = [e for e in log if e.message.startswith("Boost window over")]
    assert [("PL1" in e.message, "TGP" in e.message) for e in fades] == [
        (True, False), (False, True),
    ], "the CPU fade and the GPU fade are both named; no limiter is silent"
    # The GPU's early drop is the boost window, not a thermal clamp.
    assert not any(s.gpu_throttling for s in trace)


def test_three_engines_loudest_leg_is_readable_on_the_noise_instrument():
    """The question asks which engine is loudest: the rounded dB(A) the
    instrument prints must actually differ between the legs."""
    _, (trace, _, _) = _three_engines()
    cpu, gpu, npu = trace[399], trace[799], trace[1199]
    # DCI-064, fan law: the GPU leg reads 33.3 dB(A) at about 42% fan, the
    # CPU and NPU legs 21.8 at the 20% floor (17.1 of fan in a 20 dB(A)
    # room). The margin is 11.5 dB, against about 4 under the old quadratic.
    assert round(gpu.noise_dba) >= round(cpu.noise_dba) + 3
    assert round(gpu.noise_dba) >= round(npu.noise_dba) + 3
    assert gpu.fan_rpm_pct > 35 and npu.fan_rpm_pct <= 21


def test_system_tokens_per_joule_is_the_battery_side_ratio():
    """Engine tok/J flatters the NPU (about 1.9x the GPU); on system watts
    the lead is about 1.3x. Both are served so the screen can show both."""
    _, (trace, _, _) = _three_engines()
    for s in trace:
        if s.active_engine:
            assert abs(s.system_tokens_per_joule - s.tokens_per_s / s.system_power_w) < 1e-3
            assert s.system_tokens_per_joule < s.tokens_per_joule
    gpu, npu = trace[799], trace[1199]
    assert 1.8 < npu.tokens_per_joule / gpu.tokens_per_joule < 2.0
    assert 1.2 < npu.system_tokens_per_joule / gpu.system_tokens_per_joule < 1.4


def test_no_region_reads_below_ambient():
    _, (trace, _, _) = _three_engines()
    for s in trace:
        assert min(s.region_temps.values()) >= 22.0 - 1e-6, (s.t, s.region_temps)


# --- The boost window the map draws (DCI-101) -------------------------------

def _guided(scenario_id: str) -> Scenario:
    from app.presets import GUIDED_SCENARIOS
    return next(g for g in GUIDED_SCENARIOS if g.id == scenario_id).scenario


def _every_guided_trace():
    from app.presets import GUIDED_SCENARIOS
    for g in GUIDED_SCENARIOS:
        yield g.id, g.scenario, run(g.scenario)[0]


def test_boost_left_is_inside_the_window_and_positive_while_boosting():
    """pl_state == "pl2-boost" implies boost_left_s > 0, on every tick of
    every guided scenario and of the profiled ones."""
    window = C("pl2_tau_s")
    traces = [t for _, _, t in _every_guided_trace()]
    traces += [run(s)[0] for s in PROFILED_SCENARIOS]
    boosted = 0
    for trace in traces:
        for s in trace:
            assert 0.0 <= s.boost_left_s <= window, s.t
            if s.pl_state == "pl2-boost":
                boosted += 1
                assert s.boost_left_s > 0, s.t
    assert boosted > 0, "no scenario ever boosted — the check is empty"


def test_cpu_falls_to_pl1_on_the_tick_the_window_empties():
    """On the first tick after boost_left_s reaches 0 under load, the CPU
    is at most PL1 (the clamps only lower it further)."""
    seen = 0
    for gid, scenario, trace in _every_guided_trace():
        pl1 = scenario.config.cpu_pl1_w
        for prev, cur in zip(trace, trace[1:]):
            if prev.boost_left_s > 0 and cur.boost_left_s == 0 and cur.powered_on:
                seen += 1
                assert cur.cpu_power_w <= pl1 + 0.05, (gid, cur.t)
    assert seen > 0


def test_three_engines_boost_window_is_the_spec_table():
    """Full at 0 s, 1 s left at 27 s (88 W, pl2-boost), empty at 28 s (55 W)."""
    trace = run(_guided("three-engines"))[0]
    assert trace[0].boost_left_s == C("pl2_tau_s")
    assert (trace[27].boost_left_s, trace[27].pl_state, trace[27].cpu_power_w) == (1.0, "pl2-boost", 88.0)
    assert (trace[28].boost_left_s, trace[28].pl_state, trace[28].cpu_power_w) == (0.0, "pl1", 55.0)
    # A load step re-arms it: the GPU leg at t=400.
    assert trace[400].boost_left_s == C("pl2_tau_s")


def test_the_response_echoes_the_boost_window():
    from app.main import get_simulate
    assert get_simulate().boost_window_s == C("pl2_tau_s")


# --- DCI-064: fan noise from the fan laws -----------------------------------

def test_fan_noise_full_speed_is_l_max_and_halving_takes_15_dB():
    from app.engine import fan_noise_dba

    silent_room = -200.0  # the fan term alone
    assert abs(fan_noise_dba(1.0, silent_room) - C("fan_noise_max_dba")) < 1e-9
    # Full speed in the default room is L_max within 0.1 dB.
    assert abs(fan_noise_dba(1.0, C("room_dba")) - C("fan_noise_max_dba")) < 0.1
    for s in (1.0, 0.8, 0.5, 0.3):
        drop = fan_noise_dba(s, silent_room) - fan_noise_dba(s / 2, silent_room)
        assert abs(drop - 15.05) < 0.005, (s, drop)
        assert abs(drop - C("fan_noise_k_db") * math.log10(2)) < 1e-9


def test_two_equal_sources_add_3_dB_and_the_room_is_a_floor():
    from app.engine import fan_noise_dba

    # A fan as loud as the room: 10·log10(2) above either.
    s_equal = 10 ** ((30.0 - C("fan_noise_max_dba")) / C("fan_noise_k_db"))
    assert abs(fan_noise_dba(s_equal, 30.0) - (30.0 + 3.0103)) < 1e-3
    for room in (0.0, 20.0, 35.0, 60.0):
        for pct in range(0, 101, 5):
            assert fan_noise_dba(pct / 100.0, room) >= room
    assert fan_noise_dba(0.0, 20.0) == 20.0  # a stopped fan is the room


def test_fan_noise_is_monotone_in_speed_and_in_room():
    from app.engine import fan_noise_dba

    for room in (10.0, 20.0, 35.0):
        levels = [fan_noise_dba(p / 100.0, room) for p in range(1, 101)]
        assert all(b > a for a, b in zip(levels, levels[1:]))
    for pct in (20, 55, 100):
        levels = [fan_noise_dba(pct / 100.0, r) for r in range(0, 61, 5)]
        assert all(b > a for a, b in zip(levels, levels[1:]))


def test_fan_noise_table_matches_the_spec():
    """DCI-064's table: fan alone, and in the default 20 dB(A) room."""
    from app.engine import fan_noise_dba

    table = {20: (17.1, 21.8), 30: (25.9, 26.9), 40: (32.1, 32.4),
             55: (39.0, 39.1), 70: (44.3, 44.3), 85: (48.5, 48.5),
             100: (52.0, 52.0)}
    for pct, (alone, in_room) in table.items():
        assert round(fan_noise_dba(pct / 100.0, -200.0), 1) == alone, pct
        assert round(fan_noise_dba(pct / 100.0, 20.0), 1) == in_room, pct


def test_quiet_cap_reads_39_in_the_default_room_in_the_engine():
    """A load that pins the fan at the quiet cap: the trace reads 39.0–39.2."""
    trace, _, _ = run(Scenario(
        config=AW_LAPTOP_MAX, workload=STRESS, duration_s=600,
        environment=Environment(perf_mode="quiet", ambient_c=35),
    ))
    at_cap = [s for s in trace if s.fan_rpm_pct == C("quiet_fan_cap_pct")]
    assert at_cap, "the scenario must reach the quiet cap"
    assert all(39.0 <= s.noise_dba <= 39.2 for s in at_cap)


def test_room_level_is_a_scenario_input_and_only_moves_the_noise():
    quiet_room = Scenario(config=AW_LAPTOP, workload=AAA, duration_s=300)
    office = Scenario(config=AW_LAPTOP, workload=AAA, duration_s=300,
                      environment=Environment(room_dba=35))
    a, _, _ = run(quiet_room)
    b, _, _ = run(office)
    strip = lambda s: s.model_dump(exclude={"noise_dba"})
    assert [strip(x) for x in a] == [strip(x) for x in b]
    assert all(y.noise_dba >= 35 and y.noise_dba >= x.noise_dba for x, y in zip(a, b))
    assert a[0].noise_dba == 21.8 and b[0].noise_dba == 35.1  # the fan floor


def test_a_dark_machine_reads_the_room():
    trace, _, summary = run(Scenario(
        config=PROMAX_NPU, workload=RENDER, duration_s=6000,
        environment=Environment(plugged_in=False),
    ))
    assert summary.shutdown
    assert trace[-1].fan_rpm_pct == 0 and trace[-1].noise_dba == C("room_dba")


# --- DCI-105: what the hand feels -------------------------------------------

def test_contact_temp_limits():
    from app.engine import contact_temp_c

    # Equal effusivities give the mean.
    assert contact_temp_c(46.0, 33.0, 1000.0, 1000.0) == 39.5
    # A surface of unbounded effusivity gives the surface temperature.
    assert abs(contact_temp_c(46.0, 33.0, 1e15, 1180.0) - 46.0) < 1e-9
    # And one of none gives the skin's own.
    assert abs(contact_temp_c(46.0, 33.0, 1e-9, 1180.0) - 33.0) < 1e-9


def test_contact_temp_table_matches_the_spec_to_a_tenth():
    from app.constants import SKIN_EFFUSIVITY, shell_effusivity
    from app.engine import contact_temp_c

    table = {
        "aluminium": (39.7, 42.5, 45.4, 47.3),
        "magnesium-alloy": (39.4, 42.2, 44.9, 46.8),
        "glass": (36.9, 38.5, 40.2, 41.3),
        "abs": (35.1, 36.0, 36.9, 37.5),
    }
    for material, want in table.items():
        e = shell_effusivity(material)
        got = tuple(
            contact_temp_c(t, C("skin_ref_c"), e, SKIN_EFFUSIVITY)
            for t in (40.0, 43.0, 46.0, 48.0)
        )
        assert all(abs(g - w) <= 0.1 for g, w in zip(got, want)), (material, got)
    # The effusivities themselves, W·s^½/(m²·K), to the spec's rounding.
    assert round(shell_effusivity("aluminium"), -3) == 24000
    assert round(shell_effusivity("magnesium-alloy"), -2) == 13100
    assert round(shell_effusivity("glass"), -1) == 1450
    assert round(shell_effusivity("abs"), -1) == 500
    assert round(SKIN_EFFUSIVITY, -1) == 1180
    assert shell_effusivity("not-stated") is None


def test_shell_materials_carry_a_source_and_only_read_rows_claim_one():
    from app.constants import SHELL_MATERIALS, SKIN

    for key, m in {**SHELL_MATERIALS, "skin": SKIN}.items():
        assert m.source.strip(), key
        # A row is either read from a named page or says it is an estimate.
        assert m.estimated == m.source.startswith("estimate"), key
        assert m.estimated or "http" in m.source, key


def test_no_product_preset_assumes_a_shell_material():
    """Dell states no palm-rest or underside material for these machines on
    the pages read, so the product presets leave it unstated. Only the two
    presets that call themselves illustrative name one."""
    for p in CONFIG_PRESETS:
        named = (p.config.shell.palm_rest, p.config.shell.underside) != ("not-stated", "not-stated")
        if p.id in STATED_SHELLS:
            # Dell states this one (DCI-317); the surface it does not name
            # stays unstated.
            assert "dell.com" in STATED_SHELLS[p.id], p.id
            assert p.config.shell.palm_rest == "not-stated", p.id
            assert p.config.skin_cap_mode == "surface", p.id
        elif named or p.config.skin_cap_mode != "surface":
            assert "illustrative" in p.name and "Not a statement about any Dell product" in p.blurb, p.id
        else:
            assert p.config.shell.palm_rest == "not-stated", p.id
    assert DeviceConfig().skin_cap_mode == "surface"
    assert DeviceConfig().shell.palm_rest == "not-stated"


def _without_feel(trace):
    return [s.model_dump(exclude={"skin_contact_c"}) for s in trace]


def test_surface_mode_ignores_the_shell_material():
    """The default cap: naming a material adds the feels-like number and
    changes nothing else, on the desk and on a lap."""
    from app.models import Shell

    for env in (Environment(ambient_c=28), Environment(on_lap=True)):
        base, base_log, _ = run(Scenario(config=AW_LAPTOP, workload=AAA, environment=env, duration_s=900))
        assert all(s.skin_contact_c is None for s in base)
        for material in ("aluminium", "abs"):
            cfg = AW_LAPTOP.model_copy(update={"shell": Shell(palm_rest=material, underside=material)})
            got, got_log, _ = run(Scenario(config=cfg, workload=AAA, environment=env, duration_s=900))
            assert _without_feel(got) == _without_feel(base), material
            assert got_log == base_log
            assert all(s.skin_contact_c is not None for s in got)


def test_contact_mode_with_no_material_is_surface_mode():
    cfg = AW_LAPTOP.model_copy(update={"skin_cap_mode": "contact"})
    env = Environment(ambient_c=28)
    a, _, _ = run(Scenario(config=AW_LAPTOP, workload=AAA, environment=env, duration_s=900))
    b, _, _ = run(Scenario(config=cfg, workload=AAA, environment=env, duration_s=900))
    assert a == b
    from app.validation import validate
    rules = {v.rule_id: v.level for v in validate(Scenario(config=cfg))}
    assert rules["skin-cap-mode"] == "warning"


def test_same_heat_different_hand():
    """DCI-105's scenario: same watts and the same surface temperature on an
    aluminium and an ABS shell, and the contact cap limits only the
    aluminium one."""
    from app.presets import SHELL_ABS, SHELL_ALUMINIUM

    g = next(x for x in GUIDED_SCENARIOS if x.id == "same-heat-different-hand")
    assert g.scenario.config == SHELL_ALUMINIUM and g.compare_preset_id == "shell-abs"
    alu, alu_log, _ = run(g.scenario)
    abs_, _, _ = run(g.scenario.model_copy(update={"config": SHELL_ABS}))
    first = next(s.t for s in alu if s.pl_state == "skin-limited")
    assert first == 238
    # Up to and including that tick the two machines are the same machine.
    for a, b in zip(alu[: first + 1], abs_[: first + 1]):
        assert a.system_power_w == b.system_power_w and a.skin_temp_c == b.skin_temp_c
        assert a.cpu_power_w == b.cpu_power_w and a.gpu_power_w == b.gpu_power_w
    assert alu[first].skin_temp_c == abs_[first].skin_temp_c == 46.65
    assert alu[first].skin_contact_c == 46.01 and abs_[first].skin_contact_c == 37.07
    assert abs_[first].pl_state != "skin-limited"
    assert all(s.pl_state != "skin-limited" for s in abs_)
    assert any("feels hotter" in e.message for e in alu_log)
    # The plastic one runs on, hotter to the thermometer and cooler to the hand.
    assert abs_[-1].skin_temp_c == 49.54 and abs_[-1].skin_contact_c == 37.93
    assert abs_[-1].fps_proxy > alu[-1].fps_proxy
    # The governed quantity is held: what the hand feels stays near the cap.
    assert max(s.skin_contact_c for s in alu) < C("skin_cap_c") + 1


def test_the_lap_uses_the_long_contact_value_in_both_modes():
    """On a lap the contact lasts, so the cap is compared with the surface
    temperature whatever the mode and whatever the shell is made of."""
    from app.presets import SHELL_ABS

    env = Environment(on_lap=True)
    surface, _, _ = run(Scenario(config=AW_LAPTOP, workload=AAA, environment=env, duration_s=900))
    contact, _, _ = run(Scenario(config=SHELL_ABS, workload=AAA, environment=env, duration_s=900))
    assert _without_feel(contact) == _without_feel(surface)
    assert any(s.pl_state == "skin-limited" for s in contact)
    assert all(s.on_lap and s.skin_contact_long_c == s.skin_temp_c for s in contact)
    # The brief-touch number is still shown, for the underside, and would
    # have let the plastic shell off: it never reaches the cap.
    assert max(s.skin_contact_c for s in contact) < 40


def test_moving_to_a_lap_switches_the_touched_surface():
    from app.models import Shell

    cfg = AW_LAPTOP.model_copy(update={"shell": Shell(palm_rest="aluminium", underside="abs")})
    trace, _, _ = run(Scenario(
        config=cfg, workload=AAA, duration_s=400,
        events=[SimEvent(at_s=200, action="set-on-lap", value=1)],
    ))
    before, after = trace[199], trace[200]
    assert not before.on_lap and after.on_lap
    assert before.skin_temp_c - before.skin_contact_c < 1      # metal: feels like the surface
    assert after.skin_temp_c - after.skin_contact_c > 4        # plastic: far cooler to a brief touch


def test_the_tower_is_never_skin_limited_in_contact_mode():
    from app.models import Shell

    cfg = AW_DESKTOP.model_copy(update={
        "shell": Shell(palm_rest="aluminium"), "skin_cap_mode": "contact"})
    trace, _, _ = run(Scenario(config=cfg, workload=STRESS, duration_s=600))
    assert all(s.pl_state != "skin-limited" and not s.on_lap for s in trace)
    assert trace[-1].skin_contact_c is not None


def test_the_api_serves_the_new_constants_as_estimates_with_sources():
    """DCI-064 and DCI-105 through the wire: K and the room are flagged as
    estimates with their source text, the old quadratic's constants are gone,
    every material row says where it came from, and the touch-limit table is
    marked as not enforced."""
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    body = client.get("/api/constants").json()
    consts = body["constants"]
    for name in ("fan_noise_k_db", "room_dba", "fan_noise_max_dba", "skin_ref_c"):
        assert consts[name]["estimated"] is True and consts[name]["source"].startswith("estimate"), name
    assert "40" in consts["fan_noise_k_db"]["blurb"] and "60" in consts["fan_noise_k_db"]["blurb"]
    assert "noise_span_dba" not in consts and "noise_floor_dba" not in consts
    mats = body["shellMaterials"]
    assert set(mats) == {"aluminium", "magnesium-alloy", "glass", "abs", "skin"}
    assert all(m["source"] for m in mats.values())
    assert [k for k, m in mats.items() if not m["estimated"]] == ["aluminium"]
    assert body["touchLimitsEnforced"] is False and "not opened" in body["touchLimitsSource"]
    sim = client.get("/api/simulate").json()
    assert sim["roomDba"] == 20
    assert sim["trace"][0]["skinContactC"] is None and sim["trace"][0]["onLap"] is False
    ids = [e["id"] for e in client.get("/api/explain").json()]
    assert ids[-2:] == ["fan-noise", "contact-temperature"]
