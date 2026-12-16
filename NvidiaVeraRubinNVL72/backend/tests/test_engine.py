"""Full-trace invariants for the Vera Rubin NVL72 compute-tray engine:
assert over the whole simulate() trace, no HTTP layer."""

from __future__ import annotations

from app import engine
from app.anatomy import (
    ANATOMY,
    CABLE_SECONDS,
    CONNECTIONS,
    FACEPLATE,
    HOSE_SECONDS,
    INTERNAL,
    MODULE_IDS,
    PARTS,
    RACK_MATES,
    SEAT_SECONDS,
    cables_in,
    hoses_in,
)
from app.engine import (
    LAST_ASSEMBLY_PHASE,
    PHASES,
    SEATS,
    SERVICED,
    arithmetic,
    assembly_seconds,
    disturbed,
    hoses_disturbed,
    service_seconds,
    simulate,
    tray_ledger,
)
from app.models import AssembleState
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "kit", "midplane", "compute", "frontbays", "test",
    "insert", "fabric", "run", "fault", "service", "returned",
]

#: sha256 of the happy-path trace with the three DCI-111 keys removed,
#: computed on the engine at 5a22ed87, before those keys existed.
PRE_DCI_111_DIGEST = "05752db1ec31c17652e7e5fa78d79769a1dee91cc64791e9182e741d96ff0878"

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
CONN = {c.id: c for c in CONNECTIONS}
ASSEMBLY = PHASE_ORDER[: PHASE_ORDER.index(LAST_ASSEMBLY_PHASE) + 1]


def _first(trace: list[AssembleState], phase: str) -> int:
    return next(i for i, s in enumerate(trace) if s.phase == phase)


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle, and deterministic.
    The shared definitions live in twinkit.testing."""
    assert PHASES == PHASE_ORDER
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_no_cable_is_ever_inside_the_tray():
    """The one idea: the hero counter is zero on every step, and so is the
    count of internal hoses."""
    for s in simulate():
        assert s.internal_cables_in_tray == 0, f"step {s.step} ({s.phase})"
        assert s.internal_hoses_in_tray == 0, f"step {s.step} ({s.phase})"


def test_the_hero_counter_is_counted_not_asserted():
    """Recount the zero independently from each state's own list of mated
    connections, then show the ledger is not a constant: the same function
    under the cabled design reports 10 cables and 10 hoses."""
    for s in simulate():
        internal = [CONN[cid] for cid in s.mated_connections if CONN[cid].scope == "internal"]
        assert s.internal_mates == len(internal)
        assert s.internal_cables_in_tray == sum(1 for c in internal if c.join == "cable")
        assert s.internal_cables_in_tray == sum(cables_in(c, "midplane") for c in internal)
        assert s.cf_internal_cables == sum(cables_in(c, "cabled") for c in internal)
        assert s.cf_internal_hoses == sum(hoses_in(c, "cabled") for c in internal)
    assert tray_ledger("run", "midplane").cables == 0
    assert tray_ledger("run", "cabled").cables == 10
    assert tray_ledger("run", "cabled").hoses == 10


def test_the_counterfactual_is_one_cable_per_medium():
    """The cabled count is the module list's media, summed: nothing else."""
    electrical = [c for c in INTERNAL if c.carrier == "electrical"]
    fluid = [c for c in INTERNAL if c.carrier == "fluid"]
    assert sum(len(c.media) for c in electrical) == 10
    assert 2 * len(fluid) == 10
    run = simulate()[_first(simulate(), "run")]
    assert (run.cf_internal_cables, run.cf_internal_hoses) == (10, 10)


def test_the_counterfactual_diverges_as_soon_as_something_is_joined():
    trace = simulate()
    assert trace[_first(trace, "midplane")].cf_internal_cables == 0
    assert trace[_first(trace, "compute")].cf_internal_cables == 4
    assert trace[_first(trace, "compute")].cf_internal_hoses == 4
    for s in trace:
        if s.internal_mates:
            assert s.cf_internal_cables > s.internal_cables_in_tray


def test_every_part_is_seated_exactly_once():
    seated = [p for phase in PHASES for p in SEATS.get(phase, [])]
    assert sorted(seated) == sorted(["midplane"] + MODULE_IDS)
    assert len(seated) == PARTS == 6
    assert set(SEATS) <= set(ASSEMBLY)


def test_every_module_to_midplane_mate_is_counted_once():
    """After assembly the mated list holds every internal connection once,
    and nothing else until the tray meets the rack."""
    trace = simulate()
    built = trace[_first(trace, LAST_ASSEMBLY_PHASE)]
    assert sorted(built.mated_connections) == sorted(c.id for c in INTERNAL)
    assert built.internal_mates == built.mates_made_total == len(INTERNAL) == 10
    for s in trace:
        assert len(s.mated_connections) == len(set(s.mated_connections))
        assert len(s.mated_connections) == s.internal_mates + s.edge_mates + s.faceplate_cables


def test_the_midplane_goes_in_before_anything_mates_to_it():
    trace = simulate()
    mid = trace[_first(trace, "midplane")]
    assert mid.parts_seated == 1 and mid.internal_mates == 0
    assert trace[_first(trace, "kit")].parts_seated == 0


def test_assembly_time_is_exact_arithmetic():
    """assemblySeconds = parts x seat time, with no tolerance, and the
    counterfactual adds every cable and hose. Both stop at the last seat."""
    trace = simulate()
    for s in trace:
        if s.phase in ASSEMBLY:
            assert s.assembly_seconds == s.parts_seated * SEAT_SECONDS
            assert s.cf_assembly_seconds == (
                s.parts_seated * SEAT_SECONDS
                + s.cf_internal_cables * CABLE_SECONDS
                + s.cf_internal_hoses * HOSE_SECONDS
            )
            assert s.elapsed_seconds == s.assembly_seconds
        else:
            assert s.assembly_seconds == 120 and s.cf_assembly_seconds == 2470
    assert assembly_seconds(6, 0, 0) == 120
    assert assembly_seconds(6, 10, 10) == 2470


def test_the_time_constants_were_not_refitted_to_nvidias_claims():
    """The three constants are the first build's, which were fitted to a
    fifteen-part list the specification contradicts. On the specification's
    six parts they give 120 s and 2,470 s. Those are not NVIDIA's five
    minutes and 'more than 1.5 hours', and this test keeps anyone from
    quietly tuning them back: the constants stay, and the copy must say the
    totals are the model's."""
    assert (SEAT_SECONDS, CABLE_SECONDS, HOSE_SECONDS) == (20, 140, 95)
    a = arithmetic()
    assert (a.parts, a.internal_mates, a.cf_cables, a.cf_hoses) == (6, 10, 10, 10)
    assert a.assembly_seconds == 120 != 5 * 60
    assert a.cf_assembly_seconds == 2470 < 90 * 60
    built = simulate()[_first(simulate(), LAST_ASSEMBLY_PHASE)]
    assert "Neither total is NVIDIA's" in built.description
    assert "not refitted" in built.description


def test_every_second_of_the_difference_is_a_cable_or_a_hose():
    for s in simulate():
        gap = s.cf_assembly_seconds - s.assembly_seconds
        if s.phase in ASSEMBLY:
            assert gap == s.cf_internal_cables * CABLE_SECONDS + s.cf_internal_hoses * HOSE_SECONDS


def test_verifying_the_mates_is_the_longest_stage():
    """The test is the unique longest stage: a blind joint is proven by
    test, and no mate is made or broken in it."""
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    i = _first(trace, "test")
    assert trace[i].cycle_cost == max_cost
    assert sum(1 for s in trace if s.cycle_cost == max_cost) == 1
    assert trace[i].mated_connections == trace[i - 1].mated_connections
    assert trace[i].elapsed_seconds - trace[i - 1].elapsed_seconds > trace[i - 1].assembly_seconds
    in_tray = {r.id for r in ANATOMY.regions if r.in_tray}
    assert set(trace[i].active_regions) == in_tray


def test_the_tray_is_tested_before_it_meets_the_rack():
    trace = simulate()
    t, ins, run = (_first(trace, p) for p in ("test", "insert", "run"))
    assert t < ins < run
    for i, s in enumerate(trace):
        assert s.tray_tested == (i >= t)
        assert s.tray_in_rack == (i >= ins)
        if s.tray_serving:
            assert s.tray_tested and s.tray_in_rack
            assert s.internal_mates == len(INTERNAL)
            assert s.edge_mates == len(RACK_MATES) and s.faceplate_cables == len(FACEPLATE)


def test_the_edge_is_counted_apart_and_is_not_cable_free():
    """Four rack mates at insertion, nine faceplate cables after: the zero
    is about the tray, and the cables outside it are shown."""
    trace = simulate()
    ins, fab = _first(trace, "insert"), _first(trace, "fabric")
    assert trace[ins - 1].edge_mates == 0 and trace[ins].edge_mates == 4
    assert trace[fab - 1].faceplate_cables == 0 and trace[fab].faceplate_cables == 9
    assert all(c.join == "cable" for c in FACEPLATE)
    assert trace[fab].internal_cables_in_tray == 0
    assert "fabric" in trace[fab].active_regions
    assert {"rack-busbar", "rack-spine", "rack-coolant"} <= set(trace[ins].active_regions)


def test_coolant_is_joined_before_the_tray_serves():
    trace = simulate()
    for s in trace:
        if s.tray_serving:
            assert "edge-coolant" in s.mated_connections
            assert {f"fluid-{m}" for m in MODULE_IDS} <= set(s.mated_connections)


def test_service_disturbs_only_the_failed_module_and_its_two_mates():
    """A bay module leaves with its IO mate, its liquid mate and the
    faceplate cables on its own face, and nothing else moves."""
    trace = simulate()
    fault, svc, back = (trace[_first(trace, p)] for p in ("fault", "service", "returned"))
    assert fault.mated_connections == trace[_first(trace, "run")].mated_connections
    gone = set(fault.mated_connections) - set(svc.mated_connections)
    assert gone == {c.id for c in CONNECTIONS if c.source == SERVICED}
    assert {f"mate-{SERVICED}", f"fluid-{SERVICED}"} <= gone and len(gone) == 6
    assert svc.internal_mates == 8 and svc.faceplate_cables == 5 and svc.parts_seated == 5
    assert sorted(back.mated_connections) == sorted(fault.mated_connections)
    assert back.internal_mates == 10 and back.mates_made_total == 12
    assert svc.mates_disturbed == back.mates_disturbed == disturbed(SERVICED, "midplane") == 2
    assert svc.cf_cables_disturbed == disturbed(SERVICED, "cabled") == 2
    assert svc.cf_hoses_disturbed == hoses_disturbed(SERVICED, "cabled") == 2
    assert SERVICED in svc.active_regions


def test_service_time_is_the_same_model_run_on_one_module():
    trace = simulate()
    for s in trace:
        if s.phase not in ("service", "returned"):
            assert s.service_seconds == 0 and s.cf_service_seconds == 0
            assert s.mates_disturbed == 0 and s.cf_cables_disturbed == 0
            assert s.cf_hoses_disturbed == 0
    svc, back = (trace[_first(trace, p)] for p in ("service", "returned"))
    assert svc.service_seconds == SEAT_SECONDS == 20
    assert back.service_seconds == 2 * SEAT_SECONDS == 40
    assert svc.cf_service_seconds == SEAT_SECONDS + 2 * CABLE_SECONDS + 2 * HOSE_SECONDS == 490
    assert back.cf_service_seconds == 980
    assert service_seconds(SERVICED, "cabled", 2) == 2 * service_seconds(SERVICED, "cabled", 1)
    assert back.cf_service_seconds > 20 * back.service_seconds


def test_the_tray_is_drained_while_it_is_serviced():
    trace = simulate()
    serving = [s.phase for s in trace if s.tray_serving]
    assert serving == ["run", "returned"]


def test_the_signature_step_is_run():
    trace = simulate()
    s = trace[_first(trace, "run")]
    assert s.label == "Running: no cable inside the tray"
    assert s.internal_cables_in_tray == 0 and s.internal_mates == 10
    assert (s.cf_internal_cables, s.cf_internal_hoses) == (10, 10)
    assert set(s.active_regions) == {r.id for r in ANATOMY.regions}


def test_camel_case_wire_format():
    data = simulate()[-1].model_dump(by_alias=True)
    for key in ("internalCablesInTray", "cfInternalCables", "cfInternalHoses",
                "internalMates", "matesMadeTotal", "edgeMates", "faceplateCables",
                "assemblySeconds", "cfAssemblySeconds", "serviceSeconds",
                "cfServiceSeconds", "matesDisturbed", "cfCablesDisturbed",
                "cfHosesDisturbed",
                "matedConnections", "trayInRack", "elapsedSeconds", "cycleCost"):
        assert key in data, key


# --- DCI-111: the counterfactual as drawable ghosts, and unverified mates ----

def _strands(ghosts, kind: str) -> int:
    return sum(g.count for g in ghosts if g.kind == kind)


def test_ghost_strands_equal_the_counterfactual_counters_on_every_step():
    """The drawing's identity: the dashed cables and hoses add up to the two
    counterfactual counters, and every ghost names a mated internal join."""
    for s in simulate():
        assert _strands(s.cf_ghosts, "cable") == s.cf_internal_cables, s.phase
        assert _strands(s.cf_ghosts, "hose") == s.cf_internal_hoses, s.phase
        for g in s.cf_ghosts:
            assert CONN[g.connection].scope == "internal"
            assert g.connection in s.mated_connections
            c = CONN[g.connection]
            assert g.kind == ("cable" if c.carrier == "electrical" else "hose")
        assert len({(g.connection, g.kind) for g in s.cf_ghosts}) == len(s.cf_ghosts)


def test_ghosts_follow_the_seating_schedule():
    """None before a module is seated, never empty from ``compute`` on, ten
    cables and ten hoses once the front bays are in, and the pulled bay's
    four strands leave with it."""
    trace = simulate()
    by = {s.phase: s for s in trace}
    assert by["kit"].cf_ghosts == [] and by["midplane"].cf_ghosts == []
    for s in trace[_first(trace, "compute"):]:
        assert s.cf_ghosts, s.phase
    assert (_strands(by["frontbays"].cf_ghosts, "cable"), _strands(by["frontbays"].cf_ghosts, "hose")) == (10, 10)
    assert (_strands(by["service"].cf_ghosts, "cable"), _strands(by["service"].cf_ghosts, "hose")) == (8, 8)
    assert all(CONN[g.connection].source != SERVICED for g in by["service"].cf_ghosts)
    assert (_strands(by["returned"].cf_ghosts, "cable"), _strands(by["returned"].cf_ghosts, "hose")) == (10, 10)


def test_the_midplane_design_has_no_ghosts():
    """The same function under the design that is built returns nothing:
    a ghost is only ever the cabled design's."""
    for s in simulate():
        assert engine.ghosts(s.mated_connections, "midplane") == []


def test_disturbed_ghosts_are_the_serviced_module_and_match_the_counters():
    for s in simulate():
        assert _strands(s.cf_ghosts_disturbed, "cable") == s.cf_cables_disturbed, s.phase
        assert _strands(s.cf_ghosts_disturbed, "hose") == s.cf_hoses_disturbed, s.phase
        assert all(CONN[g.connection].source == SERVICED for g in s.cf_ghosts_disturbed)
        assert bool(s.cf_ghosts_disturbed) == (s.phase in ("service", "returned"))


def test_unverified_mates_empty_at_the_test_and_two_after_the_swap():
    """Every mated internal join before the test, none from the test to the
    pull, and exactly the replacement's two at ``returned``: the trace has
    no re-test step, so they stay unverified to its end."""
    trace = simulate()
    t = _first(trace, "test")
    for s in trace[:t]:
        internal = [cid for cid in s.mated_connections if CONN[cid].scope == "internal"]
        assert s.unverified_mates == internal, s.phase
    for s in trace[t:_first(trace, "returned")]:
        assert s.unverified_mates == [], s.phase
    last = trace[-1]
    assert last.phase == "returned"
    assert sorted(last.unverified_mates) == sorted(c.id for c in INTERNAL if c.source == SERVICED)
    assert len(last.unverified_mates) == last.mates_disturbed == 2
    for s in trace:
        assert set(s.unverified_mates) <= set(s.mated_connections)


def test_the_new_fields_change_no_existing_number():
    """With the three DCI-111 keys removed, the trace is what it was: the
    digest of every other field is pinned here from before the change."""
    import hashlib
    import json

    drop = {
        "cf_ghosts", "cf_ghosts_disturbed", "unverified_mates",
        "cycles_used_max", "cycles_rated",  # DCI-254
    }
    rows = [{k: v for k, v in s.model_dump().items() if k not in drop} for s in simulate()]
    digest = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    assert digest == PRE_DCI_111_DIGEST
