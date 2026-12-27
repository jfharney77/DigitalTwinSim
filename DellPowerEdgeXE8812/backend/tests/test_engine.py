"""Full-trace invariants for the fanless rack bring-up engine (style of the
GPU, XE9712 and IR7000 twins): assert over the whole simulate() trace, no
HTTP layer."""

from __future__ import annotations

from app.anatomy import ANATOMY, BOARDS
from app.engine import coolant_rise_c, heat_ledger, simulate
from app.models import PowerOnState
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "fill", "verify", "power", "boot",
    "gpuinit", "fuse", "fabric", "load", "steady",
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


def test_no_watt_ever_leaves_in_air():
    """The one idea: air_watts is zero on every step and fans_installed is
    zero on every step, from dry and dark to steady full load."""
    for s in simulate():
        assert s.air_watts == 0, f"step {s.step} ({s.phase}): {s.air_watts} W to air"
        assert s.fans_installed == 0, f"step {s.step}: fans appeared"


def test_liquid_heat_equals_it_load_exactly():
    """The IR7000 heat balance with the air term deleted: liquid_watts ==
    it_watts on every step, with no tolerance at all."""
    for s in simulate():
        assert s.liquid_watts == s.it_watts, (
            f"step {s.step} ({s.phase}): liquid {s.liquid_watts} != IT {s.it_watts}"
        )
        assert s.liquid_watts + s.air_watts == s.it_watts


def test_the_ledger_has_no_air_route_for_any_component():
    """The ledger is not a copy of one number into another: heat is routed by
    component, and a component with no branch under it would land in air.
    Check both halves: every component the trace uses goes to liquid, and a
    component the model cannot place would go to air."""
    it, liquid, air = heat_ledger({"standby": 80, "cpu": 1100, "gpu": 6800, "nic": 350})
    assert (it, liquid, air) == (it, it, 0)
    it, liquid, air = heat_ledger({"gpu": 100, "fan": 50})
    assert air > 0 and liquid + air == it, "an unplaced load must show up as air"


def test_flow_comes_strictly_before_the_first_watt():
    """In a rack with no fans, cooling is a precondition: coolant is flowing
    on some step where the load is still zero, every step with load has
    flow, and flow never falls during bring-up."""
    trace = simulate()
    first_flow = next(i for i, s in enumerate(trace) if s.flow_lpm > 0)
    first_watt = next(i for i, s in enumerate(trace) if s.it_watts > 0)
    assert first_flow < first_watt
    for s in trace:
        if s.it_watts > 0:
            assert s.flow_lpm > 0, f"step {s.step}: load without flow"
    flows = [s.flow_lpm for s in trace]
    assert flows == sorted(flows), "flow regressed during bring-up"


def test_every_branch_is_verified_before_any_board_draws_power():
    """The verify phase lights every branch and every sensor, and it comes
    before the first watt."""
    trace = simulate()
    verify = trace[_first(trace, "verify")]
    branches = {r.id for r in ANATOMY.regions if r.kind == "coldplate"}
    sensors = {r.id for r in ANATOMY.regions if r.kind == "sensor"}
    assert branches | sensors <= set(verify.active_regions)
    assert verify.it_watts == 0
    first_watt = next(i for i, s in enumerate(trace) if s.it_watts > 0)
    assert _first(trace, "verify") < first_watt


def test_verification_is_the_longest_stage():
    """Checking every branch for leaks and flow is the unique longest stage:
    the honest cost of having no fallback cooling path."""
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    assert trace[_first(trace, "verify")].cycle_cost == max_cost
    assert sum(1 for s in trace if s.cycle_cost == max_cost) == 1


def test_the_cold_plate_loop_runs_whenever_anything_draws_power():
    """No step with load lacks the plant and every branch: cooling is not a
    phase of bring-up, it is the condition of every watt."""
    plant = {"cdu", "facility-water", "supply-manifold", "return-manifold"}
    branches = {r.id for r in ANATOMY.regions if r.kind == "coldplate"}
    for s in simulate():
        if s.it_watts > 0:
            assert plant | branches <= set(s.active_regions), f"step {s.step}"


def test_the_coolant_rise_carries_the_heat():
    """Q = m_dot * cp * dT: with flow fixed at design, the temperature rise
    tracks the load, and at full load it is a plausible ~10 °C."""
    trace = simulate()
    for s in trace:
        assert s.coolant_rise_c == coolant_rise_c(s.it_watts, s.flow_lpm)
    rises = [s.coolant_rise_c for s in trace]
    assert rises == sorted(rises)
    assert 8.0 <= trace[-1].coolant_rise_c <= 12.0


def test_load_is_monotonic_and_ends_near_dells_rack_figure():
    """Load only climbs during bring-up and ends near Dell's 'more than
    300 kW' per rack."""
    watts = [s.it_watts for s in simulate()]
    assert watts[0] == 0 and watts == sorted(watts)
    assert 290_000 <= watts[-1] <= 310_000


def test_the_domain_is_atomic_and_stops_at_four():
    """gpus_in_domain is 0 before the fuse and exactly 4 from the fuse on;
    the rack holds 36 NVL4 domains, 0 or 36, never partial. Joining the
    fabric does not grow a domain."""
    trace = simulate()
    fuse = _first(trace, "fuse")
    for i, s in enumerate(trace):
        assert s.gpus_in_domain == (0 if i < fuse else 4), f"step {s.step}"
        assert s.domains_fused == (0 if i < fuse else 36), f"step {s.step}"
    gpus = {r.id for r in ANATOMY.regions if r.kind == "gpu"}
    nvlinks = {r.id for r in ANATOMY.regions if r.kind == "nvlink"}
    assert gpus | nvlinks <= set(trace[fuse].active_regions)


def test_scale_out_follows_the_fuse():
    """Past four GPUs it is the fabric's job: fabric_up is false until the
    fabric phase, which follows the fuse, and the fabric step lights every
    SuperNIC."""
    trace = simulate()
    fuse, fabric = _first(trace, "fuse"), _first(trace, "fabric")
    assert fuse < fabric
    for i, s in enumerate(trace):
        assert s.fabric_up == (i >= fabric), f"step {s.step}"
    nics = {r.id for r in ANATOMY.regions if r.kind == "network"}
    assert nics <= set(trace[fabric].active_regions)


def test_the_cpus_boot_before_any_gpu():
    trace = simulate()
    assert _first(trace, "boot") < _first(trace, "gpuinit")


def test_boards_light_in_lockstep():
    """Whatever lights on one drawn board lights on all four."""
    for s in simulate():
        active = set(s.active_regions)
        for rid in active:
            base, _, suffix = rid.rpartition("-")
            if suffix in BOARDS:
                for b in BOARDS:
                    assert f"{base}-{b}" in active, f"step {s.step}: {rid} without {base}-{b}"


def test_the_signature_step_is_full_load():
    trace = simulate()
    load = trace[_first(trace, "load")]
    assert load.label == "Full load — every watt leaves in liquid"
    assert load.it_watts == max(s.it_watts for s in trace)
    assert load.air_watts == 0 and load.liquid_watts == load.it_watts
