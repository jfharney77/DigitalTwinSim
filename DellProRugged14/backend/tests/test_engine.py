"""Full-trace invariants for the Pro Rugged 14 shift engine: assert over the
whole simulate() trace, no HTTP layer. The test names state the claims, and
the claims are recomputed from the trace's own data, not read back from it."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    BAYS,
    HANDOVER_WH,
    INSTALLED_WH_AT_START,
    PACK_WH_FULL,
    lone_pack_hours,
    run_shift,
    select_source,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "seated", "boot", "work", "handover", "pull", "insert", "carry",
    "secondswap", "end",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
BAY_REGION = {"left": "bay-left", "right": "bay-right"}
LATCH = {"left": "latch-left", "right": "latch-right"}
LOADS = {
    r.id for r in ANATOMY.regions
    if r.kind in ("cpu", "memory", "storage", "display", "radio")
}


def _pack(s, bay):
    return getattr(s, f"{bay}_bay_pack")


def _wh(s, bay):
    return getattr(s, f"{bay}_bay_wh")


def _drawn(s, bay):
    return getattr(s, f"{bay}_bay_drawn_wh")


def _need(s):
    return s.system_watts * s.duration_seconds / 3600.0


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


def test_the_machine_never_turns_off():
    """The one idea, recomputed: on every step the energy the load needed was
    supplied in full by packs that were seated, so there was no stretch
    without power. The engine's counter must agree with the recount."""
    interruptions = 0
    for s in simulate():
        supplied = _drawn(s, "left") + _drawn(s, "right")
        if supplied + 1e-3 < _need(s):
            interruptions += 1
        assert s.unserved_wh == 0, s.step
        assert s.power_interruptions == interruptions == 0, s.step


def test_a_seated_pack_is_supplying_on_every_step():
    for s in simulate():
        assert s.batteries_present >= 1, s.step
        assert s.supplying_bay in BAYS, s.step
        assert _pack(s, s.supplying_bay) is not None, s.step
        assert _drawn(s, s.supplying_bay) > 0, s.step


def test_nothing_is_ever_drawn_from_an_open_bay():
    """A bay that is empty during a stretch supplies nothing in it. A pack
    removed at the start of a stretch is gone for the whole stretch."""
    trace = simulate()
    opened = 0
    for s in trace:
        for bay in BAYS:
            if _pack(s, bay) is None:
                opened += 1
                assert _drawn(s, bay) == 0, (s.step, bay)
                assert _wh(s, bay) == 0, (s.step, bay)
                assert s.supplying_bay != bay, (s.step, bay)
    assert opened == 2, "each bay is open for exactly one stretch"


def test_the_per_pack_ledger_closes():
    """For every pack that ever sat in a bay: a full pack, less everything
    drawn from it while seated, is the charge it was last seen holding. And
    the load's energy, step by step, is what the packs supplied."""
    trace = simulate()
    drawn_by_pack: dict[str, float] = {}
    last_seen: dict[str, float] = {}
    load_total = 0.0
    for s in trace:
        for bay in BAYS:
            pack = _pack(s, bay)
            if pack is None:
                continue
            drawn_by_pack[pack] = drawn_by_pack.get(pack, 0.0) + _drawn(s, bay)
            last_seen[pack] = _wh(s, bay)
        assert abs(_drawn(s, "left") + _drawn(s, "right") - _need(s)) < 1e-3, s.step
        load_total += _need(s)
        assert abs(s.delivered_wh_total - load_total) < 5e-3, s.step
    assert set(drawn_by_pack) == {"A", "B", "C", "D"}
    for pack, drawn in drawn_by_pack.items():
        assert abs(PACK_WH_FULL - drawn - last_seen[pack]) < 5e-3, pack
        assert last_seen[pack] >= 0, pack
    assert abs(sum(drawn_by_pack.values()) - load_total) < 5e-3
    assert drawn_by_pack["D"] == 0, "the last spare ends the shift untouched"


def test_the_shift_delivers_more_than_two_packs_hold():
    """Only possible because of the swaps: the load's integral exceeds the
    energy installed when the shift began."""
    trace = simulate()
    load_total = sum(_need(s) for s in trace)
    assert INSTALLED_WH_AT_START == 2 * PACK_WH_FULL
    assert load_total > INSTALLED_WH_AT_START + 5
    assert abs(trace[-1].delivered_wh_total - load_total) < 5e-3
    # Every watt-hour beyond the first two packs came from a seated spare.
    from_spares = sum(
        _drawn(s, bay)
        for s in trace for bay in BAYS
        if _pack(s, bay) in ("C", "D")
    )
    assert from_spares >= load_total - INSTALLED_WH_AT_START


def test_without_spares_the_same_shift_loses_power():
    """The counterfactual: same loads, same durations, nobody swaps. The two
    original packs run dry before the shift ends, the interruption counter
    moves, and the load can never get more than was installed."""
    trace = run_shift(with_spares=False)
    real = simulate()
    assert [(_need(a)) for a in trace] == [(_need(b)) for b in real]
    assert trace[-1].power_interruptions >= 1
    assert trace[-1].unserved_wh > 5
    assert trace[-1].supplying_bay == "none"
    assert trace[-1].delivered_wh_total <= INSTALLED_WH_AT_START + 1e-6
    assert all(s.swaps_completed == 0 and s.batteries_present == 2 for s in trace)
    # Up to the first swap the two runs are the same machine.
    first_pull = next(s.step for s in real if s.phase == "pull")
    for a, b in zip(trace[:first_pull], real[:first_pull]):
        assert a.model_dump() == b.model_dump()


def test_batteries_present_goes_two_one_two_twice():
    present = [s.batteries_present for s in simulate()]
    collapsed = [present[0]] + [b for a, b in zip(present, present[1:]) if b != a]
    assert collapsed == [2, 1, 2, 1, 2]


def test_swaps_count_up_at_each_insert_and_never_fall():
    trace = simulate()
    swaps = [s.swaps_completed for s in trace]
    assert all(b >= a for a, b in zip(swaps, swaps[1:]))
    assert swaps[0] == 0 and swaps[-1] == 2
    for prev, s in zip(trace, trace[1:]):
        gained = s.batteries_present - prev.batteries_present
        assert (s.swaps_completed - prev.swaps_completed) == max(gained, 0), s.step
    # A swap replaces the pack: the letter in the bay changes across it.
    packs_seen = {bay: [] for bay in BAYS}
    for s in trace:
        for bay in BAYS:
            p = _pack(s, bay)
            if p and (not packs_seen[bay] or packs_seen[bay][-1] != p):
                packs_seen[bay].append(p)
    assert packs_seen == {"left": ["A", "C"], "right": ["B", "D"]}


def test_only_a_pack_that_is_not_supplying_is_ever_pulled():
    """Swap discipline: on the stretch before a bay opens, the load has
    already moved, or moves in that same stretch, to the other bay, and the
    pack that stays holds far more than the stretch needs."""
    trace = simulate()
    for prev, s in zip(trace, trace[1:]):
        for bay in BAYS:
            if _pack(prev, bay) is not None and _pack(s, bay) is None:
                other = "right" if bay == "left" else "left"
                assert s.supplying_bay == other, s.step
                assert _wh(prev, bay) <= HANDOVER_WH, "the pulled pack was the low one"
                assert _wh(s, other) > 10 * _need(s), s.step


def test_the_load_moves_before_the_pack_is_empty():
    """The handover step: both packs seated, the source changes from the low
    pack to the full one, and the low pack still held charge (so the bus was
    never fed from an empty pack)."""
    trace = simulate()
    (h,) = [s for s in trace if s.phase == "handover"]
    before = trace[h.step - 1]
    assert before.supplying_bay == "left" and h.supplying_bay == "right"
    assert h.batteries_present == 2
    assert 0 < before.left_bay_wh <= HANDOVER_WH
    assert h.left_bay_drawn_wh == 0 and h.right_bay_drawn_wh > 0


def test_the_selector_rule():
    assert select_source("left", {"left": 30.0, "right": 53.5}) == "left"
    assert select_source("left", {"left": HANDOVER_WH, "right": 53.5}) == "right"
    assert select_source("left", {"left": None, "right": 20.0}) == "right"
    assert select_source("right", {"left": None, "right": 2.0}) == "right"
    assert select_source("right", {"left": None, "right": 0.0}) == "none"
    assert select_source("left", {"left": None, "right": None}) == "none"


def test_the_open_bay_window_is_the_honest_cost():
    """The first live pull holds the unique longest dwell. During it one pack
    is the only source, and how long that pack could carry the load alone is
    its watt-hours divided by the watts: the bright screen and the 5G uplink
    halve it compared with the cab."""
    trace = simulate()
    top = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == top]
    assert len(longest) == 1 and longest[0].phase == "pull"
    pull = longest[0]
    assert pull.batteries_present == 1
    assert pull.system_watts == max(
        s.system_watts for s in trace if s.batteries_present == 1
    )
    cab = next(s for s in trace if s.phase == "secondswap" and s.batteries_present == 1)
    sun_hours = lone_pack_hours(PACK_WH_FULL, pull.system_watts)
    cab_hours = lone_pack_hours(PACK_WH_FULL, cab.system_watts)
    assert sun_hours < cab_hours
    assert abs(cab_hours / sun_hours - pull.system_watts / cab.system_watts) < 1e-9
    assert pull.display_watts + pull.radio_watts > cab.display_watts + cab.radio_watts
    assert pull.display_watts > pull.compute_watts, "at 1,100 nits the panel outdraws the processor"


def test_runtime_shown_is_the_supplying_pack_divided_by_the_draw():
    for s in simulate():
        want = _wh(s, s.supplying_bay) / s.system_watts
        assert abs(s.supplying_hours - want) < 0.01, s.step


def test_system_watts_is_the_sum_of_its_parts():
    for s in simulate():
        assert abs(s.system_watts - (s.compute_watts + s.display_watts + s.radio_watts)) < 1e-9


def test_the_clock_is_the_sum_of_the_durations():
    trace = simulate()
    for a, b in zip(trace, trace[1:]):
        assert b.elapsed_seconds == a.elapsed_seconds + a.duration_seconds
    total = trace[-1].elapsed_seconds + trace[-1].duration_seconds
    assert 10 * 3600 < total < 12 * 3600, "an eleven-hour shift"


def test_the_shift_outlasts_any_single_pack():
    """At the shift's average draw, one pack would not get through it, and
    neither would the original two."""
    trace = simulate()
    total_s = trace[-1].elapsed_seconds + trace[-1].duration_seconds
    average_w = sum(_need(s) for s in trace) / (total_s / 3600)
    assert lone_pack_hours(PACK_WH_FULL, average_w) < total_s / 3600 / 2
    assert lone_pack_hours(INSTALLED_WH_AT_START, average_w) < total_s / 3600


def test_the_supplying_bay_is_the_lit_bay():
    for s in simulate():
        lit = {bay for bay in BAYS if BAY_REGION[bay] in s.active_regions}
        assert lit == {s.supplying_bay}, s.step


def test_the_charger_is_never_used():
    chargers = {r.id for r in ANATOMY.regions if r.kind == "charger"}
    assert chargers
    for s in simulate():
        assert not chargers & set(s.active_regions), s.step


def test_latches_and_selector_light_on_the_swap_steps():
    trace = simulate()
    for prev, s in zip(trace, trace[1:]):
        changed = {bay for bay in BAYS if _pack(prev, bay) != _pack(s, bay)}
        lit = {bay for bay in BAYS if LATCH[bay] in s.active_regions}
        assert lit == changed, s.step
        if changed or prev.supplying_bay != s.supplying_bay:
            assert "selector" in s.active_regions, s.step


def test_the_bus_is_lit_whenever_a_load_is():
    for s in simulate():
        if LOADS & set(s.active_regions):
            assert "bus" in s.active_regions, s.step
    assert all("bus" in s.active_regions for s in simulate()[1:])


def test_radios_follow_the_setting():
    """5G and GNSS light outdoors, Wi-Fi in the cab; the sunlight stretches
    are exactly the ones with the high display and radio draw."""
    for s in simulate()[1:]:
        outdoors = "modem-5g" in s.active_regions
        assert outdoors == ("gnss" in s.active_regions), s.step
        assert outdoors != ("wifi" in s.active_regions), s.step
        if outdoors:
            assert s.display_watts >= 7 and s.radio_watts >= 4, s.step
