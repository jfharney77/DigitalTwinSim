"""The placement planner (duet_claw_improvements/DCI-049): pure rules over
the anatomy's tables, checked against brute force, and its HTTP edge.

Nothing here may move the trace: ``tests/test_scenarios.py`` pins the happy
path by digest and ``engine.py`` does not import the planner.
"""

from __future__ import annotations

import ast
import itertools
import pathlib

import pytest
from fastapi.testclient import TestClient

import app.engine as engine_module
import app.plan_view as plan_view_module
import app.planner as planner_module
from app.anatomy import (
    LAYOUT,
    MAX_INSTANCES,
    MEMORY_SLICES,
    PLACEMENTS,
    PROFILES,
    SM_SLICES,
    SUPPORTED,
)
from app.leveling import registry
from app.main import app
from app.models import MAX_PLAN_REQUESTS
from app.plan_view import EXAMPLES, PLAN_OPTIONS, plan_response
from app.planner import (
    check,
    first_fit,
    fits,
    plan,
    refusal,
    shown_supported,
    stranded,
    why_not,
)
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)
NAMES = sorted(PROFILES)
DRAWN = [(v["profile"], v["start"]) for v in LAYOUT.values()]


def _raw_fits(layout) -> bool:
    """Rules 1 to 3 only, written independently of ``planner.check``: listed
    starts, disjoint memory spans inside the GPU, SM slices within seven."""
    cells = []
    for profile, start in layout:
        if start not in PLACEMENTS[profile]:
            return False
        cells += list(range(start, start + PROFILES[profile]["mem"]))
    return (
        len(cells) == len(set(cells))
        and all(0 <= c < MEMORY_SLICES for c in cells)
        and sum(PROFILES[p]["sm"] for p, _ in layout) <= SM_SLICES
    )


def _every_layout(mix):
    """Every assignment of a listed start to each profile of ``mix``."""
    return (
        list(zip(mix, starts))
        for starts in itertools.product(*(PLACEMENTS[p] for p in mix))
    )


def _multisets(most: int):
    for k in range(most + 1):
        yield from itertools.combinations_with_replacement(NAMES, k)


# --- purity -------------------------------------------------------------------


def test_the_planner_modules_are_pure():
    assert_engine_is_pure(planner_module)
    assert_engine_is_pure(plan_view_module)


def test_the_engine_does_not_import_the_planner():
    """The trace cannot depend on it."""
    tree = ast.parse(pathlib.Path(engine_module.__file__).read_text(encoding="utf-8"))
    imported = {
        node.module
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module
    }
    assert "planner" not in imported and "plan_view" not in imported


# --- the supported list, as transcribed from NVIDIA's H100 diagram -----------


def test_the_supported_list_is_the_diagrams_nineteen_rows():
    assert len(SUPPORTED) == 19
    assert len(set(SUPPORTED)) == 19
    assert SUPPORTED[0] == (7,) and SUPPORTED[-1] == (1,) * 7
    assert SUPPORTED[11] == (2, 2, 2, 1), "config 12, the drawn layout's shape"
    for row in SUPPORTED:
        assert set(row) <= {p["sm"] for p in PROFILES.values()}
    # Every row fills the seven compute slices except the three the diagram
    # draws with the last slice grey.
    short = [i + 1 for i, row in enumerate(SUPPORTED) if sum(row) < SM_SLICES]
    assert short == [5, 6, 7]
    assert all(sum(row) == SM_SLICES - 1 for row in SUPPORTED[4:7])
    assert MAX_INSTANCES == MAX_PLAN_REQUESTS == 7


def test_every_diagram_row_can_be_placed_under_the_placement_table():
    """Reconciling the two sources. The diagram is in compute slices and the
    placement listing in memory slices, so only the mix is compared: every
    row, read with 1g.10gb for a "1", has a layout under ``PLACEMENTS``."""
    by_sm = {7: "7g.80gb", 4: "4g.40gb", 3: "3g.40gb", 2: "2g.20gb", 1: "1g.10gb"}
    for number, row in enumerate(SUPPORTED, start=1):
        mix = [by_sm[size] for size in row]
        assert plan(mix) is not None, f"config {number}"


def test_one_diagram_row_cannot_be_read_left_to_right_as_memory_positions():
    """Recorded, not hidden: config 18 draws its 2g instance last, in compute
    slices 5 and 6. Laid out left to right in memory slices that 2g would
    start at position 5, which the A100 listing does not offer (0, 2, 4).
    Every other row can be laid out left to right. The planner therefore
    treats the diagram as a list of mixes, not of positions."""
    by_sm = {7: "7g.80gb", 4: "4g.40gb", 3: "3g.40gb", 2: "2g.20gb", 1: "1g.10gb"}

    def left_to_right(row) -> bool:
        edge = 0
        for size in row:
            profile = by_sm[size]
            starts = [s for s in PLACEMENTS[profile] if s >= edge]
            if not starts:
                return False
            edge = min(starts) + PROFILES[profile]["mem"]
        return edge <= MEMORY_SLICES

    failing = [n for n, row in enumerate(SUPPORTED, start=1) if not left_to_right(row)]
    assert failing == [18]


def test_shown_supported_is_containment_in_a_row_and_one_kind_of_1g():
    assert shown_supported([])
    assert shown_supported(["4g.40gb", "3g.40gb"])
    assert shown_supported(["2g.20gb", "2g.20gb", "2g.20gb", "1g.20gb"])
    assert shown_supported(["1g.10gb"] * 7)
    assert not shown_supported(["3g.40gb", "3g.40gb", "1g.10gb"]), "no row is 3 + 3 + 1"
    assert not shown_supported(["7g.80gb", "1g.10gb"])
    assert not shown_supported(["1g.10gb", "1g.20gb"]), "the diagram cannot show it"
    assert not shown_supported(["4g.40gb", "4g.40gb"])


# --- fits ----------------------------------------------------------------------


def test_the_drawn_layout_fits():
    assert fits(DRAWN)
    assert check(DRAWN) is None


def test_fits_refuses_each_rule_by_name():
    assert check([("9g.90gb", 0)]) == "unknown"
    assert check([("4g.40gb", 4)]) == "start"
    assert check([("2g.20gb", 0), ("1g.10gb", 1)]) == "overlap"
    assert check([("1g.10gb", 3), ("1g.10gb", 3)]) == "overlap"
    assert check([("1g.20gb", 0), ("1g.10gb", 2)]) == "unsupported"
    assert not fits([("4g.40gb", 0), ("3g.40gb", 0)])
    assert fits([("4g.40gb", 0), ("3g.40gb", 4)])
    assert fits([])


def test_fits_is_the_slice_rules_and_the_supported_list_and_nothing_else():
    """Against brute force, for every layout of every mix of up to four
    profiles: ``fits`` is exactly the independent slice check and membership
    in the supported list."""
    seen = 0
    for mix in _multisets(4):
        for layout in _every_layout(mix):
            seen += 1
            want = _raw_fits(layout) and shown_supported(list(mix))
            assert fits(layout) == want, layout
    assert seen > 5_000


def test_no_layout_outside_the_supported_list_is_ever_valid():
    """The acceptance criterion. Some layouts pass the slice rules and are
    not shown as supported; ``fits`` refuses every one of them, and they are
    exactly the layouts that hold both 1g profiles."""
    refused_by_source = []
    for mix in _multisets(5):
        for layout in _every_layout(mix):
            if _raw_fits(layout) and not shown_supported(list(mix)):
                assert not fits(layout)
                assert check(layout) == "unsupported"
                refused_by_source.append(mix)
    assert refused_by_source
    for mix in refused_by_source:
        assert {"1g.10gb", "1g.20gb"} <= set(mix), mix


# --- the worked cases ---------------------------------------------------------


def test_small_then_large_strands_the_gpu_and_the_planner_fits_both():
    requests = ["1g.10gb", "4g.40gb"]
    assert first_fit(requests) == [("1g.10gb", 0), None]
    assert plan(requests) == [("1g.10gb", 6), ("4g.40gb", 0)]
    assert refusal([("1g.10gb", 0)], "4g.40gb") == "placement"


def test_two_then_four():
    requests = ["2g.20gb", "4g.40gb"]
    assert first_fit(requests) == [("2g.20gb", 0), None]
    assert plan(requests) == [("2g.20gb", 4), ("4g.40gb", 0)]


def test_a_mix_first_fit_places_without_help():
    requests = ["1g.20gb", "1g.20gb", "3g.40gb"]
    assert first_fit(requests) == [("1g.20gb", 0), ("1g.20gb", 2), ("3g.40gb", 4)]
    assert plan(requests) == [("1g.20gb", 6), ("1g.20gb", 4), ("3g.40gb", 0)]


def test_the_control_case_no_planner_can_make_room():
    requests = ["1g.10gb", "3g.40gb", "3g.40gb"]
    assert first_fit(requests) == [("1g.10gb", 0), ("3g.40gb", 4), None]
    assert plan(requests) is None
    assert why_not(requests) == "memory"
    # Not an ordering problem: no order of these three fits either.
    for order in itertools.permutations(requests):
        assert None in first_fit(list(order))


def test_the_planner_reproduces_nvidias_own_a100_placements():
    """NVIDIA's guide, getting started, "Instance Geometry", on an
    A100-40GB (same slice counts, smaller memory per slice). Example 1:
    ``-cgi 19,14,5`` (1g, 2g, 4g) is listed afterwards at 6:1, 4:2 and 0:4.
    Example 2's working order is listed with the 3g at 4:4, the 2g at 2:2
    and the 1g instances at 0:1 and 1:1. The planner's layouts are the
    same; first-fit's, for example 1, are not."""
    assert plan(["1g.10gb", "2g.20gb", "4g.40gb"]) == [
        ("1g.10gb", 6), ("2g.20gb", 4), ("4g.40gb", 0),
    ]
    assert first_fit(["1g.10gb", "2g.20gb", "4g.40gb"])[0] == ("1g.10gb", 0)
    assert sorted(plan(["3g.40gb", "1g.10gb", "2g.20gb", "1g.10gb"])) == sorted([
        ("3g.40gb", 4), ("1g.10gb", 0), ("2g.20gb", 2), ("1g.10gb", 1),
    ])


# --- plan is exact ------------------------------------------------------------


def test_every_layout_plan_returns_fits_and_keeps_request_order():
    for mix in _multisets(MAX_INSTANCES):
        for requests in {mix, mix[::-1]}:
            layout = plan(list(requests))
            if layout is not None:
                assert fits(layout), requests
                assert [p for p, _ in layout] == list(requests)


def test_plan_finds_a_layout_whenever_one_exists():
    """Brute force over every listed start for every mix of up to four
    requests, in every order: ``plan`` answers exactly when a fitting
    layout exists, and never depends on the order asked."""
    fitting = 0
    for mix in _multisets(4):
        exists = any(fits(layout) for layout in _every_layout(mix))
        fitting += exists
        for order in set(itertools.permutations(mix)):
            assert (plan(list(order)) is not None) == exists, order
    assert 0 < fitting < sum(1 for _ in _multisets(4))


def test_a_mix_that_adds_up_and_is_shown_supported_always_places():
    """Under these tables no whole mix fails on position alone: position
    strands only what is asked after something else is already in place."""
    for mix in _multisets(MAX_INSTANCES):
        assert why_not(list(mix)) in (None, "memory", "sm", "unsupported"), mix


def test_first_fit_never_beats_the_planner():
    for mix in _multisets(4):
        for order in set(itertools.permutations(mix)):
            naive = first_fit(list(order))
            placed = [p for p in naive if p is not None]
            assert fits(placed)
            if None not in naive:
                assert plan(list(order)) is not None


def test_plan_refuses_bad_input_without_raising():
    assert plan(["9g.90gb"]) is None
    assert plan(["1g.10gb"] * (MAX_INSTANCES + 1)) is None
    assert why_not(["9g.90gb"]) == "unknown"
    assert plan([]) == []


# --- stranded -----------------------------------------------------------------


def test_stranded_on_the_headline_case():
    left = stranded([("1g.10gb", 0)])
    assert left["free_memory_slices"] == 7
    assert left["free_sm_slices"] == 6
    assert "4g.40gb" not in left["creatable"]
    assert left["blocked_by_placement"] == ["4g.40gb"]
    assert left["creatable"] == ["1g.10gb", "2g.20gb", "3g.40gb"]
    reasons = {r["profile"]: r["reason"] for r in left["refused"]}
    assert reasons == {
        "1g.20gb": "unsupported", "4g.40gb": "placement", "7g.80gb": "memory",
    }


def test_stranded_agrees_with_fits_for_every_profile():
    for layout in ([], DRAWN, [("1g.10gb", 6)], [("3g.40gb", 0)], [("2g.20gb", 2)]):
        left = stranded(layout)
        for profile in PROFILES:
            can = any(fits([*layout, (profile, s)]) for s in PLACEMENTS[profile])
            assert (profile in left["creatable"]) == can, (layout, profile)
        assert left["free_memory_slices"] == len(left["free_memory_positions"])
    assert stranded(DRAWN)["creatable"] == []
    assert stranded([])["creatable"] == list(PROFILES)


# --- the payloads and the endpoint -------------------------------------------


def test_the_headline_response():
    r = plan_response(["1g.10gb", "4g.40gb"])
    assert r.verdict == "order"
    refused = r.first_fit.placements[1]
    assert (refused.start, refused.refusal, refused.outline_start) == (None, "placement", 0)
    assert r.first_fit.stranded.free_memory_slices == 7
    assert r.first_fit.stranded.blocked_by_placement == ["4g.40gb"]
    assert r.planner is not None and r.planner.refused == 0
    assert [(p.profile, p.start) for p in r.planner.placements] == [
        ("1g.10gb", 6), ("4g.40gb", 0),
    ]


def test_the_examples_cover_all_three_verdicts_and_are_computed():
    verdicts = {e.id: e.result.verdict for e in PLAN_OPTIONS.examples}
    assert verdicts == {
        "small-then-large": "order",
        "two-then-four": "order",
        "fits-either-way": "fits",
        "no-room": "cannot",
    }
    for (eid, _, requests), example in zip(EXAMPLES, PLAN_OPTIONS.examples):
        assert example.id == eid
        assert example.result == plan_response(requests)
    no_room = PLAN_OPTIONS.examples[-1].result
    assert no_room.planner is None and no_room.cannot_reason == "memory"


def test_a_response_never_shows_an_unsupported_mix_as_placed():
    for mix in _multisets(4):
        for order in set(itertools.permutations(mix)):
            r = plan_response(list(order))
            for side in (r.first_fit, r.planner):
                if side is None:
                    continue
                placed = [(p.profile, p.start) for p in side.placements if p.start is not None]
                assert fits(placed), order
                assert side.placed == len(placed)
                assert side.placed + side.refused == len(order)
            if r.verdict == "cannot":
                assert r.planner is None and r.cannot_reason and r.cannot_text
    mixed = plan_response(["1g.10gb", "1g.20gb"])
    assert mixed.verdict == "cannot" and mixed.cannot_reason == "unsupported"
    assert mixed.first_fit.placements[1].refusal == "unsupported"
    assert "not shown as supported by the source the twin read" in (
        mixed.first_fit.placements[1].refusal_text
    )


def test_the_options_come_from_the_anatomy():
    assert [p.name for p in PLAN_OPTIONS.profiles] == list(PROFILES)
    for p in PLAN_OPTIONS.profiles:
        assert p.starts == list(PLACEMENTS[p.name])
        assert (p.sm_slices, p.memory_slices) == (
            PROFILES[p.name]["sm"], PROFILES[p.name]["mem"],
        )
    assert PLAN_OPTIONS.max_requests == MAX_INSTANCES
    assert PLAN_OPTIONS.supported_configurations == len(SUPPORTED)
    assert (PLAN_OPTIONS.memory_slices, PLAN_OPTIONS.sm_slices) == (8, 7)


def test_the_scope_is_stated():
    assert "compute instances" in PLAN_OPTIONS.scope
    assert "not a model of the NVIDIA driver" in PLAN_OPTIONS.naive_note
    assert "not shown as supported by the source the twin read" in PLAN_OPTIONS.supported_note


def test_planner_prose_is_leveled_and_has_no_em_dashes():
    reg = registry()
    texts = [
        PLAN_OPTIONS.intro, PLAN_OPTIONS.naive_note, PLAN_OPTIONS.scope,
        PLAN_OPTIONS.supported_note,
        *plan_view_module.VERDICT_TEXT.values(),
        *plan_view_module.CANNOT_TEXT.values(),
    ]
    for text in texts:
        variants = reg[text]
        assert {1, 3, 5} <= set(variants), text
        assert len(variants[1]) > len(variants[3]) > len(variants[5]), text
        for variant in variants.values():
            assert "—" not in variant and "–" not in variant


def test_get_plan_serves_the_options_at_every_level():
    seen = {}
    for level in (1, 2, 3, 4, 5):
        r = client.get(f"/api/plan?level={level}")
        assert r.status_code == 200
        seen[level] = r.json()
    assert seen[3]["intro"] == PLAN_OPTIONS.intro
    assert seen[1]["intro"] != seen[3]["intro"] != seen[5]["intro"]
    # Numbers and layouts are the same at every level.
    for level in seen:
        assert seen[level]["profiles"] == seen[3]["profiles"]
        assert [e["result"]["firstFit"]["placements"] for e in seen[level]["examples"]] == [
            e["result"]["firstFit"]["placements"] for e in seen[3]["examples"]
        ]
    first = seen[3]["examples"][0]["result"]
    assert first["firstFit"]["stranded"]["freeMemorySlices"] == 7
    assert first["firstFit"]["stranded"]["blockedByPlacement"] == ["4g.40gb"]


def test_post_plan_answers_the_headline_case():
    r = client.post("/api/plan", json={"requests": ["1g.10gb", "4g.40gb"]})
    assert r.status_code == 200
    body = r.json()
    assert body["verdict"] == "order"
    assert body["firstFit"]["placements"][1]["start"] is None
    assert body["firstFit"]["placements"][1]["outlineStart"] == 0
    assert body["firstFit"]["stranded"]["freeMemorySlices"] == 7
    assert [p["start"] for p in body["planner"]["placements"]] == [6, 0]
    assert body == client.post(
        "/api/plan?level=3", json={"requests": ["1g.10gb", "4g.40gb"]}
    ).json()


@pytest.mark.parametrize(
    "body",
    [
        {"requests": ["9g.90gb"]},
        {"requests": ["1g.10gb", ""]},
        {"requests": ["1g.10gb"] * 8},
        {"requests": "1g.10gb"},
        {"requests": [7]},
    ],
)
def test_post_plan_validates_its_input(body):
    assert client.post("/api/plan", json=body).status_code == 422


def test_post_plan_accepts_an_empty_list_and_a_full_one():
    empty = client.post("/api/plan", json={"requests": []}).json()
    assert empty["verdict"] == "fits" and empty["firstFit"]["placed"] == 0
    assert empty["firstFit"]["stranded"]["creatable"] == list(PROFILES)
    full = client.post("/api/plan", json={"requests": ["1g.10gb"] * 7}).json()
    assert full["verdict"] == "fits" and full["firstFit"]["placed"] == 7
    assert full["firstFit"]["stranded"]["freeMemorySlices"] == 1
    assert full["firstFit"]["stranded"]["creatable"] == []


def test_the_static_dispatcher_answers_the_route_as_fastapi_does():
    """docs/STATIC_HOSTING.md: the hosted build answers a POST through
    ``twinkit.static_dispatch`` under Pyodide. Same body, same answer, and a
    bad body is a 422 there too."""
    from twinkit.static_dispatch import dispatch

    body = {"requests": ["2g.20gb", "4g.40gb"]}
    status, payload = dispatch(app, "POST", "/api/plan", {"level": "3"}, body)
    assert status == 200
    assert payload == client.post("/api/plan?level=3", json=body).json()
    assert dispatch(app, "POST", "/api/plan", {}, {"requests": ["nope"]})[0] == 422
    assert dispatch(app, "POST", "/api/plan", {}, {"requests": ["1g.10gb"] * 8})[0] == 422
    status, payload = dispatch(app, "GET", "/api/plan", {"level": "1"})
    assert status == 200 and payload == client.get("/api/plan?level=1").json()


def test_the_catalog_links_layouts_to_the_panel():
    from app.catalog import CATALOG

    layout = next(c for c in CATALOG if c.id == "layout")
    assert layout.link is not None and layout.link.href == "#plan"
    served = client.get("/api/catalog").json()
    assert next(c for c in served if c["id"] == "layout")["link"] == {
        "label": "Try a layout", "href": "#plan",
    }
