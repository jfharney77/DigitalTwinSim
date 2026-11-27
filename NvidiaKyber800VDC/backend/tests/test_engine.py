"""Full-trace invariants for the 800 VDC power-path engine: assert over the
whole simulate() trace and over both ledgers, no HTTP layer."""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY, BUS_VOLTS, CF_BUS_VOLTS
from app.engine import (
    IDLE_BUSBAR_WATTS,
    RATED_BUSBAR_WATTS,
    STAGES_54,
    STAGES_800,
    Stage,
    arithmetic,
    busbar_amps,
    busbar_copper_kg,
    busbar_loss_watts,
    conductor_mm2,
    conversion_stages,
    in_rack_ac_dc_conversions,
    ledger,
    simulate,
)
from app.models import PowerPathState
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "grid", "rectify", "protect", "busway",
    "rack", "stepdown", "load", "steady",
]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
BY_ID = {r.id: r for r in ANATOMY.regions}
LOADS = [0, 1, 999, IDLE_BUSBAR_WATTS, 654_321, RATED_BUSBAR_WATTS]
PATHS = [(STAGES_800, BUS_VOLTS), (STAGES_54, CF_BUS_VOLTS)]


def _first(trace: list[PowerPathState], phase: str) -> int:
    return next(i for i, s in enumerate(trace) if s.phase == phase)


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle, and deterministic.
    The shared definitions live in twinkit.testing."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- the ledger -----------------------------------------------------------


@pytest.mark.parametrize("stages,volts", PATHS)
@pytest.mark.parametrize("watts", LOADS)
def test_every_ledger_row_is_in_equals_out_plus_loss(stages, volts, watts):
    """No tolerance: integer watts, on every row, at every load."""
    for row in ledger(watts, stages, volts):
        assert row.in_watts == row.out_watts + row.loss_watts, row.id
        assert row.loss_watts >= 0 and row.out_watts <= row.in_watts


@pytest.mark.parametrize("stages,volts", PATHS)
@pytest.mark.parametrize("watts", LOADS)
def test_each_rows_output_is_the_next_rows_input(stages, volts, watts):
    """The rows are a chain, not a list of independent sums: this is what
    makes the end-to-end identity more than a restatement of each row."""
    rows = ledger(watts, stages, volts)
    for a, b in zip(rows, rows[1:]):
        assert a.out_watts == b.in_watts, (a.id, b.id)


@pytest.mark.parametrize("stages,volts", PATHS)
@pytest.mark.parametrize("watts", LOADS)
def test_grid_power_equals_delivered_plus_every_loss(stages, volts, watts):
    rows = ledger(watts, stages, volts)
    assert rows[0].in_watts == rows[-1].out_watts + sum(r.loss_watts for r in rows)


@pytest.mark.parametrize("stages,volts", PATHS)
def test_the_megawatt_is_pinned_at_the_rack_busbar_in_both_paths(stages, volts):
    """The same megawatt: both ledgers carry exactly the requested power
    into the stage marked pinned, and that stage is the rack's busbar."""
    rows = ledger(RATED_BUSBAR_WATTS, stages, volts)
    pinned = [s for s in stages if s.pinned]
    assert len(pinned) == 1
    assert pinned[0].kind == "conductor" and pinned[0].zone == "rack"
    row = next(r for r in rows if r.id == pinned[0].id)
    assert row.in_watts == RATED_BUSBAR_WATTS


def test_a_broken_chain_would_be_caught():
    """The other half: drop a stage's loss and the identity fails, so the
    closing sum is checking something."""
    rows = ledger(RATED_BUSBAR_WATTS, STAGES_800, BUS_VOLTS)
    short = sum(r.loss_watts for r in rows[1:])
    assert rows[0].in_watts != rows[-1].out_watts + short


def test_upstream_losses_are_charged_to_the_grid_not_the_load():
    """A worse upstream stage raises grid draw and leaves delivered power
    alone; a worse downstream stage does the opposite."""
    base = ledger(RATED_BUSBAR_WATTS, STAGES_800, BUS_VOLTS)
    worse_up = tuple(
        s._replace(eff_permille=900) if s.id == "mv-rectifier" else s for s in STAGES_800
    )
    worse_down = tuple(
        s._replace(eff_permille=900) if s.id == "dcdc-64" else s for s in STAGES_800
    )
    up = ledger(RATED_BUSBAR_WATTS, worse_up, BUS_VOLTS)
    down = ledger(RATED_BUSBAR_WATTS, worse_down, BUS_VOLTS)
    assert up[0].in_watts > base[0].in_watts and up[-1].out_watts == base[-1].out_watts
    assert down[0].in_watts == base[0].in_watts and down[-1].out_watts < base[-1].out_watts


def test_drawn_ledger_stages_point_at_real_regions():
    for stages in (STAGES_800, STAGES_54):
        for s in stages:
            if s.region_id is not None:
                assert s.region_id in BY_ID, s.id
    # Every 800 V stage is drawn, as a real block on the power path.
    for s in STAGES_800:
        assert s.region_id in ANATOMY.power_path, s.id
        assert BY_ID[s.region_id].zone == s.zone, s.id
    # The counterfactual's two in-rack parts are the two ghosts.
    drawn = {s.region_id for s in STAGES_54 if s.region_id}
    assert drawn == {"ghost-shelf", "ghost-busbar"}
    assert all(BY_ID[r].kind == "ghost" for r in drawn)


# --- the hero counter -----------------------------------------------------


def test_no_ac_to_dc_conversion_happens_inside_the_rack():
    """The one idea. The counter is counted from the stage table, is 0 on
    every step, and agrees with the map: no acdc block in the rack zone."""
    assert in_rack_ac_dc_conversions(STAGES_800) == 0
    for s in simulate():
        assert s.in_rack_ac_dc_conversions == 0, s.step
    assert not [r for r in ANATOMY.regions if r.kind == "acdc" and r.zone == "rack"]
    assert [s.zone for s in STAGES_800 if s.kind == "acdc"] == ["facility"]


def test_the_counterfactual_has_exactly_one_and_the_counter_can_count():
    """The other half: the same function over the 54 V stage table returns
    1 (the in-rack power shelves), and it counts what it is given."""
    assert in_rack_ac_dc_conversions(STAGES_54) == 1
    for s in simulate():
        assert s.cf_in_rack_ac_dc_conversions == 1
    extra = STAGES_800 + (
        Stage("psu", "PSU", "acdc", "rack", "AC", "DC", 970, None),
    )
    assert in_rack_ac_dc_conversions(extra) == 1
    moved = tuple(s._replace(zone="rack") for s in STAGES_800)
    assert in_rack_ac_dc_conversions(moved) == 1


def test_three_conversions_against_five():
    """Counted, not asserted: AC-DC, DC-AC and DC-DC stages only. The
    transformer and the conductors are not conversions."""
    assert conversion_stages(STAGES_800) == 3
    assert conversion_stages(STAGES_54) == 5
    assert [s.kind for s in STAGES_54].count("transform") == 1
    for s in simulate():
        assert (s.conversion_stages, s.cf_conversion_stages) == (3, 5)
    # The UPS is the double conversion: one acdc and one dcac in the facility.
    ups = [s for s in STAGES_54 if s.id.startswith("ups-")]
    assert [s.kind for s in ups] == ["acdc", "dcac"]


# --- amps and copper ------------------------------------------------------


def test_busbar_current_is_power_over_voltage_on_every_step():
    for s in simulate():
        assert s.busbar_amps == round(s.busbar_watts / BUS_VOLTS, 1)
        assert s.cf_busbar_amps == round(s.busbar_watts / CF_BUS_VOLTS, 1)
        if s.busbar_watts:
            assert s.busbar_amps * BUS_VOLTS == pytest.approx(s.busbar_watts, rel=1e-4)


def test_the_same_megawatt_needs_1250_amps_not_18519():
    trace = simulate()
    s = trace[_first(trace, "load")]
    assert s.busbar_watts == RATED_BUSBAR_WATTS == 1_000_000
    assert s.busbar_amps == 1250.0
    assert s.cf_busbar_amps == 18518.5
    assert busbar_amps(RATED_BUSBAR_WATTS, CF_BUS_VOLTS) / busbar_amps(
        RATED_BUSBAR_WATTS, BUS_VOLTS
    ) == pytest.approx(BUS_VOLTS / CF_BUS_VOLTS)


def test_copper_scales_with_current_at_one_current_density():
    """Same current density and length in both architectures, so the only
    variable is the voltage: cross-section and mass scale by 800/54."""
    ratio = BUS_VOLTS / CF_BUS_VOLTS
    assert conductor_mm2(CF_BUS_VOLTS) / conductor_mm2(BUS_VOLTS) == pytest.approx(ratio)
    assert busbar_copper_kg(CF_BUS_VOLTS) / busbar_copper_kg(BUS_VOLTS) == pytest.approx(ratio)
    for s in simulate():
        assert (s.conductor_mm2, s.cf_conductor_mm2) == (416.7, 6172.8)
        assert (s.busbar_copper_kg, s.cf_busbar_copper_kg) == (14.9, 221.2)


def test_busbar_loss_is_i_squared_r_and_falls_with_the_square_of_load():
    full = busbar_loss_watts(RATED_BUSBAR_WATTS, BUS_VOLTS)
    cf_full = busbar_loss_watts(RATED_BUSBAR_WATTS, CF_BUS_VOLTS)
    assert (full, cf_full) == (258, 3822)
    # Equal current density: loss scales with current, so by 800/54.
    assert cf_full / full == pytest.approx(BUS_VOLTS / CF_BUS_VOLTS, rel=0.01)
    half = busbar_loss_watts(RATED_BUSBAR_WATTS // 2, BUS_VOLTS)
    assert half == pytest.approx(full / 4, abs=1)
    assert busbar_loss_watts(0, BUS_VOLTS) == 0


# --- the trace ------------------------------------------------------------


def test_the_trace_states_agree_with_the_ledgers():
    """Each state's totals are the ledger's at that state's busbar power,
    and they close: grid == delivered + loss."""
    for s in simulate():
        rows = ledger(s.busbar_watts, STAGES_800, BUS_VOLTS)
        cf = ledger(s.busbar_watts, STAGES_54, CF_BUS_VOLTS)
        assert s.grid_watts == rows[0].in_watts
        assert s.delivered_watts == rows[-1].out_watts
        assert s.grid_watts == s.delivered_watts + s.loss_watts
        assert s.cf_grid_watts == cf[0].in_watts
        assert s.cf_loss_watts == sum(r.loss_watts for r in cf)


def test_the_counterfactual_draws_more_from_the_grid_for_the_same_busbar_power():
    for s in simulate():
        if s.busbar_watts:
            assert s.cf_grid_watts > s.grid_watts
            assert s.cf_loss_watts > s.loss_watts
        else:
            assert s.grid_watts == s.cf_grid_watts == s.loss_watts == 0


def test_no_load_before_the_bus_is_verified_and_live():
    """Insulation check and precharge come strictly before the first watt,
    and the bus never goes dead again."""
    trace = simulate()
    protect = _first(trace, "protect")
    first_watt = next(i for i, s in enumerate(trace) if s.busbar_watts > 0)
    assert protect < first_watt
    for s in trace:
        assert s.insulation_verified == (s.bus_volts == BUS_VOLTS)
        if s.busbar_watts:
            assert s.insulation_verified
    assert [s.bus_volts for s in trace[:protect]] == [0] * protect
    assert all(s.bus_volts == BUS_VOLTS for s in trace[protect:])


def test_the_protection_check_is_the_unique_longest_stage():
    """The honest cost of high-voltage DC is where the UI dwells."""
    trace = simulate()
    costs = [s.cycle_cost for s in trace]
    assert costs.index(max(costs)) == _first(trace, "protect")
    assert costs.count(max(costs)) == 1


def test_the_path_energises_from_the_grid_inward():
    """Lit regions only ever grow, in power-path order, and a region is
    never lit before the one upstream of it."""
    trace = simulate()
    order = ANATOMY.power_path
    seen: set[str] = set()
    for s in trace:
        lit = set(s.active_regions)
        assert seen <= lit, f"step {s.step} went dark somewhere"
        on_path = [rid for rid in order if rid in lit]
        assert on_path == order[: len(on_path)], f"step {s.step} skips a stage"
        seen = lit
    assert set(trace[-1].active_regions) == set(order) | {"storage"}


def test_ghosts_are_never_lit():
    ghosts = {r.id for r in ANATOMY.regions if r.kind == "ghost"}
    for s in simulate():
        assert not ghosts & set(s.active_regions), s.step


def test_load_ramps_idle_then_rated_and_holds():
    trace = simulate()
    watts = [s.busbar_watts for s in trace]
    assert watts == sorted(watts)
    assert trace[_first(trace, "stepdown")].busbar_watts == IDLE_BUSBAR_WATTS
    assert trace[_first(trace, "load")].busbar_watts == RATED_BUSBAR_WATTS
    assert trace[-1].busbar_watts == RATED_BUSBAR_WATTS
    # The load end lights exactly when power first flows.
    for s in trace:
        assert ("gpu" in s.active_regions) == (s.busbar_watts > 0)


def test_the_prose_quotes_the_numbers_the_engine_computes():
    """The descriptions name exact figures; pin them to the arithmetic."""
    a = arithmetic()
    assert (a.grid_watts, a.cf_grid_watts) == (1_020_331, 1_068_818)
    assert (a.delivered_watts, a.cf_delivered_watts) == (896_768, 893_571)
    assert (a.end_to_end_percent, a.cf_end_to_end_percent) == (87.9, 83.6)
    trace = simulate()
    steady = trace[-1].description
    for token in ("1,020,331", "1,068,818", "87.9%", "83.6%"):
        assert token in steady, token
    idle = trace[_first(trace, "stepdown")]
    assert (idle.busbar_amps, idle.cf_busbar_amps) == (375.0, 5555.6)


def test_the_illustrative_gap_sits_inside_nvidias_claim_and_says_so():
    """NVIDIA claims up to 5% better end-to-end efficiency. The twin's
    illustrative efficiencies land inside that, and the prose says they
    illustrate the claim, not test it."""
    a = arithmetic()
    gap = a.end_to_end_percent - a.cf_end_to_end_percent
    assert 0 < gap <= 5.0
    text = simulate()[-1].description
    assert "illustrat" in text and "NVIDIA's claim" in text


def test_wire_names():
    dumped = simulate()[0].model_dump(by_alias=True)
    for key in (
        "inRackAcDcConversions", "cfInRackAcDcConversions", "busbarAmps",
        "cfBusbarAmps", "conductorMm2", "cfConductorMm2", "busbarCopperKg",
        "cfBusbarCopperKg", "busVolts", "insulationVerified",
    ):
        assert key in dumped, key


def test_status_is_announced_in_the_first_and_last_steps():
    trace = simulate()
    for s in (trace[0], trace[-1]):
        text = s.description.lower()
        assert "announced" in text and "2028" in text, s.step
