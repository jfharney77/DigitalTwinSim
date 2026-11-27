"""Full-trace invariants for the M9825 rack bring-up engine (style of the
GPU, XE8812 and IR7000 twins): assert over the whole simulate() trace, no
HTTP layer."""

from __future__ import annotations

from app.anatomy import ANATOMY, CORES_PER_NODE, CORES_PER_RACK, ENCLOSURES, NODES_PER_RACK
from app.engine import (
    DESIGN_FLOW_LPM,
    MAX_COOLANT_RISE_C,
    NODE_FULL_CPU_WATTS,
    NODE_FULL_WATTS,
    SHELF_WATTS,
    SHELVES_INSTALLED,
    coolant_capacity_watts,
    coolant_rise_c,
    cores_supported,
    heat_ledger,
    simulate,
    usable_shelf_watts,
)
from app.models import PowerOnResponse, PowerOnState
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "fill", "verify", "power", "wave",
    "post", "boot", "fabric", "load", "steady",
]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)


def _first(trace: list[PowerOnState], phase: str) -> int:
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


# --- the heat ledger -------------------------------------------------------


def test_the_heat_ledger_closes_exactly_on_every_step():
    """liquid + air == IT, with no tolerance, from dry and dark to steady."""
    for s in simulate():
        assert s.liquid_watts + s.air_watts == s.it_watts, (
            f"step {s.step} ({s.phase}): {s.liquid_watts} + {s.air_watts} != {s.it_watts}"
        )


def test_the_ledger_routes_heat_by_placement():
    """The ledger is not one number copied into two: heat is routed by
    component. Processor watts go to liquid, everything else to air, and a
    component the model has never heard of lands in air too, because it has
    no cold plate."""
    it, liquid, air = heat_ledger({"cpu": 1100, "memory": 260, "io": 110}, 72, 72)
    assert liquid == 1100 * 72
    assert air == (260 + 110 + 30) * 72
    assert it == liquid + air == NODE_FULL_WATTS * 72
    it, liquid, air = heat_ledger({"cpu": 100, "mystery": 50}, 1, 0)
    assert (it, liquid, air) == (150, 100, 50)


def test_the_liquid_is_cpu_heat_and_most_of_the_heat_is_cpu_heat():
    """Density without GPUs: at full load the cold plates carry the
    processors' watts and nothing else, and that is the larger share of the
    rack's heat (at least 70%)."""
    load = simulate()[-1]
    assert load.liquid_watts == NODE_FULL_CPU_WATTS * NODES_PER_RACK
    assert load.liquid_watts / load.it_watts >= 0.70
    assert load.air_watts > 0, "this twin models a hybrid sled; air is not zero"


def test_no_heat_reaches_the_plates_before_a_socket_is_powered():
    for s in simulate():
        assert (s.liquid_watts > 0) == (s.sockets_powered > 0), f"step {s.step}"


def test_the_coolant_rise_carries_the_cpu_heat_inside_its_limit():
    """Q = m_dot * cp * dT on the cold-plate heat: the rise tracks the liquid
    column, never exceeds the allowed maximum, and is a plausible ~10 deg C
    at full load."""
    trace = simulate()
    for s in trace:
        assert s.coolant_rise_c == coolant_rise_c(s.liquid_watts, s.flow_lpm)
        assert s.coolant_rise_c <= MAX_COOLANT_RISE_C, f"step {s.step}"
        assert s.liquid_watts <= coolant_capacity_watts(s.flow_lpm), f"step {s.step}"
    assert 9.0 <= trace[-1].coolant_rise_c <= 11.5


# --- the watt budget -------------------------------------------------------


def test_the_load_never_exceeds_the_shelves_n_plus_one_capacity():
    """The rack never draws what its shelves cannot deliver with one held in
    reserve, and headroom is exactly capacity minus load."""
    for s in simulate():
        assert s.it_watts <= s.shelf_capacity_watts, f"step {s.step}"
        assert s.shelf_headroom_watts == s.shelf_capacity_watts - s.it_watts


def test_no_watt_before_the_shelves_and_none_before_flow():
    """Both budgets are established before anything is spent: coolant flows
    on a step where the load is zero, the shelves energize in the power
    phase, and no step has load without both."""
    trace = simulate()
    first_flow = next(i for i, s in enumerate(trace) if s.flow_lpm > 0)
    first_watt = next(i for i, s in enumerate(trace) if s.it_watts > 0)
    assert first_flow < first_watt == _first(trace, "power")
    for s in trace:
        if s.it_watts > 0:
            assert s.flow_lpm > 0 and s.shelf_capacity_watts > 0, f"step {s.step}"
    flows = [s.flow_lpm for s in trace]
    assert flows == sorted(flows), "flow regressed during bring-up"
    assert trace[_first(trace, "power")].shelf_capacity_watts == (
        (SHELVES_INSTALLED - 1) * SHELF_WATTS
    ) == 132_000


def test_load_is_monotonic_and_ends_at_the_modelled_rack_figure():
    watts = [s.it_watts for s in simulate()]
    assert watts[0] == 0 and watts == sorted(watts)
    assert watts[-1] == NODE_FULL_WATTS * NODES_PER_RACK == 108_000


# --- cores: the hero counter ----------------------------------------------


def test_cores_online_never_exceeds_cores_supported():
    """The one idea: a core is online only if the rack can pay for it, in
    watts and in coolant. Checked on every step."""
    for s in simulate():
        assert s.cores_online <= s.cores_supported, f"step {s.step} ({s.phase})"


def test_cores_supported_is_recomputed_from_the_budgets_on_every_step():
    """The field is the pure function of the step's own shelf capacity and
    flow, not a stored constant."""
    for s in simulate():
        assert s.cores_supported == cores_supported(
            NODES_PER_RACK, s.shelf_capacity_watts, s.flow_lpm
        ), f"step {s.step}"


def test_nothing_is_supported_until_both_budgets_exist():
    """Coolant alone pays for nothing, and neither would watts alone:
    cores_supported is zero through fill and verify (flow, no shelves) and
    leaves zero exactly when the shelves energize."""
    trace = simulate()
    power = _first(trace, "power")
    for i, s in enumerate(trace):
        assert (s.cores_supported > 0) == (i >= power), f"step {s.step}"
    assert trace[_first(trace, "verify")].flow_lpm == DESIGN_FLOW_LPM
    assert cores_supported(NODES_PER_RACK, 132_000, 0) == 0, "watts without flow"
    assert cores_supported(NODES_PER_RACK, 0, DESIGN_FLOW_LPM) == 0, "flow without watts"


def test_the_rack_as_built_strands_no_core():
    """With five shelves (N+1) and design flow, the slots are the least of
    the three limits: every core the rack has room for is supported."""
    usable = usable_shelf_watts(SHELVES_INSTALLED)
    by_watts = usable // NODE_FULL_WATTS
    by_coolant = coolant_capacity_watts(DESIGN_FLOW_LPM) // NODE_FULL_CPU_WATTS
    assert (by_watts, by_coolant) == (88, 84)
    assert min(NODES_PER_RACK, by_watts, by_coolant) == NODES_PER_RACK
    assert cores_supported(NODES_PER_RACK, usable, DESIGN_FLOW_LPM) == CORES_PER_RACK


def test_one_shelf_fewer_and_the_watts_bind():
    """The bound is real, not decorative: with four shelves the usable 99 kW
    covers 66 nodes, so 3,072 cores have slots but no power."""
    usable = usable_shelf_watts(SHELVES_INSTALLED - 1)
    assert usable == 99_000
    supported = cores_supported(NODES_PER_RACK, usable, DESIGN_FLOW_LPM)
    assert supported == 66 * CORES_PER_NODE == 33_792
    assert CORES_PER_RACK - supported == 3_072


def test_a_quarter_less_flow_and_the_coolant_binds():
    """Same for the other budget: at 90 L/min the coolant covers 63 nodes'
    processor heat inside the allowed rise."""
    usable = usable_shelf_watts(SHELVES_INSTALLED)
    supported = cores_supported(NODES_PER_RACK, usable, 90)
    assert supported == 63 * CORES_PER_NODE < CORES_PER_RACK


def test_more_slots_would_not_help_either():
    """Slots are a limit too, but only one of three: a rack with 100 slots
    and this power and flow would support 84 nodes, not 100."""
    usable = usable_shelf_watts(SHELVES_INSTALLED)
    assert cores_supported(100, usable, DESIGN_FLOW_LPM) == 84 * CORES_PER_NODE


def test_cores_come_online_at_boot_and_not_before():
    """A powered socket is not a usable core: cores_online is zero until the
    operating systems boot, then exactly 72 x 2 x 256, and it never moves
    again."""
    trace = simulate()
    boot = _first(trace, "boot")
    for i, s in enumerate(trace):
        assert s.cores_online == (0 if i < boot else CORES_PER_RACK), f"step {s.step}"
    assert CORES_PER_RACK == 36_864
    assert trace[boot - 1].sockets_powered == 144 and trace[boot - 1].cores_online == 0


def test_sockets_are_released_in_two_waves():
    """Half the rack, then all of it: sled A of every enclosure, then sled
    B. Sockets powered never falls."""
    trace = simulate()
    waves = [s for s in trace if s.phase == "wave"]
    assert [s.sockets_powered for s in waves] == [72, 144]
    first, second = (set(s.active_regions) for s in waves)
    sled = lambda rid: rid.split("-")[1]  # noqa: E731
    sled_regions = {r.id for r in ANATOMY.regions if r.kind in {"cpu", "memory", "io"}}
    assert {sled(r) for r in first & sled_regions} == {"a"}
    assert {sled(r) for r in second & sled_regions} == {"a", "b"}
    powered = [s.sockets_powered for s in trace]
    assert powered == sorted(powered)
    for s in trace:
        if s.sockets_powered == 0:
            assert not sled_regions & set(s.active_regions), f"step {s.step}"


def test_memory_training_is_the_longest_stage():
    """Firmware and DDR5 training on every node is the unique longest stage:
    where a CPU-dense machine spends its bring-up time. It lights every
    memory block."""
    trace = simulate()
    post = trace[_first(trace, "post")]
    max_cost = max(s.cycle_cost for s in trace)
    assert post.cycle_cost == max_cost
    assert sum(1 for s in trace if s.cycle_cost == max_cost) == 1
    memory = {r.id for r in ANATOMY.regions if r.kind == "memory"}
    assert memory <= set(post.active_regions)
    assert post.cores_online == 0


def test_the_fabric_follows_the_cores():
    trace = simulate()
    boot, fabric = _first(trace, "boot"), _first(trace, "fabric")
    assert boot < fabric
    for i, s in enumerate(trace):
        assert s.fabric_up == (i >= fabric), f"step {s.step}"
    io = {r.id for r in ANATOMY.regions if r.kind == "io"}
    assert io <= set(trace[fabric].active_regions)


# --- what is lit ----------------------------------------------------------


def test_both_heat_exits_are_lit_whenever_they_carry_heat():
    """The loop (plant and every branch) is lit on every step with load, and
    the rear door on every step with heat left in air."""
    plant = {"cdu", "facility-water", "supply-manifold", "return-manifold"}
    branches = {r.id for r in ANATOMY.regions if r.kind == "coldplate"}
    for s in simulate():
        active = set(s.active_regions)
        if s.it_watts > 0:
            assert plant | branches <= active, f"step {s.step}"
            assert "power-shelves" in active, f"step {s.step}"
        if s.air_watts > 0:
            assert "rear-door" in active, f"step {s.step}"


def test_enclosures_light_in_lockstep():
    """Whatever lights on one drawn enclosure lights on all four."""
    for s in simulate():
        active = set(s.active_regions)
        for rid in active:
            base, _, suffix = rid.rpartition("-")
            if suffix in ENCLOSURES:
                for e in ENCLOSURES:
                    assert f"{base}-{e}" in active, f"step {s.step}: {rid} without {base}-{e}"


def test_the_signature_step_is_full_load():
    trace = simulate()
    load = trace[_first(trace, "load")]
    assert load.label == "Full load — every core paid for in watts and coolant"
    assert load.it_watts == max(s.it_watts for s in trace)
    assert load.cores_online == load.cores_supported == CORES_PER_RACK
    assert load.shelf_headroom_watts == 24_000
    assert (load.liquid_watts, load.air_watts) == (79_200, 28_800)


def test_the_numbers_the_prose_quotes_are_the_numbers_the_engine_emits():
    """The step descriptions quote figures; pin the ones a reader would
    check against the counters."""
    trace = simulate()
    by_phase = {s.phase: s for s in trace}  # last step of each phase
    assert by_phase["power"].it_watts == 2_160
    assert [s.it_watts for s in trace if s.phase == "wave"] == [11_160, 20_160]
    assert by_phase["post"].it_watts == 46_080
    assert by_phase["boot"].it_watts == 48_960
    assert by_phase["load"].coolant_rise_c == 10.2


def test_wire_format_is_camel_case():
    data = PowerOnResponse(trace=simulate()).model_dump(by_alias=True)["trace"][-1]
    for key in (
        "itWatts", "liquidWatts", "airWatts", "shelfCapacityWatts",
        "shelfHeadroomWatts", "flowLpm", "coolantRiseC", "socketsPowered",
        "coresOnline", "coresSupported", "fabricUp", "elapsedSeconds",
        "cycleCost", "activeRegions",
    ):
        assert key in data, key
