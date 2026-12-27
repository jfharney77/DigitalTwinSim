"""Bandwidth per core and loaded latency (DCI-385).

Every pinned figure below was recomputed by hand from the engine's own
constants before it was typed here; the comments carry the sums.
"""

from __future__ import annotations

import re
from fractions import Fraction

import pytest
from fastapi.testclient import TestClient

import app.bandwidth as bandwidth_module
from app.bandwidth import (
    ETA,
    IDLE_LATENCY_NS,
    LINE_BYTES,
    SERVICE_NS,
    accesses_m_to,
    bandwidth_response,
    demand_gbps,
    loaded_latency_ns,
    peak_gbps,
    threads_to,
    utilisation,
)
from app.engine import (
    ACCESSES_PER_THREAD_M,
    CORES,
    MEMORY_CHANNELS,
    MEMORY_MTS,
    THREADS,
    simulate,
    snc,
)
from app.leveling import LEVELS, leveled
from app.main import app
from twinkit.testing import assert_deterministic, assert_engine_is_pure

R9810 = peak_gbps(16, 12_800)
R770 = peak_gbps(2 * 8, 6_400)
DEMAND = demand_gbps(160, 40)


def test_the_module_is_pure():
    assert_engine_is_pure(bandwidth_module)


def test_the_answer_is_deterministic():
    assert_deterministic(bandwidth_response)


def test_peak_bandwidth():
    # 16 x 8 bytes x 12.8 GT/s, and 2 x 8 x 8 bytes x 6.4 GT/s.
    assert R9810 == Fraction("1638.4")
    assert R770 == Fraction("819.2")
    assert peak_gbps(MEMORY_CHANNELS, MEMORY_MTS) == R9810


def test_peak_agrees_with_the_snc_view():
    """DCI-219 already serves the socket's total; this is the same number."""
    assert snc().modes[0].total_bandwidth_gbs == float(R9810)


def test_bandwidth_per_core():
    assert round(float(R9810 / 192), 2) == 8.53
    assert round(float(R770 / 172), 2) == 4.76
    # Intel's 256-core part on the same bus.
    assert R9810 / 256 == Fraction("6.4")


def test_demand_is_one_line_per_access():
    # 160 threads x 40 M/s x 64 bytes = 409,600 MB/s.
    assert LINE_BYTES == 64
    assert DEMAND == Fraction("409.6")
    assert demand_gbps(THREADS, ACCESSES_PER_THREAD_M) == DEMAND


def test_utilisation_against_the_sustained_ceiling():
    assert ETA == Fraction(4, 5)
    assert utilisation(DEMAND, R9810) == Fraction("0.3125")
    assert utilisation(DEMAND, R770) == Fraction("0.625")
    # The R770 has exactly half the bus, so exactly twice the load.
    assert utilisation(DEMAND, R770) == 2 * utilisation(DEMAND, R9810)


def test_loaded_latency():
    assert (IDLE_LATENCY_NS, SERVICE_NS) == (110, 50)
    # 110 + 50 x 0.3125 / 1.375 and 110 + 50 x 0.625 / 0.75.
    assert loaded_latency_ns(Fraction("0.3125")) == 110 + Fraction(125, 11)
    assert round(float(loaded_latency_ns(Fraction("0.3125"))), 1) == 121.4
    assert round(float(loaded_latency_ns(Fraction("0.625"))), 1) == 151.7
    assert loaded_latency_ns(0) == 110


def test_every_core_busy():
    r9810, r770 = bandwidth_response().machines
    # 192 x 40 x 64 = 491.52 GB/s, rho 0.375, 110 + 50 x 0.375 / 1.25 = 125.
    assert (r9810.all_cores_demand_gbs, r9810.all_cores_utilisation) == (491.52, 0.375)
    assert r9810.all_cores_latency_ns == 125.0
    # 172 x 40 x 64 = 440.32 GB/s over 655.36.
    assert (r770.all_cores_demand_gbs, r770.all_cores_utilisation) == (440.32, 0.6719)
    assert r770.all_cores_latency_ns == 161.2


def test_latency_rises_with_load_and_refuses_saturation():
    rhos = [Fraction(i, 1000) for i in range(0, 1000)]
    values = [loaded_latency_ns(r) for r in rhos]
    assert all(b > a for a, b in zip(values, values[1:]))
    for bad in (1, Fraction(3, 2), 1.0):
        with pytest.raises(ValueError):
            loaded_latency_ns(bad)
    with pytest.raises(ValueError):
        loaded_latency_ns(Fraction(-1, 10))


@pytest.mark.parametrize("call", [
    lambda: peak_gbps(0, 12_800),
    lambda: peak_gbps(16, 0),
    lambda: demand_gbps(-1, 40),
    lambda: utilisation(DEMAND, R9810, Fraction(0)),
    lambda: utilisation(DEMAND, R9810, Fraction(11, 10)),
    lambda: utilisation(DEMAND, Fraction(0)),
])
def test_bad_inputs_are_refused(call):
    with pytest.raises(ValueError):
        call()


def test_no_thread_count_saturates_it_at_the_trace_rate():
    # 0.9 x 0.8 x 1,638.4 = 1,179.648 GB/s; one thread is 2.56 GB/s; 460.8.
    assert threads_to(Fraction(9, 10), R9810) == 461
    sat = bandwidth_response().saturation
    assert (sat.threads_needed, sat.cores, sat.reachable) == (461, 192, False)
    assert sat.demand_gbs == 1179.6
    assert sat.threads_needed > CORES
    # On 192 cores: 1,179.648 / 192 / 64 bytes = 96 M/s; the ceiling 106.67.
    assert accesses_m_to(Fraction(9, 10), R9810, 192) == 96
    assert sat.accesses_per_core_m_to_target == 96.0
    assert sat.accesses_per_core_m_to_ceiling == 106.7
    assert sat.rate_multiple == 2.4


def test_the_steps_follow_the_trace():
    trace = simulate()
    steps = bandwidth_response().steps
    assert [s.step for s in steps] == [s.step for s in trace]
    for state, step in zip(trace, steps):
        assert step.memory_demand_gbs == state.memory_accesses_m * 64 / 1000
        if state.memory_accesses_m == 0:
            assert step.memory_utilisation == 0
    running = [s for s in steps if s.memory_demand_gbs]
    assert running and all(
        (s.memory_demand_gbs, s.memory_utilisation) == (409.6, 0.3125) for s in running
    )


def test_the_curve_carries_both_machines_range():
    r = bandwidth_response()
    assert [p.utilisation_percent for p in r.curve] == list(range(0, 91, 5))
    values = [p.latency_ns for p in r.curve]
    assert values == sorted(values) and values[0] == 110.0
    for m in r.machines:
        assert r.curve[0].latency_ns < m.all_cores_latency_ns < r.curve[-1].latency_ns


def test_the_prose_quotes_the_computed_figures():
    """The verdict's numbers are typed; this fails if the model moves."""
    r = bandwidth_response()
    r9810, r770 = r.machines
    for level in LEVELS:
        text = leveled(r, level).verdict
        assert text
    standard = leveled(r, 3).verdict
    # 31.25 and 62.5, rounded half up as a reader would.
    assert f"{int(r9810.utilisation * 100 + 0.5)}%" in standard
    assert f"{int(r770.utilisation * 100 + 0.5)}%" in standard
    assert f"{round(r9810.loaded_latency_ns)} ns" in standard
    assert f"{round(r770.loaded_latency_ns)} ns" in standard
    technical = leveled(r, 4).verdict
    for figure in (
        str(r9810.utilisation), str(r770.utilisation),
        str(r9810.loaded_latency_ns), str(r770.loaded_latency_ns),
        str(r.saturation.threads_needed), f"{r.demand_gbs} GB/s",
    ):
        assert figure in technical
    module = leveled(r, 3).module_note
    assert "1,024 GB/s" in module and peak_gbps(16, 8_000) == 1024
    assert f"{r.family_per_core_gbs:.2f} GB/s" in module


def test_every_estimate_is_labelled():
    r = leveled(bandwidth_response(), 3)
    assert "estimate" in r.verdict.lower()
    for word in ("80%", "110 ns", "50 ns", "announced for 2027"):
        assert word in r.note
    assert "lower bound" in r.demand_note
    estimated = [s for s in r.sums if "load" in s.label or "latency" in s.label
                 or "traffic" in s.label]
    assert len(estimated) == 5
    assert all("(estimate)" in s.label for s in estimated)
    assert r.machines[0].status == "announced"


def test_the_sums_show_their_values():
    r = bandwidth_response()
    by_label = {s.label: s for s in r.sums}
    assert by_label["R9810 peak"].value == "1,638.4 GB/s"
    assert by_label["R9810 peak"].expression == "16 channels x 8 bytes x 12.8 GT/s"
    assert by_label["R770 peak"].value == "819.2 GB/s"
    assert by_label["R9810 per core"].value == "8.53 GB/s"
    assert by_label["R770 per core"].value == "4.76 GB/s"
    assert by_label["R9810 load (estimate)"].value == "31.2%"
    assert by_label["R770 load (estimate)"].value == "62.5%"
    for s in r.sums:
        assert not re.search(r"\d{4,}\.", s.value), s.value


def test_the_route_serves_it_and_leaves_the_trace_alone():
    client = TestClient(app)
    before = client.get("/api/placement").json()
    body = client.get("/api/bandwidth").json()
    assert body["machines"][0]["peakGbs"] == 1638.4
    assert body["steps"][8]["memoryUtilisation"] == 0.3125
    assert client.get("/api/placement").json() == before
    assert "memoryDemandGbs" not in before["trace"][0]
    assert client.get("/api/bandwidth?level=9").status_code == 422
    one, five = (client.get(f"/api/bandwidth?level={n}").json() for n in (1, 5))
    assert len(one["verdict"]) > len(five["verdict"])
    assert {k: v for k, v in one.items() if k not in ("verdict", "note", "demandNote", "moduleNote")} == \
        {k: v for k, v in five.items() if k not in ("verdict", "note", "demandNote", "moduleNote")}
