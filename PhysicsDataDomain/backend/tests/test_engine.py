"""Full-trace invariants for the dedupe engine — the capacity-conservation
ledger, the emergent-ratio claims, and the spec's three scenarios as
acceptance tests (physics_specs/10-additional-products.md, product #4)."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.constants import APPLIANCES, value as C
import hashlib
import json

import pytest

from app.engine import local_compression, resolve_capacity, simulate
from app.index_model import bloom_fpr, io_per_chunk, miss_rate_finite, miss_rate_inf
from app.models import Dataset, Scenario, Schedule, SimEvent
from app.presets import (
    BRANCH,
    DATACENTER,
    DATASET_PRESETS,
    GUIDED_SCENARIOS,
    HIGH_CHURN_DB,
    THIRTY_FULLS,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

# Trace values are rounded independently (3–4 decimals), so ledger checks
# allow a small tolerance.
TOL = 0.05


def run(scenario: Scenario):
    return simulate(scenario)


def plain(full=50.0, c=1.0, e=30.0, r=30, d=60, appliance="dd9910") -> Scenario:
    return Scenario(
        appliance=appliance,
        dataset=Dataset(full_tb=full, daily_change_pct=c, entropy_pct=e),
        schedule=Schedule(retention_days=r),
        duration_days=d,
    )


# Scenario-driven: one state per tick and no narrative phases, which the
# profile says out loud. What it does check on every tick: the named clock
# advances, and the map-colouring field paints exactly the map's regions — no
# id the map does not draw, no region left grey.
PROFILE = TraceProfile(
    no_phases="per-tick physics trace: one state per timestep, no narrative phases",
    anatomy=ANATOMY,
    painted=("region_load",),
    clock="day",
)


def test_trace_invariants():
    s = plain()
    assert_trace_invariants(run(s)[0], PROFILE)
    assert_deterministic(lambda: run(s))


def test_capacity_conservation_every_day():
    """THE identity: physical(t) = physical(t−1) + (novel − reclaimed) ×
    (1 + metadata overhead), every day of every scenario — the ledger the
    ratio is a quotient of."""
    ovh = 1.0 + C("metadata_overhead_fraction")
    scenarios = [
        plain(),
        plain(c=8.0, e=70.0, r=7, d=40),
        Scenario(
            appliance="dd9910",
            dataset=Dataset(full_tb=100, daily_change_pct=2, entropy_pct=30),
            schedule=Schedule(retention_days=20),
            duration_days=50,
            events=[
                SimEvent(at_day=15, action="ransomware-start", value=4.0),
                SimEvent(at_day=25, action="ransomware-stop"),
                SimEvent(at_day=35, action="enable-host-encryption"),
            ],
        ),
    ]
    for s in scenarios:
        trace, _, _ = run(s)
        for prev, cur in zip(trace, trace[1:]):
            expected = prev.physical_tb + (
                cur.todays_novel_physical_tb - cur.gc_reclaimed_tb
            ) * ovh
            assert abs(cur.physical_tb - expected) <= TOL, f"day={cur.day}"


def test_ratio_is_the_quotient_and_logical_is_generational():
    trace, _, _ = run(plain())
    full = 50.0
    for s in trace:
        assert s.generations_retained == min(s.day, 30)
        assert abs(s.logical_tb - s.generations_retained * full) < 1e-6
        if s.physical_tb > 0:
            assert abs(s.dedupe_ratio - s.logical_tb / s.physical_tb) <= 0.05, (
                f"day={s.day}"
            )


def test_physical_matches_closed_form_with_no_events():
    """The analytic model is exactly its own closed form: physical(t) =
    (1+ovh) · (full/cf) · (1 + (retained−1)·c) while t ≤ retention."""
    full, c_pct, e, r = 80.0, 2.5, 40.0, 25
    trace, _, _ = run(plain(full=full, c=c_pct, e=e, r=r, d=r))
    cf = local_compression(e)
    ovh = 1.0 + C("metadata_overhead_fraction")
    c = c_pct / 100.0
    for s in trace[1:]:
        expected = ovh * (full / cf) * (1.0 + (s.day - 1) * c)
        assert abs(s.physical_tb - expected) <= max(TOL, expected * 1e-3), (
            f"day={s.day}: {s.physical_tb} vs {expected}"
        )


def test_ratio_grows_with_retention():
    """More generations = better ratio — the spec's generational-dedupe
    claim, asserted across runs and within one."""
    short, _, _ = run(plain(r=7, d=30))
    long, _, _ = run(plain(r=60, d=90))
    assert long[-1].dedupe_ratio > short[-1].dedupe_ratio * 3

    # Within one run the ratio is non-decreasing while generations accrue.
    trace, _, _ = run(plain(r=90, d=90))
    ratios = [s.dedupe_ratio for s in trace[1:]]
    assert all(b >= a - 0.01 for a, b in zip(ratios, ratios[1:]))


def test_host_encryption_collapses_the_ratio_toward_one():
    s = plain(full=100, r=10, d=25)
    s.events = [SimEvent(at_day=0, action="enable-host-encryption")]
    trace, _, _ = run(s)
    final = trace[-1]
    assert 0.85 <= final.dedupe_ratio <= 1.05, final.dedupe_ratio
    # Every backup is wholly novel ciphertext.
    assert abs(final.todays_novel_physical_tb - 100.0) < 0.01


def test_static_high_entropy_still_dedupes_but_does_not_compress():
    """The honest distinction the spec's entropy point rests on: entropy
    alone kills local compression; only *session-keyed* encryption kills
    cross-generation dedupe."""
    low, _, _ = run(plain(e=0.0, d=30, r=30))
    high, _, _ = run(plain(e=100.0, d=30, r=30))
    assert high[-1].dedupe_ratio < low[-1].dedupe_ratio
    # But generational dedupe survives: ratio still far above 1.
    assert high[-1].dedupe_ratio > 10


def test_acceptance_thirty_backups_fit_in_two_x():
    """Spec scenario 1: 30 dailies at low change land under 2× the first
    backup's physical footprint, and the ratio emerges high."""
    trace, _, _ = run(THIRTY_FULLS)
    first = next(s for s in trace if s.day == 1)
    last = trace[-1]
    assert last.generations_retained == 30
    assert last.physical_tb <= 2.0 * first.physical_tb, (
        f"{last.physical_tb} vs first {first.physical_tb}"
    )
    assert last.dedupe_ratio >= 20


def test_acceptance_encrypted_source_breaks_the_curve():
    """Spec scenario 2: host-side encryption at day 30 — the daily
    physical delta explodes and the store fills mid-run."""
    s = Scenario(
        appliance="dd9910",
        dataset=Dataset(full_tb=100, daily_change_pct=2.0, entropy_pct=30),
        schedule=Schedule(retention_days=30),
        duration_days=60,
        events=[SimEvent(at_day=30, action="enable-host-encryption")],
    )
    trace, log, summary = run(s)
    by_day = {st.day: st for st in trace}
    delta_before = by_day[29].physical_tb - by_day[28].physical_tb
    delta_after = by_day[35].physical_tb - by_day[34].physical_tb
    assert delta_after > 10 * delta_before
    # Ratio collapses from healthy to near-nothing.
    assert by_day[29].dedupe_ratio > 15
    assert trace[-1].dedupe_ratio < 3
    # Capacity planning explodes: the 2.1 PB flagship fills within weeks.
    assert summary.capacity_full_day != -1
    assert any("host-side encryption" in e.message for e in log)
    # The backup window explodes too, the SLA symptom. Since DCI-053 the
    # mechanism is the Summary Vector: every chunk is novel, the filter thins
    # as ciphertext piles up, and false positives become disk reads.
    assert by_day[30].ingest_limit == "write"
    assert by_day[35].ingest_limit == "disk"
    assert by_day[35].backup_window_hours > 4 * by_day[29].backup_window_hours
    assert by_day[40].backup_window_hours > 10 * by_day[29].backup_window_hours


def test_acceptance_entropy_alarm_fires_before_capacity_notices():
    """Spec scenario 3: ransomware from day 40 — the stream-entropy alarm
    fires within days, while the capacity curve takes weeks to leave its
    pre-attack trend."""
    s = Scenario(
        appliance="dd9910",
        dataset=Dataset(full_tb=100, daily_change_pct=2.0, entropy_pct=30),
        schedule=Schedule(retention_days=45),
        duration_days=90,
        events=[
            SimEvent(at_day=40, action="ransomware-start", value=3.0),
            SimEvent(at_day=70, action="ransomware-stop"),
        ],
    )
    trace, log, summary = run(s)
    assert summary.alarm_day != -1
    assert 40 <= summary.alarm_day <= 42, summary.alarm_day

    # Capacity-side detection: first day physical exceeds the pre-attack
    # linear trend by 10%.
    by_day = {st.day: st for st in trace}
    slope = (by_day[40].physical_tb - by_day[30].physical_tb) / 10.0
    capacity_notice = next(
        (
            st.day for st in trace
            if st.day > 40
            and st.physical_tb
            > 1.10 * (by_day[40].physical_tb + slope * (st.day - 40))
        ),
        None,
    )
    assert capacity_notice is not None, "the attack must eventually show in capacity"
    assert summary.alarm_day < capacity_notice, (
        f"alarm {summary.alarm_day} must precede capacity notice {capacity_notice}"
    )
    assert any("Entropy alarm" in e.message for e in log)

    # The engine's own capacity watch (looser margin than the 10% above, from
    # the constants table) puts the same comparison on screen: a summary
    # field, a log line, and a per-day trend the chart draws.
    notice = summary.capacity_notice_day
    assert notice != -1
    assert notice >= capacity_notice, "a looser margin cannot notice sooner"
    assert notice - summary.alarm_day >= 14, (
        f"'weeks later' must be a shown number, got {notice - summary.alarm_day} days"
    )
    assert any(e.day == notice and "Capacity notice" in e.message for e in log)
    assert all(st.capacity_trend_tb == 0 for st in trace if st.day < 40)
    assert all(st.capacity_trend_tb > 0 for st in trace if st.day >= 40)
    assert [st.capacity_noticed for st in trace] == [st.day >= notice for st in trace]
    margin = C("capacity_notice_margin_pct") / 100.0
    assert by_day[notice].physical_tb > (1 + margin) * by_day[notice].capacity_trend_tb
    assert by_day[notice - 1].physical_tb <= (1 + margin) * by_day[notice - 1].capacity_trend_tb

    # After the halt the model stops churning the encrypted share, and says so.
    assert by_day[71].todays_novel_physical_tb < 0.2 * by_day[39].todays_novel_physical_tb
    assert any(e.day == 70 and "no longer edited" in e.message for e in log)
    # Entropy of *changed* data spikes even while the dataset average is low.
    assert by_day[41].stream_entropy_pct > 60
    assert by_day[39].stream_entropy_pct < 40


# --- The capacity ledger is pinned (taken before DCI-051/052/053) ------------

LEDGER_FIELDS = [
    "day", "generations_retained", "logical_tb", "physical_tb", "dedupe_ratio",
    "todays_logical_tb", "todays_novel_physical_tb", "gc_reclaimed_tb",
    "capacity_used_pct", "capacity_trend_tb", "capacity_noticed",
    "stream_entropy_pct", "entropy_alarm", "host_encrypted", "ransomware_active",
    "encrypted_fraction_pct",
]
SUMMARY_FIELDS = [
    "final_ratio", "final_logical_tb", "final_physical_tb",
    "peak_stream_entropy_pct", "alarm_day", "capacity_full_day",
    "capacity_notice_day", "final_capacity_used_pct",
]
GUIDED = {g.id: g.scenario for g in GUIDED_SCENARIOS}
# sha256 over the ledger fields of every day plus the summary, computed from
# the engine as it stood before the index model, the stream fields and the
# licence were added. Ingest fields are deliberately outside it: DCI-053
# replaces them.
LEDGER_DIGESTS = {
    "thirty-fulls": (GUIDED["thirty-fulls"], "980edc3e546fc84b"),
    "encrypted-source": (GUIDED["encrypted-source"], "43540d0e6212da2e"),
    "entropy-alarm": (GUIDED["entropy-alarm"], "05b35b7dbc6822c1"),
    "index-knee": (GUIDED["index-knee"], "38a7a329a6cfdbee"),
    "retention-dial": (GUIDED["retention-dial"], "e3289933d395d0e1"),
    "branch-office": (BRANCH, "dcb2f64dc9b561ae"),
    "datacenter": (DATACENTER, "5a7ad8a432efda03"),
    "database-churn": (HIGH_CHURN_DB, "b8213b8911a93585"),
}


def ledger_digest(scenario: Scenario) -> str:
    trace, _log, summary = simulate(scenario)
    rows = [[getattr(st, f) for f in LEDGER_FIELDS] for st in trace]
    rows.append([getattr(summary, f) for f in SUMMARY_FIELDS])
    payload = json.dumps(rows, separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


@pytest.mark.parametrize("name", sorted(LEDGER_DIGESTS))
def test_capacity_ledger_is_byte_identical_to_before(name):
    """The existing appliances' capacity, entropy and alarm numbers did not
    move: same alarm day, same capacity notice day, same store-full day."""
    scenario, digest = LEDGER_DIGESTS[name]
    assert scenario.appliance != "dd6410"
    assert ledger_digest(scenario) == digest


# --- The fingerprint index (DCI-053) ------------------------------------------

S_CHUNK = 8192.0
REGION = 128.0


def containers_per(cf: float) -> float:
    """Chunks per 4 MiB container at local compression ``cf``."""
    return 512.0 * cf


def test_miss_rate_is_the_closed_form_on_a_plain_run():
    """With a constant change rate the engine's segment bookkeeping is
    m_inf(c, n) with n = day - 1, K = 512 x cf."""
    c, e = 3.0, 30.0
    trace, _, _ = run(plain(c=c, e=e, r=90, d=120))
    K = containers_per(local_compression(e))
    assert trace[1].chain_depth == 0 and trace[1].lpc_miss_rate == 0
    for st in trace[2:]:
        assert st.chain_depth == st.day - 1
        assert st.lpc_miss_rate == pytest.approx(
            miss_rate_inf(c / 100, st.day - 1, K, REGION), abs=1e-6), st.day


def test_one_days_ceilings_by_hand():
    """Day 31 of 100 TB at 3%/day on the DD9910, every step recomputed here
    from the constants, not from the engine's intermediate values."""
    full, c, e = 100.0, 0.03, 30.0
    trace, _, _ = run(plain(full=full, c=3.0, e=e, r=90, d=40))
    st = trace[31]
    a = APPLIANCES["dd9910"]
    cf = 1.0 + (C("lz_max_ratio") - 1.0) * (1 - e / 100)           # 1.7
    chunks = full * (1 + 30 * c) * 1e12 / S_CHUNK                     # image + 30 days
    assert st.unique_chunks_m == pytest.approx(chunks / 1e6, abs=0.06)
    bits = a.index_ram_gb * 8e9 * C("filter_ram_fraction") / chunks
    assert st.filter_bits_per_chunk == pytest.approx(bits, abs=0.01)
    f = (1 - 2.718281828459045 ** (-4 / bits)) ** 4
    assert st.filter_fpr == pytest.approx(f, abs=1e-6)
    m = miss_rate_inf(c, 30, 512 * cf, REGION)
    reads = c * f + (1 - c) * 2 * m
    assert st.io_per_chunk == pytest.approx(reads, abs=2e-6)
    disk = a.data_drives * C("hdd_random_iops") * S_CHUNK / reads / 1e9
    write = a.data_drives * C("hdd_seq_write_mbps") * 1e6 / (c / cf) / 1e9
    cpu = a.boost_max_tb_per_hr * 1e12 / 3600 / 1e9
    assert st.disk_ceiling_gbps == pytest.approx(disk, rel=1e-3)
    assert st.write_ceiling_gbps == pytest.approx(write, rel=1e-6)
    assert st.cpu_ceiling_gbps == pytest.approx(cpu, abs=1e-3)
    lowest = min(disk, write, cpu)
    assert st.logical_ingest_gbps == pytest.approx(lowest, rel=1e-3)
    assert st.ingest_limit == "disk" and disk < cpu < write
    assert st.backup_window_hours == pytest.approx(full * 1000 / lowest / 3600, rel=1e-3)
    # The full index is on disk: 64 B per chunk, far more than the RAM.
    assert st.index_gb == pytest.approx(chunks * 64 / 1e9, abs=0.006)
    assert st.index_gb > a.index_ram_gb


def test_backup_window_grows_with_the_age_of_the_chain_at_fixed_ram():
    """DCI-053 acceptance: 3%/day, 90-day retention, day 2 to day 91. The disk
    ceiling falls by more than 1.5x on every hard-drive appliance with no
    change in RAM, and the window grows by as much wherever the disk ceiling
    is the one that binds on both days."""
    for appliance, full in (("dd9910", 100.0), ("dd6410", 30.0), ("dd3410", 10.0)):
        trace, _, summary = run(plain(full=full, c=3.0, r=90, d=91, appliance=appliance))
        early, late = trace[2], trace[91]
        assert early.disk_ceiling_gbps / late.disk_ceiling_gbps >= 1.5, appliance
        assert late.lpc_miss_rate > 2 * early.lpc_miss_rate
        growth = late.backup_window_hours / early.backup_window_hours
        if early.ingest_limit == "disk" and late.ingest_limit == "disk":
            assert growth >= 1.5, (appliance, growth)
        else:
            # The DD9910 starts at Dell's published ceiling, so its window
            # grows by less than its disk ceiling fell.
            assert appliance == "dd9910" and early.ingest_limit == "cpu"
            assert late.ingest_limit == "disk" and 1.3 <= growth < 1.5
        windows = [st.backup_window_hours for st in trace[2:]]
        assert all(b >= a - 1e-9 for a, b in zip(windows, windows[1:]))
    # The disk-bound appliances are the two the acceptance bites on.
    for appliance, full in (("dd6410", 30.0), ("dd3410", 10.0)):
        trace, _, _ = run(plain(full=full, c=3.0, r=90, d=91, appliance=appliance))
        assert {st.ingest_limit for st in trace[2:]} == {"disk"}
        assert trace[91].backup_window_hours / trace[2].backup_window_hours >= 1.5


def test_backup_window_grows_with_retention_at_fixed_ram():
    """Same appliance, same day, same data: the longer retention is slower,
    because it leaves more unique chunks behind the same Summary Vector. The
    cache miss rate does not depend on retention in this model (no cleaning
    defragmentation), and the test says so."""
    short, _, _ = run(plain(full=20, c=2.0, r=20, d=120, appliance="dd3410"))
    long, _, _ = run(plain(full=20, c=2.0, r=80, d=120, appliance="dd3410"))
    assert long[-1].backup_window_hours > 1.2 * short[-1].backup_window_hours
    assert long[-1].lpc_miss_rate == short[-1].lpc_miss_rate
    assert long[-1].filter_bits_per_chunk < short[-1].filter_bits_per_chunk
    assert long[-1].filter_fpr > short[-1].filter_fpr


def test_all_novel_ingest_falls_only_when_the_filter_thins():
    """The real 'index outgrows RAM' knee. Under host encryption every chunk
    is novel, so reads per chunk are the false-positive rate alone. Ingest
    sits at the write ceiling until the Summary Vector thins, and the first
    day the disks bind is past the published design point's neighbourhood."""
    s = plain(full=100, r=30, d=40)
    s.events = [SimEvent(at_day=0, action="enable-host-encryption")]
    trace, _, _ = run(s)
    a = APPLIANCES["dd9910"]
    q = a.data_drives * C("hdd_random_iops")
    first_disk = None
    for st in trace[1:]:
        assert st.chain_depth == 0 and st.lpc_miss_rate == 0
        assert st.io_per_chunk == pytest.approx(st.filter_fpr, abs=1e-6)
        if st.ingest_limit == "disk":
            first_disk = first_disk or st
            assert st.logical_ingest_gbps == pytest.approx(
                q * S_CHUNK / st.filter_fpr / 1e9, rel=0.01)
        else:
            assert first_disk is None, "once the disks bind they keep binding"
            assert st.ingest_limit == "write"
            assert st.logical_ingest_gbps == pytest.approx(36.0, abs=1e-3)
    assert first_disk is not None
    # With 16 bits per chunk and more, a first full never waits on the disks.
    assert first_disk.filter_bits_per_chunk < 16
    assert all(st.ingest_limit != "disk" for st in trace[1:] if st.filter_bits_per_chunk >= 16)
    # At the paper's 8 bits per chunk (2% false positives) it is already slow.
    eight = next(st for st in trace if 0 < st.filter_bits_per_chunk <= 8)
    assert eight.logical_ingest_gbps < 0.25 * 36.0
    windows = [st.backup_window_hours for st in trace[1:]]
    assert windows[-1] > 5 * windows[0]


def test_flash_takes_the_disks_out_of_the_limit():
    hdd, _, _ = run(plain(full=100, c=3.0, r=90, d=91, appliance="dd9910"))
    ssd, _, _ = run(plain(full=100, c=3.0, r=90, d=91, appliance="dd-all-flash"))
    assert hdd[91].ingest_limit == "disk"
    assert {st.ingest_limit for st in ssd[1:]} == {"cpu"}
    # Same fragmentation on both: it is a property of the data.
    assert ssd[91].lpc_miss_rate == hdd[91].lpc_miss_rate


def test_the_segment_cache_is_large_enough_for_the_large_cache_formula():
    """The engine uses m_inf. That needs the cache to hold far more containers
    than the stream cycles through; with the cache each appliance's RAM buys,
    the finite-cache approximation agrees to a fraction of a percent."""
    for appliance in APPLIANCES:
        _, _, summary = run(plain(full=5, d=5, appliance=appliance))
        assert summary.lpc_containers > 10_000
        for c, n in ((0.01, 365), (0.03, 90), (0.03, 729), (0.10, 90), (0.25, 60)):
            K = containers_per(1.7)
            assert miss_rate_finite(c, n, K, REGION, summary.lpc_containers) == pytest.approx(
                miss_rate_inf(c, n, K, REGION), rel=0.01), (appliance, c, n)
        assert summary.summary_vector_gb == pytest.approx(
            APPLIANCES[appliance].index_ram_gb * C("filter_ram_fraction"))


def test_unique_chunks_count_logical_bytes_not_compressed_ones():
    full, c, r = 80.0, 2.5, 25
    trace, _, _ = run(plain(full=full, c=c, e=0.0, r=r, d=40))
    for st in trace[1:]:
        stored = full * (1 + (min(st.day, r) - 1) * c / 100)
        assert st.unique_chunks_m == pytest.approx(stored * 1e12 / S_CHUNK / 1e6, abs=0.06)


def test_index_region_is_the_share_of_random_reads_in_use():
    trace, _, _ = run(plain(full=100, c=3.0, r=90, d=91))
    for st in trace[1:]:
        if st.disk_ceiling_gbps:
            assert st.region_load["index"] == pytest.approx(
                min(1.0, st.logical_ingest_gbps / st.disk_ceiling_gbps), abs=2e-3)
    assert trace[91].region_load["index"] == 1.0 and trace[2].region_load["index"] < 1.0
    assert any("Lookups now set the pace" in e.message for e in run(plain(full=100, c=3.0, r=90, d=91))[1])


def test_the_guided_index_scenario_says_what_the_trace_says():
    """The narration quotes these numbers; if the engine moves, so must it."""
    trace, _, _ = run(GUIDED["index-knee"])
    d2, d60 = trace[2], trace[60]
    assert (round(d2.lpc_miss_rate, 4), round(d60.lpc_miss_rate, 4)) == (0.0012, 0.0028)
    assert (round(d2.filter_bits_per_chunk, 1), round(d60.filter_bits_per_chunk, 1)) == (12.7, 4.7)
    assert (round(100 * d2.filter_fpr, 1), round(100 * d60.filter_fpr)) == (0.5, 11)
    assert (round(d2.disk_ceiling_gbps, 1), round(d60.disk_ceiling_gbps, 1)) == (4.0, 1.2)
    assert (round(d2.backup_window_hours, 1), round(d60.backup_window_hours, 1)) == (1.4, 4.8)
    assert round(d60.capacity_used_pct) == 85
    assert 3.4 < d60.backup_window_hours / d2.backup_window_hours < 3.6


def test_a_clear_backup_after_host_encryption_is_a_new_baseline():
    s = plain(full=100, r=10, d=20)
    s.events = [SimEvent(at_day=5, action="enable-host-encryption"),
                SimEvent(at_day=8, action="disable-host-encryption")]
    trace, log, _ = run(s)
    cf = local_compression(30.0)
    assert trace[8].todays_novel_physical_tb == pytest.approx(100 / cf, abs=1e-3)
    assert trace[8].todays_unique_logical_tb == 100 and trace[8].chain_depth == 0
    assert trace[9].todays_novel_physical_tb == pytest.approx(1.0 / cf, abs=1e-3)
    assert trace[9].chain_depth == 1
    assert any(e.day == 8 and "Re-baseline in clear" in e.message for e in log)


# --- Today's stream, stage by stage (DCI-051) ---------------------------------

HIGH_ENTROPY = Scenario(
    appliance="dd9910",
    dataset=Dataset(full_tb=100, daily_change_pct=2.0, entropy_pct=100),
    schedule=Schedule(retention_days=30),
    duration_days=45,
)
STREAM_PRESETS = {
    **GUIDED,
    "branch-office": BRANCH, "datacenter": DATACENTER,
    "database-churn": HIGH_CHURN_DB, "high-entropy": HIGH_ENTROPY,
}


@pytest.mark.parametrize("name", sorted(STREAM_PRESETS))
def test_stream_identities_every_day(name):
    trace, _, _ = run(STREAM_PRESETS[name])
    ovh = 1.0 + C("metadata_overhead_fraction")
    for prev, st in zip(trace, trace[1:]):
        day = f"{name} day {st.day}"
        # 1. Each stage removes bytes, never adds them.
        assert (st.todays_novel_physical_tb <= st.todays_unique_logical_tb + 1e-4
                <= st.todays_logical_tb + 2e-4), day
        # 2. Nothing dedupes and nothing compresses under host encryption.
        if st.host_encrypted:
            assert (st.todays_novel_physical_tb == st.todays_unique_logical_tb
                    == st.todays_logical_tb), day
        # 4. The store's balance is untouched by the new fields: stranded
        #    bytes move inside the store, so they are not in this difference.
        assert st.physical_tb - prev.physical_tb == pytest.approx(
            (st.todays_novel_physical_tb - st.gc_reclaimed_tb) * ovh, abs=TOL), day
        assert st.todays_stranded_tb >= 0
    # Everything stranded is reclaimed once, R - 1 days later, or still held.
    retention = STREAM_PRESETS[name].schedule.retention_days
    stranded = {st.day: st.todays_stranded_tb for st in trace}
    for st in trace:
        if st.gc_reclaimed_tb > 0:
            assert st.gc_reclaimed_tb == pytest.approx(
                stranded[st.day - retention + 1], abs=2e-4), f"{name} day {st.day}"


def test_static_high_entropy_keeps_dedupe_and_loses_only_compression():
    """Identity 3: entropy 100, no encryption. Unique equals novel (compression
    is gone) and both are a sliver of the stream (dedupe is intact)."""
    trace, _, _ = run(HIGH_ENTROPY)
    for st in trace[1:]:
        assert st.todays_unique_logical_tb == pytest.approx(st.todays_novel_physical_tb, abs=1e-4)
    for st in trace[2:]:
        assert st.todays_unique_logical_tb == pytest.approx(0.02 * st.todays_logical_tb, abs=1e-4)


def test_quiet_estate_stream_nearly_vanishes_at_boost():
    """DCI-051 acceptance: from day 2 the bytes past DD Boost are under a
    tenth of the bytes that arrived."""
    for scenario in (THIRTY_FULLS, BRANCH):
        trace, _, _ = run(scenario)
        assert trace[1].todays_unique_logical_tb == trace[1].todays_logical_tb
        for st in trace[2:]:
            assert st.todays_unique_logical_tb < 0.1 * st.todays_logical_tb


def test_stream_fields_on_the_first_full_and_on_ransomware_days():
    trace, _, _ = run(GUIDED["entropy-alarm"])
    full = 100.0
    assert trace[0].todays_unique_logical_tb == 0 and trace[0].todays_stranded_tb == 0
    assert trace[1].todays_unique_logical_tb == full and trace[1].todays_stranded_tb == 0
    # Day 41: 2% churn of the clean 97% plus 3% newly encrypted.
    st = trace[41]
    assert st.todays_unique_logical_tb == pytest.approx(0.02 * 97 + 3, abs=1e-3)
    assert st.todays_novel_physical_tb == pytest.approx(0.02 * 97 / 1.7 + 3, abs=1e-3)


def test_churn_and_ransomware_never_charge_a_byte_twice():
    """The property test's old counter-example: 1% churn with ransomware that
    takes the whole estate in a day stored 1.005 TB from a 1 TB backup."""
    s = Scenario(
        appliance="dd3410",
        dataset=Dataset(full_tb=1.0, daily_change_pct=100.0, entropy_pct=100.0),
        schedule=Schedule(retention_days=1), duration_days=3,
        events=[SimEvent(at_day=0, action="ransomware-start", value=100.0)],
    )
    trace, _, _ = run(s)
    for st in trace:
        assert st.todays_novel_physical_tb <= st.todays_logical_tb
        assert st.todays_unique_logical_tb <= st.todays_logical_tb


# --- Licensed capacity on the DD6410 (DCI-052) --------------------------------

def dd6410(full=20.0, c=3.0, r=45, d=60, licensed=None, tier=None, events=()):
    return Scenario(
        appliance="dd6410",
        dataset=Dataset(full_tb=full, daily_change_pct=c, entropy_pct=30),
        schedule=Schedule(retention_days=r), duration_days=d,
        events=list(events), licensed_tbu=licensed, installed_tier=tier,
    )


def test_store_is_full_at_the_licence_not_at_the_disks():
    trace, log, summary = run(dd6410(licensed=24, tier=0))
    assert summary.capacity_full_day == 34
    full_day = trace[34]
    assert full_day.licensed_tbu == 24 and full_day.installed_ceiling_tbu == 40
    assert full_day.physical_tb >= 24 and trace[33].physical_tb < 24
    assert full_day.physical_tb < 40, "the disks had room when the licence ran out"
    assert full_day.ceiling_used_pct < 65
    for st in trace:
        assert st.capacity_used_pct == pytest.approx(100 * st.physical_tb / 24, abs=0.01)
        assert st.ceiling_used_pct == pytest.approx(100 * st.physical_tb / 40, abs=0.01)
    assert any("Store full at the 24 TBu licence" in e.message for e in log)


def test_licence_bump_preset_buys_weeks_with_a_key():
    scenario = GUIDED["licence-bump"]
    trace, log, summary = run(scenario)
    warn = next(e for e in log if "of the 24 TBu licence" in e.message)
    assert warn.day == 24
    assert trace[25].licensed_tbu == 24 and trace[26].licensed_tbu == 40
    assert round(trace[25].capacity_used_pct) == 88 and round(trace[26].capacity_used_pct) == 54
    # The disks did not change: same ceiling, same drives, same physical trend.
    assert {st.installed_ceiling_tbu for st in trace} == {40}
    assert trace[26].physical_tb > trace[25].physical_tb
    assert summary.capacity_full_day == -1
    without = scenario.model_copy(update={"events": []})
    assert run(without)[2].capacity_full_day == 34
    assert any(e.day == 26 and "Licence raised to 40 TBu with a key" in e.message for e in log)


def test_ceiling_preset_the_shelf_ordered_late():
    scenario = GUIDED["installed-ceiling"]
    trace, log, summary = run(scenario)
    planning = next(e for e in log if "a shelf must arrive by day" in e.message)
    assert planning.day == 49 and "arrive by day 70" in planning.message
    assert "no key helps" in planning.message
    assert summary.capacity_full_day == 70
    assert any(e.day == 60 and "it arrives on day 81" in e.message for e in log)
    # Full, and over the licence, until the shelf and the key both land.
    assert all(trace[d].capacity_used_pct >= 100 for d in range(70, 81))
    assert trace[80].installed_ceiling_tbu == 80
    assert trace[81].installed_ceiling_tbu == 120 and trace[81].licensed_tbu == 120
    assert trace[81].capacity_used_pct < 75
    # Twelve more drives are twelve more drives of random reads.
    assert trace[81].disk_ceiling_gbps > 1.4 * trace[80].disk_ceiling_gbps
    # Ordered on the day the planning line printed, it would have arrived in time.
    on_time = scenario.model_copy(update={"events": [
        SimEvent(at_day=49, action="add-shelf", value=21),
        SimEvent(at_day=70, action="add-licence", value=40),
    ]})
    assert run(on_time)[2].capacity_full_day == -1


def test_a_shelf_raises_the_ceiling_and_not_the_licence():
    trace, log, _ = run(dd6410(full=10, licensed=40, tier=1, d=30, events=[
        SimEvent(at_day=5, action="add-shelf", value=10)]))
    assert [trace[d].installed_ceiling_tbu for d in (14, 15)] == [80, 120]
    assert {st.licensed_tbu for st in trace} == {40}
    assert any(e.day == 15 and "The licence is still 40 TBu" in e.message for e in log)


def test_add_licence_past_the_ceiling_is_refused_and_logged():
    trace, log, _ = run(dd6410(full=10, licensed=24, tier=0, d=20, events=[
        SimEvent(at_day=5, action="add-licence", value=20),    # 44 > 40: refused
        SimEvent(at_day=8, action="add-licence", value=5),     # rounds up to 8 -> 32
        SimEvent(at_day=12, action="add-licence", value=8),    # 40: allowed
        SimEvent(at_day=14, action="add-licence", value=4),    # 44: refused
        SimEvent(at_day=15, action="add-licence", value=-4),   # asks for nothing
    ]))
    assert [trace[d].licensed_tbu for d in (4, 5, 8, 12, 14, 20)] == [24, 24, 32, 40, 40, 40]
    refused = [e for e in log if "Licence request refused" in e.message]
    assert [e.day for e in refused] == [5, 14]
    assert "44 TBu is more than the installed disks hold (40 TBu" in refused[0].message
    assert any(e.day == 15 and "ignored" in e.message for e in log)


def test_licence_never_exceeds_the_installed_ceiling():
    events = [SimEvent(at_day=d, action="add-licence", value=v)
              for d, v in ((3, 40), (6, 12), (9, 400), (20, 36), (30, 1000))]
    events += [SimEvent(at_day=10, action="add-shelf", value=5),
               SimEvent(at_day=11, action="add-shelf", value=0),
               SimEvent(at_day=12, action="add-shelf", value=1e9)]
    for tier in range(6):
        trace, _, _ = run(dd6410(full=5, licensed=12, tier=tier, d=40, events=events))
        step = APPLIANCES["dd6410"].licence_step_tbu
        tiers = [t.active_tbu for t in APPLIANCES["dd6410"].tiers]
        for st in trace:
            assert 12 <= st.licensed_tbu <= st.installed_ceiling_tbu
            assert st.licensed_tbu % step == 0
            assert st.installed_ceiling_tbu in tiers
        ceilings = [st.installed_ceiling_tbu for st in trace]
        assert ceilings == sorted(ceilings), "a shelf is never taken away"


def test_capacity_defaults_and_snapping():
    assert resolve_capacity(Scenario(appliance="dd9910")) == (2100.0, None, None)
    # Left out: the default hardware, fully licensed.
    assert resolve_capacity(Scenario(appliance="dd6410")) == (80.0, 80.0, 1)
    assert resolve_capacity(dd6410(licensed=13, tier=0)) == (16.0, 40.0, 0)    # up to a step
    assert resolve_capacity(dd6410(licensed=3, tier=0)) == (12.0, 40.0, 0)     # the minimum
    assert resolve_capacity(dd6410(licensed=900, tier=2)) == (120.0, 120.0, 2)  # the disks
    # A licence on an appliance sold at one size is ignored, and so are the events.
    plain_run = run(plain(d=12))[0]
    with_fields = plain(d=12)
    with_fields.licensed_tbu, with_fields.installed_tier = 24, 0
    with_fields.events = [SimEvent(at_day=3, action="add-licence", value=8),
                          SimEvent(at_day=4, action="add-shelf", value=2)]
    trace, log, _ = run(with_fields)
    assert trace == plain_run
    assert all(st.licensed_tbu is None and st.installed_ceiling_tbu is None
               and st.ceiling_used_pct is None for st in trace)
    assert sum("no licence to raise" in e.message or "no shelf was ordered" in e.message
               for e in log) == 2


def test_more_drives_in_a_bigger_tier():
    small, _, _ = run(dd6410(full=10, licensed=40, tier=0, d=30))
    big, _, _ = run(dd6410(full=10, licensed=40, tier=5, d=30))
    assert big[30].disk_ceiling_gbps == pytest.approx(6.8 * small[30].disk_ceiling_gbps, rel=1e-3)
    assert [st.physical_tb for st in big] == [st.physical_tb for st in small]


def test_gc_starts_exactly_when_retention_first_expires():
    r = 7
    trace, log, _ = run(plain(r=r, d=20))
    first_gc = next((s.day for s in trace if s.gc_reclaimed_tb > 0), None)
    assert first_gc == r + 1
    for s in trace:
        if s.day <= r:
            assert s.gc_reclaimed_tb == 0
    assert any("cleaning" in e.message.lower() for e in log)
    # After the window fills, physical plateaus (deltas ~0 at steady state).
    steady = [s.physical_tb for s in trace if s.day >= r + 2]
    assert max(steady) - min(steady) < 0.5


def test_region_load_matches_anatomy():
    region_ids = {r.id for r in ANATOMY.regions}
    trace, _, _ = run(plain(d=10))
    for s in trace:
        assert set(s.region_load.keys()) == region_ids
        for v in s.region_load.values():
            assert 0.0 <= v <= 1.0


def test_trace_shape():
    trace, _, _ = run(plain(d=45))
    assert len(trace) == 46
    assert [s.day for s in trace] == list(range(46))
    assert trace[0].physical_tb == 0 and trace[0].logical_tb == 0


def test_engine_is_pure():
    """The engine must not import FastAPI/IO/randomness — house rule."""
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_an_undisturbed_estate_never_logs_a_capacity_notice():
    s = Scenario(
        appliance="dd9910",
        dataset=Dataset(full_tb=100, daily_change_pct=2.0, entropy_pct=30),
        schedule=Schedule(retention_days=30),
        duration_days=60,
    )
    trace, log, summary = run(s)
    assert summary.capacity_notice_day == -1
    assert not any("Capacity notice" in e.message for e in log)
    assert all(st.capacity_trend_tb == 0 and not st.capacity_noticed for st in trace)


# --- Restore (TI-091) --------------------------------------------------------

def _restore_run(appliance="dd3410", days=90, events=()):
    trace, _log, summary = simulate(Scenario(
        appliance=appliance,
        dataset=Dataset(full_tb=20, daily_change_pct=3, entropy_pct=30),
        schedule=Schedule(retention_days=90),
        duration_days=days,
        events=list(events),
    ))
    return trace, summary


def test_an_aging_chain_never_restores_faster():
    for appliance in ("dd3410", "dd6410", "dd9910", "dd-all-flash"):
        trace, summary = _restore_run(appliance)
        hours = [s.restore_hours for s in trace[2:]]
        assert hours == sorted(hours), appliance
        assert summary.worst_restore_hours == max(s.restore_hours for s in trace)


def test_the_entry_appliance_restores_far_slower_after_three_months():
    trace, _ = _restore_run()
    assert trace[0].restore_gbps == trace[0].restore_hours == 0
    assert trace[1].restore_gbps == pytest.approx(2.8, abs=0.1)
    assert trace[90].restore_gbps == pytest.approx(1.1, abs=0.1)
    assert trace[1].restore_hours == pytest.approx(2.0, abs=0.1)
    assert trace[90].restore_hours == pytest.approx(5.0, abs=0.1)


def test_restore_hours_are_the_backup_over_the_restore_rate():
    trace, _ = _restore_run()
    for s in trace[1:]:
        want = s.todays_logical_tb * 1e12 / (s.restore_gbps * 1e9) / 3600
        assert s.restore_hours == pytest.approx(want, rel=1e-3)


def test_a_rebaseline_resets_the_restore_speed():
    trace, _ = _restore_run(events=[
        SimEvent(at_day=40, action="enable-host-encryption"),
        SimEvent(at_day=45, action="disable-host-encryption"),
    ], days=60)
    assert trace[39].restore_gbps < 0.6 * trace[1].restore_gbps
    assert trace[45].chain_depth == 0
    assert trace[45].restore_gbps == pytest.approx(trace[1].restore_gbps, rel=0.05)


def test_flash_restores_at_the_appliance_ceiling_in_every_shipped_run():
    runs = [Scenario(appliance="dd-all-flash")] + [
        g.scenario.model_copy(update={"appliance": "dd-all-flash"})
        for g in GUIDED_SCENARIOS
    ] + [
        Scenario(appliance="dd-all-flash", dataset=p.dataset, schedule=p.schedule)
        for p in DATASET_PRESETS
    ]
    for scenario in runs:
        trace, _log, _summary = simulate(scenario)
        for s in trace[1:]:
            assert s.restore_gbps == s.cpu_ceiling_gbps, s.day

