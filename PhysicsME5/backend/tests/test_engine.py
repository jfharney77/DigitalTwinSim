"""Full-trace invariants for the ME5 RAID engine — the spec's scenarios
as pytest, plus the two conservation identities in the house style
(Alienware's energy identity, IR7000's heat balance): the per-tick IOPS
ledger and the exact capacity arithmetic."""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.constants import value as C
from app.engine import capacity_ledger, simulate, write_cache_step
from app.models import ArrayConfig, Scenario, SimEvent, Workload
from app.presets import ALL_FLASH, ENTRY, OLTP, R6_CAPACITY, R10_PERF
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

# served/backend kIOPS are rounded to 3 decimals independently.
ROUND_TOL = 0.02


def run(scenario: Scenario):
    return simulate(scenario)


# Scenario-driven: one state per tick and no narrative phases, which the
# profile says out loud. What it does check on every tick: the named clock
# advances, and the map-colouring field paints exactly the map's regions — no
# id the map does not draw, no region left grey.
PROFILE = TraceProfile(
    no_phases="per-tick physics trace: one state per timestep, no narrative phases",
    anatomy=ANATOMY,
    painted=("region_states",),
    clock="t",
)


def test_trace_invariants():
    s = Scenario(config=R10_PERF, workload=OLTP, duration_min=200)
    assert_trace_invariants(run(s)[0], PROFILE)
    assert_deterministic(lambda: run(s))


def test_iops_balance_every_tick():
    """THE identity: backend disk I/O equals served reads × read cost +
    served writes × write penalty, every tick of every scenario — the
    RAID write penalty as an asserted fact of the ledger."""
    scenarios = [
        Scenario(config=R10_PERF, workload=OLTP, duration_min=120),
        Scenario(config=R6_CAPACITY,
                 workload=Workload(offered_kiops=0.5, read_pct=60, block_kb=64),
                 duration_min=2000, tick_minutes=30,
                 events=[SimEvent(at_min=60, action="fail-drive", index=3)]),
        Scenario(config=ALL_FLASH,
                 workload=Workload(offered_kiops=400, read_pct=70, block_kb=8),
                 duration_min=120),
    ]
    for s in scenarios:
        trace, _, _ = run(s)
        for st in trace:
            expected = (
                st.served_read_kiops * st.read_cost
                + st.served_write_kiops * st.write_penalty
            )
            assert abs(st.backend_disk_kiops - expected) <= ROUND_TOL, f"t={st.t}"


def test_capacity_arithmetic_closes_exactly():
    """raw = usable + protection overhead + spares, exactly, for every
    RAID level — the build plan's raw→usable→effective identity."""
    for cfg in (
        ENTRY, R10_PERF, R6_CAPACITY, ALL_FLASH,
        ArrayConfig(model="ME5012", drive_count=2, raid_level="1", spares=0),
    ):
        raw, usable, overhead, spare = capacity_ledger(cfg)
        assert raw == usable + overhead + spare, cfg.raid_level
        assert usable > 0
        trace, _, _ = run(Scenario(config=cfg, duration_min=20))
        st = trace[-1]
        assert st.raw_tb == raw and st.usable_tb == usable
        assert st.raw_tb == st.usable_tb + st.overhead_tb + st.spare_tb


def test_raid10_capacity_is_half_and_r6_is_n_minus_2():
    _, usable10, _, _ = capacity_ledger(R10_PERF)
    assert usable10 == 24 // 2 * R10_PERF.drive_tb  # 2 TB: 10k SAS tops out at 2.4 TB
    _, usable6, _, _ = capacity_ledger(R6_CAPACITY)
    assert usable6 == (12 - 1 - 2) * 20  # 12 drives, 1 spare, dual parity


def test_write_penalty_ratio_r10_vs_r6():
    """The spec's key scenario: same drives, saturating pure-write load —
    served write IOPS differ by exactly the 6:2 penalty ratio."""
    wl = Workload(offered_kiops=10.0, read_pct=0, block_kb=8)
    r10 = R10_PERF.model_copy(update={"raid_level": "10"})
    r6 = R10_PERF.model_copy(update={"raid_level": "6"})
    t10, _, _ = run(Scenario(config=r10, workload=wl, duration_min=60))
    t6, _, _ = run(Scenario(config=r6, workload=wl, duration_min=60))
    w10, w6 = t10[-1].served_write_kiops, t6[-1].served_write_kiops
    assert t10[-1].saturated and t6[-1].saturated
    assert abs(w10 / w6 - 3.0) < 0.05, (w10, w6)


def test_rebuild_of_20tb_takes_days_and_scales_with_drive_size():
    """The other key scenario: 20 TB spindle rebuilds are measured in
    days, and the window scales linearly with drive size."""
    def window(tb: int) -> float:
        cfg = R6_CAPACITY.model_copy(update={"drive_tb": tb})
        s = Scenario(
            config=cfg,
            workload=Workload(offered_kiops=0.4, read_pct=60, block_kb=64),
            duration_min=200000, tick_minutes=120,
            events=[SimEvent(at_min=120, action="fail-drive", index=3)],
        )
        _, _, summary = run(s)
        assert not summary.data_lost
        assert summary.rebuild_hours_total > 0, "rebuild must have run"
        return summary.rebuild_hours_total

    h20 = window(20)
    assert h20 > 72, f"20 TB must take days, got {h20} h"
    h8 = window(8)
    ratio = h20 / h8
    assert 2.0 < ratio < 3.2, f"window should scale ~linearly (20/8), got {ratio}"


def test_risk_gauge_prices_r5_far_above_r6_in_the_window():
    def peak_risk(level: str) -> float:
        cfg = R6_CAPACITY.model_copy(update={"raid_level": level})
        s = Scenario(
            config=cfg,
            workload=Workload(offered_kiops=0.4, read_pct=60, block_kb=64),
            duration_min=4000, tick_minutes=60,
            events=[SimEvent(at_min=60, action="fail-drive", index=3)],
        )
        trace, _, _ = run(s)
        return max(st.risk_index for st in trace)

    r5, r6 = peak_risk("5"), peak_risk("6")
    assert r5 > 3 * r6, (r5, r6)
    assert r5 > 50


def test_second_failure_mid_rebuild_r6_survives_r5_does_not():
    def outcome(level: str):
        cfg = R6_CAPACITY.model_copy(update={"raid_level": level})
        s = Scenario(
            config=cfg,
            workload=Workload(offered_kiops=0.4, read_pct=60, block_kb=64),
            duration_min=10080, tick_minutes=60,
            events=[
                SimEvent(at_min=60, action="fail-drive", index=3),
                SimEvent(at_min=1500, action="fail-drive", index=7),
            ],
        )
        trace, log, summary = run(s)
        return trace, log, summary

    _, _, s6 = outcome("6")
    assert not s6.data_lost and s6.offline_reason == ""
    t5, log5, s5 = outcome("5")
    assert s5.data_lost
    assert "tolerate" in s5.offline_reason or "tolerate" in s5.offline_reason.lower() \
        or "tolerat" in s5.offline_reason
    assert t5[-1].served_kiops == 0 and not t5[-1].online
    assert any(e.severity == "critical" for e in log5)


def test_degraded_reads_cost_more_on_parity_raid():
    s = Scenario(
        config=R6_CAPACITY,
        workload=Workload(offered_kiops=0.3, read_pct=100, block_kb=8),
        duration_min=600, tick_minutes=10,
        events=[SimEvent(at_min=100, action="fail-drive", index=2)],
    )
    trace, _, _ = run(s)
    before = next(st for st in trace if st.t == 90)
    after = next(st for st in trace if st.t == 200)
    assert before.read_cost == 1.0
    assert after.read_cost > 1.0 and after.degraded
    assert after.latency_ms > before.latency_ms


def test_controller_failover_service_survives_at_a_price():
    s = Scenario(
        config=ALL_FLASH,
        workload=Workload(offered_kiops=400, read_pct=100, block_kb=8),
        duration_min=300,
        events=[SimEvent(at_min=150, action="fail-controller")],
    )
    trace, log, summary = run(s)
    before = next(st for st in trace if st.t == 140)
    after = trace[-1]
    assert after.online and not summary.data_lost
    assert after.controllers_alive == 1
    assert after.served_kiops < before.served_kiops, "the ceiling halves"
    assert after.latency_ms > before.latency_ms
    assert any("survivor" in e.message.lower() for e in log)


def test_both_controllers_down_is_offline():
    s = Scenario(
        config=R10_PERF, workload=OLTP, duration_min=200,
        events=[
            SimEvent(at_min=50, action="fail-controller"),
            SimEvent(at_min=100, action="fail-controller"),
        ],
    )
    trace, _, summary = run(s)
    assert summary.offline_reason == "both controllers down"
    assert trace[-1].served_kiops == 0
    assert not summary.data_lost, "offline is not data loss"


def test_no_spare_means_degraded_until_replacement():
    cfg = R10_PERF  # spares=0
    s = Scenario(
        config=cfg, workload=OLTP, duration_min=400,
        events=[
            SimEvent(at_min=50, action="fail-drive", index=5),
            SimEvent(at_min=200, action="replace-drive", index=5),
        ],
    )
    trace, log, _ = run(s)
    mid = next(st for st in trace if st.t == 150)
    assert mid.degraded and not mid.rebuilding
    assert any("no hot spare" in e.message.lower() for e in log)
    late = next(st for st in trace if st.t == 210)
    assert late.rebuilding


def test_all_flash_hits_the_frontend_ceiling_not_the_drives():
    s = Scenario(
        config=ALL_FLASH,
        workload=Workload(offered_kiops=500, read_pct=100, block_kb=8),
        duration_min=100,
        events=[SimEvent(at_min=50, action="fail-controller")],
    )
    trace, _, _ = run(s)
    late = trace[-1]
    # One controller: front-end cap binds below the SSD disk budget.
    assert abs(late.served_kiops - C("ctrl_cap_kiops")) < 1.0
    assert late.saturated


def test_saturation_climbs_the_latency_curve():
    light, _, _ = run(Scenario(
        config=R10_PERF,
        workload=Workload(offered_kiops=0.5, read_pct=70, block_kb=8),
        duration_min=60,
    ))
    heavy, _, _ = run(Scenario(
        config=R10_PERF,
        workload=Workload(offered_kiops=20, read_pct=70, block_kb=8),
        duration_min=60,
    ))
    assert heavy[-1].saturated and not light[-1].saturated
    assert heavy[-1].latency_ms > 2 * light[-1].latency_ms


def test_region_states_match_anatomy():
    """Engine ↔ anatomy contract: every region id the engine paints
    exists in the map, and every map region gets painted."""
    region_ids = {r.id for r in ANATOMY.regions}
    trace, _, _ = run(Scenario(config=ENTRY, workload=OLTP, duration_min=30))
    for st in trace:
        assert set(st.region_states.keys()) == region_ids


# Every state string the engine can write into ``region_states``; the
# frontend's ``STATE_FILL`` table in ``ArrayView.tsx`` has a colour for each.
PAINTABLE_STATES = {
    "ok", "failed", "rebuilding", "queued", "spare", "empty", "offline",
    "write-through", "read-cache",
}


def test_region_keys_match_map():
    """The contract again, where it is likeliest to break: while things are
    failing. Every preset, with a drive and a controller dying mid-run and a
    second drive loss that takes RAID 5 offline, must still key
    ``region_states`` by exactly the map's region ids — rename a region in
    ``anatomy.py`` or a key in ``engine.py`` and this fails on the tick it
    happens — and write only states the enclosure drawing has a colour for."""
    region_ids = {r.id for r in ANATOMY.regions}
    assert {f"drive-{i}" for i in range(24)} <= region_ids
    events = [
        SimEvent(at_min=10, action="fail-drive", index=3),
        SimEvent(at_min=20, action="fail-controller"),
        SimEvent(at_min=30, action="fail-drive", index=5),
        SimEvent(at_min=40, action="restore-controller"),
        SimEvent(at_min=50, action="replace-drive", index=3),
    ]
    seen: set[str] = set()
    for config in (ENTRY, R10_PERF, R6_CAPACITY, ALL_FLASH):
        for evs in ([], events):
            trace, _, _ = run(Scenario(
                config=config, workload=OLTP, duration_min=120, events=evs,
            ))
            assert_trace_invariants(trace, PROFILE)
            for st in trace:
                assert set(st.region_states) == region_ids, (config, st.t)
                seen |= set(st.region_states.values())
    assert seen <= PAINTABLE_STATES, seen - PAINTABLE_STATES
    # The failure states were actually reached, so the check above saw them.
    assert {"failed", "write-through"} <= seen


def test_timestep_and_trace_length():
    s = Scenario(config=ENTRY, workload=OLTP, duration_min=120, tick_minutes=10)
    trace, _, _ = run(s)
    assert len(trace) == 12 + 1
    assert [x.t for x in trace] == [i * 10 for i in range(13)]


def test_engine_is_pure():
    """The engine must not import FastAPI/IO/randomness — house rule."""
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- Guided scenarios must show what their narration says ------------------

def _guided(gid: str):
    from app.presets import GUIDED_SCENARIOS
    return next(g for g in GUIDED_SCENARIOS if g.id == gid).scenario


def test_guided_rebuild_finishes_inside_its_run_and_load_stretches_it():
    # The question asks how many hours the rebuild takes and what doubling
    # the load does — both must be answerable inside the run.
    s = _guided("rebuild-20tb")
    _, log, summary = run(s)
    assert any("rebuild complete" in e.message.lower() for e in log)
    doubled = s.model_copy(deep=True)
    doubled.workload.offered_kiops *= 2
    _, log2, summary2 = run(doubled)
    assert any("rebuild complete" in e.message.lower() for e in log2)
    assert summary2.rebuild_hours_total > summary.rebuild_hours_total


def test_guided_controller_failover_is_unsaturated_and_latency_rises():
    trace, _, _ = run(_guided("controller-failover"))
    before = next(st for st in trace if st.t == 119)
    after = next(st for st in trace if st.t == 121)
    assert not before.saturated
    assert after.controllers_alive == 1
    assert after.latency_ms > before.latency_ms
    assert after.served_kiops == before.served_kiops, "disk-bound: IOPS holds"


def test_guided_flash_ceiling_moves_from_drives_to_controller():
    trace, _, _ = run(_guided("flash-ceiling"))
    both = next(st for st in trace if st.t == 299)
    one = next(st for st in trace if st.t == 301)
    assert both.saturated and both.served_kiops > C("ctrl_cap_kiops")
    assert abs(one.served_kiops - C("ctrl_cap_kiops")) < 1.0


def test_risk_gauge_prices_remaining_tolerance_not_the_raid_label():
    """RAID 6 with two members out stands where RAID 5 with one out stands:
    the gauge must rise at the second failure and must not decay while a
    missing member has no rebuild running or queued."""
    trace, _, _ = run(_guided("second-failure"))
    by_t = {st.t: st for st in trace}
    before, after = by_t[1440], by_t[1500]
    assert before.drives_failed == 1 and after.drives_failed == 2
    assert after.risk_index > before.risk_index
    assert after.risk_index == 100.0
    # Uncovered until the replacement arrives at t+2940: pinned, no decay.
    assert all(by_t[t].risk_index == 100.0 for t in range(1500, 2940, 60))
    # Tolerance returns when the first rebuild completes; the gauge falls.
    one_out = [st for st in trace if st.t > 2940 and st.drives_failed == 1]
    assert one_out and max(st.risk_index for st in one_out) < 50
    # The run is long enough for the window to close on screen.
    assert trace[-1].drives_failed == 0 and trace[-1].risk_index == 0


def test_uncovered_member_does_not_decay_with_the_clock():
    cfg = R6_CAPACITY.model_copy(update={"spares": 0})
    s = Scenario(
        config=cfg,
        workload=Workload(offered_kiops=0.4, read_pct=60, block_kb=64),
        duration_min=6000, tick_minutes=60,
        events=[SimEvent(at_min=60, action="fail-drive", index=3)],
    )
    trace, _, _ = run(s)
    risks = {st.risk_index for st in trace if st.degraded}
    assert len(risks) == 1 and risks.pop() > 0


def test_write_penalty_scenario_measures_exactly_three_on_screen():
    """The guided scenario must show the 3x its narration claims."""
    base = _guided("write-penalty")
    assert base.workload.read_pct == 0

    def writes(level: str) -> float:
        sc = base.model_copy(update={
            "config": base.config.model_copy(update={"raid_level": level})})
        trace, _, _ = run(sc)
        return trace[-1].served_write_kiops

    assert abs(writes("10") - 3 * writes("6")) < 0.005


# --- DCI-046: which drives a rebuild reads -----------------------------------

def _ids(slots):
    return [f"drive-{i}" for i in slots]


def _first_rebuilding(trace):
    return next(s for s in trace if s.rebuilding)


def test_raid6_rebuild_reads_every_surviving_member():
    """24 drives, 1 spare, RAID 6: 23 members, one lost, 22 read."""
    s = Scenario(
        config=ArrayConfig(raid_level="6", drive_count=24, spares=1),
        duration_min=120,
        events=[SimEvent(at_min=10, action="fail-drive", index=4)],
    )
    st = _first_rebuilding(run(s)[0])
    assert len(st.rebuild_reads) == 22
    assert st.rebuild_reads == _ids(i for i in range(23) if i != 4)
    assert st.rebuild_target == "drive-23"       # the hot spare
    assert st.rebuild_replaces == "drive-4"      # the slot the lost member sat in


def test_raid5_second_rebuild_reads_the_survivors_then_and_never_the_queued_spare():
    """Two spares, two failures one after the other. The first rebuild puts
    spare slot 22 into the group, so the second reads it as a member; the
    second's own target (slot 23) and both dead slots are never read."""
    s = Scenario(
        config=ArrayConfig(drive_type="ssd", raid_level="5", drive_count=24, spares=2),
        duration_min=1200,
        events=[
            SimEvent(at_min=10, action="fail-drive", index=0),
            SimEvent(at_min=600, action="fail-drive", index=1),
        ],
    )
    trace, _, summary = run(s)
    assert not summary.data_lost
    first = _first_rebuilding(trace)
    assert first.rebuild_target == "drive-22" and first.rebuild_replaces == "drive-0"
    assert first.rebuild_reads == _ids(range(1, 22))           # 21 survivors of 22
    second = next(s for s in trace if s.rebuilding and s.t >= 600)
    assert second.rebuild_target == "drive-23" and second.rebuild_replaces == "drive-1"
    assert second.rebuild_reads == _ids([*range(2, 22), 22])   # 21 again, spare 22 now a member
    for st in trace:
        assert st.rebuild_target not in st.rebuild_reads
        for rid in st.rebuild_reads:
            assert st.region_states[rid] == "ok"


def test_raid6_queued_spare_is_not_read_while_the_first_rebuild_runs():
    s = Scenario(
        config=ArrayConfig(raid_level="6", drive_count=24, spares=2),
        duration_min=120,
        events=[
            SimEvent(at_min=10, action="fail-drive", index=0),
            SimEvent(at_min=20, action="fail-drive", index=1),
        ],
    )
    st = run(s)[0][-1]
    assert st.region_states["drive-23"] == "queued"
    assert st.rebuild_target == "drive-22"
    assert st.rebuild_reads == _ids(range(2, 22))              # 22 members, 2 lost: 20 read


def test_mirror_rebuild_reads_exactly_the_partner():
    # RAID 10: slot 5 pairs with slot 4, slot 6 with slot 7.
    for failed, partner in ((5, 4), (6, 7)):
        s = Scenario(
            config=ArrayConfig(raid_level="10", drive_count=24, spares=2),
            duration_min=120,
            events=[SimEvent(at_min=10, action="fail-drive", index=failed)],
        )
        st = _first_rebuilding(run(s)[0])
        assert st.rebuild_reads == [f"drive-{partner}"]
        assert st.rebuild_replaces == f"drive-{failed}"
    # RAID 1: the other member.
    s = Scenario(
        config=ArrayConfig(model="ME5012", raid_level="1", drive_count=3, spares=1),
        duration_min=120,
        events=[SimEvent(at_min=10, action="fail-drive", index=0)],
    )
    st = _first_rebuilding(run(s)[0])
    assert st.rebuild_reads == ["drive-1"] and st.rebuild_target == "drive-2"


def test_a_spare_that_joined_a_mirror_inherits_the_partner():
    """Slot 0 is rebuilt onto spare 22, which then mirrors slot 1. When slot 1
    fails later, its rebuild reads slot 22, not the dead slot 0."""
    s = Scenario(
        config=ArrayConfig(drive_type="ssd", raid_level="10", drive_count=24, spares=2),
        duration_min=1200,
        events=[
            SimEvent(at_min=10, action="fail-drive", index=0),
            SimEvent(at_min=600, action="fail-drive", index=1),
        ],
    )
    trace, _, summary = run(s)
    assert not summary.data_lost
    late = next(s for s in trace if s.rebuilding and s.t >= 600)
    assert late.rebuild_reads == ["drive-22"]


def test_rebuild_fields_name_real_regions_and_are_empty_when_idle():
    ids = {r.id for r in ANATOMY.regions}
    for g in _all_guided():
        for st in run(g.scenario)[0]:
            named = [*st.rebuild_reads]
            if st.rebuilding:
                # ADAPT (DCI-089) writes into spare space, not to a target.
                assert (st.rebuild_target is None) == st.rebuild_distributed
                named += [r for r in (st.rebuild_target, st.rebuild_replaces) if r]
                assert st.rebuild_reads, f"{g.id} t={st.t}: rebuilding from nothing"
            else:
                assert st.rebuild_target is None and st.rebuild_replaces is None
                assert st.rebuild_reads == []
            assert set(named) <= ids, f"{g.id} t={st.t}"


def _all_guided():
    from app.presets import GUIDED_SCENARIOS
    return GUIDED_SCENARIOS


def test_in_place_rebuild_names_its_own_slot():
    """No spare: the fresh drive goes into the dead slot and rebuilds there."""
    s = Scenario(
        config=ArrayConfig(raid_level="6", drive_count=12, spares=0, model="ME5012"),
        duration_min=300,
        events=[
            SimEvent(at_min=10, action="fail-drive", index=3),
            SimEvent(at_min=60, action="replace-drive", index=3),
        ],
    )
    st = _first_rebuilding(run(s)[0])
    assert st.rebuild_target == st.rebuild_replaces == "drive-3"
    assert len(st.rebuild_reads) == 11


def test_replacing_a_drive_the_spare_already_covers_adds_a_spare_not_a_rebuild():
    """The 2026-12-05 finding: this used to queue a second rebuild for one
    failure and end with drives_failed == -1."""
    s = Scenario(
        config=ArrayConfig(drive_type="ssd", raid_level="5", drive_count=8, spares=1),
        duration_min=600,
        events=[
            SimEvent(at_min=5, action="fail-drive", index=0),
            SimEvent(at_min=10, action="replace-drive", index=0),
        ],
    )
    trace, log, _ = run(s)
    assert min(st.drives_failed for st in trace) == 0
    assert max(st.drives_serving for st in trace) == 7
    at10 = next(st for st in trace if st.t == 10)
    assert at10.region_states["drive-0"] == "spare" and at10.spares_left == 1
    assert at10.rebuild_target == "drive-7"
    assert any("stands by as a hot spare" in e.message for e in log)
    last = trace[-1]
    assert not last.degraded and not last.rebuilding and last.spares_left == 1


def test_a_queued_rebuild_starts_when_the_running_target_fails():
    """Two spares, two members lost on RAID 6, then the first rebuild's
    target dies. The queued one must start, not wait for ever."""
    s = Scenario(
        config=ArrayConfig(raid_level="6", drive_count=24, spares=2),
        duration_min=200,
        events=[
            SimEvent(at_min=10, action="fail-drive", index=0),
            SimEvent(at_min=20, action="fail-drive", index=1),
            SimEvent(at_min=30, action="fail-drive", index=22),
        ],
    )
    st = run(s)[0][-1]
    assert st.rebuilding and st.rebuild_target == "drive-23"
    assert st.drives_failed == 2


# --- TI-141: the write cache ----------------------------------------------------

def _at(trace, t):
    return next(st for st in trace if st.t == t)


def test_write_back_answers_writes_before_reads_on_spindles():
    trace, _, _ = run(_guided("controller-failover"))
    s = _at(trace, 60)
    assert s.write_cache_mode == "write-back" and not s.saturated
    assert s.write_latency_ms == C("cache_ack_ms") < s.read_latency_ms
    assert s.cache_dirty_pct == 0


def test_losing_a_controller_costs_writes_far_more_than_reads():
    trace, _, _ = run(_guided("controller-failover"))
    before, after = _at(trace, 119), _at(trace, 121)
    assert after.write_cache_mode == "write-through"
    assert after.write_latency_ms - before.write_latency_ms > C("failover_latency_ms")
    assert after.read_latency_ms - before.read_latency_ms == pytest.approx(
        C("failover_latency_ms"), abs=0.011)
    # The figures the scenario text and Learn quote.
    assert (before.write_latency_ms, after.write_latency_ms) == (0.3, 30.19)
    assert (before.read_latency_ms, after.read_latency_ms) == (29.69, 30.19)
    assert after.backend_disk_kiops == before.backend_disk_kiops


@pytest.mark.parametrize("level, rounds", [("10", 1), ("6", 2)])
def test_sustained_overload_fills_the_cache_and_converges_to_write_through(level, rounds):
    def pure_write(controllers):
        return Scenario(
            config=R10_PERF.model_copy(update={"raid_level": level, "controllers": controllers}),
            workload=Workload(offered_kiops=6.0, read_pct=0, block_kb=8),
            duration_min=30,
        )

    back, _, _ = run(pure_write(2))
    through, _, _ = run(pure_write(1))
    assert back[0].write_latency_ms == C("cache_ack_ms")
    assert 0 < back[0].cache_dirty_pct < back[1].cache_dirty_pct <= 100
    assert back[-1].cache_dirty_pct == 100
    assert back[-1].write_latency_ms == through[-1].write_latency_ms
    assert through[0].write_cache_mode == "write-through"
    disk = back[-1].read_latency_ms - C("ctrl_overhead_ms")
    assert back[-1].write_latency_ms == pytest.approx(
        rounds * disk + C("ctrl_overhead_ms"), abs=0.02)
    # Caching moves when the host is told, never how much the drives do.
    assert [s.backend_disk_kiops for s in back] == [s.backend_disk_kiops for s in through]


def test_the_cache_drains_when_the_load_falls():
    s = Scenario(
        config=R10_PERF, workload=Workload(offered_kiops=6.0, read_pct=0, block_kb=8),
        duration_min=60, events=[SimEvent(at_min=20, action="set-offered", value=0.5)],
    )
    trace, _, _ = run(s)
    assert _at(trace, 19).cache_dirty_pct == 100
    assert trace[-1].cache_dirty_pct == 0
    assert trace[-1].write_latency_ms == C("cache_ack_ms")


def test_restoring_the_controller_returns_to_write_back():
    s = Scenario(
        config=R10_PERF, workload=OLTP, duration_min=60,
        events=[
            SimEvent(at_min=20, action="fail-controller"),
            SimEvent(at_min=40, action="restore-controller"),
        ],
    )
    trace, _, _ = run(s)
    assert [_at(trace, t).write_cache_mode for t in (19, 20, 39, 40)] == [
        "write-back", "write-through", "write-through", "write-back"]
    assert _at(trace, 40).write_latency_ms == C("cache_ack_ms")


def test_the_write_cache_step_counts_the_share_of_the_tick_it_was_full():
    assert write_cache_step(0, 100, 1, 50) == (50, 0.0)
    assert write_cache_step(50, 100, 1, 200) == (100, 0.75)
    assert write_cache_step(100, 100, 0, 60) == (100, 1.0)
    assert write_cache_step(100, 100, -10, 60) == (0.0, 0.0)
