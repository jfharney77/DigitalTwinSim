"""Full-trace invariants for the XE9685L power-on engine and its heat
ledger (style of the GPU, XE9680 and XE8812 twins): assert over the whole
simulate() trace, no HTTP layer."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    _LOADS,
    DELL_GPUS_PER_RACK,
    DELL_LIQUID_CAPTURE_PERCENT,
    GPU_FULL_WATTS,
    GPUS,
    coolant_rise_c,
    heat_ledger,
    liquid_cooled_ids,
    rack_arithmetic,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = ["off", "coolant", "standby", "post", "gpuinit", "fuse", "fabric", "load"]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

KIND = {r.id: r.kind for r in ANATOMY.regions}
COLD_PLATE_KINDS = {"gpu", "cpu", "nvswitch"}


def _first(trace, phase):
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


def test_liquid_plus_air_is_the_draw_on_every_step():
    """The ledger identity, with no tolerance: every watt drawn leaves as
    liquid heat or as air heat."""
    for s in simulate():
        assert s.liquid_watts + s.air_watts == s.power_watts, s.step


def test_the_ledger_is_recomputed_from_the_load_table_by_kind():
    """Not a copy: recompute each step from the per-region watts, routing by
    region kind (the engine routes by geometry), and get the same split."""
    trace = simulate()
    assert len(_LOADS) == len(trace)
    for s, load in zip(trace, _LOADS):
        assert set(load) <= set(KIND), f"step {s.step}: load on an unknown region"
        liquid = sum(w for rid, w in load.items() if KIND[rid] in COLD_PLATE_KINDS)
        air = sum(w for rid, w in load.items() if KIND[rid] not in COLD_PLATE_KINDS)
        assert (s.power_watts, s.liquid_watts, s.air_watts) == (liquid + air, liquid, air)


def test_a_load_with_no_cold_plate_lands_in_air():
    """The routing is real: watts on a region outside the loop go to air,
    watts on one inside it go to liquid."""
    plates = liquid_cooled_ids(ANATOMY)
    assert heat_ledger({"memory": 100}, plates) == (100, 0, 100)
    assert heat_ledger({"gpu-g1": 100}, plates) == (100, 100, 0)
    assert heat_ledger({"gpu-g1": 100}, frozenset()) == (100, 0, 100)


def test_air_heat_is_never_zero_while_the_server_is_powered():
    """The counterpoint to the XE8812 twin, where airWatts exists to be 0.
    Here it exists to be above zero on every powered step."""
    for s in simulate():
        if s.power_watts > 0:
            assert s.air_watts > 0, f"step {s.step}: no air heat"
        else:
            assert s.air_watts == 0 and s.liquid_watts == 0


def test_the_liquid_share_at_full_load_is_dells_seventy_percent():
    """Computed from the load table, then compared with Dell's stated
    capture: within one point of 70%, and the highest share in the trace."""
    trace = simulate()
    last = trace[-1]
    assert last.phase == "load"
    share = 100.0 * last.liquid_watts / last.power_watts
    assert abs(share - DELL_LIQUID_CAPTURE_PERCENT) < 1.0
    assert last.liquid_share_percent == round(share, 1)
    assert last.liquid_share_percent == max(s.liquid_share_percent for s in trace)
    for s in trace:
        want = round(100.0 * s.liquid_watts / s.power_watts, 1) if s.power_watts else 0.0
        assert s.liquid_share_percent == want, s.step


def test_full_load_has_every_gpu_at_its_rated_power_and_fits_the_supplies():
    last = simulate()[-1]
    load = _LOADS[-1]
    for g in GPUS:
        assert load[f"gpu-{g}"] == GPU_FULL_WATTS
    dc = last.power_watts - load["psu-bank"]
    assert dc <= 5 * 3000, "full load must fit five 3,000 W supplies (5 + 1)"
    assert dc > 3 * 3000, "three supplies cannot carry it, hence Dell's throttle warning"


def test_only_cold_plated_parts_and_nothing_else_heat_the_liquid():
    plates = liquid_cooled_ids(ANATOMY)
    for load in _LOADS:
        for rid in load:
            assert KIND[rid] != "coolant", "the coolant bands carry heat, they do not make it"
    assert {KIND[rid] for rid in plates} == COLD_PLATE_KINDS


def test_nics_add_only_air_heat_so_the_share_falls_at_fabric():
    trace = simulate()
    f = _first(trace, "fabric")
    assert trace[f].liquid_watts == trace[f - 1].liquid_watts
    assert trace[f].air_watts > trace[f - 1].air_watts
    assert trace[f].liquid_share_percent < trace[f - 1].liquid_share_percent


def test_liquid_flows_before_any_gpu_draws_power():
    """Liquid before silicon, as in the XE9712 and XE9785L twins: the
    coolant phase precedes the first watt, and every step with power has
    flow."""
    trace = simulate()
    first_watt = next(i for i, s in enumerate(trace) if s.power_watts > 0)
    assert _first(trace, "coolant") < first_watt
    for s in trace:
        if s.power_watts > 0:
            assert s.coolant_lpm > 0, f"step {s.step}: power without flow"
        if s.coolant_lpm > 0:
            assert {"coolant-supply", "coolant-return"} <= set(s.active_regions)
    assert trace[_first(trace, "coolant")].power_watts == 0


def test_fans_run_on_every_step_from_post_to_the_end():
    trace = simulate()
    post = _first(trace, "post")
    fans = {r.id for r in ANATOMY.regions if r.kind == "airflow"}
    for i, s in enumerate(trace):
        if i >= post:
            assert s.fan_percent > 0 and fans <= set(s.active_regions), s.step
        else:
            assert s.fan_percent == 0 and not fans & set(s.active_regions), s.step
    duty = [s.fan_percent for s in trace]
    assert duty == sorted(duty) and duty[-1] == max(duty)


def test_coolant_rise_is_q_over_mdot_cp():
    for s in simulate():
        assert s.coolant_rise_c == coolant_rise_c(s.liquid_watts, s.coolant_lpm)
    last = simulate()[-1]
    m_dot = last.coolant_lpm / 60.0 * 1.02
    assert abs(last.coolant_rise_c - last.liquid_watts / (m_dot * 3900.0)) < 0.06
    assert 3 < last.coolant_rise_c < 15


def test_power_is_monotonic_with_the_largest_jump_at_load():
    trace = simulate()
    watts = [s.power_watts for s in trace]
    assert watts[0] == 0
    assert watts == sorted(watts), "power draw regressed during bring-up"
    assert watts[-1] >= 8 * GPU_FULL_WATTS
    jumps = {b.phase: b.power_watts - a.power_watts for a, b in zip(trace, trace[1:])}
    assert max(jumps, key=lambda p: jumps[p]) == "load"


def test_the_host_boots_before_any_gpu():
    trace = simulate()
    assert _first(trace, "post") < _first(trace, "gpuinit")
    gpu_ids = {f"gpu-{g}" for g in GPUS}
    for s in trace[: _first(trace, "gpuinit")]:
        assert not gpu_ids & set(s.active_regions)


def test_gpu_init_is_the_longest_stage():
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    assert trace[_first(trace, "gpuinit")].cycle_cost == max_cost
    assert sum(1 for s in trace if s.cycle_cost == max_cost) == 1


def test_gpus_and_nics_light_in_lockstep():
    for state in simulate():
        active = set(state.active_regions)
        for rid in active:
            base, _, suffix = rid.rpartition("-")
            if suffix in GPUS:
                for g in GPUS:
                    assert f"{base}-{g}" in active, (
                        f"step {state.step}: {rid} lit without {base}-{g}"
                    )


def test_the_fuse_is_atomic_and_stops_at_eight():
    trace = simulate()
    fuse = _first(trace, "fuse")
    for i, s in enumerate(trace):
        assert s.gpus_in_domain == (0 if i < fuse else 8), s.step
    assert "nvswitch" in trace[fuse].active_regions


def test_one_nic_per_gpu_joins_the_fabric_after_the_fuse():
    trace = simulate()
    fabric = _first(trace, "fabric")
    assert _first(trace, "fuse") < fabric
    for i, s in enumerate(trace):
        assert s.nics_up == (0 if i < fabric else 8), s.step
    nics = {f"nic-{g}" for g in GPUS}
    assert nics <= set(trace[fabric].active_regions)


def test_rack_arithmetic_follows_from_dells_ninety_six():
    """Dell gives 96 GPUs per rack; servers, rack units and the rack's heat
    split are multiplication, recomputed here."""
    last = simulate()[-1]
    rack = rack_arithmetic(last)
    assert rack.gpus_per_rack == DELL_GPUS_PER_RACK == 96
    assert rack.servers_per_rack == 96 // 8 == 12
    assert rack.rack_units_of_servers == 12 * 4 == 48
    assert rack.rack_watts == 12 * last.power_watts
    assert rack.rack_liquid_watts == 12 * last.liquid_watts
    assert rack.rack_air_watts == 12 * last.air_watts
    assert rack.rack_liquid_watts + rack.rack_air_watts == rack.rack_watts
    # The air share of one rack is not small: tens of kilowatts.
    assert rack.rack_air_watts > 40_000
    # The same rack units hold fewer air-cooled 6U servers.
    assert rack.air_cooled_servers_in_same_units == 48 // 6 == 8
    assert rack.air_cooled_gpus_in_same_units == 64 < rack.gpus_per_rack


def test_prose_quotes_the_numbers_the_engine_computes():
    """The full-load step's standard text names the ledger's own figures."""
    last = simulate()[-1]
    text = last.description
    assert f"{last.power_watts:,} W" in text
    assert f"{last.liquid_watts:,} W" in text
    assert f"{last.air_watts:,} W" in text
    assert f"{last.liquid_share_percent}%" in text
