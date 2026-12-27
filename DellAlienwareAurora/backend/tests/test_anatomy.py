"""Geometry/data invariants for the Aurora power map (front at x = 0)."""

from pathlib import Path
from typing import get_args

from app.anatomy import ANATOMY, BOUNDING_BOX_L, DEPTH_MM, HEIGHT_MM, WIDTH_MM
from app.engine import simulate
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BOXES = {r.id: r for r in ANATOMY.regions}
PUBLIC = Path(__file__).resolve().parents[2] / "frontend" / "public"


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


def test_no_fan_is_drawn_because_dell_publishes_none():
    """Sourced regions only: Dell's page gives no fan count or size."""
    assert "fan" not in EXPECTED_KINDS
    for r in ANATOMY.regions:
        assert "fan" not in r.id
    text = BOXES["intake-front"].description
    assert "no fan count" in text and "no fan" in text


def test_the_front_intake_is_at_the_front_and_the_wall_is_outside_the_case():
    front = BOXES["intake-front"]
    assert front.x <= 3
    wall = BOXES["wall"]
    inside = [r for r in ANATOMY.regions if r.kind not in ("wall", "vent")]
    assert all(r.x + r.w < wall.x for r in inside)


def test_the_supply_sits_under_everything_it_feeds():
    psu = BOXES["psu"]
    for rid in ("vrm", "cpu", "gpu", "board", "memory", "storage", "cooler"):
        assert BOXES[rid].y + BOXES[rid].h <= psu.y, rid


def test_the_regulators_sit_between_the_supply_path_and_the_processor():
    vrm, cpu = BOXES["vrm"], BOXES["cpu"]
    assert vrm.x + vrm.w <= cpu.x and vrm.y == cpu.y


def test_the_bounding_box_is_dells_three_dimensions_and_not_a_volume_claim():
    assert (HEIGHT_MM, WIDTH_MM, DEPTH_MM) == (418.0, 197.0, 458.4)
    assert BOUNDING_BOX_L == round(418.0 * 197.0 * 458.4 / 1e6, 1) == 37.7
    stat = next(s for s in ANATOMY.stats if s.label == "Bounding box")
    assert "not a Dell volume figure" in stat.value
    # Dell's own "up to 53% smaller than the Area-51" agrees with the box
    # against the Area-51's 80 L (Dell's figure in DellAlienwareArea51).
    assert round((1 - BOUNDING_BOX_L / 80) * 100) == 53


def test_estimates_are_named_as_estimates():
    for rid in ("vrm", "memory", "board", "storage"):
        assert "estimate" in BOXES[rid].description or "assumes" in BOXES[rid].description, rid
    for label in ("Regulators", "Everything else"):
        stat = next(s for s in ANATOMY.stats if s.label == label)
        assert "estimate" in stat.value


def test_the_cooler_conflict_is_recorded():
    text = BOXES["cooler"].description
    assert "air cooler" in text and "liquid" in text


def test_photo_is_local_and_credited():
    assert ANATOMY.photo is not None
    assert ANATOMY.photo.url.startswith("/")
    assert (PUBLIC / ANATOMY.photo.url.lstrip("/")).exists()
    assert "not a Dell" in ANATOMY.photo.credit
    for r in ANATOMY.regions:
        assert r.photo is None


def test_sources_are_listed_and_the_unread_one_says_so():
    assert len(ANATOMY.sources) >= 5
    for s in ANATOMY.sources:
        assert s.url.startswith("https://") and s.label
    intel = next(s for s in ANATOMY.sources if "intel.com" in s.url)
    assert "403" in intel.label and "not read" in intel.label


def test_flow_paths_are_on_the_map_and_read_a_real_trace_field():
    from twinkit.flow import flow_path_problems

    trace = simulate()
    assert ANATOMY.flow_paths
    assert flow_path_problems(
        ANATOMY.flow_paths, width=ANATOMY.width, height=ANATOMY.height, trace=trace
    ) == []
    assert {p.kind for p in ANATOMY.flow_paths} == {"power"}


def test_every_power_path_starts_or_ends_at_the_supply():
    psu = BOXES["psu"]

    def touches(point) -> bool:
        x, y = point
        return psu.x - 1e-6 <= x <= psu.x + psu.w + 1e-6 and psu.y - 1e-6 <= y <= psu.y + psu.h + 1e-6

    for path in ANATOMY.flow_paths:
        if path.id == "power-cpu":
            continue  # regulators to processor: the one hop past the supply
        assert touches(path.points[0]) or touches(path.points[-1]), path.id
