"""Full-trace invariants for the PERC H975i write engine: assert over the
whole simulate() trace, no HTTP layer. The test names state the claims.

The trace is the output of a small state machine (``engine._run``), not
authored numbers, so the claims below can fail. The clearest proof is the
counterfactual: the same script run with no stored energy and the
controller's rule switched off loses acknowledged writes, and with a pack one
joule short of the save it loses them too.
"""

from __future__ import annotations

import pytest

import app.engine as engine
from app.anatomy import ANATOMY
from app.engine import (
    ACK_US_WRITE_BACK,
    ACK_US_WRITE_THROUGH,
    ARM_MARGIN,
    BURST_WRITES,
    CACHE_GB,
    DARK_MS,
    FLASH_GB,
    FLUSHED_BEFORE_CUT,
    IN_FLIGHT_AT_CUT,
    PACK_AGED_FRACTION,
    PACK_NEW_J,
    SAVE_WATTS,
    WARMUP_WRITES,
    WRITE_KIB,
    _run,
    arm_threshold_joules,
    energy_budget,
    policy_outcomes,
    save_joules,
    save_seconds,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "charge", "armed", "write", "ack", "parity", "cut", "save", "dark",
    "restore", "flush", "consistent",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
ZONE = {r.id: r.zone for r in ANATOMY.regions}
KIND = {r.id: r.kind for r in ANATOMY.regions}
DRIVES = {r.id for r in ANATOMY.regions if r.kind == "drive"}


def _phase(trace, name):
    return [s for s in trace if s.phase == name]


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    assert_engine_is_pure(engine, also_ban=("random",))


# --- the one idea ---------------------------------------------------------


def test_no_acknowledged_write_is_ever_lost():
    """The hero counter, on every step."""
    for s in simulate():
        assert s.acknowledged_writes_lost == 0, s.step


def test_the_ledger_closes_on_every_step():
    """Every acknowledged write is in exactly one place: on the drives, in
    cache, in flash, or lost. Whole writes, no tolerance. The run with no
    stored energy closes too, with a non-zero last term."""
    for capacity, honour in ((PACK_NEW_J, True), (0.0, True), (0.0, False)):
        for s in _run(capacity, honour):
            assert s.writes_acknowledged == (
                s.writes_on_drives + s.writes_in_cache + s.writes_in_flash
                + s.acknowledged_writes_lost
            ), (capacity, honour, s.step)


def test_the_counter_can_fail_forced_write_back_with_no_energy_loses_writes():
    """The same script with an empty pack and the controller's rule switched
    off: everything still in cache at the cut is gone."""
    trace = _run(0.0, honour_pack=False)
    cut = next(s for s in trace if not s.server_power)
    exposed = trace[cut.step - 1].writes_in_cache
    assert exposed == WARMUP_WRITES + BURST_WRITES - FLUSHED_BEFORE_CUT - WARMUP_WRITES
    assert trace[-1].acknowledged_writes_lost == exposed > 0
    assert trace[-1].writes_on_drives == trace[-1].writes_acknowledged - exposed


def test_a_pack_one_joule_short_of_the_save_loses_everything_in_cache():
    """A partial image restores nothing. With the rule switched off and a
    pack just under the save's energy, the save runs out and the cache is
    lost; with exactly enough, nothing is."""
    short = _run(save_joules() - 1.0, honour_pack=False)
    assert short[-1].acknowledged_writes_lost == BURST_WRITES - FLUSHED_BEFORE_CUT
    assert max(s.save_percent for s in short) < 100
    assert all(s.writes_in_flash == 0 for s in short)
    enough = _run(save_joules(), honour_pack=False)
    assert enough[-1].acknowledged_writes_lost == 0


def test_the_controllers_own_rule_protects_a_pack_that_is_too_small():
    """Honouring the rule, a pack below the threshold never arms write-back,
    so nothing is ever exposed and nothing is lost."""
    for capacity in (0.0, save_joules() - 1.0, arm_threshold_joules() - 1.0):
        trace = _run(capacity, honour_pack=True)
        assert all(s.cache_policy != "write-back" for s in trace), capacity
        assert all(s.writes_in_cache == 0 and s.writes_in_flash == 0 for s in trace)
        assert trace[-1].acknowledged_writes_lost == 0


def test_the_host_never_sees_an_acknowledgement_taken_back():
    acked = [s.writes_acknowledged for s in simulate()]
    assert all(b >= a for a, b in zip(acked, acked[1:]))
    assert acked[-1] == WARMUP_WRITES + BURST_WRITES
    last = simulate()[-1]
    assert last.writes_on_drives == last.writes_acknowledged
    assert last.writes_in_cache == last.writes_in_flash == 0


# --- no early acknowledgement without the energy -----------------------------


def test_write_back_is_on_exactly_when_the_pack_is_armed():
    """With the server powered, the policy is write-back if and only if the
    pack holds the threshold; with it off, the controller takes no writes."""
    for s in simulate():
        assert s.pack_armed == (s.pack_joules >= arm_threshold_joules()), s.step
        if s.server_power:
            assert (s.cache_policy == "write-back") == s.pack_armed, s.step
        else:
            assert s.cache_policy == "off", s.step


def test_no_write_is_acknowledged_from_cache_unless_the_pack_covers_a_save():
    """Wherever acknowledged writes appear in cache, the pack holds at least
    a full save's energy with margin."""
    trace = simulate()
    for prev, s in zip(trace, trace[1:]):
        if s.writes_in_cache > prev.writes_in_cache:
            assert s.pack_joules >= arm_threshold_joules() > save_joules(), s.step
            assert s.cache_policy == "write-back", s.step
            assert s.ack_latency_us == ACK_US_WRITE_BACK, s.step
    assert any(s.writes_in_cache > 0 for s in trace)


def test_below_threshold_the_write_goes_to_the_drives_first_and_costs_more():
    """The honest cost: the first batch is acknowledged in write-through,
    lands on the drives in the same step, and takes longer."""
    trace = simulate()
    first = next(s for s in trace if s.writes_acknowledged > 0)
    assert first.phase == "charge" and first.cache_policy == "write-through"
    assert not first.pack_armed
    assert first.writes_on_drives == first.writes_acknowledged == WARMUP_WRITES
    assert first.writes_in_cache == 0 and first.exposed_mb == 0
    assert first.ack_latency_us == ACK_US_WRITE_THROUGH > ACK_US_WRITE_BACK
    burst = next(s for s in trace if s.phase == "ack")
    assert burst.ack_latency_us == ACK_US_WRITE_BACK
    assert burst.writes_on_drives == WARMUP_WRITES  # the burst reached no drive


def test_an_arriving_write_is_pending_until_it_is_acknowledged():
    trace = simulate()
    (arrive,) = _phase(trace, "write")
    assert arrive.writes_pending == BURST_WRITES
    assert arrive.writes_acknowledged == trace[arrive.step - 1].writes_acknowledged
    (ack,) = _phase(trace, "ack")
    assert ack.writes_pending == 0 and ack.writes_in_cache == BURST_WRITES


def test_latency_is_reported_only_where_something_is_acknowledged():
    trace = simulate()
    for prev, s in zip([None, *trace], trace):
        grew = s.writes_acknowledged > (prev.writes_acknowledged if prev else 0)
        assert (s.ack_latency_us is not None) == grew, s.step


# --- the cut and the save ----------------------------------------------------


def test_unacknowledged_writes_are_dropped_not_lost():
    """Writes in flight at the cut were never promised. They are counted
    apart and never enter the acknowledged ledger."""
    trace = simulate()
    (cut,) = _phase(trace, "cut")
    before = trace[cut.step - 1]
    assert cut.unacked_writes_dropped == IN_FLIGHT_AT_CUT
    assert cut.writes_acknowledged == before.writes_acknowledged
    assert cut.writes_pending == 0 and cut.acknowledged_writes_lost == 0
    assert all(s.unacked_writes_dropped == IN_FLIGHT_AT_CUT for s in trace[cut.step:])


def test_the_cut_comes_mid_flush():
    trace = simulate()
    (cut,) = _phase(trace, "cut")
    assert 0 < cut.writes_in_cache < BURST_WRITES
    assert cut.writes_in_cache == BURST_WRITES - FLUSHED_BEFORE_CUT
    assert cut.writes_on_drives == WARMUP_WRITES + FLUSHED_BEFORE_CUT


def test_the_save_runs_only_on_stored_energy_with_the_host_dark():
    """During the cut and the save: no server power, the pack is the only
    source, and every lit block is inside the controller."""
    trace = simulate()
    on_pack = [s for s in trace if s.controller_source == "pack"]
    assert [s.phase for s in on_pack] == ["cut", "save", "save"]
    for s in on_pack:
        assert not s.server_power
        assert all(ZONE[r] == "controller" for r in s.active_regions), s.step
        assert "energy-pack" in s.active_regions and "roc" in s.active_regions
    for s in _phase(trace, "save"):
        assert set(s.active_regions) == {"roc", "cache", "flash", "energy-pack"}


def test_the_pack_only_ever_loses_energy_while_it_is_the_source():
    trace = simulate()
    for prev, s in zip(trace, trace[1:]):
        if s.phase == "save":
            assert s.pack_joules < prev.pack_joules, s.step
        if s.server_power and prev.server_power:
            assert s.pack_joules >= prev.pack_joules, s.step


def test_the_save_costs_what_the_arithmetic_says_and_the_pack_had_more():
    """Energy needed < energy held, computed from the trace."""
    trace = simulate()
    (cut,) = _phase(trace, "cut")
    done = _phase(trace, "save")[-1]
    spent = cut.pack_joules - done.pack_joules
    assert spent == pytest.approx(save_joules())
    assert spent < cut.pack_joules
    assert done.pack_joules > 0 and done.save_percent == 100
    seconds = (done.elapsed_ms - cut.elapsed_ms) / 1000
    assert seconds == pytest.approx(save_seconds(), abs=0.01)


def test_only_a_complete_image_counts():
    """Half-way through the save the writes are still counted in cache; they
    move to flash, all at once, when the image is whole."""
    half, full = _phase(simulate(), "save")
    assert half.save_percent == 50 and half.writes_in_flash == 0
    assert half.writes_in_cache == BURST_WRITES - FLUSHED_BEFORE_CUT
    assert full.save_percent == 100 and full.writes_in_cache == 0
    assert full.writes_in_flash == half.writes_in_cache


def test_the_energy_budget_holds_new_and_aged():
    b = energy_budget()
    assert b.save_seconds == pytest.approx(CACHE_GB * 1024 / b.flash_write_mb_per_s)
    assert b.save_joules == pytest.approx(SAVE_WATTS * b.save_seconds)
    assert b.pack_aged_joules == pytest.approx(PACK_NEW_J * PACK_AGED_FRACTION)
    assert b.arm_threshold_joules == pytest.approx(ARM_MARGIN * b.save_joules)
    assert b.save_joules < b.arm_threshold_joules <= b.pack_aged_joules < b.pack_new_joules
    assert b.margin_new > b.margin_aged > 1
    assert "illustrative" in b.basis and "publishes no" in b.basis


def test_an_aged_pack_still_arms_and_still_loses_nothing():
    trace = _run(PACK_NEW_J * PACK_AGED_FRACTION, honour_pack=True)
    assert any(s.cache_policy == "write-back" for s in trace)
    assert all(s.acknowledged_writes_lost == 0 for s in trace)
    assert trace[-1].writes_on_drives == trace[-1].writes_acknowledged


def test_what_is_exposed_fits_in_the_cache_and_the_flash_holds_the_cache():
    assert FLASH_GB >= CACHE_GB
    for s in simulate():
        assert s.exposed_mb == (s.writes_in_cache + s.writes_in_flash) * WRITE_KIB / 1024
        assert s.exposed_mb <= CACHE_GB * 1024, s.step


# --- dark, restore, flush ----------------------------------------------------


def test_retention_needs_no_energy():
    """Three days dark: nothing powered, nothing lit, the pack at zero, and
    the flash still holding every write it was given."""
    trace = simulate()
    (dark,) = _phase(trace, "dark")
    before = trace[dark.step - 1]
    assert dark.controller_source == "none" and not dark.server_power
    assert dark.active_regions == []
    assert dark.pack_joules == 0 and before.pack_joules > 0
    assert dark.writes_in_flash == before.writes_in_flash > 0
    assert dark.elapsed_ms - before.elapsed_ms == DARK_MS


def test_nothing_reaches_a_drive_without_server_power():
    trace = simulate()
    for prev, s in zip(trace, trace[1:]):
        if not s.server_power:
            assert s.writes_on_drives == prev.writes_on_drives, s.step
            assert not DRIVES & set(s.active_regions), s.step


def test_the_flash_image_is_kept_until_the_drives_have_the_data():
    """Restore reads the image back and leaves the ledger alone; the writes
    leave the flash column only by arriving on the drives."""
    trace = simulate()
    (restore,) = _phase(trace, "restore")
    (flush,) = _phase(trace, "flush")
    before = trace[restore.step - 1]
    assert restore.writes_in_flash == before.writes_in_flash
    assert restore.writes_in_cache == 0
    assert flush.writes_in_flash == 0
    assert flush.writes_on_drives - restore.writes_on_drives == restore.writes_in_flash


def test_after_the_outage_the_controller_is_careful_again_until_recharged():
    """The pack is empty when power returns, so the same rule as at first
    power-on applies: write-through until it is back above threshold."""
    trace = simulate()
    for s in _phase(trace, "restore") + _phase(trace, "flush"):
        assert s.cache_policy == "write-through" and not s.pack_armed, s.step
    last = trace[-1]
    assert last.phase == "consistent" and last.cache_policy == "write-back"
    assert last.pack_joules == PACK_NEW_J


# --- the contrast table ------------------------------------------------------


def test_same_cut_three_policies():
    rows = {r.case: r for r in policy_outcomes()}
    assert list(rows) == [
        "write-back-protected", "write-through", "write-back-unprotected",
    ]
    wb, wt, forced = rows.values()
    assert wb.acknowledged_writes_lost == 0 and wt.acknowledged_writes_lost == 0
    assert forced.acknowledged_writes_lost == forced.exposed_at_cut == wb.exposed_at_cut > 0
    assert wt.exposed_at_cut == 0
    assert wt.ack_latency_us > wb.ack_latency_us == forced.ack_latency_us
    assert wb.pack_joules_at_cut >= arm_threshold_joules()
    assert wt.pack_joules_at_cut == forced.pack_joules_at_cut == 0
    assert len({r.writes_acknowledged for r in rows.values()}) == 1


def test_the_protected_row_is_the_trace():
    trace = simulate()
    row = policy_outcomes()[0]
    assert row.acknowledged_writes_lost == trace[-1].acknowledged_writes_lost
    assert row.writes_acknowledged == trace[-1].writes_acknowledged
    assert "Dell" in policy_outcomes()[2].basis


# --- regions follow the numbers ----------------------------------------------


def test_lit_regions_follow_the_counters():
    for s in simulate():
        lit = set(s.active_regions)
        assert ("server-power" in lit) == s.server_power, s.step
        if not s.server_power:
            assert not any(ZONE[r] != "controller" for r in lit), s.step
        assert ("flash" in lit) == (s.phase in ("save", "restore", "flush")), s.step
        assert ("roc" in lit) == (s.controller_source != "none"), s.step
        if s.writes_in_cache > 0 or s.writes_pending > 0:
            assert "cache" in lit, s.step
        if s.ack_latency_us is not None:
            assert {"host", "host-link"} <= lit, s.step


def test_the_drives_are_lit_exactly_when_writes_reach_them():
    trace = simulate()
    for prev, s in zip([None, *trace], trace):
        grew = s.writes_on_drives > (prev.writes_on_drives if prev else 0)
        if grew:
            assert DRIVES | {"backplane"} <= set(s.active_regions), s.step
    assert all(
        (DRIVES <= set(s.active_regions)) or not (DRIVES & set(s.active_regions))
        for s in trace
    )


def test_idrac_watches_the_pack_and_goes_dark_with_the_server():
    trace = simulate()
    assert "idrac" in trace[0].active_regions and "idrac" in trace[-1].active_regions
    for s in trace:
        if "idrac" in s.active_regions:
            assert s.server_power, s.step


# --- the longest stage -------------------------------------------------------


def test_charging_the_pack_is_the_unique_longest_stage():
    """The honest cost of the promise is the wait before it can be made: the
    pack charging, in write-through, holds the unique longest dwell, and the
    save and the replay cost strictly less."""
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == max_cost]
    assert len(longest) == 1
    (s,) = longest
    assert s.phase == "charge" and s.cache_policy == "write-through"
    assert 0 < s.pack_joules < arm_threshold_joules()
    assert trace[s.step + 1].pack_armed
    for other in trace:
        if other.phase in ("save", "flush", "restore"):
            assert other.cycle_cost < max_cost


def test_the_pack_charges_in_minutes():
    """Dell: a supercapacitor typically recharges within a few minutes. The
    twin's illustrative charge rate has to agree."""
    trace = simulate()
    armed = next(s for s in trace if s.pack_armed)
    assert 60_000 < armed.elapsed_ms < 10 * 60_000
