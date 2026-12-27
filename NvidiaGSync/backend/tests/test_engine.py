"""Full-trace invariants for the G-SYNC frame engine: assert over the whole
simulate() trace and over the three presentation functions directly, no HTTP
layer. The test names state the claims."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    ALL_FRAMES,
    CEILING,
    CHAIN,
    HOLD_TICKS,
    IN_RANGE_PHASES,
    LOW,
    MATCHED,
    MAX_REFRESH_HZ,
    MIN_REFRESH_HZ,
    PHASE_FRAMES,
    PULSAR,
    PULSAR_MAX_TICKS,
    PULSE_DIVISOR,
    SCAN_TICKS,
    TICKS_PER_SECOND,
    TRIGGER,
    UNEVEN,
    band_of,
    fixed_refresh_table,
    present_tearing,
    present_variable,
    present_vsync,
    simulate,
    strobes,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = ["idle", "matched", "uneven", "low", "ceiling", "pulsar"]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
PATHS = ("fixed_tearing", "fixed_vsync", "variable")


def _phase(name: str):
    return next(s for s in simulate() if s.phase == name)


def _lcg_frames(seed: int, count: int, lo: int, hi: int) -> list[int]:
    """A deterministic pseudo-random frame list for sweeping the model. The
    arithmetic lives here, in the test; the engine has no randomness."""
    out, x = [], seed
    for _ in range(count):
        x = (x * 1103515245 + 12345) % (2**31)
        out.append(lo + x % (hi - lo + 1))
    return out


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


def test_one_step_per_phase_in_order():
    assert [s.phase for s in simulate()] == PHASE_ORDER
    assert [p for p, _ in PHASE_FRAMES] == PHASE_ORDER


# --- the clock: every refresh period is a whole number of ticks ---------------

def test_the_tick_divides_every_refresh_rate_used():
    for hz in (360, 240, 144, 120, 90, 60, 48):
        assert TICKS_PER_SECOND % hz == 0, hz
    assert SCAN_TICKS == TICKS_PER_SECOND // MAX_REFRESH_HZ == 200
    assert HOLD_TICKS == TICKS_PER_SECOND // MIN_REFRESH_HZ == 1500
    assert PULSAR_MAX_TICKS == 800


# --- the one idea: inside the range, nothing tears and nothing waits -----------

def test_hero_counters_are_zero_on_every_step():
    for s in simulate():
        assert s.torn_frames == 0, s.step
        assert s.ms_waited_for_refresh == 0, s.step


def test_hero_counters_are_recomputed_from_the_variable_run():
    """The zeros are a result, not a constant: recompute them from the
    per-frame records of the variable-refresh run."""
    records, _ = present_variable(ALL_FRAMES)
    in_range = [r for r in records if r["band"] == "in"]
    assert len(in_range) == len(MATCHED) + len(UNEVEN) + len(PULSAR) == 44
    assert all(r["wait"] == 0 and not r["torn"] for r in in_range)
    assert all(r["repeats"] == 0 for r in in_range)
    # ... and the scan starts exactly when the frame arrives.
    assert all(r["flip"] == r["done"] for r in in_range)
    assert simulate()[-1].frames_in_range == 44


def test_the_fixed_refresh_counterfactuals_are_not_zero():
    """The other half: the same frames on a fixed refresh do tear, or wait."""
    s = _phase("uneven")
    assert s.fixed_tearing.step_torn_frames == 16 == s.step_frames
    assert s.fixed_vsync.step_wait_ticks == 1550
    assert s.fixed_vsync.step_ms_waited == 21.528
    assert s.fixed_tearing.step_wait_ticks == 0   # tearing never waits
    assert s.fixed_vsync.step_torn_frames == 0    # waiting never tears
    assert s.variable.step_torn_frames == 0 and s.variable.step_wait_ticks == 0
    last = simulate()[-1]
    assert last.fixed_tearing.torn_frames == 53
    assert last.fixed_vsync.ms_waited == 61.208


def test_in_range_frames_never_tear_or_wait_for_any_frame_list():
    """A sweep: whatever in-range frame times are fed in, variable refresh
    shows each frame the tick it arrives, and the fixed refresh does not."""
    for seed in range(1, 40):
        frames = _lcg_frames(seed, 60, SCAN_TICKS, HOLD_TICKS)
        records, scans = present_variable(frames)
        assert all(r["band"] == "in" for r in records)
        assert sum(r["wait"] for r in records) == 0
        assert sum(r["repeats"] for r in records) == 0
        assert not any(r["torn"] for r in records)
        assert any(r["torn"] for r in present_tearing(frames))
        assert sum(r["wait"] for r in present_vsync(frames)) > 0


def test_every_in_band_frame_is_clean_even_in_a_mixed_list():
    """Frames of every kind mixed together: a frame the model calls 'in'
    still has no wait and no repeat."""
    seen, clean = set(), 0
    for seed in range(1, 40):
        frames = _lcg_frames(seed, 80, 100, 3200)
        records, _ = present_variable(frames)
        seen |= {r["band"] for r in records}
        for r in records:
            if r["band"] == "in":
                clean += 1
                assert r["wait"] == 0 and r["repeats"] == 0, (seed, r)
    assert seen == {"in", "below", "above"} and clean > 100


def test_when_frames_fit_the_refresh_all_three_presentations_agree():
    """The computed counters can be zero on a fixed refresh too: frames of
    exactly two scan periods never tear and never wait."""
    s = _phase("matched")
    for path in PATHS:
        totals = getattr(s, path)
        assert totals.torn_frames == 0 and totals.wait_ticks == 0, path
        assert totals.elapsed_ticks == sum(MATCHED)
    assert s.fixed_vsync.repeat_scans == len(MATCHED)   # each frame scanned twice
    assert s.variable.repeat_scans == 0                 # scanned once and held


# --- one model, three presentations ----------------------------------------------

def test_all_three_presentations_render_the_same_frames():
    for s in simulate():
        renders = {getattr(s, p).render_ticks for p in PATHS}
        counts = {getattr(s, p).frames for p in PATHS}
        assert len(renders) == 1 and len(counts) == 1, s.step
        assert counts == {s.frames_rendered}
    assert simulate()[-1].frames_rendered == len(ALL_FRAMES) == 68


def test_the_time_ledger_closes_exactly_on_every_path_at_every_step():
    """Every tick is either rendering or waiting for the display. Integers,
    no tolerance."""
    for s in simulate():
        for path in PATHS:
            t = getattr(s, path)
            assert t.elapsed_ticks == t.render_ticks + t.wait_ticks, (s.step, path)
    for s in simulate():
        assert s.fixed_tearing.wait_ticks == 0


def test_the_time_ledger_closes_for_any_frame_list():
    for seed in range(1, 25):
        frames = _lcg_frames(seed, 50, 100, 3200)
        for records in (present_tearing(frames), present_vsync(frames),
                        present_variable(frames)[0]):
            assert records[-1]["flip"] == sum(frames) + sum(r["wait"] for r in records)


def test_vsync_costs_exactly_the_time_it_waited():
    last = simulate()[-1]
    assert (last.fixed_vsync.elapsed_ticks - last.fixed_tearing.elapsed_ticks
            == last.fixed_vsync.wait_ticks)
    assert (last.variable.elapsed_ticks - last.fixed_tearing.elapsed_ticks
            == last.variable.wait_ticks)


def test_scan_ledgers_close():
    """Display side: every scan either shows a new frame or repeats one."""
    for s in simulate():
        for path in ("fixed_vsync", "variable"):
            t = getattr(s, path)
            assert t.scans == t.frames + t.repeat_scans, (s.step, path)
        # A fixed display scans on its clock: elapsed time is whole scans.
        assert s.fixed_vsync.elapsed_ticks == s.fixed_vsync.scans * SCAN_TICKS
        assert s.fixed_tearing.scans is None
    _, scans = present_variable(ALL_FRAMES)
    last = simulate()[-1]
    assert len(scans) - 1 == last.variable.scans   # minus the desktop's scan at 0


def test_every_frame_is_in_exactly_one_band():
    for s in simulate():
        assert (s.frames_in_range + s.frames_below_range + s.frames_above_range
                == s.frames_rendered), s.step
    last = simulate()[-1]
    assert (last.frames_in_range, last.frames_below_range, last.frames_above_range) == (44, 8, 16)


def test_bands_are_decided_by_the_range():
    assert band_of(SCAN_TICKS - 1, False) == "above"
    assert band_of(SCAN_TICKS, False) == "in"
    assert band_of(HOLD_TICKS, False) == "in"
    assert band_of(HOLD_TICKS + 1, False) == "below"
    assert band_of(400, True) == "below"      # still placing repeat scans
    for phase, frames in PHASE_FRAMES:
        s = _phase(phase)
        bands = {f.band for f in s.frames}
        if phase in IN_RANGE_PHASES:
            assert bands == {"in"}, phase
    assert {f.band for f in _phase("low").frames} == {"below"}
    assert {f.band for f in _phase("ceiling").frames} == {"above"}


# --- the panel's limits are honoured -----------------------------------------------

def test_the_variable_display_never_scans_faster_or_slower_than_its_range():
    _, scans = present_variable(ALL_FRAMES)
    gaps = [b - a for a, b in zip(scans, scans[1:])]
    assert min(gaps) >= SCAN_TICKS
    assert max(gaps) <= HOLD_TICKS
    for seed in range(1, 25):
        _, scans = present_variable(_lcg_frames(seed, 80, 100, 6000))
        gaps = [b - a for a, b in zip(scans, scans[1:])]
        assert min(gaps) >= SCAN_TICKS and max(gaps) <= HOLD_TICKS, seed


def test_the_model_holds_for_nvidias_example_range_of_60_to_144_hz():
    """The 2.4:1 range NVIDIA gives as the minimum for G-SYNC Compatible."""
    scan, hold = TICKS_PER_SECOND // 144, TICKS_PER_SECOND // 60
    assert (scan, hold) == (500, 1200) and hold * 10 == scan * 24
    for seed in range(1, 25):
        frames = _lcg_frames(seed, 80, 300, 4000)
        records, scans = present_variable(frames, scan=scan, hold=hold)
        gaps = [b - a for a, b in zip(scans, scans[1:])]
        assert min(gaps) >= scan and max(gaps) <= hold, seed
        for r, d in zip(records, frames):
            if scan <= d <= hold and r["repeats"] == 0:
                assert r["wait"] == 0


# --- the honest edges ---------------------------------------------------------------

def test_below_the_floor_the_display_repeats_frames():
    s, before = _phase("low"), _phase("uneven")
    assert before.repeated_scans == 0
    assert s.repeated_scans == 13
    assert all(f.variable_repeats >= 1 for f in s.frames)
    assert all(d > HOLD_TICKS for d in LOW)


def test_a_frame_that_meets_a_repeat_scan_waits_at_most_one_scan():
    s = _phase("low")
    assert s.repeat_collisions == 1
    assert s.variable.step_wait_ticks == 100 and s.variable.step_ms_waited == 1.389
    assert all(f.variable_wait_ticks < SCAN_TICKS for f in s.frames)
    assert s.ms_waited_outside_range == 1.389
    # ... and it is booked outside the hero counters.
    assert s.ms_waited_for_refresh == 0


def test_above_the_ceiling_variable_refresh_is_vsync_at_the_maximum_rate():
    s, before = _phase("ceiling"), _phase("low")
    assert all(d < SCAN_TICKS for d in CEILING)
    assert s.variable.step_wait_ticks == s.fixed_vsync.step_wait_ticks == 747
    assert [f.variable_wait_ticks for f in s.frames][1:] == [
        SCAN_TICKS - d for d in CEILING][1:]
    assert all(f.variable_interval_ticks == SCAN_TICKS for f in s.frames)
    # With V-SYNC off each of those frames would be switched in mid-scan.
    assert s.torn_frames_if_ceiling_tears - before.torn_frames_if_ceiling_tears == 16
    assert s.variable.step_ms_waited == 10.375


def test_waits_on_the_variable_path_happen_only_outside_the_range():
    for s in simulate():
        for f in s.frames:
            if f.variable_wait_ticks:
                assert f.band != "in", f.index
    last = simulate()[-1]
    assert last.variable.wait_ticks == 847
    assert last.ms_waited_outside_range == last.variable.ms_waited == 11.764


def test_the_below_floor_step_is_the_unique_longest_stage():
    trace = simulate()
    costs = [s.cycle_cost for s in trace]
    longest = max(range(len(trace)), key=lambda i: costs[i])
    assert trace[longest].phase == "low"
    assert costs.count(max(costs)) == 1
    # ... and it is also the longest in the trace's own time.
    assert trace[longest].duration_ms == max(s.duration_ms for s in trace)


# --- the wait shrinks with refresh rate, the tears do not ---------------------------

def test_fixed_refresh_table():
    rows = {r["refresh_hz"]: r for r in fixed_refresh_table()}
    assert set(rows) == {60, 144, 360}
    assert rows[360]["torn_frames"] == 53 and rows[360]["ms_waited"] == 61.208
    assert rows[60]["ms_waited"] == 752.875
    assert rows[60]["ms_waited"] > rows[144]["ms_waited"] > rows[360]["ms_waited"]
    for hz, row in rows.items():
        assert row["worst_wait_ms"] < row["period_ms"]
        assert row["torn_frames"] > 0


# --- Pulsar -----------------------------------------------------------------------

def test_pulsar_strobes_only_from_90_frames_a_second_up():
    assert strobes(SCAN_TICKS) and strobes(PULSAR_MAX_TICKS)
    assert not strobes(PULSAR_MAX_TICKS + 1)
    assert not strobes(SCAN_TICKS - 1)
    assert not any(strobes(d) for d in LOW)


def test_the_backlight_is_on_for_exactly_a_quarter_of_the_strobed_time():
    assert all(d % PULSE_DIVISOR == 0 for d in PULSAR)
    trace = simulate()
    for s in trace:
        # steady time is fully lit; strobed time is lit for a quarter.
        steady = s.variable.elapsed_ticks - s.strobed_ticks
        assert s.backlight_on_ticks == steady + s.strobed_ticks // PULSE_DIVISOR
        assert s.pulsar_enabled == (s.phase == "pulsar")
    last, before = trace[-1], trace[-2]
    assert before.strobed_scans == 0 and before.strobed_ticks == 0
    assert last.strobed_scans == len(PULSAR) == 16
    assert last.strobed_ticks == sum(PULSAR)
    assert (last.backlight_on_ticks - before.backlight_on_ticks) * PULSE_DIVISOR == sum(PULSAR)
    assert all(f.strobed for f in last.frames)


# --- the map ------------------------------------------------------------------------

def test_the_scan_trigger_is_lit_whenever_frames_flow_and_history_never_is():
    for s in simulate():
        if s.step_frames:
            assert TRIGGER in s.active_regions, s.step
            assert set(CHAIN) <= set(s.active_regions)
        else:
            assert s.active_regions == []
        assert "module-2013" not in s.active_regions
        assert ("backlight" in s.active_regions) == s.pulsar_enabled
        assert ("policy" in s.active_regions) == (s.phase in ("low", "ceiling"))


def test_per_frame_records_match_the_step():
    for s in simulate():
        assert len(s.frames) == s.step_frames
        assert sum(f.vsync_wait_ticks for f in s.frames) == s.fixed_vsync.step_wait_ticks
        assert sum(f.variable_wait_ticks for f in s.frames) == s.variable.step_wait_ticks
        assert (sum(1 for f in s.frames if f.tear_fraction is not None)
                == s.fixed_tearing.step_torn_frames)
        for f in s.frames:
            assert f.tear_fraction is None or 0 < f.tear_fraction < 1


def test_descriptions_quote_the_computed_numbers():
    s = _phase("uneven")
    assert "16 of 16 frames tear" in s.description
    assert "21.528 ms" in s.description
    assert "0 torn frames and 0 ms" in s.description
    assert "13 repeat scans" in _phase("low").description
    assert "illustrative" in _phase("low").description
    assert "10.375 ms" in _phase("ceiling").description
    assert "NVIDIA's claim" in _phase("pulsar").description
