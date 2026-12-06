"""Full-trace invariants for the PowerEdge R6715 memory-population engine:
assert over the whole simulate() trace and over evaluate(), no HTTP layer."""

from __future__ import annotations

import hashlib
import itertools
import json

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    CHANNEL_COUNT,
    CHANNEL_SLOTS,
    CHANNELS,
    DENSER_DIMM_GB,
    MAX_CAPACITY_GB,
    ONE_DPC_COUNTS,
    ONE_DPC_MTS,
    ONE_DPC_ORDER,
    RDIMMS,
    SLOTS_TOTAL,
    TRACE_DIMM_GB,
    TWO_DPC_COUNTS,
    TWO_DPC_ORDER,
    bandwidth_gbps,
    channel_dimms,
    contrast,
    contrast_target_gb,
    evaluate,
    kits,
    peak_bandwidth_gbps,
    simulate,
    slot_id,
    slots_for,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = ["empty", "filling", "onedpc", "odd", "doubling", "twodpc", "denser"]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
ALLOWED = (0,) + ONE_DPC_COUNTS + TWO_DPC_COUNTS


def _first(phase: str):
    return next(s for s in simulate() if s.phase == phase)


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, only real regions
    lit, every step at least one cycle, and deterministic."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_the_default_trace_is_pinned():
    """The numbers the course and the smoke routes quote. Prose is left out
    so a wording fix does not move the pin."""
    rows = [
        (s.step, s.phase, s.dimm_gb, s.dimms_installed, s.capacity_gb, s.bus_mts,
         s.bandwidth_gbps, s.channels_populated, s.balanced, s.dell_allowed)
        for s in simulate()
    ]
    digest = hashlib.sha256(json.dumps(rows).encode()).hexdigest()
    assert digest == PINNED, rows


PINNED = "a1f77385ac15b4c763dd7e51b268a76eb04a0340aa7124e257d196aa75294faa"


# --- the spec's invariants ---------------------------------------------------


def test_capacity_never_falls_along_the_trace():
    caps = [s.capacity_gb for s in simulate()]
    assert caps == sorted(caps)
    assert caps[0] == 0 and caps[-1] == SLOTS_TOTAL * TRACE_DIMM_GB


def test_a_channel_with_two_dimms_never_runs_faster_than_4400():
    """On every trace step, and for every module and every allowed count."""
    for s in simulate():
        if s.channels_with_two:
            assert s.bus_mts <= 4400 < ONE_DPC_MTS, s.step
    for gb in RDIMMS:
        for count in TWO_DPC_COUNTS:
            pop = evaluate(slots_for(count), gb)
            assert pop.channels_with_two and pop.bus_mts <= 4400, (gb, count)
        for count in ONE_DPC_COUNTS:
            assert evaluate(slots_for(count), gb).bus_mts == ONE_DPC_MTS


def test_bandwidth_at_24_dimms_is_lower_than_at_12():
    """With every module Dell lists, and by the amount the speeds imply."""
    twelve, full = _first("onedpc"), _first("twodpc")
    assert (twelve.dimms_installed, full.dimms_installed) == (12, 24)
    assert full.capacity_gb == 2 * twelve.capacity_gb
    assert full.bandwidth_gbps < twelve.bandwidth_gbps
    for gb, dimm in RDIMMS.items():
        one = evaluate(slots_for(12), gb)
        two = evaluate(slots_for(24), gb)
        assert two.capacity_gb == 2 * one.capacity_gb
        assert two.bandwidth_gbps < one.bandwidth_gbps
        assert two.bandwidth_gbps / one.bandwidth_gbps == pytest.approx(
            dimm.two_dpc_mts / ONE_DPC_MTS, abs=1e-3
        )


def test_an_unbalanced_population_is_flagged():
    """Some channels with two and some with one is never balanced, and the
    one such step in the trace says so and says Dell does not allow it."""
    odd = _first("odd")
    assert odd.dimms_installed == 13
    assert (odd.channels_with_two, odd.channels_with_one) == (1, 11)
    assert odd.balanced is False and odd.dell_allowed is False
    assert "not" in odd.label and "Dell" in odd.label
    for s in simulate():
        mixed = s.channels_with_one > 0 and s.channels_with_two > 0
        assert s.balanced == (not mixed), s.step
        if s.phase != "odd":
            assert s.balanced and s.dell_allowed, s.step
    # Every way of doubling k channels of a full one-per-channel board.
    for k in range(1, CHANNEL_COUNT):
        extra = tuple(CHANNEL_SLOTS[ch][1] for ch in CHANNELS[:k])
        pop = evaluate(ONE_DPC_ORDER + extra, TRACE_DIMM_GB)
        assert not pop.balanced and not pop.dell_allowed, k


# --- hand calculations and limiting cases ------------------------------------


def test_bandwidth_is_channels_times_speed_times_eight_bytes():
    assert bandwidth_gbps(1, 5200) == 41.6          # 5,200e6 x 8 B = 41.6e9 B/s
    assert bandwidth_gbps(12, 5200) == 499.2
    assert bandwidth_gbps(12, 4000) == 384.0
    assert bandwidth_gbps(12, 4400) == 422.4
    assert bandwidth_gbps(8, 4000) == 256.0
    assert bandwidth_gbps(0, 5200) == 0
    assert peak_bandwidth_gbps() == 499.2
    for s in simulate():
        assert s.bandwidth_gbps == bandwidth_gbps(s.channels_populated, s.bus_mts), s.step
        assert s.bandwidth_percent_of_peak == round(100 * s.bandwidth_gbps / 499.2, 1)


def test_hand_checked_steps():
    by_count = {s.dimms_installed: s for s in simulate() if s.dimm_gb == TRACE_DIMM_GB}
    assert (by_count[12].capacity_gb, by_count[12].bandwidth_gbps) == (768, 499.2)
    assert (by_count[13].capacity_gb, by_count[13].bandwidth_gbps) == (832, 384.0)
    assert (by_count[16].capacity_gb, by_count[16].bandwidth_gbps) == (1024, 256.0)
    assert (by_count[20].capacity_gb, by_count[20].bandwidth_gbps) == (1280, 320.0)
    assert (by_count[24].capacity_gb, by_count[24].bandwidth_gbps) == (1536, 384.0)


def test_an_empty_board_has_no_speed_and_no_bandwidth():
    empty = evaluate((), TRACE_DIMM_GB)
    assert (empty.capacity_gb, empty.bus_mts, empty.bandwidth_gbps) == (0, 0, 0)
    assert empty.balanced and empty.dell_allowed
    assert simulate()[0].active_regions == []


def test_while_no_channel_is_doubled_capacity_and_bandwidth_rise_together():
    filling = [s for s in simulate() if s.phase in ("filling", "onedpc")]
    for s in filling:
        assert s.channels_populated == s.dimms_installed
        assert s.bus_mts == ONE_DPC_MTS
        assert s.bandwidth_gbps == pytest.approx(41.6 * s.dimms_installed)
    assert [s.dimms_installed for s in filling] == list(ONE_DPC_COUNTS)


def test_twelve_dimms_is_the_bandwidth_peak_of_the_whole_trace():
    peak = max(s.bandwidth_gbps for s in simulate())
    assert peak == _first("onedpc").bandwidth_gbps == peak_bandwidth_gbps()
    assert _first("denser").bandwidth_gbps == peak


def test_sixteen_dimms_carries_less_than_eight():
    """Both use eight channels. Twice the capacity, a lower ceiling."""
    eight = evaluate(slots_for(8), TRACE_DIMM_GB)
    sixteen = evaluate(slots_for(16), TRACE_DIMM_GB)
    assert eight.channels_populated == sixteen.channels_populated == 8
    assert sixteen.capacity_gb == 2 * eight.capacity_gb
    assert sixteen.bandwidth_gbps < eight.bandwidth_gbps
    assert sixteen.balanced and sixteen.dell_allowed


def test_the_denser_step_reaches_the_same_capacity_at_full_speed():
    full, denser = _first("twodpc"), _first("denser")
    assert denser.capacity_gb == full.capacity_gb == contrast_target_gb()
    assert (denser.dimm_gb, denser.dimms_installed) == (DENSER_DIMM_GB, 12)
    assert denser.bus_mts == ONE_DPC_MTS > full.bus_mts
    assert RDIMMS[DENSER_DIMM_GB].needs_hpr_fans
    assert "fan" in denser.description


# --- Dell's tables -----------------------------------------------------------


def test_the_channel_table_covers_every_slot_once():
    slots = [s for pair in CHANNEL_SLOTS.values() for s in pair]
    assert sorted(slots) == list(range(1, SLOTS_TOTAL + 1))
    assert list(CHANNEL_SLOTS) == list(CHANNELS) and len(CHANNELS) == 12
    for first, second in CHANNEL_SLOTS.values():
        assert first <= 12 < second == first + 12
    # Spot checks against Dell's table.
    assert CHANNEL_SLOTS["A"] == (1, 13) and CHANNEL_SLOTS["G"] == (2, 14)
    assert CHANNEL_SLOTS["D"] == (9, 21) and CHANNEL_SLOTS["L"] == (12, 24)


def test_only_dells_counts_are_allowed():
    for count in range(SLOTS_TOTAL + 1):
        if count in ALLOWED:
            pop = evaluate(slots_for(count), TRACE_DIMM_GB)
            assert pop.dell_allowed and pop.balanced, count
        else:
            with pytest.raises(ValueError):
                slots_for(count)
    assert 3 not in ALLOWED and 13 not in ALLOWED


def test_the_first_list_puts_every_dimm_on_its_own_channel():
    for count in ONE_DPC_COUNTS:
        assert max(channel_dimms(slots_for(count))) == 1
    assert sorted(TWO_DPC_ORDER) == list(range(1, 25))
    for count in TWO_DPC_COUNTS:
        per = channel_dimms(slots_for(count))
        assert set(per) <= {0, 2} and per.count(2) == count // 2


def test_the_right_slots_but_the_wrong_ones_are_not_allowed():
    """Twelve DIMMs in the wrong slots is an allowed count and not an
    allowed population."""
    wrong = tuple(range(1, 7)) + tuple(range(13, 19))
    pop = evaluate(wrong, TRACE_DIMM_GB)
    assert len(pop.slots) == 12 and pop.balanced and not pop.dell_allowed


def test_bad_input_is_refused():
    with pytest.raises(ValueError):
        evaluate((1, 1), TRACE_DIMM_GB)
    with pytest.raises(ValueError):
        evaluate((25,), TRACE_DIMM_GB)
    with pytest.raises(ValueError):
        evaluate((1,), 48)


def test_the_maximum_is_six_terabytes():
    assert MAX_CAPACITY_GB == 24 * 256 == 6144
    assert evaluate(slots_for(24), 256).capacity_gb == MAX_CAPACITY_GB
    assert evaluate(slots_for(12), 256).capacity_gb == 3072   # the 3 TB of one per channel


def test_the_supported_memory_matrix():
    assert sorted(RDIMMS) == [16, 32, 64, 96, 128, 256]
    assert {gb: d.two_dpc_mts for gb, d in RDIMMS.items()} == {
        16: 4400, 32: 4000, 64: 4000, 96: 4000, 128: 4000, 256: 4000,
    }
    assert {gb: d.rank for gb, d in RDIMMS.items()} == {
        16: "1R", 32: "2R", 64: "2R", 96: "2R", 128: "2R", 256: "8R",
    }
    assert {gb for gb, d in RDIMMS.items() if d.needs_hpr_fans} == {96, 128, 256}


# --- the trace as drawn ------------------------------------------------------


def test_lit_slots_are_the_slots_holding_a_dimm():
    for s in simulate():
        lit = {r for r in s.active_regions if r.startswith("slot-")}
        assert lit == {slot_id(n) for n in s.slots}, s.step
        assert ("cpu" in s.active_regions) == (s.dimms_installed > 0)
        assert s.first_slots_filled + s.second_slots_filled + s.slots_empty == s.slots_total == 24
        assert s.channel_dimms == list(channel_dimms(s.slots))


def test_the_full_board_holds_the_longest_dwell():
    trace = simulate()
    longest = max(trace, key=lambda s: s.cycle_cost)
    assert longest.phase == "twodpc"
    assert [s.cycle_cost for s in trace].count(longest.cycle_cost) == 1


def test_prose_quotes_the_engines_numbers():
    """A description that states a capacity or a ceiling states this step's."""
    for s in simulate():
        if s.dimms_installed == 0:
            continue
        gb = f"{s.capacity_gb:,} GB"
        assert gb in s.description, (s.step, gb)
        ceiling = f"{s.bandwidth_gbps:.1f} GB/s"
        assert ceiling in s.description, (s.step, ceiling)


def test_the_unsourced_speed_is_labelled_as_the_twins():
    odd = _first("odd")
    assert "twin's reading" in odd.description
    assert "publishes no speed" in odd.description
    sixteen = next(s for s in simulate() if s.dimms_installed == 16)
    assert "this twin's" in sixteen.description


# --- the tables beside the trace --------------------------------------------


def test_kits_cover_every_module_and_agree_with_evaluate():
    rows = kits()
    assert [r.dimm_gb for r in rows] == sorted(RDIMMS)
    for r in rows:
        assert r.one_dpc_capacity_gb == 12 * r.dimm_gb
        assert r.two_dpc_capacity_gb == 24 * r.dimm_gb
        assert r.one_dpc_bandwidth_gbps == 499.2
        assert r.two_dpc_bandwidth_gbps == bandwidth_gbps(12, r.two_dpc_mts)
        assert r.bandwidth_loss_percent == (15.4 if r.dimm_gb == 16 else 23.1)


def test_the_contrast_names_both_siblings_and_invents_no_capacity():
    rows = {r.id: r for r in contrast()}
    assert set(rows) == {"r6715-two-per-channel", "r6715-one-per-channel", "r7725", "r9810"}
    target = contrast_target_gb()
    assert target == 1536
    assert rows["r6715-two-per-channel"].capacity_gb == target
    assert rows["r6715-one-per-channel"].capacity_gb == target
    assert rows["r7725"].capacity_gb == target
    assert rows["r7725"].twin_directory == "DellPowerEdgeR7725"
    assert rows["r9810"].twin_directory == "DellPowerEdgeR9810"
    assert rows["r9810"].capacity_gb == 0 and rows["r9810"].basis == "unpublished"
    assert rows["r7725"].basis == "illustrative"
    for r in rows.values():
        assert r.bandwidth_gbps == bandwidth_gbps(r.channels, r.mts)
        assert r.basis in {"sourced", "illustrative", "unpublished"}


def test_the_sibling_figures_match_the_sibling_twins():
    """Copied, not imported (engines are shared by copy). If a sibling's
    constant moves, this says so."""
    import pathlib
    import re

    repo = pathlib.Path(__file__).resolve().parents[3]
    r7725 = (repo / "DellPowerEdgeR7725" / "backend" / "app" / "engine.py").read_text()
    r9810 = (repo / "DellPowerEdgeR9810" / "backend" / "app" / "engine.py").read_text()
    rows = {r.id: r for r in contrast()}
    assert re.search(r"^DIMM_MTS = 6400\b", r7725, re.M) and rows["r7725"].mts == 6400
    assert re.search(r"^SOCKETS = 2\b", r7725, re.M) and rows["r7725"].sockets == 2
    assert re.search(r"^CHANNELS_PER_SOCKET = 12\b", r7725, re.M) and rows["r7725"].channels == 24
    assert re.search(r"^MEMORY_CHANNELS = 16\b", r9810, re.M) and rows["r9810"].channels == 16
    assert re.search(r"^MEMORY_MTS = 12_800\b", r9810, re.M) and rows["r9810"].mts == 12800


def test_every_way_of_filling_keeps_the_identities():
    """A sweep over many populations, allowed or not: capacity is DIMMs x
    size, the ceiling never exceeds the peak, and a doubled channel always
    costs speed."""
    for gb in (16, 64):
        for k in range(0, 13):
            for doubled in itertools.islice(itertools.combinations(range(k), min(k, 2)), 6):
                slots = ONE_DPC_ORDER[:k] + tuple(s + 12 for i, s in enumerate(ONE_DPC_ORDER[:k]) if i in doubled)
                pop = evaluate(slots, gb)
                assert pop.capacity_gb == len(slots) * gb
                assert pop.bandwidth_gbps <= peak_bandwidth_gbps()
                assert pop.channels_populated == k
                if pop.channels_with_two:
                    assert pop.bus_mts == RDIMMS[gb].two_dpc_mts < ONE_DPC_MTS
