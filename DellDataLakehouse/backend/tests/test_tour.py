"""The narrated tour, checked against this twin's own map and trace. The
shared rules live in ``twinkit.testing.assert_tour_invariants``; what stays
here is the Data Lakehouse's."""

from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

import app.tour
from app.anatomy import ANATOMY
from app.engine import GHOST, simulate
from app.leveling import LEVELS, registry
from app.main import app as api
from app.tour import SIGNATURE_STEP_ID, TOUR_RESPONSE, build_tour, layer_map
from twinkit.testing import assert_deterministic, assert_tour_invariants

PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
TOUR = TOUR_RESPONSE.tour
STEPS = {s.id: s for s in TOUR.steps}
WORKERS = {r.id for r in ANATOMY.regions if r.kind == "worker"}
SOURCES = {
    r.id for r in ANATOMY.regions
    if r.kind in {"lake", "objectstore", "database", "files"}
}


def test_tour_invariants():
    assert_tour_invariants(
        TOUR_RESPONSE,
        ANATOMY,
        simulate(),
        SIGNATURE_STEP_ID,
        module=app.tour,
        public_dir=PUBLIC,
    )


def test_tour_is_deterministic():
    assert_deterministic(lambda: build_tour(ANATOMY))


def test_whole_map_first_and_last():
    steps = TOUR.steps
    assert 6 <= len(steps) <= 10
    for step in (steps[0], steps[-1]):
        assert step.layer_reveal == 0
        assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)


def test_the_signature_step_pins_the_closed_ledger():
    """The narration and the trace say the same thing at the same moment:
    the ledger closed, most rows left at the source, nothing copied."""
    trace = simulate()
    step = STEPS[SIGNATURE_STEP_ID]
    state = trace[step.trace_cursor]
    assert state.label == "Ledger closed: 4,910 GB at rest, 138 GB moved, 0 copied"
    assert state.copied_to_warehouse_gb == 0
    assert (
        state.rows_left_at_source_m + state.rows_moved_to_engine_m
        == state.rows_in_scope_m
    )
    assert state.rows_left_at_source_m > state.rows_moved_to_engine_m
    assert SOURCES <= set(step.region_ids)
    assert step.layer_reveal == max(layer_map(ANATOMY).values())
    # The signature shows the whole path, client to sources.
    assert (step.camera.w, step.camera.h) == (ANATOMY.width, ANATOMY.height)


def test_the_tour_never_lights_the_warehouse_copy():
    """The ghost is on screen and never spotlit, in the tour as in the
    trace; and it is on the deepest layer, so the peel never fades it."""
    for step in TOUR.steps:
        assert GHOST not in step.region_ids, step.id
    layers = layer_map(ANATOMY)
    assert layers[GHOST] == max(layers.values())


def test_the_longest_stage_gets_a_beat():
    trace = simulate()
    longest = max(range(len(trace)), key=lambda i: trace[i].cycle_cost)
    step = STEPS["one-source-ships-everything"]
    assert longest == step.trace_cursor
    assert "src-files" in step.region_ids
    assert trace[longest].rows_left_at_source_m == trace[longest - 1].rows_left_at_source_m


def test_the_pushdown_beat_precedes_every_scan_beat():
    trace = simulate()
    ids = [s.id for s in TOUR.steps]
    push = ids.index("predicates-go-out")
    assert trace[STEPS["predicates-go-out"].trace_cursor].phase == "pushdown"
    for sid in ("metadata-prunes", "source-filters-itself", "one-source-ships-everything"):
        assert ids.index(sid) > push
        assert trace[STEPS[sid].trace_cursor].phase == "scan"


def test_each_scan_beat_lights_what_its_trace_step_lights():
    trace = simulate()
    for sid in ("metadata-prunes", "source-filters-itself", "one-source-ships-everything"):
        step = STEPS[sid]
        active = set(trace[step.trace_cursor].active_regions)
        assert set(step.region_ids) <= active, sid
        assert "network" in step.region_ids


def test_the_join_beat_lights_no_source():
    trace = simulate()
    step = STEPS["join-at-the-engine"]
    assert trace[step.trace_cursor].phase == "join"
    assert not SOURCES & set(step.region_ids)
    assert WORKERS <= set(step.region_ids)


def test_workers_are_lit_as_a_set():
    for step in TOUR.steps:
        lit = WORKERS & set(step.region_ids)
        assert not lit or lit == WORKERS, step.id


def test_every_script_is_authored_at_one_three_and_five():
    reg = registry()
    for step in TOUR.steps:
        variants = reg.get(step.script)
        assert variants is not None, f"{step.id}: script is not wrapped in L()"
        assert {1, 3, 5} <= set(variants), f"{step.id}: levels {sorted(variants)}"
        assert len(variants[1]) > len(variants[5]), step.id


def test_endpoint_serves_the_tour_at_every_level():
    client = TestClient(api)
    base = client.get("/api/tour").json()
    assert base["tour"]["steps"][0]["id"] == "three-places-one-question"
    assert set(base["layers"]) == {r.id for r in ANATOMY.regions}
    assert base["mapWidth"] == ANATOMY.width
    scripts = {}
    for level in LEVELS:
        body = client.get(f"/api/tour?level={level}").json()
        assert [s["id"] for s in body["tour"]["steps"]] == list(STEPS)
        scripts[level] = [s["script"] for s in body["tour"]["steps"]]
        assert all(text.strip() for text in scripts[level])
    assert scripts[3] == [s.script for s in TOUR.steps]
    assert scripts[1] != scripts[5]


def _overlap(cam, r) -> float:
    w = min(cam.x + cam.w, r.x + r.w) - max(cam.x, r.x)
    h = min(cam.y + cam.h, r.y + r.h) - max(cam.y, r.y)
    return max(w, 0) * max(h, 0)


def test_every_lit_region_is_on_camera():
    """A beat never spotlights something the camera cannot see: at least a
    fifth of every lit region sits inside the frame."""
    boxes = {r.id: r for r in ANATOMY.regions}
    for step in TOUR.steps:
        for rid in step.region_ids:
            r = boxes[rid]
            assert _overlap(step.camera, r) >= (r.w * r.h) / 5 - 1e-6, (step.id, rid)


def test_the_tour_says_the_numbers_are_illustrative():
    client = TestClient(api)
    for level in (1, 3):
        body = client.get(f"/api/tour?level={level}").json()
        last = body["tour"]["steps"][-1]["script"]
        assert "illustrative" in last or "made-up" in last, level


def test_api_endpoints_answer():
    client = TestClient(api)
    assert client.get("/api/health").json() == {"status": "ok"}
    body = client.get("/api/query?level=5").json()
    assert body["trace"][-1]["copiedToWarehouseGb"] == 0
    assert body["trace"][-1]["warehouseCopyAvoidedGb"] == 4_910
    assert [row["pushdown"] for row in body["ledger"]] == [True, True, False]
    assert "JOIN" in body["sql"]
    assert body["introTitle"].strip() and body["intro"].strip()
    for path in ("/api/anatomy", "/api/catalog", "/api/usecases", "/api/levels"):
        assert client.get(path).status_code == 200, path
