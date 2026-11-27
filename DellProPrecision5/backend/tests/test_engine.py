"""Full-trace invariants for the Pro Precision 5 upgrade engine: assert over
the whole simulate() trace, no HTTP layer."""

from __future__ import annotations

from app.anatomy import ANATOMY, MEMORY_SPEED_MTPS
from app.engine import (
    LEDGER,
    MEMORY_ID,
    NEW_MODULE_GB,
    OLD_MODULE_GB,
    SOLDERED_LEDGER,
    SOLDERED_PEER_MTPS,
    WORKING_SET_GB,
    paged_gb,
    repair_ledger,
    simulate,
    soldered_counterfactual,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "running", "shutdown", "open", "remove", "fit", "close", "train", "boot",
    "upgraded",
]
POWERED = {"running", "train", "boot", "upgraded"}
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
KIND = {r.id: r.kind for r in ANATOMY.regions}
ATTACH = {r.id: r.attach for r in ANATOMY.regions}


def _first(phase: str) -> int:
    return next(i for i, s in enumerate(simulate()) if s.phase == phase)


def _kinds(state) -> set[str]:
    return {KIND[r] for r in state.active_regions}


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_no_mainboard_is_replaced_on_any_step():
    """The hero counter."""
    for s in simulate():
        assert s.mainboards_replaced == 0, f"step {s.step} ({s.phase})"


def test_the_zero_is_computed_from_how_the_memory_is_attached():
    """mainboardsReplaced is not a constant in a vacuum: it is what
    repair_ledger() returns for the memory region of the drawn anatomy, and
    the trace carries exactly that from the removal on."""
    ledger = repair_ledger(ANATOMY, MEMORY_ID)
    assert ledger == LEDGER
    assert ATTACH[MEMORY_ID] == "module"
    assert ledger.parts_retired == [MEMORY_ID]
    assert ledger.mainboards_replaced == 0
    removed = _first("remove")
    for i, s in enumerate(simulate()):
        if i < removed:
            assert (s.parts_retired, s.mainboards_replaced) == (0, 0), s.step
        else:
            assert s.parts_retired == len(ledger.parts_retired) == 1, s.step
            assert s.mainboards_replaced == ledger.mainboards_replaced, s.step


def test_soldering_the_memory_down_would_cost_the_mainboard():
    """The proof that the ledger can say something other than zero. Flip
    one field, the memory's attach, and the same function on the same map
    retires one mainboard and every soldered part: the memory, the
    processor, the graphics chip and its memory among them."""
    cf = soldered_counterfactual(ANATOMY)
    changed = [
        r.id for r, o in zip(cf.regions, ANATOMY.regions) if r != o
    ]
    assert changed == [MEMORY_ID], "exactly one field of one region differs"
    ledger = repair_ledger(cf, MEMORY_ID)
    assert ledger == SOLDERED_LEDGER
    assert ledger.mainboards_replaced == 1
    retired_kinds = {KIND[r] for r in ledger.parts_retired}
    assert {"memory", "cpu", "gpu", "gpumemory"} <= retired_kinds
    expected = {r.id for r in ANATOMY.regions if r.attach == "soldered"} | {MEMORY_ID}
    assert set(ledger.parts_retired) == expected
    assert len(ledger.parts_retired) > len(LEDGER.parts_retired)
    # Parts that are not on the board never leave with it.
    for kind in ("storage", "battery", "cooling", "cover"):
        assert kind not in retired_kinds


def test_the_counterfactual_counters_follow_the_soldered_ledger():
    removed = _first("remove")
    for i, s in enumerate(simulate()):
        if i < removed:
            assert (s.cf_parts_retired, s.cf_mainboards_replaced) == (0, 0), s.step
        else:
            assert s.cf_parts_retired == len(SOLDERED_LEDGER.parts_retired), s.step
            assert s.cf_mainboards_replaced == 1, s.step
            assert s.cf_parts_retired > s.parts_retired


def test_replacing_a_soldered_part_of_the_real_machine_also_costs_the_board():
    """The honest limit: the ledger is not flattering the product. Ask it
    about the graphics memory, which really is soldered, and it answers
    one mainboard."""
    (vram,) = [r.id for r in ANATOMY.regions if r.kind == "gpumemory"]
    ledger = repair_ledger(ANATOMY, vram)
    assert ledger.mainboards_replaced == 1
    assert MEMORY_ID not in ledger.parts_retired, "the module stays behind"


def test_one_slot_means_the_old_module_leaves():
    """partsRetired is one, not zero: the upgrade replaces, it never adds.
    Installed memory is never the sum of the two modules."""
    trace = simulate()
    assert trace[-1].parts_retired == 1
    for s in trace:
        assert s.installed_memory_gb in {OLD_MODULE_GB, 0, NEW_MODULE_GB}, s.step
        assert s.installed_memory_gb != OLD_MODULE_GB + NEW_MODULE_GB


def test_installed_memory_goes_sixteen_zero_sixty_four():
    trace = simulate()
    removed, fitted = _first("remove"), _first("fit")
    assert removed < fitted
    for i, s in enumerate(trace):
        if i < removed:
            assert s.installed_memory_gb == OLD_MODULE_GB
        elif i < fitted:
            assert s.installed_memory_gb == 0
        else:
            assert s.installed_memory_gb == NEW_MODULE_GB
    assert (OLD_MODULE_GB, NEW_MODULE_GB) == (16, 64)


def test_memory_is_usable_only_after_it_is_trained():
    """Installed is not usable. Between fitting and the end of training the
    machine holds 64 GB and can use none of it; usable memory is nonzero
    only on steps where the operating system is up, and then equals what is
    installed."""
    trace = simulate()
    up = {"running", "boot", "upgraded"}
    for s in trace:
        if s.phase in up:
            assert s.usable_memory_gb == s.installed_memory_gb > 0, s.step
            assert s.memory_speed_mtps == MEMORY_SPEED_MTPS, s.step
        else:
            assert s.usable_memory_gb == 0 and s.memory_speed_mtps == 0, s.step
    assert _first("fit") < _first("train") < _first("boot")
    assert trace[_first("train")].installed_memory_gb == NEW_MODULE_GB
    assert trace[_first("train")].usable_memory_gb == 0


def test_the_speed_is_the_same_before_and_after_and_below_soldered():
    """Fast like soldered is nearly true and the twin says nearly: the
    module's rate does not change with its size, and it is below the rate
    the soldered peer reaches."""
    trace = simulate()
    assert trace[0].memory_speed_mtps == trace[-1].memory_speed_mtps == 8533
    assert MEMORY_SPEED_MTPS < SOLDERED_PEER_MTPS == 9600


def test_training_the_new_module_is_the_longest_stage():
    """The honest cost of memory that can change: the first boot on an
    unfamiliar module holds the unique maximum cycle cost, and the longest
    single stretch of the clock."""
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == max_cost]
    assert len(longest) == 1 and longest[0].phase == "train"
    assert {"cpu", "connector", "memory"} <= _kinds(longest[0])
    deltas = [b.elapsed_minutes - a.elapsed_minutes for a, b in zip(trace, trace[1:])]
    i = _first("train")
    assert deltas[i - 1] == max(deltas) and deltas.count(max(deltas)) == 1


def test_nothing_is_powered_while_the_machine_is_open():
    """No watt flows from shutdown until the cover is back on, and no
    silicon is lit on those steps."""
    for s in simulate():
        if s.phase in POWERED:
            assert s.power_watts > 0, s.step
        else:
            assert s.power_watts == 0, s.step
            assert not _kinds(s) & {"cpu", "gpu", "gpumemory", "storage", "cooling"}, s.step


def test_the_battery_is_isolated_before_the_cover_comes_off():
    trace = simulate()
    assert "battery" in _kinds(trace[_first("shutdown")])
    assert _first("shutdown") < _first("open") < _first("remove")
    assert "battery" in _kinds(trace[_first("close")])


def test_only_the_module_and_its_connector_are_handled():
    """The swap touches the memory path and nothing else: on the remove and
    fit steps no soldered silicon, drive or cooling part is lit."""
    for phase in ("remove", "fit"):
        s = simulate()[_first(phase)]
        assert set(s.active_regions) == {"lpcamm2", "connector"}, phase


def test_paging_is_arithmetic_and_ends_with_the_upgrade():
    """The working set does not change; what fits does. Paged-to-disk is
    max(0, working set - usable) on the running steps, and the drive is lit
    for paging before the upgrade and dark after it."""
    trace = simulate()
    first, last = trace[0], trace[-1]
    assert first.paged_to_disk_gb == paged_gb(OLD_MODULE_GB) == WORKING_SET_GB - 16 == 24
    assert last.paged_to_disk_gb == paged_gb(NEW_MODULE_GB) == 0
    assert OLD_MODULE_GB < WORKING_SET_GB < NEW_MODULE_GB
    assert "storage" in _kinds(first) and "storage" not in _kinds(last)
    assert set(first.active_regions) - {"ssd"} == set(last.active_regions)
    assert first.power_watts == last.power_watts


def test_the_ledgers_never_run_backwards():
    trace = simulate()
    for a, b in zip(trace, trace[1:]):
        assert b.parts_retired >= a.parts_retired
        assert b.cf_parts_retired >= a.cf_parts_retired
        assert b.cf_mainboards_replaced >= a.cf_mainboards_replaced


def test_camel_case_wire_keys():
    data = simulate()[3].model_dump(by_alias=True)
    for key in (
        "installedMemoryGb", "usableMemoryGb", "memorySpeedMtps",
        "pagedToDiskGb", "partsRetired", "mainboardsReplaced",
        "cfPartsRetired", "cfMainboardsReplaced", "elapsedMinutes",
        "cycleCost", "activeRegions",
    ):
        assert key in data, key
