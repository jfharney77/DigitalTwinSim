"""When SHARP pays and who gets a tree (DCI-358).

``tools/collective_tables.py`` is a second implementation that shares no code
with ``app/collective.py``: exact fractions, a bounded depth-first allocator, a
closed-form fit and a discrete-event simulation. These tests run both and
compare, then pin the numbers ``spec_collective.md`` states.
"""

from __future__ import annotations

import importlib.util
import random
from math import log2
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import collective as co
from app.engine import simulate
from app.main import app as api
from twinkit.testing import assert_engine_is_pure

_TOOL = Path(__file__).resolve().parents[3] / "tools" / "collective_tables.py"
_spec = importlib.util.spec_from_file_location("collective_tables", _TOOL)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

KIB, MIB, GIB = co.KIB, co.MIB, co.GIB
REL = 1e-3  # the two implementations agree to 0.1% (in fact to rounding)


def test_module_is_pure():
    assert_engine_is_pure(co)


def test_the_tool_imports_nothing_from_the_backend():
    text = _TOOL.read_text()
    assert "from app" not in text and "import app" not in text
    assert "DellQuantumX800" not in text.split('"""')[2]


# --- The table -----------------------------------------------------------------

# p, n, ring, RHD, SHARP (µs), ring/SHARP, RHD/SHARP: the spec's worked table.
# Every printed figure reproduces; ratios are pinned to two places here where
# the spec printed 9.1, 4.1, 23.5, 3.6, 676, 12.2, 7.0, 5,419, 16.1 and 4.6.
SPEC_TABLE = [
    (8, 64 * KIB, 36.2, 16.2, 4.0, 9.08, 4.07),
    (8, 64 * MIB, 1290.8, 1270.8, 709.7, 1.82, 1.79),
    (8, GIB, 20127.6, 20107.6, 11305.8, 1.78, 1.78),
    (64, MIB, 337.1, 52.1, 14.3, 23.51, 3.63),
    (64, GIB, 22919.2, 22634.2, 11305.8, 2.03, 2.00),
    (512, 64 * KIB, 3578.4, 64.4, 5.3, 676.46, 12.17),
    (512, 64 * MIB, 5009.4, 1495.4, 711.0, 7.05, 2.10),
    (4096, 64 * KIB, 28666.4, 85.4, 5.3, 5419.13, 16.14),
    (4096, GIB, 51622.4, 23041.4, 11307.1, 4.57, 2.04),
]


@pytest.mark.parametrize("p, n, ring, rhd, sharp, ring_x, rhd_x", SPEC_TABLE)
def test_the_specs_table_reproduces(p, n, ring, rhd, sharp, ring_x, rhd_x):
    row = co.cost(p, n)
    assert (row.ring_us, row.rhd_us, row.sharp_us) == (ring, rhd, sharp)
    assert (row.ring_over_sharp, row.rhd_over_sharp) == (ring_x, rhd_x)
    assert row.chosen == "sharp" and row.host == "rhd"


def test_the_table_agrees_with_the_independent_tool():
    assert [(r.p, r.bytes) for r in co.collective().table] == tool.TABLE
    for p in (2, 3, 8, 9, 64, 72, 73, 100, 512, 4096, 5184):
        for n in (1, 4096, 64 * KIB, MIB, 64 * MIB, GIB):
            assert co.ring_us(p, n) == pytest.approx(float(tool.t_ring(p, n)), rel=REL)
            assert co.sharp_us(p, n) == pytest.approx(float(tool.t_sharp(p, n)), rel=REL)
            theirs = tool.t_rhd(p, n)
            if theirs is None:
                assert co.rhd_us(p, n) is None
            else:
                assert co.rhd_us(p, n) == pytest.approx(float(theirs), rel=REL)
            assert co.select(p, n) == tool.select(p, n)
            assert co.select(p, n, False) == tool.select(p, n, False)


def test_hops_and_tree_depth_step_at_the_leaf_and_at_the_two_level_tree():
    assert [co.hops(p) for p in (2, 72, 73, 5184)] == [1, 1, 3, 3]
    assert [co.tree_depth(p) for p in (2, 72, 73, 5184)] == [1, 1, 2, 2]
    with pytest.raises(ValueError):
        co.ring_us(5185, MIB)
    with pytest.raises(ValueError):
        co.sharp_us(1, MIB)


def test_rhd_needs_a_power_of_two_and_never_loses_to_the_ring():
    assert co.rhd_us(12, MIB) is None and co.cost(12, MIB).host == "ring"
    assert co.rhd_us(2, MIB) == co.ring_us(2, MIB)
    assert co.best_host(2, MIB)[0] == "ring"  # the tie goes to the ring
    for k in range(2, 13):
        assert co.rhd_us(2 ** k, 64 * KIB) < co.ring_us(2 ** k, 64 * KIB)


def test_without_a_tree_the_selector_falls_back_to_the_best_host_algorithm():
    assert co.select(512, 64 * MIB) == "sharp"
    assert co.select(512, 64 * MIB, sharp_available=False) == "rhd"
    assert co.select(100, 64 * MIB, sharp_available=False) == "ring"


# --- Lemma 1 and Lemma 2 ---------------------------------------------------------

# p, the limit, then the half sizes in bytes: ring as the spec writes it
# (p a / beta), ring with the adder counted, and SHARP.
LEMMAS = [
    (8, 1.7777, 1_900_000, 1_870_386, 313_500),
    (64, 1.9999, 15_200_000, 14_963_084, 313_500),
    (512, 2.0277, 170_240_000, 167_586_546, 437_000),
    (4096, 2.0312, 1_361_920_000, 1_340_692_371, 437_000),
]


@pytest.mark.parametrize("p, limit, ring_spec, ring_half, sharp_half", LEMMAS)
def test_lemma_1_the_large_message_limit(p, limit, ring_spec, ring_half, sharp_half):
    gamma_over_beta = co.ADD_US_PER_BYTE / co.US_PER_BYTE
    assert gamma_over_beta == pytest.approx(0.95 * 100 / 3000)
    want = (p - 1) / p * (2 + gamma_over_beta)
    assert co.limit_ratio(p) == pytest.approx(want, rel=1e-12)
    assert co.limit(p).limit_ratio == limit == round(float(tool.limit_ratio(p)), 4)
    # The quotient falls towards the limit from above and is within 0.01% at 1 PB
    # (the ring at 4,096 endpoints is still 0.13% above it at 1 TB).
    big = 10 ** 15
    for t in (co.ring_latency_us(p), co.rhd_latency_us(p)):
        q = (t + co.host_us_per_byte(p) * big) / (co.sharp_latency_us(p) + co.US_PER_BYTE * big)
        assert want < q < want * 1.0001
    # SHARP's bandwidth gain never passes 2 + gamma/beta, whatever p.
    assert co.limit_ratio(p) < 2 + gamma_over_beta


@pytest.mark.parametrize("p, limit, ring_spec, ring_half, sharp_half", LEMMAS)
def test_lemma_2_the_half_bandwidth_sizes(p, limit, ring_spec, ring_half, sharp_half):
    row = co.limit(p)
    assert row.ring_half_bytes == ring_half
    assert row.sharp_half_bytes == sharp_half
    # The spec's p a / beta leaves the adder out, so it reads 1.6% high.
    assert p * co.message_us(p) / co.US_PER_BYTE == pytest.approx(ring_spec)
    assert float(tool.half_ring_spec(p)) == pytest.approx(ring_spec)
    assert ring_spec / ring_half == pytest.approx(1 + 0.95 / 60, rel=1e-6)
    # At the half size the two terms are equal, so the time is twice the latency.
    n = row.ring_half_bytes
    assert co.ring_us(p, round(n)) == pytest.approx(2 * co.ring_latency_us(p), rel=1e-6)
    assert co.sharp_us(p, round(row.sharp_half_bytes)) == pytest.approx(
        2 * co.sharp_latency_us(p), rel=1e-6)
    for name in ("ring_half_bytes", "rhd_half_bytes", "sharp_half_bytes"):
        theirs = next(r for r in tool.limit_rows() if r["p"] == p)[name]
        assert getattr(row, name) == pytest.approx(theirs, rel=REL)


def test_at_scale_the_ring_is_latency_bound_and_rhd_is_the_host_algorithm():
    # 512 endpoints: the ring's half size is 160 MiB, RHD's under 3 MiB.
    row = co.limit(512)
    assert row.ring_half_bytes > 150 * MIB and row.rhd_half_bytes < 3 * MIB
    assert row.rhd_half_bytes / row.ring_half_bytes == pytest.approx(log2(512) / 511)
    # SHARP's half size depends on p only through the tree depth.
    assert {co.limit(p).sharp_half_bytes for p in (2, 8, 64, 72)} == {313_500}
    assert {co.limit(p).sharp_half_bytes for p in (73, 512, 4096, 5184)} == {437_000}


# --- The trace's 1,600 and 2,900 --------------------------------------------------

def test_the_trace_pair_is_unchanged_and_is_what_this_page_reads():
    by_phase = {s.phase: s for s in simulate()}
    assert by_phase["collective"].allreduce_gbps == co.TRACE_HOST_GBPS == 1600
    assert by_phase["sharp"].allreduce_gbps == co.TRACE_SHARP_GBPS == 2900
    assert by_phase["sharp"].fabric_tbps < by_phase["collective"].fabric_tbps
    assert co.trace_reading().ratio == 1.8125


def test_where_the_models_ratio_equals_the_traces():
    fits = {(f.p, f.against): f for f in co.trace_reading().fits}
    # Against the ring: 3 to 9 endpoints, and nothing from 10 up. The spec said
    # 8 only; 9 fits at 469 MiB, inside the range it searched.
    assert sorted(p for p, a in fits if a == "ring") == [3, 4, 5, 6, 7, 8, 9]
    assert sorted(p for p, a in fits if a == "rhd") == [4, 8]
    assert fits[8, "ring"].bytes / MIB == pytest.approx(75.6, abs=0.05)
    assert fits[9, "ring"].bytes / MIB == pytest.approx(468.8, abs=0.05)
    assert fits[8, "rhd"].bytes / MIB == pytest.approx(23.5, abs=0.05)
    # No one-port reading reaches 1,600 Gb/s: it takes about four ports.
    assert fits[8, "ring"].ports == 3.83
    assert all(f.ports > 3.8 for f in fits.values())
    # From 10 endpoints the ratio against the ring never gets down to 1.8125.
    assert co.limit_ratio(9) < 1.8125 < co.limit_ratio(10)
    assert round(co.limit_ratio(10), 2) == 1.83
    for f in fits.values():
        n = round(f.bytes)
        host = co.ring_us(f.p, n) if f.against == "ring" else co.rhd_us(f.p, n)
        assert host / co.sharp_us(f.p, n) == pytest.approx(1.8125, rel=1e-6)


def test_the_fit_agrees_with_the_tools_closed_form():
    theirs = {(f["p"], f["against"]): f for f in tool.trace_fits()}
    ours = {(f.p, f.against): f for f in co.trace_reading().fits}
    assert set(ours) == set(theirs)
    for key, f in ours.items():
        assert f.bytes == pytest.approx(theirs[key]["bytes"], rel=REL)
        assert f.ports == pytest.approx(theirs[key]["ports"], abs=0.006)


def test_the_adopted_reading_and_what_the_model_gives_for_it():
    t = co.trace_reading()
    assert (t.endpoints, t.bucket_bytes, t.rails) == (8, 64 * MIB, 4)
    # Four ports, 8 endpoints, 64 MiB: 1,664 by ring and 3,026 by SHARP, where
    # the trace types 1,600 and 2,900. The rise is strict either way.
    assert (t.model_host_gbps, t.model_sharp_gbps) == (1664, 3026)
    assert t.model_sharp_gbps > t.model_host_gbps
    assert t.model_host_gbps / t.host_gbps == pytest.approx(1.04, abs=0.005)
    # One port can never finish more payload than it carries.
    for sweep in co.collective().sweeps:
        for r in sweep.rows:
            assert r.host_gbps < r.sharp_gbps < co.LINE_GBPS * co.EFFICIENCY


# --- Allocation ------------------------------------------------------------------

def test_the_three_job_example():
    a = next(x for x in co.collective().allocations if x.id == "biggest-first-fails")
    saving = {j.id: j.saving_ms_per_step for j in a.jobs}
    per_slot = {j.id: j.saving_per_slot_ms for j in a.jobs}
    assert saving == {"A": 12.39, "B": 9.14, "C": 9.14}
    assert per_slot == {"A": 2.48, "B": 3.05, "C": 3.05}
    assert (a.greedy_chosen, a.greedy_saved_ms) == (["A"], 12.39)
    assert (a.chosen, a.saved_ms_per_step) == (["B", "C"], 18.29)
    assert a.ratio_chosen == ["B", "C"]
    assert a.gain_percent == 47.6
    assert "48% more" in a.summary


def test_a_case_where_saving_per_slot_is_strictly_worse():
    a = next(x for x in co.collective().allocations if x.id == "per-slot-fails")
    assert (a.ratio_chosen, a.ratio_saved_ms) == (["X"], 5.86)
    assert (a.chosen, a.saved_ms_per_step) == (["Y"], 9.14)
    assert a.greedy_chosen == ["Y"]
    assert a.ratio_saved_ms < a.saved_ms_per_step
    assert a.gain_percent == 55.9


def test_the_examples_agree_with_the_tool():
    theirs = {k: tool.allocate(v) for k, v in tool.examples().items()}
    for a in co.collective().allocations:
        t = theirs[a.id]
        assert a.chosen == t["exact"][0] and a.saved_ms_per_step == pytest.approx(t["exact"][1], abs=0.006)
        assert a.greedy_chosen == t["greedy"][0]
        assert a.ratio_chosen == t["ratio"][0]
        for j in a.jobs:
            assert j.saving_ms_per_step == pytest.approx(t["savings_ms"][j.id], abs=0.006)
            # Each job's endpoints fit under the leaves it names.
            leaves = [s for s in j.footprint if s.startswith("leaf")]
            assert j.endpoints <= len(leaves) * co.LEAF_DOWN_PORTS
            assert ("spine" in j.footprint) == (co.tree_depth(j.endpoints) == 2)


def test_exact_is_never_worse_than_either_greedy_rule_and_matches_the_tools_search():
    rng = random.Random(358)
    switches = [f"s{i}" for i in range(6)]
    strictly_better = {"saving": 0, "ratio": 0}
    for _ in range(300):
        capacity = {s: rng.randint(1, 3) for s in switches}
        count = rng.randint(1, 9)
        weights = [float(rng.randint(1, 40)) for _ in range(count)]
        footprints = [rng.sample(switches, rng.randint(1, 4)) for _ in range(count)]
        chosen, value = co.solve_exact(weights, footprints, capacity)
        # Feasible.
        for s in switches:
            assert sum(s in footprints[j] for j in chosen) <= capacity[s]
        assert value == sum(weights[j] for j in chosen)
        greedy = co.solve_greedy(weights, footprints, capacity)
        ratio = co.solve_greedy(weights, footprints, capacity, per_slot=True)
        assert value >= greedy[1] and value >= ratio[1]
        strictly_better["saving"] += value > greedy[1]
        strictly_better["ratio"] += value > ratio[1]
        jobs = [{"id": str(j), "w": tool.F(int(weights[j])), "footprint": footprints[j]}
                for j in range(count)]
        assert float(tool.solve_exact(jobs, capacity)[1]) == value
        assert float(tool.solve_greedy(jobs, capacity, "saving")[1]) == greedy[1]
        assert float(tool.solve_greedy(jobs, capacity, "ratio")[1]) == ratio[1]
    assert strictly_better["saving"] > 0 and strictly_better["ratio"] > 0


def test_exact_search_refuses_more_jobs_than_it_can_enumerate():
    with pytest.raises(ValueError):
        co.solve_exact([1.0] * 17, [["s"]] * 17, {"s": 1})


# --- The simulation ---------------------------------------------------------------

# A subset of the tool's cases, to keep the suite quick; the tool runs them all.
@pytest.mark.parametrize("alg, p, n", [
    ("ring", 8, MIB), ("ring", 16, 16 * MIB), ("rhd", 8, MIB),
    ("rhd", 128, 16 * MIB), ("sharp", 8, MIB), ("sharp", 144, MIB),
])
def test_the_closed_forms_match_a_chunked_simulation_within_3_percent(alg, p, n):
    assert (alg, p, n) in tool.SIM_CASES and n >= MIB
    closed = {"ring": co.ring_us, "rhd": co.rhd_us, "sharp": co.sharp_us}[alg](p, n)
    simulated = tool.simulate([(alg, p, n)])[0]["des_us"]
    assert abs(simulated - closed) / closed < 0.03
    # Seeded: the same run gives the same time.
    assert tool.simulate([(alg, p, n)])[0]["des_us"] == simulated


# --- The served answer -------------------------------------------------------------

def test_the_route_serves_it_leveled_with_estimates_labelled():
    client = TestClient(api)
    body = client.get("/api/collective").json()
    basis = {c["label"]: c["basis"] for c in body["constants"]}
    assert basis["Port speed"] == basis["Largest streaming message"] == "sourced"
    assert basis["Ports facing down on a leaf"] == "assumption"
    for label in ("Endpoint cost per message", "One switch, port to port",
                  "Reduction pipeline, per switch level", "Adding on the GPU",
                  "Share of the line rate that is payload"):
        assert basis[label] == "estimate"
    assert "teaching values" in body["capacityNote"]
    assert [s["p"] for s in body["sweeps"]] == [8, 64, 512, 4096]
    assert [r["overSatMax"] for r in body["sweeps"][0]["rows"]] == [False] * 8 + [True]
    assert body["sweeps"][0]["rows"][0]["bytes"] == co.SAT_THRESHOLD_BYTES
    notes = [client.get(f"/api/collective?level={n}").json()["note"] for n in range(1, 6)]
    assert len(set(notes)) == 5
    assert len(notes[0]) > len(notes[2]) > len(notes[4])
    # The numbers do not move with the reading level.
    for n in (1, 5):
        other = client.get(f"/api/collective?level={n}").json()
        assert {k: v for k, v in other.items() if k != "note"} == {
            k: v for k, v in body.items() if k != "note"}


def test_the_headline_gains():
    by = {(r.p, r.bytes): r for s in co.collective().sweeps for r in s.rows}
    # About 2 times on 64 MiB and up, at every size of job from 64 endpoints.
    for p in (64, 512, 4096):
        assert 2.0 <= by[p, 64 * MIB].speedup <= 2.15
    # 12 and 16 times on 64 KiB at 512 and 4,096 endpoints.
    assert (by[512, 64 * KIB].speedup, by[4096, 64 * KIB].speedup) == (12.17, 16.14)
    # The gain falls as the message grows and rises with the job.
    for s in co.collective().sweeps:
        ups = [r.speedup for r in s.rows]
        assert ups == sorted(ups, reverse=True)
    for n in co.SWEEP_BYTES:
        assert by[8, n].speedup < by[64, n].speedup < by[512, n].speedup < by[4096, n].speedup
