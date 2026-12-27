"""Full-trace invariants for the PowerScale-for-Azure engine: assert over the
whole simulate() trace, no HTTP layer."""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    ARITHMETIC,
    CLOUD_DISKS,
    CLOUD_NODES,
    CLOUD_VMS,
    DAILY_CHANGE_TB,
    DATASET_TB,
    EFFECTIVE_GBPS,
    FULL_SYNC_MINUTES,
    INCREMENTAL_MINUTES,
    LINK_GBPS,
    MAX_CLOUD_NODES,
    MAX_RAW_TIB,
    MIN_CLOUD_NODES,
    ON_PREM_MAX_NODES,
    ONPREM_SERVING,
    PROTOCOLS,
    RAW_CAPACITY_TIB,
    SOURCE_PATH,
    TARGET_PATH,
    TRANSFER_PHASES,
    simulate,
    tb_per_minute,
    transfer_minutes,
    usable_fraction_plus_2n,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "onprem", "deploy", "form", "serve", "pair",
    "replicate", "incremental", "attach", "steady",
]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

TIB_IN_TB = 1.099511627776


def _first(trace, phase):
    return next(i for i, s in enumerate(trace) if s.phase == phase)


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle — and deterministic.
    The shared definitions live in twinkit.testing."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- the claim: three zeroes and a one ----------------------------------------


def test_nothing_is_ever_converted():
    """THE invariant. The dataset is OneFS files at the source, OneFS files in
    flight and OneFS files at the target; there is no step in which it is
    anything else."""
    for s in simulate():
        assert s.format_conversions == 0, f"step {s.step} ({s.phase})"


def test_the_application_never_changes():
    """Including at the attach step — the one step that could have moved it."""
    trace = simulate()
    assert any(s.phase == "attach" for s in trace), "no attach step: untested"
    for s in trace:
        assert s.application_changes == 0, f"step {s.step} ({s.phase})"


def test_no_dell_hardware_ever_reaches_azure():
    """The hardware is deleted, not relocated: cloud nodes appear while the
    hardware counter stays at zero."""
    trace = simulate()
    assert max(s.cloud_nodes for s in trace) > 0, "no cloud nodes: untested"
    for s in trace:
        assert s.dell_hardware_in_azure == 0, f"step {s.step} ({s.phase})"
        assert not any(r.startswith(("node-", "drives-")) and r not in ONPREM_SERVING
                       for r in s.active_regions)


def test_the_cloud_cluster_presents_exactly_one_namespace_once_formed():
    """0 before OneFS forms the cluster, 1 on every step after — replication,
    growth of the dataset and cloud clients attaching never mint a second."""
    trace = simulate()
    form = _first(trace, "form")
    for s in trace[:form]:
        assert s.namespaces == 0, f"step {s.step}: a namespace before a cluster"
    for s in trace[form:]:
        assert s.namespaces == 1, f"step {s.step} ({s.phase}): {s.namespaces}"
        assert "ns-azure" in s.active_regions


def test_the_same_path_and_the_same_protocols_at_both_ends():
    """No path remapping and no protocol substitution: the target path is the
    source path, and every protocol offered in Azure is offered on-premises."""
    assert SOURCE_PATH == TARGET_PATH
    assert ARITHMETIC.source_path == ARITHMETIC.target_path == SOURCE_PATH
    assert SOURCE_PATH.startswith("/ifs/")
    assert PROTOCOLS == ["NFS", "SMB", "S3"]
    assert ARITHMETIC.protocols == PROTOCOLS
    # The step that pairs the clusters names the path it keeps.
    pair = next(s for s in simulate() if s.phase == "pair")
    assert SOURCE_PATH in pair.description


# --- the on-premises side is never disturbed -----------------------------------


def test_the_on_premises_cluster_serves_on_every_step():
    """This is an extension, not a migration: there is no cutover and no
    window. Every on-premises region is lit from the first step to the last."""
    for s in simulate():
        for rid in ONPREM_SERVING:
            assert rid in s.active_regions, (
                f"step {s.step} ({s.phase}): {rid} went dark — someone cut over"
            )


# --- the cloud cluster --------------------------------------------------------


def test_cloud_nodes_appear_together_each_with_its_disks():
    """Nodes are identical and deployed as a set: the lit VM set is empty or
    all four, and a VM is never lit without its managed disks."""
    for s in simulate():
        vms = {r for r in s.active_regions if r in CLOUD_VMS}
        disks = {r for r in s.active_regions if r in CLOUD_DISKS}
        assert vms in (set(), set(CLOUD_VMS)), f"step {s.step}: partial {vms}"
        assert len(vms) == len(disks) == s.cloud_nodes
        assert ("azure-platform" in s.active_regions) == bool(vms)


def test_infrastructure_then_file_system_then_protocols():
    """A cluster cannot form before its machines exist, and cannot serve
    before it has formed."""
    trace = simulate()
    assert _first(trace, "deploy") < _first(trace, "form") < _first(trace, "serve")
    for s in trace:
        if "ns-azure" in s.active_regions:
            assert s.cloud_nodes == CLOUD_NODES
        if "proto-azure" in s.active_regions:
            assert "ns-azure" in s.active_regions
        if "gpu-azure" in s.active_regions:
            assert "proto-azure" in s.active_regions


def test_the_build_is_within_the_products_published_limits():
    """4 to 18 nodes and at most 5,760 TiB raw (Dell's deployment guide);
    the ceiling is far below an on-premises cluster's, and the test says so."""
    assert (MIN_CLOUD_NODES, MAX_CLOUD_NODES, MAX_RAW_TIB) == (4, 18, 5760)
    assert MAX_RAW_TIB / 1024 == pytest.approx(5.625)  # Microsoft's "5.6 PiB"
    assert MIN_CLOUD_NODES <= CLOUD_NODES <= MAX_CLOUD_NODES
    assert RAW_CAPACITY_TIB == (
        ARITHMETIC.cloud_nodes * ARITHMETIC.disks_per_node * ARITHMETIC.disk_tib
    )
    assert 10 <= RAW_CAPACITY_TIB <= MAX_RAW_TIB
    assert ON_PREM_MAX_NODES / MAX_CLOUD_NODES == 14
    for s in simulate():
        assert s.cloud_nodes in (0, CLOUD_NODES)
        assert s.raw_capacity_tib in (0, RAW_CAPACITY_TIB)


def test_the_dataset_fits_after_protection_is_paid_for_twice():
    """+2n on four nodes leaves half the raw capacity (illustrative), on top
    of disks Azure already keeps redundant. The dataset still has to fit."""
    assert usable_fraction_plus_2n(4) == 0.5
    assert usable_fraction_plus_2n(18) == pytest.approx(16 / 18)
    usable_tb = RAW_CAPACITY_TIB * usable_fraction_plus_2n(CLOUD_NODES) * TIB_IN_TB
    assert DATASET_TB + 30 * DAILY_CHANGE_TB < usable_tb


# --- the cost: bounded by the link ----------------------------------------------


def test_link_arithmetic():
    """The pure functions, pinned directly."""
    assert tb_per_minute(8.0) == pytest.approx(0.06)
    assert tb_per_minute(8.0) * 60 == pytest.approx(3.6)
    assert transfer_minutes(108.0, 8.0) == 1800
    assert transfer_minutes(108.0, 4.0) == 3600  # halve the link, double the wait
    assert FULL_SYNC_MINUTES == 30 * 60
    assert INCREMENTAL_MINUTES == 36
    assert ARITHMETIC.full_sync_hours == 30.0
    assert ARITHMETIC.incremental_minutes == 36


def test_replication_never_exceeds_the_link():
    assert EFFECTIVE_GBPS <= LINK_GBPS
    for s in simulate():
        assert s.link_gbps <= LINK_GBPS, f"step {s.step}"
        assert s.link_gbps in (0.0, EFFECTIVE_GBPS)


def test_every_transferred_terabyte_is_rate_times_time():
    """The ledger: each step's increase in transferred_tb equals link rate ×
    transfer minutes, and the link cannot have been busy for longer than the
    clock advanced."""
    trace = simulate()
    prev_tb, prev_t = 0.0, 0
    for s in trace:
        delta = s.transferred_tb - prev_tb
        assert delta == pytest.approx(tb_per_minute(s.link_gbps) * s.transfer_minutes), (
            f"step {s.step} ({s.phase}): {delta} TB appeared without the link carrying it"
        )
        assert s.transfer_minutes <= s.elapsed_minutes - prev_t or s.step == 0
        prev_tb, prev_t = s.transferred_tb, s.elapsed_minutes
    full = [s for s in trace if s.phase == "replicate"]
    assert sum(s.transfer_minutes for s in full) == FULL_SYNC_MINUTES
    assert full[-1].transferred_tb == pytest.approx(DATASET_TB)


def test_the_link_is_lit_exactly_while_it_carries_data():
    for s in simulate():
        busy = s.link_gbps > 0
        assert ("link" in s.active_regions) == busy, f"step {s.step} ({s.phase})"
        assert busy == (s.transfer_minutes > 0)
        if busy:
            assert s.phase in TRANSFER_PHASES
            assert "synciq" in s.active_regions


def test_nothing_moves_before_the_policy_exists():
    trace = simulate()
    first_transfer = _first(trace, "replicate")
    assert _first(trace, "pair") < first_transfer
    for s in trace[:first_transfer]:
        assert s.transferred_tb == 0 and s.replicated_percent == 0
        assert s.link_gbps == 0
    pair = trace[_first(trace, "pair")]
    assert "synciq" in pair.active_regions and "link" not in pair.active_regions


def test_replicated_percent_is_monotonic_and_matches_the_ledger():
    trace = simulate()
    pcts = [s.replicated_percent for s in trace]
    assert all(a <= b for a, b in zip(pcts, pcts[1:]))
    assert pcts[-1] == 100
    for s in trace:
        expected = min(100, round(100 * s.transferred_tb / DATASET_TB))
        assert s.replicated_percent == expected, f"step {s.step}"


def test_the_first_full_sync_is_the_longest_stage():
    """Unique max cycle_cost. The data is not converted, but it still has to
    travel — that is the honest price of the claim."""
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == max_cost]
    assert len(longest) == 1
    assert longest[0].phase == "replicate"
    assert longest[0].step == _first(trace, "replicate")


def test_an_incremental_costs_far_less_than_the_full_sync():
    trace = simulate()
    incr = next(s for s in trace if s.phase == "incremental")
    assert incr.transfer_minutes == INCREMENTAL_MINUTES
    assert incr.transfer_minutes * 10 < FULL_SYNC_MINUTES
    before = trace[incr.step - 1]
    assert incr.transferred_tb - before.transferred_tb == pytest.approx(DAILY_CHANGE_TB)
    # A day passed since the full sync finished: the replica lags by the schedule.
    assert incr.elapsed_minutes - before.elapsed_minutes == 24 * 60


# --- the replica is a replica -----------------------------------------------------


def test_the_target_is_read_only_throughout():
    """A SyncIQ target is read-only while its policy is in force. The trace
    never fails over, so the target is never writable — a replica, not a
    second master, and not a backup."""
    for s in simulate():
        assert s.target_writable is False, f"step {s.step} ({s.phase})"


def test_cloud_compute_attaches_only_to_a_complete_replica_and_reads_locally():
    trace = simulate()
    attach = next(s for s in trace if s.phase == "attach")
    for s in trace[: attach.step]:
        assert "gpu-azure" not in s.active_regions, f"step {s.step}"
    assert attach.replicated_percent == 100
    # Reads are served in Azure: the WAN is not in the training loop.
    assert attach.link_gbps == 0 and "link" not in attach.active_regions
    assert {"proto-azure", "ns-azure", *CLOUD_VMS} <= set(attach.active_regions)
    assert TARGET_PATH in attach.description


def test_the_last_step_lights_the_whole_map():
    last = simulate()[-1]
    assert set(last.active_regions) == {r.id for r in ANATOMY.regions}


def test_the_costs_are_stated_in_the_trace_not_only_in_the_readme():
    """Double protection, the link bound, the scale ceiling and 'not a
    backup' must each appear in step prose at the standard level."""
    text = " ".join(s.description for s in simulate())
    assert "already" in text and "+2n" in text
    assert "30 hours" in text
    assert "18 nodes" in text and "252" in text
    assert "not a backup" in text
    assert "read-only" in text


def test_every_trace_step_is_authored_at_every_level():
    from app.leveling import LEVELS, resolve

    for s in simulate():
        texts = {lv: resolve(s.description, lv) for lv in LEVELS}
        assert len(set(texts.values())) == len(LEVELS), s.phase
        assert len(texts[1]) > len(texts[5]), s.phase
