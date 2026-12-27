"""Geometry/data invariants for the MDA20 side elevation."""

from typing import get_args

from app import arm
from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}


def test_region_ids_unique():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))


def test_regions_within_bounds():
    for r in ANATOMY.regions:
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


def test_regions_positive_size():
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0, r.id


def test_regions_do_not_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            disjoint = (
                a.x + a.w <= b.x
                or b.x + b.w <= a.x
                or a.y + a.h <= b.y
                or b.y + b.h <= a.y
            )
            assert disjoint, f"{a.id} overlaps {b.id}"


def test_every_region_described():
    for r in ANATOMY.regions:
        assert r.description.strip(), r.id


def test_kinds_are_expected_set():
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS


def test_the_load_path_runs_left_to_right_from_desk_to_monitor():
    """The side elevation's order: each part starts at or right of the one
    before it, and the chain touches edge to edge from clamp to monitor."""
    chain = ["desk", "clamp", "lower-arm", "tension", "upper-arm", "tilt-head", "qr-plate", "monitor"]
    xs = [BY_ID[i].x for i in chain]
    assert xs == sorted(xs)
    for a, b in zip(chain, chain[1:]):
        assert BY_ID[a].x + BY_ID[a].w == BY_ID[b].x, (a, b)


def test_the_post_stands_on_the_clamp_and_the_clamp_is_on_the_desks_edge():
    desk, clamp, post = BY_ID["desk"], BY_ID["clamp"], BY_ID["post"]
    assert (post.x, post.w) == (clamp.x, clamp.w)
    assert post.y + post.h == clamp.y
    assert desk.x + desk.w == clamp.x
    assert clamp.y <= desk.y and desk.y + desk.h <= clamp.y + clamp.h


def test_the_moving_parts_envelopes_cover_the_whole_swing():
    """One unit is about a centimetre. The upper arm's block must hold the
    arm at both ends of its travel, and the head and plate travel with it."""
    upper, head, plate = BY_ID["upper-arm"], BY_ID["tilt-head"], BY_ID["qr-plate"]
    assert (upper.y, upper.h) == (head.y, head.h) == (plate.y, plate.h)
    travel_units = arm.SPEC.height_range_mm.value / 10.0
    assert upper.h >= travel_units
    shoulder = BY_ID["tension"]
    pivot_y = shoulder.y + shoulder.h / 2
    assert upper.y <= pivot_y - travel_units / 2 and pivot_y + travel_units / 2 <= upper.y + upper.h
    monitor = BY_ID["monitor"]
    assert monitor.h >= travel_units + 30, "a 30-unit monitor moved through the travel"


def test_the_spring_has_its_own_block_under_the_arm_it_is_inside():
    spring, upper = BY_ID["spring"], BY_ID["upper-arm"]
    assert (spring.x, spring.w) == (upper.x, upper.w)
    assert spring.y >= upper.y + upper.h
    assert "inside the upper arm" in spring.label


def test_no_photographs_ship():
    """None of the product is licensed for this repo, so the map and every
    region carry no photo."""
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_dells_figures_are_labelled_as_dells_and_the_twins_as_the_twins():
    by_label = {s.label: s.value for s in ANATOMY.stats}
    assert by_label["Load per arm (Dell)"] == "2.2 to 10 kg"
    assert by_label["VESA pattern (Dell)"] == "100 x 100 mm"
    assert "the twin's estimates" in by_label["Upper arm, friction, reach, arm mass, plate"]
    quoted = [l for l in by_label if "quoted, not re-read" in l]
    assert len(quoted) == 2


def test_both_of_dells_disagreeing_figures_are_shown():
    by_label = {s.label: s.value for s in ANATOMY.stats}
    size = by_label["Monitor size (Dell, two places)"]
    assert "27 in." in size and "34 in." in size
    pounds = by_label["Minimum load in pounds (Dell, two places)"]
    assert "4.8 lb" in pounds and "4.90 lb" in pounds
    assert "27" in BY_ID["monitor"].description and "34" in BY_ID["monitor"].description


def test_unpublished_figures_are_stated_as_unpublished():
    by_label = {s.label: s.value for s in ANATOMY.stats}
    assert by_label["Spring type and arm dimensions"].startswith("Not published")
    assert "do not say what the MDA20 uses" in BY_ID["spring"].description
    for rid in ("spring", "tension"):
        assert "the twin's model" in BY_ID[rid].description
    assert "makes no claim" in BY_ID["desk"].description


def test_quoted_figures_say_they_were_not_re_read():
    for rid in ("clamp", "lower-arm"):
        assert "was not re-read" in BY_ID[rid].description, rid


def test_the_overview_says_the_mechanism_is_not_dells_stated_design():
    assert "not Dell's stated design" in ANATOMY.overview


def test_every_source_is_a_dell_page():
    for s in ANATOMY.sources:
        assert s.url.startswith("https://www.dell.com/") and " " not in s.url


def test_sources_json_records_how_each_cited_page_was_read():
    import json
    import pathlib

    path = pathlib.Path(__file__).resolve().parents[2] / "sources.json"
    entries = {e["url"]: e for e in json.loads(path.read_text())}
    for s in ANATOMY.sources:
        e = entries[s.url]
        assert e["howRead"] not in ("", "unrecorded") and e["dateAccessed"]
        assert e["supports"], s.url
    assert entries[arm.PRODUCT_PAGE]["howRead"] == "opened"
    assert entries[arm.KB_ARTICLE]["howRead"] == "not-opened"


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert {"id", "kind", "label", "x", "y", "w", "h", "description", "photo"} == set(data["regions"][0])
