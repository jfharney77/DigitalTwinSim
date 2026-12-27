"""The broken-reference failure scenario (app/scenarios.py), in the house
style: full-trace assertions, and the HTTP layer only for the endpoint
checks at the bottom.

The happy trace proves nobody overwrites anybody's file while a value is
set, overridden and restored. This one takes a referenced file away and
checks that the stage still composes and that the same counter stays zero.
"""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.engine import ASSET, CAD_TOOL, LAYOUT, ROOT, SIM, SIM_SPEED, simulate
from app.leveling import resolve
from app.main import app
from app.scenarios import (
    BYSTANDERS,
    PHASE_ORDER,
    SCENARIO,
    SCENARIO_ID,
    SCENARIOS,
    simulate_broken_reference,
    unresolved,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

# sha256 of the happy path's trace as served at reading levels 1, 3 and 5,
# taken before this scenario was written.
HAPPY_SHA256 = {
    1: "85b9df39933e93882facb05486e7daade682da8bd890c3178fc14d4f4dbe4cd5",
    3: "8ada589ea8a0dc9a9203ba0519bd23deda20b44a947b5b633ff5e2f7dd6f53cd",
    5: "ab4eb0eaaad7957be137995b616df001cd166b8729b537e4f7530f807ca902d7",
}
HAPPY_KEYS = ["trace", "viz"]


def _digest(trace) -> str:
    blob = json.dumps(trace, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


def _phase(name: str):
    return next(s for s in simulate_broken_reference() if s.phase == name)


def _digests(state) -> dict[str, str]:
    return {f.layer: f.digest for f in state.files}


# --- the shared invariants ---------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(simulate_broken_reference(), PROFILE)
    assert_deterministic(simulate_broken_reference)


def test_the_scenario_module_is_as_pure_as_the_engine():
    import app.scenarios as scenarios_module

    assert_engine_is_pure(scenarios_module, also_ban=("random",))


# --- the happy path is untouched ----------------------------------------------


def test_the_happy_path_is_byte_identical_to_before():
    client = TestClient(app)
    for level, want in HAPPY_SHA256.items():
        body = client.get(f"/api/compose?level={level}").json()
        assert sorted(body) == HAPPY_KEYS, "the happy response gained or lost a key"
        assert _digest(body["trace"]) == want, f"level {level}"
        assert "unresolvedReferences" not in body["trace"][0]
    assert client.get("/api/compose").json() == client.get("/api/compose?scenario=compose").json()
    assert len(simulate()) == 9


# --- what must hold because the referenced file is missing ----------------------


def test_the_stage_composes_without_the_missing_file():
    """Composition does not fail: every step has a stage, a value for the
    watched attribute, and a ledger whose opinion counts still add up."""
    for s in simulate_broken_reference():
        assert ROOT in s.layers_on_stage
        assert s.composed_max_speed == SIM_SPEED and s.winning_layer == SIM
        assert s.opinions_authored == s.values_resolved + s.opinions_shadowed + s.opinions_ignored
        assert s.values_resolved > 0 and s.prims_on_stage > 0
        assert sum(1 for o in s.opinions if o.wins) == 1
    for name in ("missing", "reads"):
        s = _phase(name)
        assert ASSET not in s.layers_on_disk and ASSET not in s.layers_on_stage
        assert [o.layer for o in s.opinions] == [SIM], "only the surviving opinion is left"


def test_the_unresolved_reference_is_counted_from_the_layers():
    """Recount it here from what is on disk: a reference whose target file
    is not there. One while the file is away, none before or after."""
    trace = simulate_broken_reference()
    assert [s.unresolved_references for s in trace] == [0, 1, 1, 0]
    assert [s.missing_files for s in trace] == [[], [ASSET], [ASSET], []]
    for s in trace:
        staged_has_reference = LAYOUT in s.layers_on_stage
        assert staged_has_reference
        assert s.unresolved_references == (0 if ASSET in s.layers_on_disk else 1)
    assert unresolved({}) == []


def test_what_only_the_missing_file_said_is_gone_and_nothing_else():
    whole, broken = _phase("composed"), _phase("missing")
    assert whole.composed_mass_kg == 250.0 and broken.composed_mass_kg is None
    assert whole.prims_on_stage == 5 and broken.prims_on_stage == 4
    assert whole.values_resolved == 7 and broken.values_resolved == 5
    # The asset held four opinions; with it gone, exactly those are gone.
    assert whole.opinions_authored - broken.opinions_authored == 4
    restored = _phase("restored")
    assert (restored.composed_mass_kg, restored.prims_on_stage, restored.values_resolved) == (250.0, 5, 7)


def test_no_weaker_file_is_rewritten():
    """The counter this twin exists for stays at zero, and the proof is in
    the digests: the three other files are byte-identical at every step."""
    trace = simulate_broken_reference()
    first = _digests(trace[0])
    for s in trace:
        assert s.source_layers_modified_by_others == 0
        now = _digests(s)
        for lid in BYSTANDERS:
            assert now[lid] == first[lid], f"{lid} changed at {s.phase}"
        if s.step > 0:
            assert not any(f.changed for f in s.files if f.layer in BYSTANDERS)
    assert _digests(trace[-1])[ASSET] == first[ASSET], "the file came back as it left"


def test_every_write_was_by_the_files_owner():
    trace = simulate_broken_reference()
    # Four files written, one moved away by its owner, one put back.
    assert [s.edits_by_owner for s in trace] == [4, 5, 5, 6]
    owners = {f.layer: f.owner for f in trace[0].files}
    assert owners[ASSET] == CAD_TOOL
    assert all(s.file_conversions == 0 for s in trace)
    assert trace[-1].exports_to_usd == 1


def test_the_step_where_a_tool_reads_changes_nothing_on_disk():
    missing, reads = _phase("missing"), _phase("reads")
    assert _digests(missing) == _digests(reads)
    assert reads.edits_by_owner == missing.edits_by_owner


def test_the_new_prose_is_leveled_and_the_levels_differ():
    for s in simulate_broken_reference():
        novice, standard, expert = (resolve(s.description, n) for n in (1, 3, 5))
        assert len({novice, standard, expert}) == 3, s.phase
        assert len(novice) > len(expert), s.phase


def test_the_scenario_says_what_is_documented_and_what_is_not():
    assert "Documented" in SCENARIO.basis and "twin's reading" in SCENARIO.basis
    assert SCENARIO.sources


# --- the endpoints -------------------------------------------------------------


def test_the_endpoint_serves_the_scenario_lists_it_and_404s_an_unknown_id():
    client = TestClient(app)
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    # The variants-and-payloads scenario (tests/test_variants.py) follows.
    assert ids[:2] == [s.id for s in SCENARIOS] == ["compose", SCENARIO_ID]
    body = client.get(f"/api/compose?scenario={SCENARIO_ID}").json()
    assert body["scenario"]["id"] == SCENARIO_ID
    assert [s["phase"] for s in body["trace"]] == PHASE_ORDER
    assert body["trace"][1]["unresolvedReferences"] == 1
    assert body["trace"][1]["sourceLayersModifiedByOthers"] == 0
    assert client.get("/api/compose?scenario=no-such").status_code == 404
    for level in (1, 3, 5):
        assert client.get(f"/api/compose?scenario={SCENARIO_ID}&level={level}").status_code == 200
