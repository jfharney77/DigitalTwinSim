"""Trace invariants for the R5715 backup engine, and the domain claims: the
story runs idle, ingest, restore, verify, done; data only ever accumulates;
the clock is terabytes over a rate; and the processor limits nothing."""

from __future__ import annotations

import pytest

from app import engine
from app.anatomy import ANATOMY
from app.clocks import NIGHTLY_TB, RESTORE_TB, clock
from app.engine import (
    AS_TESTED_ID,
    BIG_CPU_ID,
    BUILDS,
    DEFAULT_READER_ID,
    PHASE_ORDER,
    PHASES,
    SIGNATURE_STEP,
    STORY_ID,
    TEN_GBE_ID,
    WIDE_STRIP_ID,
    build_rows,
    measured,
    processor_rows,
    simulate,
    stage_hours,
)
from app.models import Build
from twinkit.testing import TraceProfile, assert_deterministic, assert_engine_is_pure, assert_trace_invariants

# Restore starts the moment ingest ends, and verify the moment the restore
# ends, so two steps share a time at each boundary: the clock is held, never reversed.
PROFILE = TraceProfile(phases=list(PHASE_ORDER), anatomy=ANATOMY, strict_clock=False)


@pytest.mark.parametrize("scenario", list(BUILDS))
def test_trace_invariants(scenario):
    trace = simulate(scenario)
    assert_trace_invariants(trace, PROFILE)
    assert [s.phase for s in trace] == list(PHASES)
    assert len(trace) == 10


def test_deterministic():
    assert_deterministic(simulate)
    assert_deterministic(lambda: simulate(AS_TESTED_ID))


def test_engine_is_pure():
    assert_engine_is_pure(engine)


def test_unknown_scenario_is_a_key_error():
    with pytest.raises(KeyError):
        simulate("no-such")


def test_the_scenarios_are_the_story_and_five_single_changes():
    assert list(BUILDS) == [STORY_ID, AS_TESTED_ID, TEN_GBE_ID, DEFAULT_READER_ID, WIDE_STRIP_ID, BIG_CPU_ID]
    story = BUILDS[STORY_ID].model_dump()
    for sid, b in BUILDS.items():
        changed = [k for k, v in b.model_dump().items() if v != story[k]]
        assert len(changed) == (0 if sid == STORY_ID else 1), sid


def test_the_story_is_the_tested_processor_and_array_on_one_25gbe_port():
    assert BUILDS[STORY_ID] == Build(processor="9015", strip_kib=64, nic_gbe=25, ports=1, verify_readers=16)


@pytest.mark.parametrize("scenario", list(BUILDS))
def test_data_accumulates_and_the_clock_is_terabytes_over_a_rate(scenario):
    trace = simulate(scenario)
    c = clock(BUILDS[scenario])
    t_in, t_re, t_ve = stage_hours(BUILDS[scenario])
    assert t_in == pytest.approx(NIGHTLY_TB * 1e6 / c.ingest_mbs / 3600)
    assert t_ve == pytest.approx(c.stored_tb * 1e6 / c.verify_mbs / 3600)
    for a, b in zip(trace, trace[1:]):
        assert b.tb_written >= a.tb_written and b.tb_read >= a.tb_read
        assert b.elapsed_hours >= a.elapsed_hours
    last = trace[-1]
    assert last.tb_written == NIGHTLY_TB and last.tb_read == RESTORE_TB + c.stored_tb
    assert last.elapsed_hours == pytest.approx(t_in + t_re + t_ve, abs=0.001)
    assert trace[3].elapsed_hours == pytest.approx(t_in, abs=0.001)
    assert trace[5].elapsed_hours == pytest.approx(t_in + t_re, abs=0.001)


@pytest.mark.parametrize("scenario", list(BUILDS))
def test_the_processor_limits_no_stage_on_any_step(scenario):
    for s in simulate(scenario):
        assert s.cpu_bound_stages == 0
        assert s.binding != "processor"
        assert s.cpu_busy_cores + s.cpu_idle_cores == pytest.approx(s.clock.cores, abs=0.011)
        assert s.cpu_idle_cores > 0


@pytest.mark.parametrize("scenario", list(BUILDS))
def test_the_largest_processor_keeps_the_same_time_on_every_step(scenario):
    for s in simulate(scenario):
        assert s.largest_cpu_elapsed_hours == s.elapsed_hours


def test_the_story_labels_carry_the_three_times():
    t = simulate()
    assert t[3].label == "Ingest done: 1.5 TB in 12.1 minutes"
    assert t[5].label == "Restore done: 1 TB in 1.63 hours"
    assert t[8].label == "Verify done: 140 TB in 6.87 days"
    assert t[9].label == "Done: three clocks set by the disks, none by the processor"
    assert t[SIGNATURE_STEP].label == "Verify: 0.6 of 8 cores busy, the rest wait for the disks"
    assert t[SIGNATURE_STEP].phase == "verify" and t[SIGNATURE_STEP].binding == "disks-seek"


def test_the_as_tested_link_changes_the_ingest_and_the_last_label():
    t = simulate(AS_TESTED_ID)
    assert t[2].label == "Ingest: the 1 GbE link sets the pace" and t[2].binding == "network"
    assert t[3].label == "Ingest done: 1.5 TB in 3.55 hours"
    assert t[5].binding == "network" and t[5].label == "Restore done: 1 TB in 2.36 hours"
    assert t[9].label == "Done: three clocks set by the link and the disks, none by the processor"
    assert "which is less, so the link sets the pace" in t[4].description


def test_the_other_scenarios_move_only_what_they_should():
    story = simulate()
    one = simulate(DEFAULT_READER_ID)
    assert one[8].label == "Verify done: 140 TB in 13.33 days" and one[3].label == story[3].label
    assert "is still running" in one[8].description and "finishes with" in story[8].description
    wide = simulate(WIDE_STRIP_ID)
    assert wide[5].label == "Restore done: 1 TB in 57.7 minutes" and wide[8].label == "Verify done: 140 TB in 2.99 days"
    big = simulate(BIG_CPU_ID)
    assert [s.elapsed_hours for s in big] == [s.elapsed_hours for s in story]
    assert big[SIGNATURE_STEP].label == "Verify: 0.6 of 32 cores busy, the rest wait for the disks"
    assert "EPYC 9015 (8 cores, 125 W) gives the same three times" in big[9].description
    assert "$3,393.59" in story[9].description and "85 W" in story[9].description


def test_processor_rows_are_dells_four_with_identical_times():
    rows = processor_rows(BUILDS[STORY_ID])
    assert [(r.id, r.cores, r.tdp_w, r.price_delta_usd) for r in rows] == [
        ("9015", 8, 125, 0.0), ("9135", 16, 200, 145.02), ("9255", 24, 200, 2523.44), ("9335", 32, 210, 3393.59)]
    assert len({(r.ingest_minutes, r.restore_hours_per_tb, r.verify_days) for r in rows}) == 1
    assert all(r.cpu_bound_stages == 0 and r.cpu_peak_cores == 6.91 for r in rows)
    assert rows[0].cpu_idle_cores_at_peak == 1.09


def test_build_rows_cover_the_whole_space_once_and_none_is_processor_bound():
    rows = build_rows()
    assert len(rows) == 4 * 3 * 3 * 2 * 4 == 288
    keys = {(r.processor, r.strip_kib, r.nic_gbe, r.ports, r.verify_readers) for r in rows}
    assert len(keys) == 288
    assert all(r.cpu_bound_stages == 0 for r in rows)
    assert max(r.cpu_peak_cores for r in rows) == 6.91


def test_measured_rows_quote_the_report_and_say_where_the_model_differs():
    rows = {m.what: m for m in measured()}
    assert "2,199 MB/s on four" in rows["Sequential read, 128K"].measured
    assert "2,066 MB/s" in rows["Sequential read, 128K"].model
    assert "3,727 MB/s" in rows["Sequential write, 128K"].measured and "cache" in rows["Sequential write, 128K"].note
    rand = rows["Random read, 4K"]
    assert "256 IOPS" in rand.measured and "919" in rand.measured and "32 and 128" in rand.measured
    assert "1,252 and 1,766" in rand.model and "two to five times longer" in rand.note
    assert 1252 / 256 < 5 and 1766 / 919 > 1.9
    assert any("1 GbE" in m.measured for m in measured())
