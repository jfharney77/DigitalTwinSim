"""Full-trace invariants for the R770 power-on engine (style of the GPU,
R760 and XE9785L twins): assert over the whole simulate() trace, no HTTP
layer."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    MODULE_COUNT,
    MODULES,
    SCM_MAX_WATTS,
    simulate,
    unverified_host_watts,
)
from app.models import HPM_KINDS
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "standby", "scm", "verify", "inventory", "poweron", "post", "boot", "os",
]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

KIND = {r.id: r.kind for r in ANATOMY.regions}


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


def test_the_power_ledger_closes_on_every_step():
    """Watts by module: the DC-SCM, the host (the HPM's main rails) and the
    peripherals sum to the total, exactly, on every step."""
    for s in simulate():
        assert s.scm_watts + s.host_watts + s.peripheral_watts == s.power_watts, s.step


def test_unverified_host_watts_is_zero_on_every_step():
    """The hero counter exists to be zero, and it is computed, not typed in:
    it equals the host's draw whenever the firmware is unverified."""
    for s in simulate():
        assert s.unverified_host_watts == unverified_host_watts(
            s.host_watts, s.firmware_verified
        ), s.step
        assert s.unverified_host_watts == 0, s.step


def test_the_counter_would_catch_an_early_power_on():
    """Not a constant: a host energized before verification shows up."""
    assert unverified_host_watts(180, False) == 180
    assert unverified_host_watts(180, True) == 0
    assert unverified_host_watts(0, False) == 0


def test_firmware_is_verified_strictly_before_the_first_host_watt():
    trace = simulate()
    verified_at = next(i for i, s in enumerate(trace) if s.firmware_verified)
    first_host_watt = next(i for i, s in enumerate(trace) if s.host_watts > 0)
    assert trace[verified_at].phase == "verify"
    assert verified_at < first_host_watt
    assert trace[first_host_watt].phase == "poweron"
    # Trust, once established, is not lost mid-sequence.
    flags = [s.firmware_verified for s in trace]
    assert flags == sorted(flags)


def test_the_management_module_wakes_first_and_alone():
    """From AC until the main rails, the only watts in the machine are the
    DC-SCM's, and nothing on the HPM is lit before the inventory."""
    trace = simulate()
    poweron = _first(trace, "poweron")
    assert trace[0].power_watts == 0
    for s in trace[1:poweron]:
        assert s.scm_watts > 0, s.step
        assert s.host_watts == 0 and s.peripheral_watts == 0, s.step
        assert s.power_watts == s.scm_watts, s.step
        assert "dc-scm" in s.active_regions and "dc-sci" in s.active_regions
        assert s.fan_percent == 0, f"step {s.step}: fans turning on standby power"
    for s in trace[1:_first(trace, "inventory")]:
        lit_kinds = {KIND[r] for r in s.active_regions}
        assert lit_kinds == {"power", "scm", "connector"}, (s.step, lit_kinds)


def test_no_processor_or_memory_is_lit_before_the_main_rails():
    trace = simulate()
    for s in trace[:_first(trace, "poweron")]:
        for rid in s.active_regions:
            assert KIND[rid] not in {"cpu", "memory"}, (s.step, rid)


def test_the_scm_stays_small_and_never_goes_down():
    """A management controller is a few watts on standby, and it is still up
    at the end: every step after AC lights the DC-SCM."""
    trace = simulate()
    for s in trace[1:]:
        assert 0 < s.scm_watts <= SCM_MAX_WATTS, s.step
        assert "dc-scm" in s.active_regions, s.step
    assert max(s.scm_watts for s in trace) < min(
        s.host_watts for s in trace if s.host_watts > 0
    )


def test_every_module_is_identified_at_once_before_power_on():
    trace = simulate()
    inv = _first(trace, "inventory")
    assert inv < _first(trace, "poweron")
    for i, s in enumerate(trace):
        assert s.modules_identified == (0 if i < inv else MODULE_COUNT), s.step


def test_the_module_list_covers_the_map():
    """Every region belongs to exactly one module, except the connector,
    which is a joint and not a module. The HPM module is the HPM kinds."""
    all_ids = {r.id for r in ANATOMY.regions}
    listed = [rid for ids in MODULES.values() for rid in ids]
    assert len(listed) == len(set(listed)), "a region is in two modules"
    assert set(listed) == all_ids - {"dc-sci"}
    assert KIND["dc-sci"] == "connector"
    assert {KIND[r] for r in MODULES["hpm"]} == set(HPM_KINDS)
    assert set(MODULES["hpm"]) == {r.id for r in ANATOMY.regions if r.kind in HPM_KINDS}
    assert MODULE_COUNT == 15


def test_memory_training_is_the_longest_stage():
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == max_cost]
    assert len(longest) == 1
    assert longest[0].phase == "post"
    assert longest[0].label == "DDR5 memory training"
    assert {r.id for r in ANATOMY.regions if r.kind == "memory"} <= set(
        longest[0].active_regions
    )
    # It is also the longest in illustrative seconds.
    spans = {b.step: b.elapsed_seconds - a.elapsed_seconds for a, b in zip(trace, trace[1:])}
    assert max(spans, key=lambda k: spans[k]) == longest[0].step


def test_fans_spin_whenever_the_host_draws_power():
    fans = {r.id for r in ANATOMY.regions if r.kind == "cooling"}
    for s in simulate():
        if s.host_watts > 0:
            assert s.fan_percent > 0, s.step
            assert fans <= set(s.active_regions), s.step
        else:
            assert s.fan_percent == 0, s.step


def test_twinned_regions_light_together():
    """Two supplies, two processors: neither half is privileged. Where one
    is lit, so is the other; the same for the six fans and four DIMM banks."""
    groups = [
        [r.id for r in ANATOMY.regions if r.kind == kind]
        for kind in ("power", "cpu", "cooling", "memory", "riser")
    ]
    for s in simulate():
        active = set(s.active_regions)
        for group in groups:
            lit = active & set(group)
            assert not lit or lit == set(group), (s.step, sorted(lit))


def test_the_final_step_lights_the_whole_machine():
    last = simulate()[-1]
    assert last.phase == "os"
    assert set(last.active_regions) == {r.id for r in ANATOMY.regions}
    assert last.firmware_verified and last.modules_identified == MODULE_COUNT


def test_power_fits_the_supplies():
    """Illustrative watts stay inside one 1,500 W supply, so the pair is
    redundant for the build the trace describes."""
    assert max(s.power_watts for s in simulate()) <= 1500
