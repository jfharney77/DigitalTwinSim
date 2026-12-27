"""C9 — a MIG partition becomes Run:ai's pool.

Tolerance, stated: zero. Devices are whole, SM slices are sevenths of a GPU
held as exact binary floats (1.0 and 2.0), and device-minutes are integers.
The capacity seam allows 1e-9 for float addition and nothing else.
"""

from __future__ import annotations

import copy

import pytest

from compose import Chain, Link, assert_seams, presets, run
from compose.couplings import c9_mig_partition_to_runai_pool as c9
from compose.loader import load_engine


def _chain(params: dict, runai: dict | None = None) -> Chain:
    return Chain(id="t-c9", scenarios={"NvidiaRunAI": runai or {}},
                 links=(Link("c9", "NvidiaMIG", "NvidiaRunAI", params),))


def _engines():
    return load_engine("NvidiaMIG").engine, load_engine("NvidiaRunAI").engine


def test_the_partition_is_the_pool_device_for_device():
    trace = run(presets.chain("partition-to-pool"))
    assert_seams(trace)
    devices, capacity, minutes = trace.seams
    assert devices.abs_error == 0 and devices.tolerance == 0
    assert capacity.abs_error == 0 and capacity.tolerance <= 1e-9
    assert minutes.abs_error == 0 and minutes.tolerance == 0
    # Eight H100s of four instances (2g + 2g + 2g + 1g = 7 SM slices each).
    assert devices.lhs == 32 and capacity.lhs == 56
    assert minutes.lhs == 32 * 780
    runai = trace.stages[-1]
    assert runai.scenario == {"policy": "reclaim", "poolGpus": 32,
                              "quotas": {"vision": 12, "nlp": 12, "robotics": 8}}
    assert runai.injected_config["smSlicesPerSlot"] == [2.0, 2.0, 2.0, 1.0] * 8


def test_the_pool_is_busy_enough_for_the_identity_to_mean_something():
    """allocated + idle == offered is trivially true of an empty pool."""
    trace = run(presets.chain("partition-to-pool"))
    allocated = [t.values["NvidiaRunAI.devices_allocated"] for t in trace.timeline]
    assert min(allocated) == 0 and max(allocated) == 32
    assert len(set(allocated)) >= 4


def test_equal_device_counts_are_not_equal_compute():
    """The scheduler counts devices; the partition's instances differ in size."""
    trace = run(presets.chain("partition-to-pool"))
    last = trace.timeline[-1].values
    per_device = {
        p: last[f"NvidiaRunAI.sm_slices_{p}"] / last[f"NvidiaRunAI.devices_{p}"]
        for p in ("vision", "nlp", "robotics")
    }
    assert len(set(per_device.values())) > 1, per_device
    assert all(1.0 <= v <= 2.0 for v in per_device.values())


@pytest.mark.parametrize("params, devices, sm_slices", [
    ({"gpus": 8, "mig_phase": "fault"}, 24, 40),    # instance 2 (2g) faulted on every GPU
    ({"gpus": 8, "mig_step": 2}, 24, 48),           # the partition half built: three 2g
    ({"gpus": 1}, 4, 7),                            # one GPU: nothing bigger than 4 fits
    ({"gpus": 3, "mig_phase": "running"}, 12, 21),
])
def test_the_identity_holds_for_other_partitions_and_pool_sizes(params, devices, sm_slices):
    trace = run(_chain(params))
    assert_seams(trace)
    assert trace.seams[0].lhs == devices
    assert trace.seams[1].lhs == sm_slices
    quotas = trace.stages[-1].scenario["quotas"]
    assert sum(quotas.values()) == devices, "every guaranteed device is backed by an instance"


def test_a_faulted_instance_is_not_offered_and_the_chain_says_so():
    trace = run(_chain({"gpus": 8, "mig_phase": "fault"}))
    cfg = trace.stages[-1].injected_config
    assert cfg["instancesOfferedPerGpu"] == [1, 3, 4]
    assert any("faulted" in n for n in trace.notes)
    # The MIG ledger still counts the faulted instance's slices as held.
    assert trace.stages[0].summary["smSlicesAllocated"] == 7


def test_no_partition_is_refused_not_scheduled():
    for phase in ("whole", "enable"):
        with pytest.raises(c9.NothingOffered, match="offers no GPU instance"):
            run(_chain({"mig_phase": phase}))


def test_quotas_that_do_not_add_up_to_the_partition_are_refused():
    with pytest.raises(c9.QuotasDoNotCoverThePool, match="backed by a device"):
        run(_chain({"gpus": 8}, {"quotas": {"vision": 16, "nlp": 12, "robotics": 8}}))
    trace = run(_chain({"gpus": 8}, {"quotas": {"vision": 16, "nlp": 8, "robotics": 8}}))
    assert_seams(trace)


def test_the_seam_catches_a_scheduler_that_binds_what_was_not_offered():
    """Adversarial: the identity must be able to fail. Doctor one tick so a
    workload sits on a slot the partition never offered, then on a slot
    another workload already holds."""
    mig, runai = _engines()
    sizes, per = list(mig.SIZES), int(mig.UNITS_PER_SLICE)
    mig_trace = mig.simulate()
    scn, cfg, _ = c9.adapt(mig_trace, {}, {"gpus": 8}, sizes_units=sizes, units_per_slice=per,
                           default_quotas=dict(runai.QUOTAS))
    state = mig_trace[cfg["migStep"]]
    snaps = runai.run(scn["policy"], pool_gpus=scn["poolGpus"], quotas=scn["quotas"])
    kw = dict(sizes_units=sizes, units_per_slice=per)
    assert all(s.holds for s in c9.check(state, snaps, cfg, **kw))

    stray = copy.deepcopy(snaps)
    job = next(j for j in stray[2]["jobs"] if j["status"] == "running")
    job["slots"][0] = 99
    devices, capacity, _ = c9.check(state, stray, cfg, **kw)
    assert not devices.holds and devices.worst_tick == 2 and "99" in devices.note
    # The slot it left is idle again, so every offered slice is still counted
    # once: the device seam is the one that sees a stray binding.
    assert capacity.holds

    doubled = copy.deepcopy(snaps)
    running = [j for j in doubled[2]["jobs"] if j["status"] == "running"]
    running[1]["slots"][0] = running[0]["slots"][0]
    devices, capacity, _ = c9.check(state, doubled, cfg, **kw)
    assert not devices.holds and not capacity.holds


def test_a_smaller_partition_than_the_pool_assumed_breaks_the_seam():
    """The pool was sized from the steady partition. Checked against the step
    on which an instance had faulted, the same day no longer balances."""
    mig, runai = _engines()
    sizes, per = list(mig.SIZES), int(mig.UNITS_PER_SLICE)
    mig_trace = mig.simulate()
    scn, cfg, _ = c9.adapt(mig_trace, {}, {"gpus": 8}, sizes_units=sizes, units_per_slice=per,
                           default_quotas=dict(runai.QUOTAS))
    snaps = runai.run(scn["policy"], pool_gpus=scn["poolGpus"], quotas=scn["quotas"])
    faulted = next(s for s in mig_trace if s.phase == "fault")
    seams = c9.check(faulted, snaps, cfg, sizes_units=sizes, units_per_slice=per)
    assert [s.holds for s in seams] == [False, False, False]
    assert seams[0].abs_error == 8 and seams[1].abs_error == 16


def test_the_run_ai_twin_is_unchanged_by_the_parameter_it_gained():
    """``run`` gained ``pool_gpus`` and ``quotas`` so a partition can be handed
    in. Its defaults are the twin's own pool, and it refuses quotas that do
    not add up, because its ledgers rest on that."""
    _, runai = _engines()
    assert runai.run("reclaim") == runai.run("reclaim", runai.POOL_GPUS, dict(runai.QUOTAS))
    for policy in runai.POLICIES:
        assert runai.run(policy)[-1]["ledger"]["allocated"] + \
            runai.run(policy)[-1]["ledger"]["idle"] == runai.POOL_GPUS * runai.TICKS[-1]
    with pytest.raises(ValueError, match="add up to"):
        runai.run("reclaim", 24)


def test_apportionment_is_exact_and_keeps_the_twins_own_quotas_at_its_own_size():
    shares = {"vision": 12, "nlp": 12, "robotics": 8}
    assert c9.apportion(shares, 32) == shares
    assert c9.apportion(shares, 24) == {"vision": 9, "nlp": 9, "robotics": 6}
    for total in range(1, 70):
        assert sum(c9.apportion(shares, total).values()) == total
