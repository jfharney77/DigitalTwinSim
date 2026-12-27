"""Queue depth on a 7.2k drive (DCI-278): the engine's drive figures derived
from the drive model, the pinned constants that keep every earlier run
byte-identical, a second implementation in ``tools/hdd_stripe_tables.py``,
and queue depth as an input every lab accepts."""

from __future__ import annotations

import importlib.util
import itertools
import json
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.queuedepth as qd_module
from app import hddmodel
from app import queuedepth as qd
from app.constants import value as C
from app.engine import simulate
from app.labs import GAMING_ATTEMPTS, LABS, REFERENCE_SOLUTIONS, grade_scenario
from app.main import app
from app.models import ArrayConfig, Scenario, Workload
from app.presets import R6_CAPACITY
from app.validation import validate
from twinkit.testing import assert_engine_is_pure

TOOL = Path(__file__).resolve().parents[3] / "tools" / "hdd_stripe_tables.py"
_spec = importlib.util.spec_from_file_location("hdd_stripe_tables_qd", TOOL)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

CLIENT = TestClient(app)
LOAD = Workload(offered_kiops=0.6, read_pct=70, block_kb=8)


def _with(sc: Scenario, q: int | None) -> Scenario:
    return sc.model_copy(update={"config": sc.config.model_copy(update={"queue_depth": q})})


def _r6(q: int | None, wl: Workload = LOAD) -> Scenario:
    return Scenario(config=R6_CAPACITY.model_copy(update={"queue_depth": q}), workload=wl, duration_min=60)


# --- derived from the drive model ---------------------------------------------


def test_the_copied_series_is_the_drive_models_own():
    assert qd.QUEUES == hddmodel.QUEUES
    assert qd.IOPS_4K == hddmodel.PINNED_IOPS[4096]


def test_the_pinned_constants_and_what_the_model_derives():
    """The default path keeps 80 IOPS and 10 ms so no trace moves. The model
    says 78.1 and 12.80: the constant is 2.4% high, the latency 22% low."""
    assert C("hdd_72k_iops") == 80 and C("hdd_72k_latency_ms") == 10.0
    assert qd.ceiling_iops(1) == 78.1
    assert qd.unloaded_ms(1) == pytest.approx(12.804, abs=1e-3)
    assert (C("hdd_72k_iops") / qd.ceiling_iops(1) - 1) * 100 == pytest.approx(2.43, abs=0.01)
    assert (C("hdd_72k_latency_ms") / qd.unloaded_ms(1) - 1) * 100 == pytest.approx(-21.9, abs=0.1)
    # The closed-form service time agrees with the simulated depth-1 rate.
    closed = hddmodel.service_ms_qd1(hddmodel.DRIVE, 4096)
    assert qd.unloaded_ms(1) == pytest.approx(closed, rel=0.005)


def test_depth_one_is_the_engines_own_knee():
    """At q = 1 the chain is M/M/1, the engine's base / (1 - u) with base =
    1 / mu(1)."""
    base = qd.unloaded_ms(1)
    for u in (0.0, 0.1, 0.5, 0.9, 0.95):
        assert qd.time_at_drive_ms(u * qd.iops(1), 1) == pytest.approx(base / (1 - u), rel=1e-12)


def test_interpolation_hits_the_simulated_depths_and_is_monotone():
    for q, v in zip(qd.QUEUES, qd.IOPS_4K):
        assert qd.iops(q) == pytest.approx(v, rel=1e-12)
    rates = [qd.iops(n) for n in range(1, 40)]
    assert rates == sorted(rates)
    assert qd.iops(64) == qd.IOPS_4K[-1]


def test_a_deeper_queue_never_costs_time_and_more_load_always_does():
    for rate in (10, 40, 70, 90, 120, 150, 190):
        times = [qd.time_at_drive_ms(rate, q) for q in range(1, 33)]
        assert all(b <= a + 1e-12 for a, b in zip(times, times[1:])), rate
    for q in qd.QUEUES:
        top = qd.ceiling_iops(q)
        ts = [qd.time_at_drive_ms(f * top, q) for f in (0.0, 0.2, 0.5, 0.8, 0.95, 0.99)]
        assert ts == sorted(ts), q
        assert qd.time_at_drive_ms(top, q) == math.inf


def test_the_tool_agrees_on_the_chain():
    for q, rate in itertools.product(range(1, 33), (1, 20, 40, 70, 77, 90, 110, 130, 160, 190, 198)):
        if rate >= qd.ceiling_iops(q):
            continue
        want = tool.queue_time_ms(rate, q, qd.QUEUES, qd.IOPS_4K)
        assert qd.time_at_drive_ms(rate, q) == pytest.approx(want, rel=1e-9), (q, rate)


def test_the_module_is_pure():
    assert_engine_is_pure(qd_module)


# --- unset changes nothing ------------------------------------------------------


def test_unset_is_left_off_the_wire():
    assert "queueDepth" not in ArrayConfig().model_dump(by_alias=True)
    assert "queueDepth" not in json.dumps([lab.start for lab in LABS])
    assert ArrayConfig(queue_depth=4).model_dump(by_alias=True)["queueDepth"] == 4
    assert Scenario.model_validate({"config": {"queueDepth": 8}}).config.queue_depth == 8


def test_a_depth_on_a_drive_without_a_model_changes_no_number():
    for drive, tb in (("hdd-10k", 2), ("ssd", 8)):
        cfg = ArrayConfig(drive_type=drive, drive_tb=tb)
        base = Scenario(config=cfg, workload=LOAD, duration_min=60)
        a, b = simulate(base), simulate(_with(base, 16))
        assert [s.model_dump() for s in a[0]] == [s.model_dump() for s in b[0]], drive
        warn = [v for v in validate(_with(base, 16)) if v.rule_id == "queue-depth"]
        assert len(warn) == 1 and warn[0].level == "warning"
        assert not [v for v in validate(base) if v.rule_id == "queue-depth"]


# --- set on a 7.2k array -----------------------------------------------------------


def test_the_engine_reads_the_models_ceiling():
    """Saturated, the served disk work is the group times IOPS(q), less
    nothing: no rebuild is running."""
    heavy = Workload(offered_kiops=5.0, read_pct=100, block_kb=8)
    group = R6_CAPACITY.drive_count - R6_CAPACITY.spares
    for q in qd.QUEUES:
        s = simulate(_r6(q, heavy))[0][-1]
        assert s.saturated
        assert s.backend_disk_kiops == pytest.approx(group * qd.ceiling_iops(q) / 1000, abs=6e-4), q


def test_deeper_queue_lifts_a_saturated_array_out_of_saturation():
    served = [simulate(_r6(q))[0][-1] for q in (1, 4, 32)]
    assert [s.saturated for s in served] == [True, True, False]
    assert served[0].served_kiops < served[1].served_kiops < served[2].served_kiops
    assert served[2].latency_ms < served[1].latency_ms < served[0].latency_ms


def test_depth_one_is_the_pinned_path_with_the_derived_figures():
    """q = 1 runs the same formula as the default, with 78.1 IOPS and 12.80
    ms in place of 80 and 10: so it differs from the default, by design."""
    light = Workload(offered_kiops=0.2, read_pct=100, block_kb=8)
    unset, one = simulate(_r6(None, light))[0][-1], simulate(_r6(1, light))[0][-1]
    group = R6_CAPACITY.drive_count - R6_CAPACITY.spares
    u = 200 / (group * 78.1)
    assert one.read_latency_ms == pytest.approx(
        C("ctrl_overhead_ms") + qd.unloaded_ms(1) / (1 - u), abs=0.01
    )
    assert unset.read_latency_ms != one.read_latency_ms


def test_validation_reports_the_depth_it_applied():
    v = [x for x in validate(_r6(32)) if x.rule_id == "queue-depth"]
    assert len(v) == 1 and v[0].level == "ok" and "198.5" in v[0].message
    head = [x for x in validate(_r6(32)) if x.rule_id == "headroom"]
    assert head[0].level == "ok"
    assert [x for x in validate(_r6(1)) if x.rule_id == "headroom"][0].level == "warning"


# --- a lab input ----------------------------------------------------------------------


def test_every_lab_still_holds_at_every_queue_depth():
    """Queue depth is an input every lab accepts. No depth lets a lab's start
    pass, rescues a gaming attempt on a 7.2k build, or fails a reference."""
    for lab in LABS:
        start = Scenario.model_validate(lab.start)
        for q in qd.QUEUES:
            assert not grade_scenario(lab.id, _with(start, q)).passed, (lab.id, q)
            assert grade_scenario(lab.id, _with(REFERENCE_SOLUTIONS[lab.id], q)).passed, (lab.id, q)
        for name, sc in GAMING_ATTEMPTS.get(lab.id, {}).items():
            if sc.config.drive_type != "hdd-7.2k":
                continue
            for q in qd.QUEUES:
                assert not grade_scenario(lab.id, _with(sc, q)).passed, (lab.id, name, q)


def test_a_depth_opens_a_second_way_through_the_rebuild_window_lab():
    """Pinned so the owner can see it: 12 TB drives at the start's own 0.3
    kIOPS saturate on the pinned 80 IOPS and pass from depth 4. The gain rests
    on estimated seek times. On 20 TB drives no depth fits the window."""
    lab = next(lab for lab in LABS if lab.id == "close-the-window")
    start = Scenario.model_validate(lab.start)
    twelve = start.model_copy(update={"config": start.config.model_copy(update={"drive_tb": 12})})
    got = {q: grade_scenario(lab.id, _with(twelve, q)) for q in (None, 1, 2, 4, 32)}
    assert {q: r.passed for q, r in got.items()} == {None: False, 1: False, 2: False, 4: True, 32: True}
    assert got[4].metrics["rebuildHours"] == 94.67
    assert grade_scenario(lab.id, _with(start, 32)).metrics["rebuildHours"] == 133.33


def test_a_lab_grades_the_depth_it_is_sent():
    lab = next(lab for lab in LABS if lab.id == "close-the-window")
    body = REFERENCE_SOLUTIONS[lab.id].model_dump(by_alias=True)
    plain = CLIENT.post(f"/api/labs/{lab.id}/grade", json=body).json()
    body["config"]["queueDepth"] = 32
    deep = CLIENT.post(f"/api/labs/{lab.id}/grade", json=body).json()
    assert plain["passed"] and deep["passed"]
    assert deep["metrics"]["peakLatencyMs"] < plain["metrics"]["peakLatencyMs"]


# --- the route -------------------------------------------------------------------------


def test_the_route():
    t = CLIENT.get("/api/queue-depth?level=1").json()
    assert [r["queueDepth"] for r in t["rows"]] == list(qd.QUEUES)
    assert t["pinnedIops"] == 80 and t["pinnedLatencyMs"] == 10
    deepest = t["rows"][-1]
    assert deepest["ceilingIops"] == 198.5 and None not in deepest["timeAtDriveMs"]
    assert t["rows"][0]["timeAtDriveMs"][2] is None   # 90 IOPS is past depth 1
    sim = CLIENT.post("/api/simulate", json=_r6(8).model_dump(by_alias=True)).json()
    assert any(v["ruleId"] == "queue-depth" for v in sim["validations"])
    bad = _r6(None).model_dump(by_alias=True)
    bad["config"]["queueDepth"] = 33
    assert CLIENT.post("/api/simulate", json=bad).status_code == 422
