"""DCI-300: bringing the rack back after an outage.

The spec's four pinned numbers are recomputed here with plain arithmetic, and
the engine is run both ways (every outlet together, and on the planner's
delays). Dell's figure read for this work is 25 A per supply, which the spec
did not list: k is 2 there, pinned beside the spec's 20, 30 and 50 A rows.
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import restart as rst
from app.constants import CONSTANTS
from app.engine import simulate
from app.main import app as api
from app.models import PowerOnProfile, RackConfig, RackLoad, Scenario, SimEvent
from app.presets import EXPLAINS, GUIDED_SCENARIOS, RESTORE_ALL_AT_ONCE, RESTORE_STAGGERED
from twinkit.testing import assert_deterministic, assert_engine_is_pure

I_MAG = 5 * 16
M = 1.25
OUTAGE = [SimEvent(at_s=5, action="utility-fail"),
          SimEvent(at_s=120, action="utility-restore")]


def rack(specs, plan="all-at-once", profile=PowerOnProfile(), **cfg) -> RackConfig:
    loads = [RackLoad(label=lbl, power_w=w, phase=p, power_on=profile)
             for lbl, w, p in specs]
    while len(loads) < 8:
        loads.append(RackLoad(label=f"Empty {len(loads) + 1}", power_w=0, phase="C"))
    # A pack that is flat within seconds, so the restore is a cold one.
    base = dict(ups_nameplate_wh=500, ups_age_years=4, start_charge_pct=2)
    return RackConfig(loads=loads, restart_plan=plan, **{**base, **cfg})


def run(config: RackConfig, duration: int = 300, events=OUTAGE):
    return simulate(Scenario(config=config, duration_s=duration, events=events))


def guided(scenario_id: str):
    return next(g for g in GUIDED_SCENARIOS if g.id == scenario_id)


def test_the_module_is_pure():
    assert_engine_is_pure(rst)


# --- The four pinned numbers --------------------------------------------------

@pytest.mark.parametrize("i_pk,k", [(20, 3), (30, 2), (50, 1), (25, 2), (55, 1)])
def test_supplies_per_window(i_pk, k):
    assert math.floor(I_MAG / (M * i_pk)) == k
    assert rst.supplies_per_window(I_MAG, i_pk, M) == k


def test_k_is_exact_where_the_division_is():
    # 80 / (1.25 x 16) is 4, and must not read as 3 from rounding.
    assert rst.supplies_per_window(80, 16, 1.25) == 4
    assert rst.supplies_per_window(80, 100, 1.25) == 0


def test_eight_supplies_at_k_2_restore_in_three_seconds():
    assert rst.restore_seconds(8, 2, 1.0) == 3.0
    cfg = rack([(f"Web {i}", 100, "A") for i in range(1, 9)], plan="staggered",
               profile=PowerOnProfile(inrush_peak_a=30))
    delays = rst.plan(cfg, [ld.phase for ld in cfg.loads], I_MAG, M, 1.0)
    assert sorted(delays.values()) == [0, 0, 1, 1, 2, 2, 3, 3]
    _, _, summary = run(cfg)
    assert summary.restart.restore_s == 3.0
    assert summary.restart.breakers[0].per_window == 2


def test_the_boot_trip_threshold_is_1_29_for_90_s():
    threshold = CONSTANTS["breaker_i2t_threshold"].value
    assert threshold == 60
    L = rst.boot_trip_multiple(threshold, 90)
    assert L == pytest.approx(math.sqrt(1 + 60 / 90))
    assert round(L, 2) == 1.29
    # At a boot draw of 1.3 times steady, the steady load that trips is 99%.
    assert round(100 * L / 1.3) == 99


def test_no_group_in_any_plan_exceeds_the_margin():
    for i_pk in (20, 25, 30, 50):
        for n_a in range(1, 9):
            specs = [(f"Web {i}", 100, "A" if i <= n_a else "B") for i in range(1, 9)]
            cfg = rack(specs, plan="staggered", profile=PowerOnProfile(inrush_peak_a=i_pk))
            phases = [ld.phase for ld in cfg.loads]
            delays = rst.plan(cfg, phases, I_MAG, M, 1.0)
            k = rst.supplies_per_window(I_MAG, i_pk, M)
            for key, by_delay in rst.groups(cfg, phases, delays).items():
                n = sum(len(g) for g in by_delay.values())
                for grp in by_delay.values():
                    assert rst.coincident_peak(cfg, grp) <= I_MAG / M
                # Optimal on every phase: groups of k, none skipped.
                assert max(by_delay) == rst.restore_seconds(n, k, 1.0), (i_pk, key)


# --- The planner ---------------------------------------------------------------

def test_roles_come_from_the_label():
    assert rst.role_of("Switch 1") == "network"
    assert rst.role_of("Storage 2") == "storage"
    assert rst.role_of("NAS") == "storage"
    assert rst.role_of("GPU 1") == "compute"
    assert rst.role_of("DB 1") == "compute"


def test_network_then_storage_then_compute_heavier_first():
    cfg = rack([("App 1", 300, "A"), ("Web 1", 500, "A"), ("Storage 1", 200, "A"),
                ("Switch 1", 100, "A"), ("App 2", 300, "A")], plan="staggered")
    delays = rst.plan(cfg, [ld.phase for ld in cfg.loads], I_MAG, M, 1.0)
    # Switch and storage first; Web 1 (500 W) before the 300 W boxes.
    assert delays == {3: 0, 2: 0, 1: 1, 0: 1, 4: 2}


def test_two_pdus_keep_every_breaker_within_k():
    cfg = rack(
        [("Web 1", 200, "A"), ("Web 2", 200, "A"), ("Web 3", 200, "A"),
         ("Web 4", 200, "A")], plan="staggered", second_feed=True)
    cfg.loads[3].cords = 1
    cfg.loads[3].feed = "B"
    phases = [ld.phase for ld in cfg.loads]
    delays = rst.plan(cfg, phases, I_MAG, M, 1.0)
    for by_delay in rst.groups(cfg, phases, delays).values():
        assert all(len(g) <= 2 for g in by_delay.values())
    # PDU B phase A has four supplies (three dual-corded and the single).
    assert len([i for i in delays if "B" in rst.cords_of(cfg, i)]) == 4


def test_the_profile_defaults_are_the_constants_table():
    p = PowerOnProfile()
    for name in ("inrush_peak_a", "inrush_ms", "boot_multiplier", "boot_s"):
        assert getattr(p, name) == CONSTANTS[name].value
    assert CONSTANTS["inrush_peak_a"].estimated is False
    assert "dl.dell.com" in CONSTANTS["inrush_peak_a"].source
    for name in ("restart_margin", "restart_gap_s", "boot_multiplier", "boot_s"):
        assert CONSTANTS[name].estimated is True, name
        assert "estimate" in CONSTANTS[name].source


# --- The engine ---------------------------------------------------------------

def test_defaults_leave_the_wire_as_it_was():
    cfg = RackConfig()
    dumped = cfg.model_dump(by_alias=True)
    assert "restartPlan" not in dumped
    assert all("powerOn" not in ld and "onDelayS" not in ld for ld in dumped["loads"])
    _, _, summary = simulate(Scenario(events=OUTAGE))
    assert "restart" not in summary.model_dump(by_alias=True)


def test_a_rack_without_profiles_restarts_as_it_always_did():
    plain = rack([("Web 1", 300, "A"), ("Web 2", 300, "A")])
    for ld in plain.loads:
        ld.power_on = None
    staggered = plain.model_copy(update={"restart_plan": "staggered"})
    a, b = run(plain), run(staggered)
    assert [s.model_dump() for s in a[0]] == [s.model_dump() for s in b[0]]
    assert a[2].restart is None and b[2].restart is None
    after = a[0][121]
    assert after.rack_powered and after.phase_a_w == 600


def test_all_at_once_trips_when_the_sum_exceeds_the_instant_trip():
    # Four supplies: 100 A against 80 A. Three: 75 A, which holds.
    four = rack([(f"Web {i}", 200, "A") for i in range(1, 5)])
    trace, log, summary = run(four)
    assert summary.restart.tripped_on_restore == ["A"]
    assert trace[119].tripped_phases == [] and trace[120].tripped_phases == ["A"]
    assert trace[120].phase_a_w == 0
    assert any(e.t == 120 and "tripped instantly on the restore" in e.message
               and "100 A" in e.message and "80 A" in e.message for e in log)
    three = rack([(f"Web {i}", 200, "A") for i in range(1, 4)])
    assert run(three)[2].tripped_phases == []


def test_a_sum_equal_to_the_trip_holds():
    # The spec's rule is "exceeds": 4 x 20 A = 80 A does not trip.
    cfg = rack([(f"Web {i}", 200, "A") for i in range(1, 5)],
               profile=PowerOnProfile(inrush_peak_a=20))
    assert run(cfg)[2].tripped_phases == []


@pytest.mark.parametrize("i_pk", [20, 25, 30, 50, 55, 79])
@pytest.mark.parametrize("model", ["i2t", "thermal"])
def test_the_staggered_plan_never_trips_on_inrush(i_pk, model):
    specs = [(f"Web {i}", 150, "A" if i <= 5 else "B") for i in range(1, 9)]
    profile = PowerOnProfile(inrush_peak_a=i_pk)
    together = run(rack(specs, profile=profile, breaker_model=model))
    staggered = run(rack(specs, plan="staggered", profile=profile, breaker_model=model))
    assert "A" in together[2].restart.tripped_on_restore     # 5 x 20 A = 100 A
    assert staggered[2].restart.tripped_on_restore == []
    assert staggered[2].tripped_phases == []
    assert all(b.worst_peak_a <= I_MAG for b in staggered[2].restart.breakers)


def test_outlets_draw_nothing_until_their_delay_then_boot_then_settle():
    cfg = rack([("Web 1", 400, "A"), ("Web 2", 400, "A"), ("Web 3", 400, "A")],
               plan="staggered")
    trace, _, summary = run(cfg, duration=300)
    assert [o.delay_s for o in summary.restart.outlets] == [0, 0, 1]
    assert trace[119].phase_a_w == 0
    assert trace[120].phase_a_w == pytest.approx(2 * 400 * 1.3)
    assert trace[121].phase_a_w == pytest.approx(3 * 400 * 1.3)
    assert trace[209].phase_a_w == pytest.approx(3 * 400 * 1.3)
    assert trace[210].phase_a_w == pytest.approx(400 + 2 * 400 * 1.3 - 400 * 0.3 * 1)
    assert trace[211].phase_a_w == 1200
    # Conservation holds through the boot: outlets = phases = PDU input.
    for s in trace:
        outlets = sum(v for k, v in s.region_watts.items() if k.startswith("load-"))
        assert outlets == pytest.approx(s.phase_a_w + s.phase_b_w + s.phase_c_w, abs=0.2)
        assert s.pdu_input_w == pytest.approx(outlets, abs=0.2)


def test_an_outlets_own_delay_is_used_when_the_plan_is_all_at_once():
    cfg = rack([(f"Web {i}", 200, "A") for i in range(1, 5)])
    cfg.loads[2].on_delay_s = 3
    cfg.loads[3].on_delay_s = 3
    trace, _, summary = run(cfg)
    assert summary.restart.tripped_on_restore == []
    assert trace[122].phase_a_w == pytest.approx(2 * 200 * 1.3)
    assert trace[123].phase_a_w == pytest.approx(4 * 200 * 1.3)


def _boot_run(watts_each: float, model: str = "i2t", **cfg):
    # Three supplies on phase A (75 A of inrush, no magnetic trip).
    return run(rack([(f"Web {i}", watts_each, "A") for i in (1, 2, 3)],
                    breaker_model=model, **cfg), duration=400)


def test_the_boot_surge_trips_only_a_phase_already_at_99_percent():
    rating_w = 16 * 230 * 0.98                      # 3,606.4 W
    # 99.5% of rating: 1.2935 x during the boot, and (L^2 - 1) x 90 = 60.6.
    trace, log, summary = _boot_run(0.995 * rating_w / 3)
    assert summary.tripped_phases == ["A"]
    assert summary.restart.tripped_on_restore == []          # thermal, not inrush
    tripped_at = next(s.t for s in trace if s.tripped_phases)
    assert 120 + 85 <= tripped_at <= 120 + 90
    assert any("sustained 129% of rating" in e.message for e in log)
    # 98%: 1.274 x, 56.1 of the 60 needed. It rides the boot out.
    assert _boot_run(0.98 * rating_w / 3)[2].tripped_phases == []


def test_the_thermal_breaker_rides_the_boot_out_at_full_rating():
    """DCI-113's two-body breaker on the same boot. The spec expected it to
    agree with I2t (a trip from 99% of rating); the engine's breaker is slower:
    a phase at 100% of rating boots at 130% for 90 s and reaches 0.70 of its
    trip line settled-warm, 0.40 from cold. It does not trip."""
    rating_w = 16 * 230 * 0.98
    warm = _boot_run(rating_w / 3, "thermal")[2]
    cold = _boot_run(rating_w / 3, "thermal", breaker_preload_pct=0)[2]
    assert warm.tripped_phases == [] and cold.tripped_phases == []
    assert warm.worst_breaker_theta == pytest.approx(0.704, abs=0.002)
    assert cold.worst_breaker_theta == pytest.approx(0.405, abs=0.002)
    assert warm.worst_breaker_theta > cold.worst_breaker_theta
    assert warm.restart.boot_trip_multiple is None      # an I2t figure only
    # The same phase on the I2t model trips.
    assert _boot_run(rating_w / 3)[2].tripped_phases == ["A"]


def test_a_restore_that_finds_the_rack_still_up_has_no_transient():
    # A full pack carries the two minutes: no supply lost power.
    cfg = rack([(f"Web {i}", 200, "A") for i in range(1, 5)],
               ups_nameplate_wh=2000, ups_age_years=0, start_charge_pct=100)
    trace, _, summary = run(cfg)
    assert summary.tripped_phases == []
    assert summary.restart.restored_at_s is None
    assert all(s.phase_a_w == 800 for s in trace)


def test_determinism():
    assert_deterministic(lambda: run(RESTORE_STAGGERED)[0])


# --- The shipped scenarios ------------------------------------------------------

def test_the_guided_pair():
    together = simulate(guided("the-restore-not-the-outage").scenario)
    staggered = simulate(guided("staggered-restore").scenario)
    # The outage itself trips nothing and the pack is flat at t=181.
    assert together[0][239].tripped_phases == []
    assert next(e.t for e in together[1] if "exhausted" in e.message) == 181
    r = together[2].restart
    assert r.restored_at_s == 240 and r.tripped_on_restore == ["A"]
    assert {(b.phase, b.supplies, b.worst_peak_a, b.tripped) for b in r.breakers} == {
        ("A", 5, 125.0, True), ("B", 3, 75.0, False)}
    assert together[0][240].phase_b_w == 1430.0       # 1,100 W x 1.3
    s = staggered[2].restart
    assert s.tripped_on_restore == [] and staggered[2].tripped_phases == []
    assert s.restore_s == 2.0
    assert {(b.phase, b.per_window, b.worst_peak_a, b.restore_s) for b in s.breakers} == {
        ("A", 2, 50.0, 2.0), ("B", 2, 50.0, 1.0)}
    assert [o.label for o in s.outlets if o.delay_s == 0] == [
        "Switch 1", "Storage 1", "DB 1", "DB 2"]
    assert staggered[0][242].phase_a_w == 1885.0      # 1,450 W x 1.3, 52% of rating
    assert staggered[0][242].phase_a_pct == 52.3
    assert staggered[0][-1].phase_a_w == 1450.0
    assert RESTORE_ALL_AT_ONCE.restart_plan == "all-at-once"


def test_the_api_serves_the_scenarios_the_explain_entry_and_the_report():
    client = TestClient(api)
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert "the-restore-not-the-outage" in ids and "staggered-restore" in ids
    entry = next(e for e in client.get("/api/explain").json() if e["id"] == "restore-inrush")
    assert entry["title"] == "Why the restore trips the breaker"
    body = guided("staggered-restore").scenario.model_dump(by_alias=True, mode="json")
    assert body["config"]["restartPlan"] == "staggered"
    assert body["config"]["loads"][0]["powerOn"]["inrushPeakA"] == 25
    out = client.post("/api/simulate", json=body).json()
    restart = out["summary"]["restart"]
    assert restart["restoreS"] == 2.0 and restart["magneticAmps"] == 80
    assert restart["outlets"][0] == {
        "slot": 0, "label": "Switch 1", "phase": "A", "role": "network",
        "delayS": 0.0, "inrushPeakA": 25.0}
    assert set(restart["breakers"][0]) == {
        "feed", "phase", "supplies", "perWindow", "worstGroup", "worstPeakA",
        "restoreS", "tripped"}


def test_the_explain_entry_names_its_estimates_and_its_limit():
    entry = next(e for e in EXPLAINS if e.id == "restore-inrush")
    assert "Estimates" in entry.explanation and "Not modelled" in entry.explanation


# --- The frontend fixture -------------------------------------------------------

FIXTURE = Path(__file__).resolve().parents[2] / "frontend/test/fixtures/restart.json"


def _fixture() -> dict:
    out = {}
    for sid in ("the-restore-not-the-outage", "staggered-restore"):
        _, _, summary = simulate(guided(sid).scenario)
        out[sid] = summary.restart.model_dump(by_alias=True, mode="json")
    return out


def test_the_frontend_fixture_is_the_engines_answer():
    built = _fixture()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.write_text(json.dumps(built, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == built
