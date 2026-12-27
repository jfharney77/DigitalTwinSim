"""DCI-024: wave quantization and the stream-K alternative."""

from __future__ import annotations

import math
from fractions import Fraction

import pytest
from fastapi.testclient import TestClient

from app.engine import analyze, simulate
from app.main import app
from app.models import Workload
from app.profiles import GENERIC_128, H100_SXM, MI300X, PROFILES, RTX_4060_LAPTOP
from app.waves import dp_assignment, num_sms, stream_k_assignment

client = TestClient(app)


def waves(profile, **kw):
    return analyze(profile, Workload(waves=True, **kw)).waves


def test_spec_example_generic128():
    w = waves(GENERIC_128, N=12, tile_size=4)
    assert (w.sms, w.tiles, w.waves) == (8, 9, 2)
    assert Fraction(w.wave_efficiency).limit_denominator(1000) == Fraction(9, 16)
    # Hand count: SM 0 has two 4x4x12 tiles = 384 MACs, the rest one = 192.
    assert w.sm_work_macs == [384] + [192] * 7
    # Per-SM rate 4/8 MACs/cycle: 384 MACs -> 768 cycles; the even spread is
    # 1728 / 4 = 432.
    assert (w.makespan_dp_cycles, w.ideal_cycles) == (768, 432)
    # Stream-K: 27 units of 64 MACs; unit u starts at 64u and goes to SM
    # floor(64u * 8 / 1728) = floor(8u / 27): u = 0..3 -> 0, 4..6 -> 1,
    # 7..10 -> 2, 11..13 -> 3, 14..16 -> 4, 17..20 -> 5, 21..23 -> 6,
    # 24..26 -> 7: 4,3,4,3,3,4,3,3 units. Every tile has 3 units, so the
    # boundaries at units 4, 7, 11, 14, 17, 21, 24 split tiles 1, 2, 3, 4 and
    # 5 (a boundary at a multiple of 3 splits nothing): 5 split tiles. Tiles straddling a boundary pay one partial
    # each: 16 cells x 4 B x 2 / 8 B per cycle = 16 cycles of fix-up.
    assert w.sm_work_macs_sk == [64 * u for u in (4, 3, 4, 3, 3, 4, 3, 3)]
    assert (w.split_tiles, w.fixup_cycles) == (5, 16)
    assert w.makespan_sk_cycles == 4 * 64 * 2 + 16
    assert w.schedule == "stream_k"


def test_spec_example_h100():
    w = waves(H100_SXM, N=64, tile_size=8)
    assert (w.sms, w.tiles, w.waves, w.idle_sms) == (132, 64, 1, 68)
    assert w.wave_efficiency == pytest.approx(64 / 132)


CASES = [
    (p, dict(N=n, tile_size=t, **extra))
    for p in (GENERIC_128, RTX_4060_LAPTOP, H100_SXM, MI300X)
    for n, t in ((8, 0), (8, 2), (12, 4), (13, 5), (32, 8), (64, 16), (64, 3))
    for extra in ({}, {"M": 7, "K": 11} if n >= 11 else {})
]


@pytest.mark.parametrize("profile,kw", CASES)
def test_invariants(profile, kw):
    w = waves(profile, **kw)
    s = analyze(profile, Workload(**kw))
    m, k, n = (kw.get("M") or kw["N"]), (kw.get("K") or kw["N"]), kw["N"]
    mac_total = m * k * n
    assert sum(w.sm_work_macs) == mac_total == sum(w.sm_work_macs_sk)
    assert 0 < w.wave_efficiency <= 1
    assert w.makespan_dp_cycles >= w.ideal_cycles == s.compute_cycles_total
    assert w.split_tiles <= w.sms - 1
    # stream-K: no SM exceeds the even share by more than one unit
    t = min(kw["tile_size"] or max(m, k, n), max(m, k, n))
    unit_max = min(t, m) * min(t, n) * min(t, k)
    assert max(w.sm_work_macs_sk) <= mac_total / w.sms + unit_max
    # the chosen schedule is the faster one, and stream-K is never worse
    # than data-parallel by more than its fix-up
    assert min(w.makespan_dp_cycles, w.makespan_sk_cycles) == (
        w.makespan_sk_cycles if w.schedule == "stream_k" else w.makespan_dp_cycles
    )
    # Stream-K's compute is never worse than data-parallel's by more than
    # one unit of work (MAC-balanced runs vs whole tiles); with equal units
    # (T divides every dimension) not at all.
    eff = mac_total / s.compute_cycles_total if s.compute_cycles_total else 1
    one_unit = math.ceil(unit_max * w.sms / eff) + 1
    assert w.makespan_sk_cycles - w.fixup_cycles <= w.makespan_dp_cycles + one_unit
    if all(d % t == 0 for d in (m, k, n)):
        assert w.makespan_sk_cycles - w.fixup_cycles <= w.makespan_dp_cycles
    if w.schedule == "data_parallel":
        assert w.makespan_dp_cycles <= w.makespan_sk_cycles


@pytest.mark.parametrize("name", list(PROFILES))
def test_one_tile_leaves_all_but_one_sm_idle(name):
    w = waves(PROFILES[name], N=16, tile_size=0)
    assert w.tiles == 1 and w.idle_sms == w.sms - 1
    assert w.wave_efficiency == pytest.approx(1 / w.sms)


def test_equal_tiles_filling_whole_waves_are_perfect():
    # Generic-128 has 8 SMs; N = 16, T = 4 is 16 equal tiles, two full waves.
    w = waves(GENERIC_128, N=16, tile_size=4)
    assert (w.tiles, w.waves, w.wave_efficiency) == (16, 2, 1.0)
    assert w.makespan_dp_cycles == w.ideal_cycles
    assert w.schedule == "data_parallel" and w.split_tiles == 0


def test_tensor_mode_scales_makespans_like_compute():
    for t in (4, 8, 16):
        a = analyze(H100_SXM, Workload(N=64, tile_size=t, dtype="fp16", waves=True))
        b = analyze(H100_SXM, Workload(N=64, tile_size=t, dtype="fp16", waves=True,
                                       execution="tensor"))
        ratio = a.compute_cycles_total / b.compute_cycles_total
        assert ratio == 4.0
        assert a.waves.makespan_dp_cycles / b.waves.makespan_dp_cycles == pytest.approx(ratio)
        assert a.waves.sm_work_macs == b.waves.sm_work_macs  # same work, faster SMs
        sk_a = a.waves.makespan_sk_cycles - a.waves.fixup_cycles
        sk_b = b.waves.makespan_sk_cycles - b.waves.fixup_cycles
        assert sk_a / sk_b == pytest.approx(ratio, rel=1e-3)
        assert a.waves.fixup_cycles == b.waves.fixup_cycles  # memory, not math


def test_occupancy_does_not_change_waves():
    a = waves(H100_SXM, N=64, tile_size=8)
    b = waves(H100_SXM, N=64, tile_size=8, block_size=128)
    assert a == b


def test_headline_figures_and_trace_are_untouched():
    w = Workload(N=12, tile_size=4)
    ww = Workload(N=12, tile_size=4, waves=True)
    a, b = analyze(GENERIC_128, w), analyze(GENERIC_128, ww)
    assert a.waves is None
    assert b.model_copy(update={"waves": None}) == a
    assert simulate(GENERIC_128, w) == simulate(GENERIC_128, ww)
    # the waves-aware estimates use the makespan in place of compute
    best = min(b.waves.makespan_dp_cycles, b.waves.makespan_sk_cycles)
    assert b.waves.serial_cycles_waves == a.load_cycles_total + best
    assert b.waves.serial_cycles_waves >= a.serial_cycles


def test_assignment_helpers_by_hand():
    work = dp_assignment([2, 1], [2, 1], 5, 3)  # tiles 2x2, 2x1, 1x2, 1x1
    assert work == [20 + 5, 10, 10]
    sk, splits = stream_k_assignment([2], [2], [3, 3], 4)  # one tile, 2 units
    assert sk == [12, 0, 12, 0] and splits == [(4, 1)]
    assert num_sms(H100_SXM) == 132


def test_api_opt_in_and_chained_workloads_drop_it():
    p = H100_SXM.model_dump(by_alias=True)
    r = client.post("/api/simulate", json={"profile": p, "workload": {"N": 8, "waves": True}})
    assert r.json()["summary"]["waves"]["tiles"] == 1
    assert {"smWorkMacs", "smWorkMacsSk", "makespanSkCycles", "idleSms",
            "waveEfficiency", "pipelinedCyclesWaves"} <= set(r.json()["summary"]["waves"])
    r = client.post("/api/simulate", json={"profile": p, "workload": {"N": 8}})
    assert "waves" not in r.json()["summary"]
    for kind in ("mlp_step", "llm_decode"):
        r = client.post("/api/simulate",
                        json={"profile": p, "workload": {"N": 4, "kind": kind, "waves": True}})
        assert r.status_code == 200 and "waves" not in r.json()["summary"]
    r = client.post("/api/simulate",
                    json={"profile": p, "workload": {"N": 8, "gpus": 2, "waves": True}})
    assert r.status_code == 200 and "waves" not in r.json()["summary"]


def test_sm_list_is_capped():
    w = waves(MI300X, N=64, tile_size=2)
    assert len(w.sm_work_macs) == min(512, w.sms) == 304
    assert math.ceil(w.tiles / w.sms) == w.waves
