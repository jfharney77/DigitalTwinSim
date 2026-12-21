"""DCI-295: when the utility asks the factory to shed load.

The spec's per-GPU table is recomputed here from the closed forms. The
engine applies a request to facility megawatts at the build's own
utilization, so its figures are pinned separately and differ a little: the
spec's 7.1% and 22.7% are per-GPU figures for a 20% GPU-power cut; a 20%
facility cut on the default factory is a 21.2% GPU cut, 7.6% of tokens by
the clock and 24.3% of GPUs parked by shrinking.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import curtail as cu
from app.constants import CONSTANTS
from app.engine import simulate
from app.main import app as api
from app.models import FacilityBlock, ResilienceBlock, Scenario, SimEvent
from app.presets import EXPLAINS, FACTORY, FRONTIER_LLM, GUIDED_SCENARIOS
from twinkit.testing import assert_deterministic, assert_engine_is_pure

IDLE = CONSTANTS["gpu_idle_fraction"].value
ALPHA = CONSTANTS["dvfs_exponent"].value
FLOOR = CONSTANTS["clock_floor_fraction"].value
MEM = 0.3

BASE = Scenario(config=FACTORY, job=FRONTIER_LLM, duration_h=480)


def run(fraction=0.2, method="clock", notice=30, start=300, hours=2, base=BASE):
    scenario = base.model_copy(update={"events": [
        SimEvent(at_h=start, action="curtail", value=fraction,
                 notice_min=notice, method=method),
        SimEvent(at_h=start + hours, action="end-curtail"),
    ]})
    return simulate(scenario)


def test_the_module_is_pure():
    assert_engine_is_pure(cu)


def test_the_constants_are_the_ones_the_spec_used():
    assert (IDLE, ALPHA, FLOOR) == (0.12, 2.5, 0.5)
    assert FRONTIER_LLM.mem_bound_fraction == MEM
    for name in ("gpu_idle_fraction", "dvfs_exponent", "clock_floor_fraction"):
        assert CONSTANTS[name].estimated is True


# --- The spec's table, per GPU at full utilization -----------------------------

@pytest.mark.parametrize("cut,phi,speed,lost,idled", [
    (0.10, 0.953, 0.967, 3.3, 11.4),
    (0.20, 0.902, 0.929, 7.1, 22.7),
    (0.30, 0.846, 0.887, 11.3, 34.1),
    (0.40, 0.785, 0.839, 16.1, 45.5),
    (0.60, 0.633, 0.711, 28.9, 68.2),
])
def test_the_per_gpu_table(cut, phi, speed, lost, idled):
    got = cu.clock_for_cut(cut, IDLE, ALPHA)
    assert got == pytest.approx(phi, abs=0.001)
    # The clock really does deliver the cut.
    assert cu.gpu_power(got, IDLE, ALPHA) == pytest.approx(1 - cut)
    assert cu.step_speed(got, MEM) == pytest.approx(speed, abs=0.001)
    assert 100 * (1 - cu.step_speed(got, MEM)) == pytest.approx(lost, abs=0.06)
    assert 100 * cu.idled_share_for_cut(cut, IDLE) == pytest.approx(idled, abs=0.06)


def test_the_clock_floor():
    assert cu.floor_cut(IDLE, ALPHA, FLOOR) == pytest.approx(0.724, abs=0.001)
    assert cu.gpu_power(FLOOR, IDLE, ALPHA) == pytest.approx(0.2756, abs=0.0001)
    assert cu.step_speed(FLOOR, MEM) == pytest.approx(0.588, abs=0.001)
    assert 100 * (1 - cu.step_speed(FLOOR, MEM)) == pytest.approx(41.2, abs=0.05)
    assert 100 * cu.idled_share_for_cut(0.724, IDLE) == pytest.approx(82.3, abs=0.05)
    # Past the dynamic share no clock delivers the cut.
    assert cu.clock_for_cut(0.9, IDLE, ALPHA) is None
    assert cu.clock_for_cut(1 - IDLE, IDLE, ALPHA) == 0


def test_the_clock_is_about_three_times_cheaper_before_any_restart():
    lost_clock = 1 - cu.step_speed(cu.clock_for_cut(0.2, IDLE, ALPHA), MEM)
    assert cu.idled_share_for_cut(0.2, IDLE) / lost_clock == pytest.approx(3.2, abs=0.05)


# --- The engine ---------------------------------------------------------------

def test_a_run_without_the_event_is_unchanged_and_carries_no_new_key():
    trace, log, summary = simulate(BASE)
    dumped = summary.model_dump(by_alias=True)
    assert "curtailment" not in dumped
    assert all("curtailment" not in s.model_dump(by_alias=True) for s in trace)
    event = SimEvent(at_h=250, action="warm-day", value=0.2).model_dump(by_alias=True)
    assert set(event) == {"atH", "action", "value"}
    curtail = SimEvent(at_h=1, action="curtail", value=0.2, notice_min=30,
                       method="shrink").model_dump(by_alias=True)
    assert curtail["noticeMin"] == 30 and curtail["method"] == "shrink"
    # Hours outside the curtailment are the uncurtailed run's hours.
    cut, _, _ = run()
    for a, b in zip(trace[:300], cut[:300]):
        assert a == b
    assert cut[303].tokens_per_s == trace[303].tokens_per_s
    assert cut[303].facility_mw == trace[303].facility_mw


def test_clock_meets_a_20_percent_request():
    trace, log, summary = run(0.2, "clock")
    c = summary.curtailment
    before = trace[299]
    assert c.baseline_mw == before.facility_mw == 0.8536
    assert c.target_mw == pytest.approx(0.8 * 0.8536, abs=1e-4)
    for s in trace[300:302]:
        assert s.curtailment is not None and s.curtailment.met
        assert s.facility_mw <= c.target_mw + 1e-4
        assert s.power_capped and s.clock_fraction == 0.8949
        # 7.6% on facility MW; the spec's 7.1% is the per-GPU figure.
        assert 100 * (1 - s.tokens_per_s / before.tokens_per_s) == pytest.approx(7.6, abs=0.05)
    assert trace[302].curtailment is None and trace[302].clock_fraction == 1.0
    assert c.met and c.hours == 2 and c.restarts == 0 and c.rewind_b == 0
    assert c.facility_cut_fraction == pytest.approx(0.2, abs=1e-3)
    assert c.gpu_cut_fraction == pytest.approx(0.2123, abs=1e-3)
    assert c.lost_factory_hours == pytest.approx(0.152, abs=0.002)
    assert any("Utility asks for 20% less load, 30 min notice" in e.message for e in log)


def test_the_engines_clock_is_the_closed_form_at_its_own_gpu_cut():
    """The engine solves the clock on facility MW; fed the GPU-power cut it
    ended up making, the per-GPU closed form gives the same clock once the
    build's utilization is put in."""
    trace, _, _ = run(0.2, "clock")
    before, during = trace[299], trace[300]
    peak_mw = 576 * 1200 / 1e6
    dyn_before = before.gpu_mw / peak_mw - IDLE
    dyn_during = during.gpu_mw / peak_mw - IDLE
    assert (dyn_during / dyn_before) ** (1 / ALPHA) == pytest.approx(
        during.clock_fraction, abs=5e-4)
    assert during.tokens_per_s / before.tokens_per_s == pytest.approx(
        cu.step_speed(during.clock_fraction, MEM), abs=1e-4)


def test_shrink_parks_gpus_and_charges_two_restarts():
    trace, log, summary = run(0.2, "shrink", notice=30)
    c = summary.curtailment
    assert c.met and c.restarts == 2 and c.checkpointed_on_notice and c.rewind_b == 0
    # 24.3% parked for a 20% facility cut (21.9% of GPU power); the spec's
    # 22.7% is 0.20 / 0.88 per GPU at full utilization.
    assert c.max_gpus_idled == 140
    assert 100 * 140 / 576 == pytest.approx(24.3, abs=0.05)
    assert trace[300].curtailment.gpus_idled == 140
    assert trace[300].facility_mw <= c.target_mw and trace[301].facility_mw <= c.target_mw
    # One more GPU would not fit.
    per_gpu_mw = (trace[299].facility_mw - trace[301].facility_mw) / 140
    assert trace[301].facility_mw + per_gpu_mw > c.target_mw
    # The restart hours: 15 of 60 minutes lost, at the smaller size and at full.
    assert trace[300].tokens_per_s == pytest.approx(0.75 * trace[301].tokens_per_s, rel=1e-6)
    assert trace[302].tokens_per_s == pytest.approx(0.75 * trace[303].tokens_per_s, rel=1e-6)
    assert trace[301].tokens_per_s == pytest.approx(
        trace[299].tokens_per_s * (576 - 140) / 576, rel=1e-6)
    restarts = [e.t_h for e in log if "restarted from its checkpoint" in e.message]
    assert restarts == [300, 302]
    assert c.lost_factory_hours == pytest.approx(0.925, abs=0.002)


def test_without_notice_the_rewind_is_the_time_since_the_last_checkpoint():
    # A 4 h checkpoint interval; training starts at t=112, so a checkpoint
    # lands at 300 (188 h in) and the request at 302 finds 2 h unsaved.
    slow = BASE.model_copy(update={"config": FACTORY.model_copy(update={
        "resilience": ResilienceBlock(checkpoint_interval_min=240, gpu_mtbf_h=1e6)})})
    plain, _, _ = simulate(slow)
    assert next(s.t_h for s in plain if s.phase == "train") == 112
    hour_b = plain[301].tokens_per_s * 3600 / 1e9
    for method in ("shrink", "stop"):
        # The hour-300 checkpoint is written at that hour's end, so a request
        # at 302 finds one hour unsaved, at 303 two, at 304 three.
        for start, unsaved_h in ((301, 0), (302, 1), (303, 2), (304, 3)):
            _, log, cold = run(0.2, method, notice=0, start=start, base=slow)
            _, _, warned = run(0.2, method, notice=30, start=start, base=slow)
            c, w = cold.curtailment, warned.curtailment
            assert c.rewind_b == pytest.approx(unsaved_h * hour_b, abs=0.002)
            assert not c.checkpointed_on_notice and w.checkpointed_on_notice
            assert w.rewind_b == 0
            assert c.tokens_lost_b - w.tokens_lost_b == pytest.approx(c.rewind_b, abs=0.002)
            assert any("No time to checkpoint" in e.message for e in log)
    # The clock interrupts nothing: no rewind, with or without notice.
    assert run(0.2, "clock", notice=0, start=302, base=slow)[2].curtailment.rewind_b == 0


def test_at_the_default_hourly_checkpoint_the_rewind_rounds_to_zero():
    # Deviation from the spec's 0.5 h average rewind: the engine ticks in
    # hours and checkpoints on the hour, so nothing is unsaved at a tick.
    assert FACTORY.resilience.checkpoint_interval_min == 60
    assert run(0.2, "shrink", notice=0)[2].curtailment.rewind_b == 0


def test_stop_idles_everything_and_restarts_once():
    trace, _, summary = run(0.2, "stop")
    c = summary.curtailment
    assert trace[300].tokens_per_s == 0 and trace[301].tokens_per_s == 0
    assert trace[300].gpu_util_pct == 0
    assert c.max_gpus_idled == 576 and c.restarts == 1
    assert c.peak_delivered_mw == 0.1494           # the site's idle floor
    assert c.lost_factory_hours == pytest.approx(2.25, abs=0.002)   # 2 h + 15 min


def test_the_order_is_clock_then_shrink_then_stop():
    lost = {m: run(0.2, m)[2].curtailment.lost_factory_hours
            for m in ("clock", "shrink", "stop")}
    assert lost["clock"] < lost["shrink"] < lost["stop"]
    assert lost["shrink"] / lost["clock"] == pytest.approx(6.1, abs=0.1)
    # Even with free restarts the clock is about three times cheaper.
    free = BASE.model_copy(update={"config": FACTORY.model_copy(update={
        "resilience": ResilienceBlock(restart_min=1)})})
    a = run(0.2, "clock", base=free)[2].curtailment.lost_factory_hours
    b = run(0.2, "shrink", base=free)[2].curtailment.lost_factory_hours
    assert b / a == pytest.approx(3.4, abs=0.1)


def test_an_80_percent_request_runs_past_the_clock_floor():
    trace, log, summary = run(0.8, "clock")
    c = summary.curtailment
    assert c.clock_floor_hit and c.min_clock_fraction == 0.5
    assert trace[300].clock_fraction == 0.5
    assert trace[300].gpu_util_pct == pytest.approx(16.4, abs=0.05)   # from 95.9%
    assert c.met and trace[300].facility_mw == pytest.approx(c.target_mw, abs=1e-4)
    assert sum("The clock alone could not carry this cut" in e.message for e in log) == 1
    assert not any("could not carry" in e.message for e in run(0.2, "clock")[1])
    # Still cheaper than parking GPUs or stopping.
    assert c.lost_factory_hours < run(0.8, "shrink")[2].curtailment.lost_factory_hours \
        < run(0.8, "stop")[2].curtailment.lost_factory_hours


def test_a_request_under_the_sites_idle_floor_is_reported_as_missed():
    # Every GPU idle still leaves 0.149 MW, 17.5% of the baseline.
    for method in ("clock", "shrink", "stop"):
        trace, _, summary = run(0.9, method)
        c = summary.curtailment
        assert not c.met, method
        assert trace[300].tokens_per_s == 0
        assert trace[300].facility_mw == 0.1494 > c.target_mw
        assert not trace[300].curtailment.met


def test_the_target_never_exceeds_the_facilitys_own_budget():
    tight = BASE.model_copy(update={"config": FACTORY.model_copy(update={
        "facility": FacilityBlock(mw_budget=0.8)})})
    trace, _, summary = run(0.0, "clock", base=tight)
    assert summary.curtailment.target_mw <= 0.8
    assert all(s.facility_mw <= 0.8 + 1e-4 for s in trace)


def test_the_clock_method_uses_the_clock_even_on_a_utilization_capped_build():
    linear = BASE.model_copy(update={"config": FACTORY.model_copy(update={
        "facility": FacilityBlock(mw_budget=1.2, cap_mode="utilization")})})
    trace, _, _ = run(0.2, "clock", base=linear)
    assert trace[300].clock_fraction == 0.8949


def test_a_request_before_training_is_ignored():
    trace, log, summary = run(0.2, "clock", start=10)
    assert summary.curtailment is None
    assert trace == simulate(BASE)[0]


def test_determinism():
    assert_deterministic(lambda: run(0.2, "shrink", notice=0)[0])


# --- The comparison and the wire ------------------------------------------------

def guided(scenario_id):
    return next(g for g in GUIDED_SCENARIOS if g.id == scenario_id)


def test_the_report_sets_the_three_methods_side_by_side():
    r = cu.report(guided("the-utility-calls").scenario)
    assert [row.method for row in r.rows] == ["clock", "shrink", "stop"]
    assert [row.played for row in r.rows] == [True, False, False]
    assert all(row.met for row in r.rows)
    assert r.cheapest == "clock"
    assert [row.lost_factory_hours for row in r.rows] == [0.152, 0.925, 2.25]
    assert [row.restarts for row in r.rows] == [0, 2, 1]
    assert r.rows[1].idled_fraction == pytest.approx(0.2431, abs=1e-4)
    assert (r.requested_fraction, r.notice_min, r.hours) == (0.2, 30, 2)
    assert (r.clock_for_request, r.speed_for_request) == (0.902, 0.9293)
    assert r.idled_for_request == 0.2273
    assert (r.clock_floor_cut, r.clock_floor_speed) == (0.7244, 0.5882)
    assert cu.report(BASE) is None


def test_the_deep_scenario():
    r = cu.report(guided("the-utility-calls-deep").scenario)
    assert r.rows[0].clock_floor_hit and r.clock_for_request is None
    assert [row.lost_factory_hours for row in r.rows] == [1.799, 2.198, 2.25]
    assert r.rows[1].max_gpus_idled == 559
    assert r.cheapest == "clock"


def test_the_api():
    client = TestClient(api)
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert "the-utility-calls" in ids and "the-utility-calls-deep" in ids
    assert any(e["id"] == "curtailment" for e in client.get("/api/explain").json())
    body = guided("the-utility-calls").scenario.model_dump(by_alias=True, mode="json")
    assert body["events"][0] == {"atH": 300, "action": "curtail", "value": 0.2, "noticeMin": 30}
    out = client.post("/api/simulate", json=body).json()
    assert out["summary"]["curtailment"]["met"] is True
    assert out["trace"][300]["curtailment"] == {
        "method": "clock", "targetMw": 0.6829, "deliveredMw": 0.6829, "met": True,
        "gpusIdled": 0, "tokensLostB": 0.03}
    assert "curtailment" not in out["trace"][299]
    assert len(out["curtailment"]["rows"]) == 3
    novice = client.post("/api/simulate?level=1", json=body).json()["curtailment"]["about"]
    expert = client.post("/api/simulate?level=5", json=body).json()["curtailment"]["about"]
    assert len(novice) > len(expert)
    # No request, no report.
    plain = client.post("/api/simulate", json=BASE.model_dump(by_alias=True, mode="json")).json()
    assert "curtailment" not in plain and "curtailment" not in plain["summary"]
    bad = dict(body, events=[dict(body["events"][0], method="pause")])
    assert client.post("/api/simulate", json=bad).status_code == 422


def test_the_explain_entry_says_what_is_estimated():
    entry = next(e for e in EXPLAINS if e.id == "curtailment")
    assert "estimates" in entry.explanation
    assert "Elastic training is not universal" in entry.explanation


# --- The frontend fixture -------------------------------------------------------

FIXTURE = Path(__file__).resolve().parents[2] / "frontend/test/fixtures/curtail.json"


def _fixture() -> dict:
    out = {}
    for sid in ("the-utility-calls", "the-utility-calls-deep"):
        r = cu.report(guided(sid).scenario).model_dump(by_alias=True, mode="json")
        r.pop("about")
        out[sid] = r
    miss = BASE.model_copy(update={"events": [
        SimEvent(at_h=300, action="curtail", value=0.9, notice_min=0, method="shrink"),
        SimEvent(at_h=302, action="end-curtail")]})
    r = cu.report(miss).model_dump(by_alias=True, mode="json")
    r.pop("about")
    out["missed"] = r
    return out


def test_the_frontend_fixture_is_the_engines_answer():
    built = _fixture()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.write_text(json.dumps(built, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == built
