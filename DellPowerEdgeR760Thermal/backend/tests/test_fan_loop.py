"""DCI-098: why the fans hunt.

The default fan law is an integral controller; its ring is predicted from
the engine's own plant gain and no gain makes it settle sooner. The PI
options are opt-in: the default trace is untouched (golden digests), and
under the scheduled PI every guided scenario meets the spec's acceptance
list."""

from __future__ import annotations

import pytest

from app import engine, fanloop
from app.constants import CONSTANTS
from app.engine import die_steady, fan_loop, simulate, _cpu_power, _drive_power, _gpu_power
from app.models import Environment, Scenario, ServerConfig
from app.presets import AI_TRAINING, CONFIG_PRESETS, GUIDED_SCENARIOS, HPC
from twinkit.fancontrol import central_difference, count_reversals, margins, scheduled_gain
from twinkit.testing import assert_engine_is_pure

BY_ID = {g.id: g for g in GUIDED_SCENARIOS}


def _with(scenario: Scenario, **cfg) -> Scenario:
    return scenario.model_copy(update={"config": scenario.config.model_copy(update=cfg)})


def _fan_kj(trace) -> float:
    return sum(s.fan_power_w for s in trace) / 1000.0


def test_modules_are_pure():
    assert_engine_is_pure(fanloop)


def test_default_settings_are_not_serialized():
    cfg = ServerConfig()
    dumped = cfg.model_dump(by_alias=True)
    assert "fanController" not in dumped and "sensorLagS" not in dumped
    assert "fanLagS" not in dumped
    pi = ServerConfig(fan_controller="pi").model_dump(by_alias=True)
    assert pi["fanController"] == "pi" and pi["sensorLagS"] == 0 and pi["fanLagS"] == 0
    # Reading accepts both forms.
    assert ServerConfig.model_validate(pi).fan_controller == "pi"


def test_explicit_integral_is_the_default_trace():
    s = BY_ID["kill-a-fan"].scenario
    a, _, _ = simulate(s)
    b, _, _ = simulate(_with(s, fan_controller="integral", sensor_lag_s=0, fan_lag_s=0))
    assert a == b


def test_kill_a_fan_ring_period_is_predicted_within_ten_percent():
    _, p = fanloop.compare(BY_ID["fans-hunt"].scenario)
    assert p.period_s is not None and p.measured_period_s is not None
    assert p.measured_period_s == pytest.approx(p.period_s, rel=0.10)
    # The spec's derivation: 5 fans at 67.1 %, g ≈ 0.67 K per point, 19.5 s.
    assert p.fan_rpm_pct == pytest.approx(67.1, abs=0.05)
    assert p.plant_gain_k_per_pct == pytest.approx(0.672, abs=0.005)
    assert p.period_s == pytest.approx(19.5, abs=0.1)
    assert p.pole_modulus == pytest.approx((1 - 1 / 20) ** 0.5, abs=1e-4)
    assert p.envelope_settle_s == pytest.approx(152.5, abs=0.1)


@pytest.fixture
def restore_kp():
    kp = CONSTANTS["fan_kp"].value
    yield
    CONSTANTS["fan_kp"].value = kp


@pytest.mark.parametrize("kp", [1.5, 6.0, 12.0])
def test_no_gain_settles_the_integral_loop_sooner(kp, restore_kp):
    """Halving or quadrupling kp changes the period (as predicted) but not
    when the fans stop moving: the decay is √(1 − DT/τ) per tick for any kp."""
    base, _ = fanloop.compare(BY_ID["fans-hunt"].scenario)
    CONSTANTS["fan_kp"].value = kp
    runs, p = fanloop.compare(BY_ID["fans-hunt"].scenario)
    assert p.measured_period_s == pytest.approx(p.period_s, rel=0.10)
    assert abs(runs[0].settled_at_s - base[0].settled_at_s) <= 15
    assert runs[0].reversals >= 25


@pytest.mark.parametrize("g", GUIDED_SCENARIOS, ids=[g.id for g in GUIDED_SCENARIOS])
def test_scheduled_pi_meets_the_acceptance_list(g):
    base, _, _ = simulate(g.scenario)
    trace, _, summary = simulate(_with(g.scenario, fan_controller="pi"))
    assert count_reversals([s.fan_rpm_pct for s in trace]) <= 5
    # Under a power cap (TI-104) the two laws leave the processors different
    # watts, so their fan energies are not like for like.
    if g.scenario.power_cap_w is None:
        assert _fan_kj(trace) <= 1.01 * _fan_kj(base)
    if g.id == "350w-problem":
        assert summary.throttle_seconds <= 25


# What the narration of "Why the fans hunt" and the README quote.
def test_fans_hunt_narration_numbers():
    runs, p = fanloop.compare(BY_ID["fans-hunt"].scenario)
    by = {r.controller: r for r in runs}
    assert by["integral"].reversals == 44
    assert by["pi"].reversals == 2
    assert by["integral"].fan_energy_kj == 13.77
    assert by["pi"].fan_energy_kj == 12.86
    assert round(100 * (1 - 12.86 / 13.77)) == 7
    lagged = {m.controller: m for m in p.margins if m.lags != "none"}
    assert lagged["integral"].phase_margin_deg == pytest.approx(-55.2, abs=0.1)
    assert not lagged["integral"].stable
    assert lagged["pi"].phase_margin_deg > 60 and lagged["pi-fixed"].phase_margin_deg > 60
    text = " ".join(BY_ID["fans-hunt"].narration)
    for quoted in ("19.5 s", "152 s", "67.1%", "12.86 kJ", "13.77", "44"):
        assert quoted in text


def test_with_lags_the_integral_loop_hunts_and_the_pi_settles():
    s = _with(BY_ID["fans-hunt"].scenario, sensor_lag_s=2, fan_lag_s=3)
    integ, _, _ = simulate(s)
    pi, _, _ = simulate(_with(s, fan_controller="pi"))
    tail_i = [x.fan_rpm_pct for x in integ[-120:]]
    tail_p = [x.fan_rpm_pct for x in pi[-120:]]
    # Still swinging by more than ten points two minutes before the end…
    assert max(tail_i) - min(tail_i) > 10
    assert count_reversals(tail_i) >= 6
    # …while the PI has stopped moving.
    assert max(tail_p) - min(tail_p) < 0.5
    assert count_reversals([x.fan_rpm_pct for x in pi]) <= 8


def test_with_lags_the_350w_build_shuts_down_under_the_integral_law_only():
    s = _with(BY_ID["350w-problem"].scenario, sensor_lag_s=2, fan_lag_s=3)
    _, _, integ = simulate(s)
    _, _, pi = simulate(_with(s, fan_controller="pi"))
    assert integ.shutdown
    assert not pi.shutdown


@pytest.mark.parametrize("preset", CONFIG_PRESETS, ids=[p.id for p in CONFIG_PRESETS])
def test_scheduled_pi_keeps_45_degrees_with_lags_at_every_speed(preset):
    """At an equilibrium the scheduled PI's gain is λ / ĝ at the current
    speed. With a 2 s sensor and 3 s fan lag its phase margin stays above
    45° from the floor to 100 %, on 6 or 5 fans, for every preset build."""
    cfg = preset.config.model_copy(update={"fan_controller": "pi"})
    wl = AI_TRAINING if cfg.gpus_double_wide else HPC
    env = Environment()
    C = engine.C
    cpu = _cpu_power(cfg, wl.cpu_pct / 100, False, 1.0)
    gpu = _gpu_power(cfg, wl.gpu_pct / 100, 1.0)
    dimm = cfg.dimms * (C("dimm_idle_w")
                        + (C("dimm_active_w") - C("dimm_idle_w")) * wl.mem_pct / 100)
    drv = _drive_power(cfg, wl.storage_pct / 100)
    floor = C("fan_floor_gpu_pct") if cfg.gpus_double_wide else C("fan_floor_pct")
    loop = fan_loop(cfg)
    worst = 180.0
    for fans in (6, 5):
        for owner_gpu in ((False, True) if cfg.gpus_double_wide else (False,)):
            def f(u):
                d = die_steady(cfg, env, u, fans, env.inlet_c, None, cpu, dimm, gpu,
                               cfg.io_card_w, drv)
                return d.t_gpu_ss if owner_gpu else d.t_cpu_ss
            for i in range(41):
                u = floor + (100 - floor) * i / 40
                g = central_difference(f, u, C("fan_ghat_delta_pct"))
                m = margins("pi", scheduled_gain(loop, g), g, C("cpu_tau"),
                            sensor_lag_s=2, fan_lag_s=3)
                worst = min(worst, m["phase_margin_deg"])
    assert worst >= 45.0


def test_fanloop_endpoint():
    from fastapi.testclient import TestClient

    from app.main import app

    body = BY_ID["fans-hunt"].scenario.model_dump(by_alias=True)
    r = TestClient(app).post("/api/fanloop?level=1", json=body)
    assert r.status_code == 200
    data = r.json()
    assert [x["controller"] for x in data["runs"]] == ["integral", "pi", "pi-fixed"]
    assert len(data["runs"][0]["fanRpmPct"]) == 601
    assert data["note"]
    # The simulate answer is the same whether or not anyone asked for this.
    assert TestClient(app).post("/api/simulate", json=body).status_code == 200
