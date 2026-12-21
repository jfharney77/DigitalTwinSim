"""The three clocks: the catalog item's pinned figures, the drive model they
rest on, and the claim that no build in the page's reach is processor-bound."""

from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from app import clocks
from app.clocks import (
    DISKS_SEQUENTIAL_MBS,
    DRIVE_MEAN_MBS,
    DRIVE_OUTER_MBS,
    EXPANSION,
    READER_COUNTS,
    SEEK_BOUND_MBS,
    STRIPS_KIB,
    clock,
    cores_per_mbs,
    network_mbs,
    stage_rate,
)
from app.engine import MODEL_RANDOM_IOPS_PER_DRIVE
from app.models import Build
from app.product import CPUS
from twinkit import hdd
from twinkit.testing import assert_engine_is_pure

builds = st.builds(
    Build,
    processor=st.sampled_from(["9015", "9135", "9255", "9335"]),
    strip_kib=st.sampled_from([64, 256, 1024]),
    nic_gbe=st.sampled_from([1, 10, 25]),
    ports=st.sampled_from([1, 2]),
    verify_readers=st.sampled_from([1, 4, 16, 32]),
)


def test_clocks_module_is_pure():
    assert_engine_is_pure(clocks)


def test_the_tested_array_holds_200_tb_and_140_are_stored():
    c = clock(Build())
    assert c.usable_tb == 200 and c.stored_tb == 140


def test_the_acceptance_criteria_for_the_tested_build():
    """Ingest about 13 minutes, verify over 6 days at 64 KiB strips, and the
    three bindings the catalog item names."""
    c = clock(Build())
    assert 12 <= c.ingest_minutes <= 14 and c.ingest_minutes == 12.1
    assert c.verify_days > 6 and c.verify_days == 6.87
    assert c.restore_hours_per_tb == 1.63
    assert c.binding == {"ingest": "disks-sequential", "restore": "disks-seek", "verify": "disks-seek"}
    assert c.cpu_bound_stages == 0


def test_the_catalog_items_own_figures_beside_the_built_ones():
    """The spec used a 270 MB/s outer rate: 1.96 GB/s and about 13 minutes.
    The built drive is twinkit.hdd's Exos X20 class at 285: 2.07 GB/s, 12.1."""
    spec_set = 10 * hdd.streaming_mbs(hdd.SPEC_SCRATCH)
    assert round(spec_set) == 1958                         # the spec's "about 1.96 GB/s"
    assert round(1.5e6 / spec_set / 60, 1) == 12.8         # the spec's "about 13 minutes"
    assert DISKS_SEQUENTIAL_MBS == 2066.25
    # The spec's pinned seek-bound table: 170 / 290 restore, 236 / 540 verify.
    assert round(SEEK_BOUND_MBS[64][4]) == 170 and round(SEEK_BOUND_MBS[1024][4]) == 289
    assert round(SEEK_BOUND_MBS[64][16]) == 236 and round(SEEK_BOUND_MBS[1024][16]) == 542
    # The spec's 0.4 of a core for verify left out the expansion to plain bytes.
    assert round(SEEK_BOUND_MBS[64][16] / 1500 + SEEK_BOUND_MBS[64][16] / 1000, 1) == 0.4
    assert clock(Build()).cpu_busy_cores == 0.6


def test_the_drive_constants_are_the_shared_models():
    d = hdd.EXOS_X20_CLASS
    assert DRIVE_OUTER_MBS == d.r_out_mbs and d.rpm == 7200 and d.capacity_bytes == 20 * 10**12
    assert hdd.streaming_mbs(d) == pytest.approx(DRIVE_MEAN_MBS)
    s = hdd.StripeSet(d, 12, 2, 64 * hdd.KIB)
    assert hdd.stripe_streaming_mbs(s) == pytest.approx(DISKS_SEQUENTIAL_MBS)


@pytest.mark.parametrize("strip", STRIPS_KIB)
@pytest.mark.parametrize("readers", READER_COUNTS)
def test_every_pinned_cell_is_within_two_percent_of_one_run_of_the_drive_model(strip, readers):
    s = hdd.StripeSet(hdd.EXOS_X20_CLASS, 12, 2, strip * hdd.KIB)
    assert hdd.chunk_read_mbs(s, 2 * hdd.MIB, readers) == pytest.approx(SEEK_BOUND_MBS[strip][readers], rel=0.02)


@pytest.mark.parametrize("strip,readers", [(64, 4), (64, 16), (1024, 16)])
def test_the_headline_cells_are_the_drive_models_ten_seed_mean(strip, readers):
    s = hdd.StripeSet(hdd.EXOS_X20_CLASS, 12, 2, strip * hdd.KIB)
    mean, half_width = hdd.chunk_read_stats(s, 2 * hdd.MIB, readers)
    assert round(mean, 2) == SEEK_BOUND_MBS[strip][readers]
    assert half_width / mean < 0.01


def test_the_random_read_comparison_is_the_drive_models():
    for depth, iops in MODEL_RANDOM_IOPS_PER_DRIVE.items():
        assert hdd.random_iops(hdd.EXOS_X20_CLASS, 4096, depth) == pytest.approx(iops, abs=0.01)


def test_more_readers_never_slow_a_verify_and_wider_strips_help_once_readers_queue():
    for strip in STRIPS_KIB:
        row = [SEEK_BOUND_MBS[strip][r] for r in READER_COUNTS]
        assert row == sorted(row)
    for readers in (4, 16, 32):
        col = [SEEK_BOUND_MBS[s][readers] for s in STRIPS_KIB]
        assert col == sorted(col)
    # With one reader a wide strip is slower: one or two heads work at a time.
    assert SEEK_BOUND_MBS[1024][1] < SEEK_BOUND_MBS[64][1]


def test_the_network_is_line_rate_over_eight_less_six_percent():
    assert network_mbs(Build(nic_gbe=25)) == pytest.approx(2937.5)
    assert network_mbs(Build(nic_gbe=10)) == pytest.approx(1175.0)
    assert network_mbs(Build(nic_gbe=1)) == pytest.approx(117.5)
    assert network_mbs(Build(nic_gbe=10, ports=2)) == pytest.approx(2350.0)


def test_one_gigabit_binds_ingest_and_restore_and_leaves_verify_alone():
    slow, fast = clock(Build(nic_gbe=1)), clock(Build())
    assert slow.binding == {"ingest": "network", "restore": "network", "verify": "disks-seek"}
    assert slow.ingest_minutes == 212.8 and slow.restore_hours_per_tb == 2.36
    assert slow.verify_days == fast.verify_days


def test_ten_gigabit_binds_ingest_only():
    c = clock(Build(nic_gbe=10))
    assert c.binding == {"ingest": "network", "restore": "disks-seek", "verify": "disks-seek"}
    assert c.ingest_minutes == 21.3


def test_verify_at_the_proxmox_default_of_one_reader_takes_about_two_weeks():
    assert clock(Build(verify_readers=1)).verify_days == 13.33
    assert clock(Build(verify_readers=32)).verify_days == 5.93
    assert clock(Build(strip_kib=1024)).verify_days == 2.99


def test_the_processor_peaks_during_ingest_and_below_the_smallest_parts_cores():
    c = clock(Build())
    by = {s.stage: s for s in c.cpu}
    assert by["ingest"].busy_cores == 6.91 and by["restore"].busy_cores == 0.13 and by["verify"].busy_cores == 0.6
    assert c.cpu_peak_cores == 6.91 < c.cores == 8
    assert cores_per_mbs("verify") == pytest.approx(EXPANSION / 783.43)


@pytest.mark.parametrize("cpu", [c.id for c in CPUS])
def test_no_stage_is_processor_bound_on_any_of_dells_four_processors(cpu):
    assert clock(Build(processor=cpu)).cpu_bound_stages == 0


def test_switching_the_processor_changes_none_of_the_three_times():
    small, large = clock(Build(processor="9015")), clock(Build(processor="9335"))
    assert (small.ingest_minutes, small.restore_hours_per_tb, small.verify_days) == (
        large.ingest_minutes, large.restore_hours_per_tb, large.verify_days)
    assert small.binding == large.binding


@given(builds)
@settings(max_examples=300, deadline=None)
def test_every_build_is_bound_by_disks_or_network_never_the_processor(build):
    c = clock(build)
    assert c.cpu_bound_stages == 0
    assert set(c.binding.values()) <= {"disks-sequential", "disks-seek", "network"}
    assert c.binding["verify"] == "disks-seek"
    for s in c.cpu:
        assert 0 < s.busy_cores < c.cores
        assert s.busy_cores + s.idle_cores == pytest.approx(c.cores, abs=0.011)
    for stage in clocks.STAGES:
        rate, _ = stage_rate(build, stage)
        assert rate <= clocks.disk_mbs(build, stage) + 1e-9


@given(builds)
@settings(max_examples=200, deadline=None)
def test_the_processor_never_moves_a_time(build):
    base = clock(build)
    for cpu in CPUS:
        other = clock(build.model_copy(update={"processor": cpu.id}))
        assert (other.ingest_minutes, other.restore_hours_per_tb, other.verify_days) == (
            base.ingest_minutes, base.restore_hours_per_tb, base.verify_days)
