"""The side-by-side view's counterfactual map (future_enhancements/12)."""

from __future__ import annotations

from fastapi.testclient import TestClient

import app.counterfactual as counterfactual_module
from app.anatomy import ANATOMY
from app.counterfactual import COUNTERFACTUAL, GHOSTS
from app.engine import CF_DIMM_SLOTS, MEMS, simulate
from app.main import app
from twinkit.compare import counterfactual_problems
from twinkit.testing import assert_engine_is_pure


def test_the_counterfactual_map_lines_up_with_the_twins_own():
    assert counterfactual_problems(
        ANATOMY, COUNTERFACTUAL.anatomy, COUNTERFACTUAL.lit_with, trace=simulate()
    ) == []


def test_every_promoted_part_lights_on_some_step_and_not_on_the_first():
    """The right pane must change with the cursor: each promoted part is dark
    at step 0 and lit somewhere, by the trace or through lit_with."""
    trace = simulate()
    base = {r.id: r for r in ANATOMY.regions}
    promoted = []
    for region in COUNTERFACTUAL.anatomy.regions:
        if base[region.id].kind != "ghost":
            continue
        promoted.append(region.id)
        sources = {region.id, *COUNTERFACTUAL.lit_with.get(region.id, [])}
        lit = [bool(sources & set(s.active_regions)) for s in trace]
        assert not lit[0] and any(lit), region.id
    assert promoted == GHOSTS


def test_the_slots_drawn_on_the_right_are_the_engines_count():
    """The promoted labels carry the slot count, and together they are the
    trace's cf_dimm_slots; the trace's own dimm_slots stays zero."""
    other = {r.id: r for r in COUNTERFACTUAL.anatomy.regions}
    counts = [int(other[g].label.split()[0]) for g in GHOSTS]
    assert sum(counts) == CF_DIMM_SLOTS
    for s in simulate():
        assert s.cf_dimm_slots == CF_DIMM_SLOTS and s.dimm_slots == 0, s.step
    for g in GHOSTS:
        assert other[g].kind == "memory" and not other[g].on_module, g


def test_the_other_node_has_no_memory_on_the_processor_board():
    """The four LPDDR5X banks are dashed and off the outline on the right,
    and its only memory is the promoted slots."""
    other = {r.id: r for r in COUNTERFACTUAL.anatomy.regions}
    for bank in MEMS:
        assert other[bank].kind == "ghost" and not other[bank].on_module, bank
        assert "not here" in other[bank].label, bank
    memory = [r.id for r in COUNTERFACTUAL.anatomy.regions if r.kind == "memory"]
    assert memory == GHOSTS


def test_the_note_says_what_the_right_hand_map_is():
    note = COUNTERFACTUAL.note
    assert "not a product" in note and "NVIDIA" in note and "one-fifth" in note
    assert "—" not in note


def test_the_module_is_pure():
    assert_engine_is_pure(counterfactual_module)


def test_the_endpoint_serves_it_and_the_trace_is_untouched():
    client = TestClient(app)
    body = client.get("/api/counterfactual").json()
    assert body["title"] and body["baseTitle"] and body["note"] and body["moduleCaption"]
    assert [r["id"] for r in body["anatomy"]["regions"]] == [r.id for r in ANATOMY.regions]
    assert client.get("/api/counterfactual?level=1").status_code == 200
    assert "counterfactual" not in client.get("/api/anatomy").json()
