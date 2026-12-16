"""Full-trace invariants for the XE7740 budget engine: assert over the whole
``simulate()`` trace and over the pure budget functions, no HTTP layer."""

from __future__ import annotations

import itertools

import pytest

from app.anatomy import ANATOMY_FULL, anatomy_for
from app.engine import (
    ALL_PSUS,
    BASEBOARD_WATTS,
    CPU_ZONE_PSUS,
    DW_CAP_WATTS,
    DW_CARDS,
    FAILED_PSU,
    GPU_FAN_WATTS,
    GPU_ZONE_PSUS,
    GRID_A,
    LINE_HIGH,
    LINE_LOW,
    NIC_WATTS,
    POLICIES,
    POPULATIONS,
    SW_CAP_WATTS,
    SW_CARDS,
    accel_watts,
    budget,
    gpu_zone_load_watts,
    guaranteed_watts,
    psu_rating_watts,
    psus_needed,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "empty", "populate", "poweron", "load", "derate", "psufail",
    "swap", "reload", "rederate", "refail",
]

# The sixteen-card map resolves every region id either population lights.
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY_FULL)


def _by_phase():
    return {s.phase: s for s in simulate()}


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, only real regions
    lit, every step at least one cycle, and deterministic. The trace carries
    no clock: it is a walk through configurations, not through time."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- the spec's three invariants ---------------------------------------------

def test_accelerator_power_never_exceeds_the_population_cap():
    """accel <= 8 x 600 W in the double-wide population and <= 16 x 75 W in
    the single-wide one, on every step."""
    for s in simulate():
        cap = DW_CARDS * DW_CAP_WATTS if s.population == "dw" else SW_CARDS * SW_CAP_WATTS
        assert s.accel_watts <= cap, s.step
        assert s.accel_watts == s.cards * s.card_cap_watts


def test_the_budget_function_refuses_a_card_or_a_count_over_the_limit():
    with pytest.raises(ValueError):
        accel_watts("dw", 8, 601)
    with pytest.raises(ValueError):
        accel_watts("sw", 16, 76)
    with pytest.raises(ValueError):
        accel_watts("dw", 9)
    with pytest.raises(ValueError):
        accel_watts("sw", 17)
    assert accel_watts("dw", 8) == 4800 and accel_watts("sw", 16) == 1200
    assert accel_watts("sw", 16, 72) == 1152


def test_the_supply_rating_follows_dells_voltage_rule_exactly():
    """3200 W on 220.1 to 240 V, 2900 W on 200 to 220 V, nothing outside."""
    for volts in range(200, 221):
        assert psu_rating_watts(volts) == 2900, volts
    for volts in range(221, 241):
        assert psu_rating_watts(volts) == 3200, volts
    assert psu_rating_watts(220.1) == 3200
    assert psu_rating_watts(220.0) == 2900
    for volts in (120, 199.9, 240.1, 277):
        with pytest.raises(ValueError):
            psu_rating_watts(volts)
    for s in simulate():
        assert s.psu_watts == psu_rating_watts(s.line_volts)


def test_headroom_never_rises_when_another_supply_fails():
    """For every policy, population and line voltage, and every set of failed
    supplies: failing one more never increases the GPU zone's headroom."""
    for policy, pop, volts in itertools.product(POLICIES, POPULATIONS, (LINE_HIGH, LINE_LOW)):
        cards = POPULATIONS[pop].cards
        for k in range(len(ALL_PSUS)):
            for failed in itertools.combinations(ALL_PSUS, k):
                before = budget(pop, cards, volts, failed, policy)
                for extra in ALL_PSUS:
                    if extra in failed:
                        continue
                    after = budget(pop, cards, volts, (*failed, extra), policy)
                    assert after.gpu_zone_headroom_watts <= before.gpu_zone_headroom_watts
                    assert after.installed_capacity_watts < before.installed_capacity_watts


# --- the lesson pins ----------------------------------------------------------

def test_the_double_wide_cap_is_four_times_the_single_wide_cap():
    phases = _by_phase()
    assert phases["populate"].accel_watts == 4800
    assert phases["swap"].accel_watts == 1200
    assert phases["populate"].accel_watts == 4 * phases["swap"].accel_watts
    assert phases["swap"].cards == 2 * phases["populate"].cards


def test_the_derating_step_costs_exactly_300_w_per_live_supply():
    """The acceptance check: 230 V to 208 V takes 300 W from each live supply,
    2,400 W from eight, 9.375% of the rating, with no failure. Both times."""
    phases = _by_phase()
    for before, after in (("load", "derate"), ("reload", "rederate")):
        a, b = phases[before], phases[after]
        assert (a.line_volts, b.line_volts) == (230, 208)
        assert a.psus_live == b.psus_live == 8 and not b.failed_regions
        assert a.psu_watts - b.psu_watts == 300 == b.derating_per_psu_watts
        drop = a.installed_capacity_watts - b.installed_capacity_watts
        assert drop == 300 * b.psus_live == 2400 == b.capacity_lost_to_line_watts
        assert 300 / 3200 == pytest.approx(0.09375)
        assert a.gpu_zone_guaranteed_watts - b.gpu_zone_guaranteed_watts == 3 * 300
    assert all(
        s.capacity_lost_to_line_watts == s.psus_live * s.derating_per_psu_watts
        for s in simulate()
    )


def test_headroom_by_hand():
    """An independent hand calculation of every step's GPU-zone headroom:
    three (or two) supplies at 3200 or 2900 W, minus cards plus 3,360 W."""
    by_hand = [
        3 * 3200 - 3360,                 # empty
        3 * 3200 - (8 * 600 + 3360),     # populate
        3 * 3200 - (8 * 600 + 3360),     # poweron
        3 * 3200 - (8 * 600 + 3360),     # load
        3 * 2900 - (8 * 600 + 3360),     # derate
        2 * 2900 - (8 * 600 + 3360),     # psufail
        3 * 3200 - (16 * 75 + 3360),     # swap
        3 * 3200 - (16 * 75 + 3360),     # reload
        3 * 2900 - (16 * 75 + 3360),     # rederate
        2 * 2900 - (16 * 75 + 3360),     # refail
    ]
    assert by_hand == [6240, 1440, 1440, 1440, 540, -2360, 5040, 5040, 4140, 1240]
    assert [s.gpu_zone_headroom_watts for s in simulate()] == by_hand


# --- the ledger ---------------------------------------------------------------

def test_the_ledger_closes_on_every_step():
    for s in simulate():
        assert s.gpu_zone_load_watts == (
            s.accel_watts + s.gpu_fan_watts + s.baseboard_watts + s.nic_watts
        )
        assert s.gpu_zone_headroom_watts == s.gpu_zone_guaranteed_watts - s.gpu_zone_load_watts
        assert s.grid_redundant == (s.gpu_zone_headroom_watts >= 0)
        assert s.installed_capacity_watts == s.psus_live * s.psu_watts
        assert s.gpu_zone_capacity_watts == s.gpu_zone_psus_live * s.psu_watts
        assert s.psus_live == 8 - len(s.failed_regions)
        assert s.slots_covered == s.cards * POPULATIONS[s.population].slots_per_card
        assert s.slots_covered in (0, 16)


def test_the_other_components_are_dells_three_figures():
    assert (GPU_FAN_WATTS, BASEBOARD_WATTS, NIC_WATTS) == (2160, 200, 1000)
    assert gpu_zone_load_watts(0) == 3360
    for s in simulate():
        assert (s.gpu_fan_watts, s.baseboard_watts, s.nic_watts) == (2160, 200, 1000)


def test_the_cpu_zone_counts_only_the_published_term():
    """Two processors at Dell's 350 W, and one supply guaranteed (1+1). No
    CPU-zone total or headroom exists on the state, because Dell publishes no
    figure for the DIMMs, drives, mid-tray fans or boards."""
    for s in simulate():
        assert s.cpu_watts == 700
        assert s.cpu_zone_guaranteed_watts == s.psu_watts
    fields = set(type(simulate()[0]).model_fields)
    assert not {f for f in fields if f.startswith("cpu_zone") and "headroom" in f}
    assert "memory_watts" not in fields and "storage_watts" not in fields


def test_guaranteed_power_per_policy():
    assert guaranteed_watts("not-redundant", 3, 3, 3200) == 19200
    assert guaranteed_watts("psu-redundant", 3, 3, 3200) == 16000
    assert guaranteed_watts("ab-grid", 3, 3, 3200) == 9600
    assert guaranteed_watts("ab-grid", 2, 3, 2900) == 5800
    assert guaranteed_watts("ab-grid", 0, 3, 3200) == 0
    assert guaranteed_watts("psu-redundant", 0, 0, 3200) == 0
    with pytest.raises(ValueError):
        guaranteed_watts("n+2", 3, 3, 3200)
    assert psus_needed(8160, 3200) == 3 and psus_needed(8160, 2900) == 3
    assert psus_needed(4560, 2900) == 2 and psus_needed(9600, 3200) == 3


def test_bad_failed_supplies_are_refused():
    with pytest.raises(ValueError):
        budget("dw", 8, 230, ("psu-9",))
    with pytest.raises(ValueError):
        budget("dw", 8, 230, ("psu-3", "psu-3"))


# --- the story ----------------------------------------------------------------

def test_both_populations_meet_the_same_three_events():
    """The second half repeats the first: same voltages, same failed supply."""
    phases = _by_phase()
    pairs = [("load", "reload"), ("derate", "rederate"), ("psufail", "refail")]
    for first, second in pairs:
        a, b = phases[first], phases[second]
        assert (a.population, b.population) == ("dw", "sw")
        assert a.line_volts == b.line_volts
        assert a.failed_regions == b.failed_regions
        assert a.psu_watts == b.psu_watts and a.psus_live == b.psus_live
        assert a.gpu_zone_guaranteed_watts == b.gpu_zone_guaranteed_watts
        assert a.gpu_fan_watts == b.gpu_fan_watts


def test_the_same_failure_ends_grid_redundancy_for_one_population_only():
    """The twin's one idea, as numbers: at 208 V with PSU 3 failed, eight
    600 W cards leave the zone 2,360 W short of what the smaller grid offers
    and sixteen 75 W cards leave 1,240 W to spare."""
    phases = _by_phase()
    wide, thin = phases["psufail"], phases["refail"]
    assert wide.failed_regions == thin.failed_regions == [FAILED_PSU]
    assert not wide.grid_redundant and wide.gpu_zone_headroom_watts == -2360
    assert thin.grid_redundant and thin.gpu_zone_headroom_watts == 1240
    # The load is still carried in both: five supplies exceed either budget.
    assert wide.gpu_zone_capacity_watts == thin.gpu_zone_capacity_watts == 14500
    assert wide.gpu_zone_capacity_watts > wide.gpu_zone_load_watts
    assert (wide.gpu_zone_psus_needed, thin.gpu_zone_psus_needed) == (3, 2)
    # Every other step of the walk is grid redundant.
    assert [s.phase for s in simulate() if not s.grid_redundant] == ["psufail"]


def test_the_inlet_limit_follows_what_is_fitted():
    phases = _by_phase()
    assert phases["empty"].max_inlet_c == 35
    assert all(phases[p].max_inlet_c == 30 for p in ("populate", "load", "derate", "psufail"))
    assert all(phases[p].max_inlet_c == 35 for p in ("swap", "reload", "rederate", "refail"))


def test_the_server_is_dark_while_cards_are_fitted():
    phases = _by_phase()
    assert [s.phase for s in simulate() if not s.powered] == ["empty", "populate", "swap"]
    assert phases["swap"].failed_regions == [], "the failed supply is replaced at the swap"
    assert phases["swap"].line_volts == LINE_HIGH


def test_the_swap_is_the_longest_step():
    trace = simulate()
    longest = max(s.cycle_cost for s in trace)
    assert [s.phase for s in trace if s.cycle_cost == longest] == ["swap"]


def test_each_step_lights_only_regions_of_its_own_population():
    """A step's regions resolve on the map of the population it names: a
    double-wide step never lights an even-numbered slot."""
    for s in simulate():
        ids = {r.id for r in anatomy_for(s.population).regions}
        assert set(s.active_regions) <= ids, s.step
        slots = [r for r in s.active_regions if r.startswith("slot-")]
        if slots:
            assert len(slots) == s.cards, s.step
        assert not set(s.failed_regions) & set(s.active_regions)
        assert set(s.failed_regions) <= set(GPU_ZONE_PSUS)


def test_supplies_are_zoned_two_and_six():
    assert CPU_ZONE_PSUS == ("psu-1", "psu-2")
    assert len(GPU_ZONE_PSUS) == 6 and len(ALL_PSUS) == 8
    full = budget("dw", 8, 230)
    assert full.gpu_zone_psus_live == 6 and full.psus_live == 8


def test_each_grids_watts_and_the_smaller_one_is_the_guarantee():
    """DCI-241: the grid-loss bars. PSU 3 is on grid A, so grid A shrinks."""
    for s in simulate():
        a, b = s.gpu_zone_grid_a_watts, s.gpu_zone_grid_b_watts
        assert min(a, b) == s.gpu_zone_guaranteed_watts, s.step
        assert a + b == s.gpu_zone_capacity_watts, s.step
        assert (a != b) == (s.phase in {"psufail", "refail"}), s.step
    for phase in ("psufail", "refail"):
        s = _by_phase()[phase]
        assert (s.gpu_zone_grid_a_watts, s.gpu_zone_grid_b_watts) == (5800, 8700)


def test_the_map_names_the_engines_grid_for_every_supply():
    for population in ("dw", "sw"):
        grids = {r.id: r.grid for r in anatomy_for(population).regions if r.grid}
        assert grids == {p: "A" if p in GRID_A else "B" for p in ALL_PSUS}


# --- against Dell's own matrix -------------------------------------------------

# Dell's "PSU-GPU Configuration Matrix" (read 2026-12-05), reduced to the four
# layouts that differ by arithmetic: GPU-zone supplies as (grid A, grid B) and
# the policy. The other two columns (3+1 and A/B 4+0) are "Not Supported" or
# "SKU not supported" for every row, which is a product decision, not a sum.
LAYOUTS = {
    "not-redundant 4+0": ("not-redundant", 3, 0),
    "not-redundant 8+0": ("not-redundant", 3, 3),
    "psu-redundant 7+1": ("psu-redundant", 3, 3),
    "ab-grid 4+4": ("ab-grid", 3, 3),
}
ROWS = [  # (cards, nameplate watts per card)
    (8, 600), (8, 400), (8, 350), (16, 72),
    (4, 600), (4, 400), (4, 350), (8, 72),
    (2, 600), (6, 600),
]
# Rows Dell marks Not Supported; everything else in these columns is Supported.
DELL_NOT_SUPPORTED = {
    3200: set(),
    2400: {
        ("not-redundant 4+0", 8, 600),
        ("ab-grid 4+4", 8, 600),
        ("ab-grid 4+4", 6, 600),
    },
}
#: Where the twin's nameplate sum disagrees with Dell: six 600 W cards on
#: 2400 W supplies under A/B Grid budget 6,960 W against 7,200 W, and Dell
#: still marks them Not Supported. Dell's rule is stricter than the sum.
KNOWN_DISAGREEMENT = {(2400, "ab-grid 4+4", 6, 600)}


def test_the_nameplate_sum_agrees_with_dells_support_matrix():
    disagreements = set()
    for psu_watts, not_supported in DELL_NOT_SUPPORTED.items():
        for name, (policy, a, b) in LAYOUTS.items():
            for cards, watts in ROWS:
                load = gpu_zone_load_watts(cards * watts)
                twin_says = guaranteed_watts(policy, a, b, psu_watts) >= load
                dell_says = (name, cards, watts) not in not_supported
                if twin_says != dell_says:
                    disagreements.add((psu_watts, name, cards, watts))
    assert disagreements == KNOWN_DISAGREEMENT
