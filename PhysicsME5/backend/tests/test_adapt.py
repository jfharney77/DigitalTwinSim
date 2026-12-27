"""DCI-089: ADAPT distributed RAID — capacity, the rebuild every survivor
works on, Dell's rules, and the durability coupling.

The two tables are the spec's, reproduced from the constants: the rebuild
constant is read as what one drive gives a rebuild, so a traditional
rebuild runs at it and ADAPT at (n − 1) × b ÷ (k + 1).
"""

from __future__ import annotations

import pytest

from app.constants import value as C
from app.engine import (
    adapt_rate_mbps,
    capacity_ledger,
    durability_of,
    rebuild_read_set,
    simulate,
    unloaded_rebuild_hours,
)
from app.models import ArrayConfig, Scenario, SimEvent, Workload
from app.presets import ADAPT_24, GUIDED_SCENARIOS, R6_CAPACITY
from app.validation import validate


def adapt(n: int, tb: int, k: int = 8, model: str = "ME5024", **kw) -> ArrayConfig:
    return ArrayConfig(model=model, drive_type="hdd-7.2k", drive_count=n,
                       drive_tb=tb, raid_level="adapt", adapt_width=k, spares=0, **kw)


# --- Capacity ---------------------------------------------------------------------

def test_the_capacity_table():
    assert capacity_ledger(adapt(12, 20, model="ME5012"))[1] == pytest.approx(160.0)
    assert capacity_ledger(R6_CAPACITY)[1] == 180.0
    assert capacity_ledger(adapt(24, 2))[1] == pytest.approx(35.2)
    assert capacity_ledger(adapt(24, 2, 16))[1] == pytest.approx(39.111, abs=5e-4)
    r6 = ArrayConfig(drive_count=24, drive_tb=2, raid_level="6", spares=1)
    assert capacity_ledger(r6)[1] == 42.0


def test_the_capacity_identity_is_exact_and_spare_is_two_drives():
    for n in range(12, 25):
        for tb in (2, 4, 8, 12, 16, 20):
            for k in (8, 16):
                raw, usable, overhead, spare = capacity_ledger(adapt(n, tb, k))
                assert raw == usable + overhead + spare
                assert spare == 2 * tb
                assert usable == pytest.approx((n - 2) * tb * k / (k + 2))


# --- The rebuild rate ---------------------------------------------------------------

# (n, k) -> (R MB/s, window h at u = 1, at u = 0.5, speed-up at u = 1); C = 20 TB.
RATE_TABLE = {
    (12, 8): (61.1, 90.9, 45.5, 1.22),
    (24, 8): (127.8, 43.5, 21.7, 2.56),
    (24, 16): (67.6, 82.1, 41.1, 1.35),
}


@pytest.mark.parametrize("n,k", sorted(RATE_TABLE))
def test_the_rebuild_table(n, k):
    rate, full, half, speedup = RATE_TABLE[(n, k)]
    assert C("hdd_rebuild_mbps") == 50
    assert round(adapt_rate_mbps("hdd-7.2k", n - 1, k), 1) == rate
    cfg = adapt(n, 20, k)
    assert round(unloaded_rebuild_hours(cfg), 1) == full
    assert round(unloaded_rebuild_hours(cfg.model_copy(update={"allocated_pct": 50})), 1) == half
    traditional = 20_000 / (50 * 3.6)
    assert round(traditional, 1) == 111.1
    assert round(traditional / unloaded_rebuild_hours(cfg), 2) == speedup


def test_the_small_drive_rows():
    """The scenario's 2 TB drives: 11.1 h traditional, 4.35 h at 8+2, 8.2 h at 16+2."""
    r6 = ArrayConfig(drive_count=24, drive_tb=2, raid_level="6", spares=1)
    assert round(unloaded_rebuild_hours(r6), 1) == 11.1
    assert round(unloaded_rebuild_hours(adapt(24, 2)), 2) == 4.35
    assert round(unloaded_rebuild_hours(adapt(24, 2, 16)), 1) == 8.2


def test_more_drives_rebuild_faster_and_a_wider_stripe_slower():
    hours = [unloaded_rebuild_hours(adapt(n, 2)) for n in range(12, 25)]
    assert hours == sorted(hours, reverse=True)
    for n in range(20, 25):
        assert unloaded_rebuild_hours(adapt(n, 2, 16)) > unloaded_rebuild_hours(adapt(n, 2, 8))


# --- The engine -----------------------------------------------------------------------

def _distributed():
    return next(g for g in GUIDED_SCENARIOS if g.id == "distributed-rebuild").scenario


def test_every_survivor_reads_and_nothing_is_the_target():
    trace, log, summary = simulate(_distributed())
    running = [s for s in trace if s.rebuilding]
    assert running
    for s in running:
        assert s.rebuild_distributed and s.rebuild_target is None
        assert s.rebuild_replaces == "drive-3"
        assert s.rebuild_reads == [f"drive-{j}" for j in range(24) if j != 3]
        assert s.spare_space_drives == 1.0
    assert rebuild_read_set("adapt", list(range(24)), [3], 3) == [j for j in range(24) if j != 3]
    after = trace[-1]
    assert not after.degraded and after.drives_failed == 0
    assert after.drives_serving == 23 and after.region_states["drive-3"] == "failed"
    assert after.spares_left == 0


def test_adapt_rebuilds_faster_than_raid6_with_a_spare_and_16_2_in_between():
    sc = _distributed()
    hours = {}
    for name, cfg in {
        "adapt8": sc.config,
        "adapt16": sc.config.model_copy(update={"adapt_width": 16}),
        "raid6": sc.config.model_copy(update={"raid_level": "6", "spares": 1}),
    }.items():
        hours[name] = simulate(sc.model_copy(update={"config": cfg}))[2].rebuild_hours_total
    assert hours["adapt8"] < hours["adapt16"] < hours["raid6"]
    # Light load: within a tick or two of the unloaded windows.
    assert hours["adapt8"] == pytest.approx(4.35, abs=0.3)
    assert hours["adapt16"] == pytest.approx(8.2, abs=0.5)
    assert hours["raid6"] == pytest.approx(11.1, abs=0.7)


def test_spare_space_runs_out_and_a_replacement_brings_it_back():
    events = [
        SimEvent(at_min=10, action="fail-drive", index=0),
        SimEvent(at_min=20, action="fail-drive", index=1),
        SimEvent(at_min=1200, action="fail-drive", index=2),   # after both rebuilt
        SimEvent(at_min=1300, action="replace-drive", index=0),
    ]
    sc = Scenario(config=ADAPT_24, workload=Workload(offered_kiops=0.1),
                  duration_min=2400, tick_minutes=5, events=events)
    trace, log, summary = simulate(sc)
    assert not summary.data_lost
    at = {s.t: s for s in trace}
    assert at[1200].drives_failed == 1 and not at[1200].rebuilding
    assert at[1200].spare_space_drives == 0.0
    assert any("No spare space left" in e.message for e in log)
    assert at[1300].rebuilding and at[1300].rebuild_replaces == "drive-2"
    assert trace[-1].drives_failed == 0
    assert trace[-1].drives_serving == 22   # slot 0 back, slots 1 and 2 gone


def test_a_third_overlapping_failure_loses_data():
    events = [SimEvent(at_min=10 + i, action="fail-drive", index=i) for i in range(3)]
    sc = Scenario(config=ADAPT_24, duration_min=60, events=events)
    trace, _, summary = simulate(sc)
    assert summary.data_lost and not trace[-1].online


def test_quick_rebuild_scales_the_window_with_the_allocated_share():
    sc = _distributed()
    half = sc.model_copy(update={"config": sc.config.model_copy(update={"allocated_pct": 50})})
    full_h = simulate(sc)[2].rebuild_hours_total
    half_h = simulate(half)[2].rebuild_hours_total
    assert half_h == pytest.approx(full_h / 2, abs=0.1)


def test_the_summary_leads_with_the_ratio():
    a = simulate(_distributed())[2].adapt
    assert a.width == 8 and a.survivors == 23 and a.per_drive_mbps == 50
    assert a.window_hours == pytest.approx(4.35, abs=0.01)
    assert a.traditional_hours == pytest.approx(11.11, abs=0.01)
    assert a.speedup == pytest.approx(23 / 9, abs=1e-3)
    assert simulate(Scenario(duration_min=10))[2].adapt is None


# --- Durability ---------------------------------------------------------------------------

def test_adapt_durability_is_the_raid6_chain_with_adapts_repair_time():
    d = durability_of(ADAPT_24)
    assert d.raid_level == "adapt" and not d.waits_for_drive
    assert d.repair_hours == pytest.approx(unloaded_rebuild_hours(ADAPT_24))
    r6 = durability_of(ADAPT_24.model_copy(update={"raid_level": "6", "spares": 1}))
    # Same tolerance, shorter repair, one more member: longer MTTDL.
    assert d.mttdl_years > r6.mttdl_years
    assert [o.raid_level for o in d.alternatives] == ["5", "6", "10", "adapt"]


# --- Dell's rules -----------------------------------------------------------------------------

def _errors(cfg: ArrayConfig) -> list[str]:
    return [v.message for v in validate(Scenario(config=cfg)) if v.level == "error"]


def test_adapt_on_fewer_than_12_drives_is_rejected():
    assert any("ADAPT requires a minimum of 12 disks" in m for m in _errors(adapt(11, 2)))
    assert _errors(adapt(12, 2)) == []


def test_16_2_on_fewer_than_20_drives_is_rejected():
    assert any("16+2 can only be selected with a minimum of 20 drives" in m
               for m in _errors(adapt(19, 2, 16)))
    assert _errors(adapt(20, 2, 16)) == []


def test_adapt_with_a_designated_spare_is_rejected():
    msgs = _errors(adapt(24, 2).model_copy(update={"spares": 1}))
    assert any("ADAPT disk groups do not use global spares or dynamic spares" in m for m in msgs)
