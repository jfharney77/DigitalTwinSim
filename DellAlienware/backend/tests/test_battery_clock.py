"""The battery clock (DCI-404) and the granted budget (DCI-401).

With the clock off the trace is what it always was (test_diagnostics pins its
digest). With it on, the percent moves by one energy rule, and the
hybrid-endurance trace answers how long the pack can supplement the adapter.
"""

from __future__ import annotations

import itertools

import pytest
from fastapi.testclient import TestClient

from app import endurance
from app.catalog import PROFILES
from app.endurance import (
    ENDURANCE_ID,
    MARKS_MIN,
    analyze_endurance,
    endurance_inputs,
    simulate_endurance,
)
from app.engine import (
    CLOCK_DT_S,
    ETA_CHARGE,
    ETA_DISCHARGE,
    HOLD_BAND_PCT,
    HYBRID_FLOOR_PCT,
    THROTTLED_CPU_W,
    THROTTLED_GPU_W,
    clock_delta_pct,
    simulate,
)
from app.main import app
from app.models import Scenario
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)

SWEEP = [
    (p, a, Scenario(profile_id=p.id, adapter_id=a.id, start_battery_pct=start,
                    thermal_mode=mode, workload=load))
    for p in PROFILES.values()
    for a in p.adapters
    for mode, load, start in itertools.product(
        ["quiet", "balanced", "performance", "fullSpeed"],
        ["idle", "gaming", "fullLoad"],
        [0, 5, 15, 21, 40, 80, 100],
    )
]


def _m18(adapter_id: str, load: str, start: float = 40, mode: str = "performance"):
    p = PROFILES["m18-r2"]
    a = next(x for x in p.adapters if x.id == adapter_id)
    return p, a, Scenario(profile_id=p.id, adapter_id=a.id, start_battery_pct=start,
                          thermal_mode=mode, workload=load)


# --- the duration table ---------------------------------------------------------


def test_the_duration_table_is_pinned():
    """Seconds per step, derived from the per-step constants on the 97 Wh pack
    with the two 0.95 estimates: e.g. bulk charge, 0.2 %/W x 0.97 Wh/% / 0.95 =
    0.2042 h."""
    assert ETA_CHARGE == 0.95 and ETA_DISCHARGE == 0.95
    assert CLOCK_DT_S == {
        "s0-unplugged": 0.0,
        "s1-ac-convert": 1.0,
        "s2-plug-detect": 1.0,
        "s3-psid-handshake": 2.0,
        "s4-power-budget": 1.0,
        "s5-power-path": 1.0,
        "s6-charge-disabled": 1.0,
        "s7-full-hold": 1.0,
        "s6-precharge": 918.9,
        "s6-charge-cc-1": 735.2,
        "s6-charge-cc-2": 735.2,
        "s6-charge-cv": 350.1,
        "run": 73.5,
        "run-hybrid": 99.5,
    }


def test_the_clock_reproduces_the_per_step_percents_on_the_m18_r2():
    """The durations were chosen so that the rule gives today's percents."""
    p = PROFILES["m18-r2"]
    for a in p.adapters:
        for mode, load, start in itertools.product(
            ["quiet", "performance", "fullSpeed"], ["idle", "gaming", "fullLoad"],
            [0, 5, 40, 80, 100],
        ):
            sc = Scenario(profile_id=p.id, adapter_id=a.id, start_battery_pct=start,
                          thermal_mode=mode, workload=load)
            off = simulate(p, a, sc)
            on = simulate(p, a, sc, clock=True)
            assert len(off) == len(on)
            for x, y in zip(off, on):
                assert y.battery_pct == pytest.approx(x.battery_pct, abs=0.1), x.stage_id
                assert (x.stage_id, x.ac_w, x.system_w, x.charge_w, x.battery_w) == (
                    y.stage_id, y.ac_w, y.system_w, y.charge_w, y.battery_w)


# --- clock off / clock on ---------------------------------------------------------


def test_clock_off_carries_no_time():
    for p, a, sc in SWEEP:
        for s in simulate(p, a, sc):
            assert s.dt_s is None and s.elapsed_s is None


def test_clock_on_every_step_moves_by_the_energy_rule():
    """Replayed from the start level, the rule lands on every emitted percent.
    The wire rounds watts and percent to 0.1, so the replay is held to 0.1%
    over the whole trace; the rule itself is exact (the next test). The only
    clamps are the engine's own: the 94% hold band while charging, 99% on the
    taper, 0%."""
    checked = 0
    for p, a, sc in SWEEP:
        trace = simulate(p, a, sc, clock=True)
        pct = float(sc.start_battery_pct)
        elapsed = 0.0
        for s in trace:
            delta = clock_delta_pct(p.battery.wh, s.charge_w, s.battery_w, s.dt_s)
            if s.charge_w > 0:
                cap = 99.0 if s.stage_id == "s6-charge-cv" else (
                    100.0 if s.stage_id == "s6-precharge" else HOLD_BAND_PCT)
                pct = min(pct + delta, cap)
            else:
                pct = max(pct + delta, 0.0)
            elapsed += s.dt_s
            assert s.battery_pct == pytest.approx(pct, abs=0.1), (sc, s.stage_id)
            assert s.elapsed_s == pytest.approx(elapsed, abs=0.11)
            checked += 1
    assert checked > 8_000


def test_the_rule_is_symmetric_per_watt_hour():
    """Equal seconds, equal watts: charging adds eta_c x the energy and
    draining removes 1/eta_d x it. Nothing else differs, so the 1.5x gap
    between a draining and a charging step is gone."""
    up = clock_delta_pct(97.0, 27.2, 0.0, 600.0)
    down = clock_delta_pct(97.0, 0.0, 27.2, 600.0)
    wh = 27.2 * 600.0 / 3600.0
    assert up == pytest.approx(100 * ETA_CHARGE * wh / 97.0)
    assert down == pytest.approx(-100 * wh / ETA_DISCHARGE / 97.0)
    assert -down / up == pytest.approx(1 / (ETA_CHARGE * ETA_DISCHARGE))
    assert clock_delta_pct(97.0, 0.0, 0.0, 600.0) == 0.0
    assert clock_delta_pct(97.0, 50.0, 0.0, 0.0) == 0.0


def test_energy_identity_holds_with_the_clock_on():
    for p, a, sc in SWEEP:
        for s in simulate(p, a, sc, clock=True, session_min=120.0):
            assert s.ac_w == pytest.approx(s.system_w + s.charge_w - s.battery_w, abs=0.05)
            assert s.ac_w <= a.watts + 0.05
            assert s.dt_s >= 0


def test_endurance_needs_the_clock():
    p, a, sc = _m18("barrel-280", "fullLoad")
    with pytest.raises(ValueError):
        simulate(p, a, sc, endurance_min=(30.0,))


# --- hybrid-endurance ---------------------------------------------------------------


def _endurance():
    p, a, sc = endurance_inputs(PROFILES)
    trace = simulate_endurance(p, a, sc)
    return p, a, sc, trace, analyze_endurance(p, a, sc, trace)


def test_endurance_script_is_the_m18_r2_on_280_w_at_full_load():
    p, a, sc, _, _ = _endurance()
    assert (p.id, a.id, a.watts, sc.workload, sc.thermal_mode, sc.start_battery_pct) == (
        "m18-r2", "barrel-280", 280.0, "fullLoad", "performance", 40.0)


def test_endurance_reaches_the_floor_in_133_minutes_then_throttles():
    p, a, sc, trace, summary = _endurance()
    onset = next(s for s in trace if s.hybrid)
    assert onset.stage_id == "s9-hybrid"
    assert (onset.battery_pct, onset.battery_w, onset.system_w) == (85.4, 27.2, 307.2)
    # 65.4% of 97 Wh
    assert summary.hybrid_wh_to_floor == pytest.approx(63.44, abs=0.005)
    # 63.44 Wh x 0.95 / 27.2 W
    assert summary.hybrid_minutes_to_floor == pytest.approx(132.9, abs=0.05)
    assert summary.hybrid_minutes_to_floor == pytest.approx(133.0, abs=0.5)
    assert summary.hybrid_minutes_ideal == pytest.approx(139.9, abs=0.05)
    assert summary.eta_discharge == 0.95
    # (280 - 25) / (133.45 + 148.75)
    assert summary.throttle_scale == pytest.approx(0.9036, abs=0.0002)

    marks = [s for s in trace if s.stage_id.startswith("s10-hybrid-") and s.hybrid]
    assert [s.stage_id for s in marks] == [
        f"s10-hybrid-{m:g}m" for m in MARKS_MIN] + ["s10-hybrid-at-floor"]
    minutes = [(s.elapsed_s - onset.elapsed_s) / 60 for s in marks]
    assert minutes == pytest.approx([30, 60, 90, 120, 132.9], abs=0.05)
    assert [s.battery_pct for s in marks] == [70.6, 55.9, 41.1, 26.4, 20.0]
    for s in marks:
        assert (s.battery_w, s.ac_w, s.system_w, s.charge_w) == (27.2, 280.0, 307.2, 0.0)
        # the countdown on each mark agrees with the clock's own arrival
        left = 132.9 - (s.elapsed_s - onset.elapsed_s) / 60
        assert s.minutes_to_floor == pytest.approx(max(left, 0), abs=0.25)
    assert marks[-1].minutes_to_floor == 0

    last = trace[-1]
    assert last.stage_id == "s11-hybrid-floor" and not last.hybrid
    assert (last.cpu_w, last.gpu_w, last.ac_w, last.system_w) == (120.6, 134.4, 280.0, 280.0)
    assert last.battery_w == 0 and last.charge_w == 0
    assert last.battery_pct == HYBRID_FLOOR_PCT
    assert last.cpu_w + last.gpu_w == pytest.approx(255.0, abs=0.05)


def test_endurance_drains_by_the_rule_and_keeps_the_identity():
    p, _, _, trace, _ = _endurance()
    for prev, s in zip(trace, trace[1:]):
        assert s.ac_w == pytest.approx(s.system_w + s.charge_w - s.battery_w, abs=0.05)
        assert s.elapsed_s == pytest.approx(prev.elapsed_s + s.dt_s, abs=0.11)
        if s.stage_id.startswith("s10-hybrid-"):
            delta = clock_delta_pct(p.battery.wh, 0.0, s.battery_w, s.dt_s)
            assert s.battery_pct - prev.battery_pct == pytest.approx(delta, abs=0.1)
    phases = [s.phase for s in trace]
    order = endurance.ENDURANCE_PHASES
    assert phases == sorted(phases, key=order.index)
    assert [s.cycle for s in trace] == list(range(len(trace)))


def test_endurance_endpoint_is_a_fixed_script_and_says_what_is_estimated():
    other = {"scenario": {"profileId": "area51-18", "adapterId": "usbc-100",
                          "startBatteryPct": 90, "thermalMode": "quiet",
                          "workload": "idle"}}
    r = client.post(f"/api/simulate?scenario={ENDURANCE_ID}", json=other)
    assert r.status_code == 200
    body = r.json()
    assert body["profile"]["id"] == "m18-r2" and body["adapter"]["id"] == "barrel-280"
    assert body["traceScenario"]["id"] == ENDURANCE_ID
    assert body["traceScenario"]["kind"] == "what-if"
    assert "estimate" in body["traceScenario"]["illustrative"]
    assert body["summary"]["hybridMinutesToFloor"] == 132.9
    assert body["summary"]["throttleScale"] == 0.9036
    assert any("estimated 95%" in n for n in body["summary"]["notes"])
    assert body["viz"] is not None and body["hybridTable"] == []
    stages = [s["stageId"] for s in body["trace"]]
    assert stages[-6:] == ["s10-hybrid-30m", "s10-hybrid-60m", "s10-hybrid-90m",
                           "s10-hybrid-120m", "s10-hybrid-at-floor", "s11-hybrid-floor"]
    for s in body["trace"]:
        if s["stageId"].startswith("s10-hybrid-"):
            assert "estimate" in s["description"], s["stageId"]
    easy = client.post(f"/api/simulate?scenario={ENDURANCE_ID}&level=1", json=other).json()
    assert easy["trace"][-1]["description"] != body["trace"][-1]["description"]
    assert [s["batteryPct"] for s in easy["trace"]] == [s["batteryPct"] for s in body["trace"]]


def test_plug_in_response_has_no_endurance_fields():
    _, _, sc = _m18("barrel-280", "fullLoad")
    body = client.post("/api/simulate", json={"scenario": sc.model_dump(by_alias=True)}).json()
    assert "traceScenario" not in body
    assert "hybridMinutesToFloor" not in body["summary"]
    assert all(s["dtS"] is None and s["elapsedS"] is None for s in body["trace"])


def test_endurance_module_is_pure():
    assert_engine_is_pure(endurance)


# --- the granted budget (DCI-401) -----------------------------------------------------


def test_budget_is_the_rating_or_the_capped_draw_at_steady():
    for adapter_id, budget, ceiling in [
        ("barrel-280", 280.0, 90.0), ("barrel-360", 360.0, 90.0),
        ("barrel-unknown", 60.0, 0.0),
    ]:
        p, a, sc = _m18(adapter_id, "fullLoad")
        last = simulate(p, a, sc)[-1]
        assert (last.budget_w, last.charge_ceiling_w) == (budget, ceiling)


def test_the_six_rows_the_budget_drawing_is_specified_on():
    """adapter, workload -> acW, batteryW, chargeW at steady (m18 R2,
    performance, from 40%). frontend/src/budgetGlyphs.test.ts uses these."""
    rows = {
        ("barrel-280", "fullLoad"): (280.0, 27.2, 0.0),
        ("barrel-360", "fullLoad"): (360.0, 0.0, 52.8),
        ("barrel-360", "gaming"): (343.8, 0.0, 90.0),
        ("barrel-280", "gaming"): (280.0, 0.0, 26.2),
        ("barrel-unknown", "fullLoad"): (60.0, 0.0, 0.0),
    }
    for (adapter_id, load), want in rows.items():
        p, a, sc = _m18(adapter_id, load)
        last = simulate(p, a, sc)[-1]
        assert (last.ac_w, last.battery_w, last.charge_w) == want, (adapter_id, load)
    p, a, sc = _m18("barrel-360", "gaming")
    bulk = next(s for s in simulate(p, a, sc) if s.stage_id == "s6-charge-cc-1")
    assert (bulk.ac_w, bulk.charge_w) == (93.0, 90.0)


def test_budget_is_zero_until_the_handshake_is_over_and_never_exceeded_after():
    for p, a, sc in SWEEP:
        cap = a.watts if a.recognized else p.idle_w + THROTTLED_CPU_W + THROTTLED_GPU_W
        for s in simulate(p, a, sc, session_min=120.0):
            if s.phase in ("off", "detect", "handshake"):
                assert s.budget_w == 0 and s.charge_ceiling_w == 0
                continue
            assert s.budget_w == cap
            assert s.ac_w <= s.budget_w + 0.05, (sc, s.stage_id)
            assert s.charge_w <= s.charge_ceiling_w + 0.05, (sc, s.stage_id)
            if not a.recognized:
                assert s.charge_ceiling_w == 0


def test_the_diagnostics_walk_carries_neither():
    _, _, sc = _m18("barrel-280", "gaming")
    body = client.post("/api/simulate?scenario=charge-taper-diagnostics",
                       json={"scenario": sc.model_dump(by_alias=True)}).json()
    for s in body["trace"]:
        for key in ("dtS", "elapsedS", "budgetW", "chargeCeilingW"):
            assert key not in s
