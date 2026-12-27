"""Full-trace invariants for the H710 and A310 engine: assert over the whole
simulate() trace and over the read-rate model, no HTTP layer."""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    CONSTANTS,
    COLD_DAYS,
    DRIVES_PER_CHASSIS,
    FILE_PATH,
    HDD_SIZES_TB,
    MBPS_PER_CORE_DEFAULT,
    POLICY,
    YOUNG_DAYS,
    binding,
    build_pool,
    ceiling_sweep,
    chassis_raw_tb,
    pool_ceilings,
    pool_spec,
    pools,
    restripe,
    separate_system_path,
    simulate,
    target_pool,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "ingest", "age-flash", "policy-h", "age-hybrid", "policy-a", "recall", "steady",
]
JOB_PHASES = {"policy-h", "policy-a", "steady"}

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY, clock="elapsed_days")
POOLS = {p.id: p for p in pools()}


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle, and deterministic."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- the invariant the twin exists for ---------------------------------------


def test_the_path_never_changes():
    """THE invariant. The file changes pool three times and its path zero
    times: path_changes is 0 on every step and file_path is one string."""
    trace = simulate()
    assert trace[-1].moves_done == 3, "three moves, or the invariant is untested"
    for s in trace:
        assert s.path_changes == 0, f"step {s.step} ({s.phase}): the path changed"
        assert s.file_path == FILE_PATH
    assert len({s.file_path for s in trace}) == 1


def test_path_changes_is_counted_not_assumed():
    """restripe() hands back the path it was given for every pool, and the
    counterfactual address really does differ per pool, so the two counters
    are measurements of two designs and not two constants."""
    for pool in POOLS:
        assert restripe(FILE_PATH, pool) == FILE_PATH
    assert len({separate_system_path(pool) for pool in POOLS}) == len(POOLS)


def test_a_separate_system_per_tier_would_change_the_path_at_every_move():
    for s in simulate():
        assert s.cf_path_changes == s.moves_done


def test_one_file_three_pools():
    trace = simulate()
    assert [s.file_pool for s in trace] == [
        "flash", "flash", "h710", "h710", "a310", "a310", "h710",
    ]
    assert {s.file_pool for s in trace} == set(POOLS)
    assert len({s.file_size_gb for s in trace}) == 1


# --- the policy ---------------------------------------------------------------


def test_the_file_moves_only_when_the_job_runs_and_the_policy_says_so():
    trace = simulate()
    for prev, s in zip(trace, trace[1:]):
        if s.phase in JOB_PHASES:
            want = target_pool(s.elapsed_days, s.days_since_access)
            assert s.file_pool == want, f"step {s.step}: policy says {want}"
            assert s.moved == (want != prev.file_pool)
        else:
            assert not s.moved and s.file_pool == prev.file_pool, (
                f"step {s.step} ({s.phase}): the file moved with no job run"
            )
        assert s.moves_done == prev.moves_done + (1 if s.moved else 0)
    assert trace[0].moves_done == 0 and not trace[0].moved


def test_policy_rules_first_match_wins():
    assert target_pool(0, 0) == "flash"
    assert target_pool(YOUNG_DAYS - 1, YOUNG_DAYS - 1) == "flash"
    # A young file is never archived, however idle: rule 1 is tried first.
    assert target_pool(YOUNG_DAYS - 1, 10_000) == "flash"
    assert target_pool(YOUNG_DAYS, 0) == "h710"
    assert target_pool(1000, COLD_DAYS - 1) == "h710"
    assert target_pool(1000, COLD_DAYS) == "a310"
    assert [r.order for r in POLICY] == [1, 2, 3]
    assert [r.target for r in POLICY] == ["flash", "a310", "h710"]
    assert str(YOUNG_DAYS) in POLICY[0].matches and str(COLD_DAYS) in POLICY[1].matches


def test_a_lit_policy_region_means_the_job_ran():
    for s in simulate():
        assert ("policy" in s.active_regions) == (s.phase in JOB_PHASES), s.phase
        assert "namespace" in s.active_regions
        assert f"pool-{s.file_pool}" in s.active_regions
        assert f"ceil-{s.file_pool}" in s.active_regions


# --- the read-rate model ------------------------------------------------------


def test_read_rate_is_the_minimum_of_its_three_ceilings():
    for s in simulate():
        ceilings = {
            "disk": s.disk_ceiling_mbps,
            "cpu": s.cpu_ceiling_mbps,
            "network": s.network_ceiling_mbps,
        }
        assert s.read_mbps == min(ceilings.values()), f"step {s.step}"
        assert ceilings[s.read_limiter] == s.read_mbps, f"step {s.step}: wrong limiter"
        pool = POOLS[s.file_pool]
        assert (s.read_mbps, s.read_limiter) == (pool.read_mbps, pool.read_limiter)


def test_ceilings_against_hand_calculation():
    """Independent arithmetic, written out, not through pool_ceilings()."""
    h, a, f = POOLS["h710"], POOLS["a310"], POOLS["flash"]
    # disk: nodes x drives x MB/s per drive
    assert h.disk_ceiling_mbps == 4 * 15 * 200 == 12_000
    assert a.disk_ceiling_mbps == 4 * 15 * 200 == 12_000
    assert f.disk_ceiling_mbps == 3 * 24 * 3000 == 216_000
    # cpu: nodes x cores x MB/s per core
    assert h.cpu_ceiling_mbps == 4 * 16 * 250 == 16_000
    assert a.cpu_ceiling_mbps == 4 * 8 * 250 == 8_000
    assert f.cpu_ceiling_mbps == 3 * 48 * 250 == 36_000
    # network: nodes x ports x Gb/s x 125
    assert h.network_ceiling_mbps == a.network_ceiling_mbps == 4 * 2 * 100 * 125 == 100_000
    assert f.network_ceiling_mbps == 3 * 2 * 100 * 125 == 75_000
    assert (h.read_mbps, h.read_limiter) == (12_000, "disk")
    assert (a.read_mbps, a.read_limiter) == (8_000, "cpu")
    assert (f.read_mbps, f.read_limiter) == (36_000, "cpu")


def test_the_two_hard_disk_pools_differ_only_in_the_node():
    h, a = pool_spec("h710"), pool_spec("a310")
    same = ("nodes", "drives_per_node", "drive_kind", "drive_tb", "front_end_ports", "front_end_gbps")
    for key in same:
        assert h[key] == a[key], key
    assert h["cores_per_node"] == 2 * a["cores_per_node"] == 16
    assert h["memory_gb"] == 2 * a["memory_gb"] == 192
    assert POOLS["h710"].disk_ceiling_mbps == POOLS["a310"].disk_ceiling_mbps
    assert POOLS["h710"].raw_tb == POOLS["a310"].raw_tb


@pytest.mark.parametrize("nodes", [4, 8, 20, 64, 252])
@pytest.mark.parametrize("per_core", [50, 187.5, 250, 375, 1000])
def test_with_equal_nodes_the_a310_cpu_ceiling_is_half_the_h710s(nodes, per_core):
    h = build_pool(pool_spec("h710"), per_core, nodes)
    a = build_pool(pool_spec("a310"), per_core, nodes)
    assert a.cpu_ceiling_mbps * 2 == h.cpu_ceiling_mbps
    assert a.disk_ceiling_mbps == h.disk_ceiling_mbps
    assert a.read_mbps <= h.read_mbps


def test_the_read_rate_falls_at_each_move_down_and_only_the_node_explains_it():
    trace = simulate()
    by_phase = {s.phase: s for s in trace}
    assert by_phase["ingest"].read_mbps > by_phase["policy-h"].read_mbps > by_phase["policy-a"].read_mbps
    assert by_phase["policy-h"].read_limiter == "disk"
    assert by_phase["policy-a"].read_limiter == "cpu"
    # Same disk ceiling before and after the second move: the disks did not slow.
    assert by_phase["policy-h"].disk_ceiling_mbps == by_phase["policy-a"].disk_ceiling_mbps
    assert by_phase["recall"].read_mbps == by_phase["policy-a"].read_mbps
    assert by_phase["steady"].read_mbps == by_phase["policy-h"].read_mbps


@pytest.mark.parametrize("pool_id", ["flash", "h710", "a310"])
def test_which_ceiling_binds_does_not_depend_on_the_node_count(pool_id):
    """All three ceilings are linear in n, so the limiter is a property of the
    node, and the rate is exactly proportional to n. (The spec expected the
    limiter to flip with node count; under its own model it cannot.)"""
    spec = pool_spec(pool_id)
    base = build_pool(spec, MBPS_PER_CORE_DEFAULT, 1)
    for n in (3, 4, 8, 63, 252):
        p = build_pool(spec, MBPS_PER_CORE_DEFAULT, n)
        assert p.read_limiter == base.read_limiter
        assert p.read_mbps == n * base.read_mbps


def test_limiting_cases_of_the_model():
    kw = dict(nodes=4, drives_per_node=15, drive_seq_mbps=200, cores_per_node=16,
              mbps_per_core=250, front_end_ports=2, front_end_gbps=100)
    # Starve one resource and it binds; flood it and it cannot.
    assert binding(pool_ceilings(**{**kw, "mbps_per_core": 1}))[1] == "cpu"
    assert binding(pool_ceilings(**{**kw, "drive_seq_mbps": 1}))[1] == "disk"
    assert binding(pool_ceilings(**{**kw, "front_end_gbps": 1}))[1] == "network"
    assert binding(pool_ceilings(**{**kw, "front_end_gbps": 1}))[0] == 4 * 2 * 1 * 125
    flooded = pool_ceilings(**{**kw, "mbps_per_core": 10**6, "front_end_gbps": 10**6})
    assert binding(flooded) == (12_000, "disk")
    # A tie is broken deterministically, disk first.
    assert binding({"disk": 5, "cpu": 5, "network": 5}) == (5, "disk")


def test_the_sweep_flips_each_pool_at_its_own_threshold():
    """Per node the disks deliver 15 x 200 = 3000 MB/s. The processor ceiling
    crosses that at 3000/16 = 187.5 MB/s per core on an H710 node and at
    3000/8 = 375 on an A310 node: between the two, only the A310 is
    processor-bound."""
    rows = ceiling_sweep()
    assert [r.mbps_per_core for r in rows] == sorted(r.mbps_per_core for r in rows)
    assert [r.is_default for r in rows].count(True) == 1
    seen = set()
    for r in rows:
        lim = {p.pool_id: p.read_limiter for p in r.pools}
        c = r.mbps_per_core
        assert lim["h710"] == ("cpu" if c < 187.5 else "disk"), c
        assert lim["a310"] == ("cpu" if c < 375 else "disk"), c
        seen.add((lim["h710"], lim["a310"]))
        if r.is_default:
            assert c == MBPS_PER_CORE_DEFAULT
            for p in r.pools:
                assert (p.read_mbps, p.read_limiter) == (
                    POOLS[p.pool_id].read_mbps, POOLS[p.pool_id].read_limiter)
    assert seen == {("cpu", "cpu"), ("disk", "cpu"), ("disk", "disk")}, (
        "the sweep must show all three regimes"
    )


def test_read_seconds_is_size_over_rate():
    for s in simulate():
        assert s.read_seconds == pytest.approx(s.file_size_gb * 1000 / s.read_mbps, abs=0.05)


# --- capacity -----------------------------------------------------------------


def test_pool_capacities_sum_to_the_clusters_raw():
    total = sum(p.raw_tb for p in POOLS.values())
    for s in simulate():
        assert s.cluster_raw_tb == pytest.approx(total)
    for p in POOLS.values():
        assert p.drives == p.nodes * p.drives_per_node
        assert p.raw_tb == pytest.approx(p.drives * p.drive_tb)
    assert POOLS["h710"].drives == POOLS["a310"].drives == DRIVES_PER_CHASSIS


def test_chassis_arithmetic_matches_every_offered_size():
    """Dell's pages: sixty drives a chassis, sizes 2 to 24 TB, 120 TB to
    1.4 PB, and capacity options 120, 240, 480, 720, 960 TB, 1.2 and 1.4 PB."""
    assert HDD_SIZES_TB == (2, 4, 8, 12, 16, 20, 24)
    raws = [chassis_raw_tb(size) for size in HDD_SIZES_TB]
    assert raws == [120, 240, 480, 720, 960, 1200, 1440]
    assert raws[0] == 120
    assert round(raws[-1] / 1000, 1) == 1.4
    assert DRIVES_PER_CHASSIS == CONSTANTS["nodes_per_chassis"].value * CONSTANTS["hdd_drives_per_node"].value
    # Cluster rows: 252 nodes is 63 chassis, and 63 full chassis is Dell's
    # "75 PB" only if PB is read loosely: 63 x 1.44 = 90.72. Recorded in the
    # README as a discrepancy on Dell's page, not asserted as a fact.
    assert 252 / CONSTANTS["nodes_per_chassis"].value == 63
    assert pool_spec("h710")["drive_tb"] in HDD_SIZES_TB


def test_a_move_changes_the_split_of_used_capacity_never_the_sum():
    trace = simulate()
    file_tb = trace[0].file_size_gb / 1000
    for s in trace:
        assert s.used_tb == pytest.approx(s.flash_used_tb + s.h710_used_tb + s.a310_used_tb)
        assert s.used_tb == pytest.approx(trace[0].used_tb)
        assert s.used_tb <= s.cluster_raw_tb
    for prev, s in zip(trace, trace[1:]):
        used = lambda t, pool: getattr(t, f"{pool}_used_tb")  # noqa: E731
        if s.moved:
            assert used(s, s.file_pool) == pytest.approx(used(prev, s.file_pool) + file_tb)
            assert used(s, prev.file_pool) == pytest.approx(used(prev, prev.file_pool) - file_tb)
        else:
            for pool in POOLS:
                assert used(s, pool) == used(prev, pool)


# --- constants and prose ------------------------------------------------------


def test_every_constant_has_a_unit_a_source_and_an_honest_flag():
    for c in CONSTANTS.values():
        assert c.unit and c.source and c.blurb, c.id
        if c.estimated:
            assert c.source.startswith("estimate"), c.id
        else:
            assert "dell.com" in c.source or "arithmetic" in c.source, c.id
    # No throughput figure is published: every rate constant is an estimate.
    for cid in ("hdd_seq_mbps", "nvme_seq_mbps", "mbps_per_core"):
        assert CONSTANTS[cid].estimated


def test_the_longest_stage_is_the_idle_months_on_the_hybrid_pool():
    trace = simulate()
    longest = max(trace, key=lambda s: s.cycle_cost)
    assert longest.phase == "age-hybrid"
    assert sum(1 for s in trace if s.cycle_cost == longest.cycle_cost) == 1
    assert longest.days_since_access >= COLD_DAYS


def test_step_prose_quotes_the_numbers_the_step_carries():
    """The description is built from the same pool the state is, so the rate
    and the path it names are the step's own."""
    from app.leveling import resolve

    for s in simulate():
        for level in (1, 3, 5):
            text = resolve(s.description, level)
            assert f"{s.read_mbps:,}" in text, (s.phase, level)
    for s in simulate():
        if s.moved:
            assert FILE_PATH in s.description or "path" in s.description.lower()


def test_every_trace_step_is_authored_at_one_three_and_five():
    from app.leveling import registry, resolve

    reg = registry()
    for s in simulate():
        variants = reg.get(s.description)
        assert variants is not None and {1, 3, 5} <= set(variants), s.phase
        assert len({resolve(s.description, lv) for lv in (1, 3, 5)}) == 3
        assert len(variants[1]) > len(variants[5])
