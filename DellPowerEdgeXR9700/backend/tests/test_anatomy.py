"""Geometry/data invariants for the XR9700 cross-section."""

from typing import get_args

from app.anatomy import ANATOMY, MAX_SECTORS, RATED_MAX_C, RATED_MIN_C
from app.models import HEAT_KINDS, RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}
ENCLOSURE = BY_ID["enclosure"]
EXCHANGER = BY_ID["exchanger"]
AMBIENT = BY_ID["outside-air"]


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _within(r, box) -> bool:
    return box.x < r.x and r.x + r.w < box.x + box.w and box.y < r.y and r.y + r.h < box.y + box.h


def _disjoint(a, b) -> bool:
    return a.x + a.w <= b.x or b.x + b.w <= a.x or a.y + a.h <= b.y or b.y + b.h <= a.y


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


def test_only_the_enclosure_contains_other_regions():
    """Nothing overlaps anything else, except that the enclosure wholly
    contains what is sealed inside it."""
    rs = [r for r in ANATOMY.regions if r.id != "enclosure"]
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            assert _disjoint(a, b), f"{a.id} overlaps {b.id}"
    for r in rs:
        assert _within(r, ENCLOSURE) or _disjoint(r, ENCLOSURE), (
            f"{r.id} straddles the enclosure wall"
        )


def test_every_region_described():
    for r in ANATOMY.regions:
        assert r.description.strip(), r.id


def test_kinds_are_expected_set():
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds == EXPECTED_KINDS
    for kind in EXPECTED_KINDS:
        assert len(_of(kind)) == 1, kind


def test_there_is_no_vent_fan_or_filter():
    """The one idea, drawn as an absence: the model cannot express an air
    path through the box, and no label names one. PhysicsXR's air-cooled XR
    map starts with a dust filter; this map has nowhere to put one."""
    forbidden = {"fan", "fans", "vent", "filter", "airflow", "intake", "exhaust", "cooling"}
    assert not forbidden & EXPECTED_KINDS
    for r in ANATOMY.regions:
        words = set(r.label.lower().replace("·", " ").split())
        assert not forbidden & words, f"{r.id} is labelled as an air path"


def test_every_heat_source_is_sealed_inside_the_enclosure():
    """Every region that turns electricity into heat lies strictly inside
    the enclosure, and nothing else of substance does."""
    heat = [r for r in ANATOMY.regions if r.kind in HEAT_KINDS]
    assert len(heat) == len(HEAT_KINDS)
    for r in heat:
        assert _within(r, ENCLOSURE), f"{r.id} is not sealed in"
    inside = {r.id for r in ANATOMY.regions if r.id != "enclosure" and _within(r, ENCLOSURE)}
    assert inside == {r.id for r in heat} | {"coldplate"}


def test_the_outside_air_never_touches_the_enclosure():
    """The ambient region is strictly right of the enclosure with the
    exchanger strictly between them: air meets the exchanger, not the box."""
    assert ENCLOSURE.x + ENCLOSURE.w <= EXCHANGER.x
    assert EXCHANGER.x + EXCHANGER.w < AMBIENT.x
    assert ENCLOSURE.x + ENCLOSURE.w < AMBIENT.x
    between = [
        r for r in ANATOMY.regions
        if r.x >= ENCLOSURE.x + ENCLOSURE.w and r.x + r.w <= AMBIENT.x
    ]
    assert [r.id for r in between] == ["exchanger"]


def test_the_exchanger_is_the_whole_outer_face():
    """The exchanger starts at the enclosure wall and spans its full height:
    the heat exit is one surface, and it is all of that side."""
    assert EXCHANGER.x == ENCLOSURE.x + ENCLOSURE.w
    assert (EXCHANGER.y, EXCHANGER.h) == (ENCLOSURE.y, ENCLOSURE.h)
    assert (AMBIENT.y, AMBIENT.h) == (EXCHANGER.y, EXCHANGER.h)


def test_every_hot_part_sits_against_the_cold_plate():
    """Each heat source other than the pump touches the cold plate from
    above or below (within 2 units) and lies within its width: in a sealed
    box there is no air stream to carry its heat anywhere else."""
    plate = BY_ID["coldplate"]
    for r in ANATOMY.regions:
        if r.kind not in HEAT_KINDS or r.kind == "pump":
            continue
        assert plate.x <= r.x and r.x + r.w <= plate.x + plate.w, r.id
        above = 0 <= plate.y - (r.y + r.h) <= 2
        below = 0 <= r.y - (plate.y + plate.h) <= 2
        assert above or below, f"{r.id} does not touch the cold plate"


def test_plate_pump_and_exchanger_form_one_line_out():
    """The loop reads left to right: plate, then pump, then the wall and the
    exchanger, all on the same band."""
    plate, pump = BY_ID["coldplate"], BY_ID["pump"]
    assert 0 <= pump.x - (plate.x + plate.w) <= 2
    assert (pump.y, pump.h) == (plate.y, plate.h)
    assert 0 <= EXCHANGER.x - (pump.x + pump.w) <= 2
    assert EXCHANGER.y <= pump.y and pump.y + pump.h <= EXCHANGER.y + EXCHANGER.h


def test_only_sealed_entries_and_the_exchanger_touch_the_wall():
    """Besides the exchanger, the only region touching the enclosure from
    outside is the sealed cable entry; the mount stands clear of it."""
    seal, mount = BY_ID["cable-seals"], BY_ID["pole-mount"]
    assert seal.y == ENCLOSURE.y + ENCLOSURE.h
    assert ENCLOSURE.x <= seal.x and seal.x + seal.w <= ENCLOSURE.x + ENCLOSURE.w
    assert mount.x + mount.w < ENCLOSURE.x

    def touches(r) -> bool:
        gap_x = max(ENCLOSURE.x - (r.x + r.w), r.x - (ENCLOSURE.x + ENCLOSURE.w))
        gap_y = max(ENCLOSURE.y - (r.y + r.h), r.y - (ENCLOSURE.y + ENCLOSURE.h))
        return max(gap_x, gap_y) == 0

    outside = [r for r in ANATOMY.regions if r.id != "enclosure" and not _within(r, ENCLOSURE)]
    assert {r.id for r in outside if touches(r)} == {"exchanger", "cable-seals"}


def test_the_enclosure_is_drawn_first():
    """The map draws regions in order; the enclosure must be underneath."""
    assert ANATOMY.regions[0].id == "enclosure"


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_the_announced_status_is_stated():
    """Announced, shipment unconfirmed: the stats and overview say so."""
    status = " ".join(s.value for s in ANATOMY.stats)
    assert "Announced" in status and "not confirmed" in status
    assert "could not confirm" in ANATOMY.overview


def test_dells_published_figures():
    assert (RATED_MIN_C, RATED_MAX_C, MAX_SECTORS) == (-40.0, 46.0, 15)
    values = " ".join(s.value for s in ANATOMY.stats)
    for needle in ("IP66", "-40 to 46", "15 litres", "15 5G sectors"):
        assert needle in values, needle


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "regions" in data and "description" in data["regions"][0]


def test_flow_paths_are_on_the_map_and_read_a_real_trace_field():
    """The moving markers follow data: the rate behind each path is a trace
    field that exists, is a number, never goes negative, is above zero
    somewhere and is zero somewhere (so the no-flow drawing is reachable)."""
    from app.anatomy import ANATOMY
    from app.engine import simulate
    from twinkit.flow import flow_path_problems

    trace = simulate()
    assert ANATOMY.flow_paths
    assert flow_path_problems(
        ANATOMY.flow_paths, width=ANATOMY.width, height=ANATOMY.height, trace=trace
    ) == []
    for path in ANATOMY.flow_paths:
        assert min(getattr(s, path.rate_field) for s in trace) == 0, path.id
        assert path.rate_key in trace[0].model_dump(by_alias=True), path.id


def test_no_flow_path_runs_through_the_middle_of_a_region_it_crosses():
    """A region's label is drawn at its centre. No path segment may pass
    within the middle third of a region's height and width at once, so a
    moving marker never sits on a label."""
    from app.anatomy import ANATOMY

    def crosses(a, b, r):
        cx0, cx1 = r.x + r.w / 3, r.x + 2 * r.w / 3
        cy0, cy1 = r.y + r.h / 3, r.y + 2 * r.h / 3
        for i in range(21):
            t = i / 20
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if cx0 < x < cx1 and cy0 < y < cy1:
                return True
        return False

    # Regions that only frame other regions and carry no centred label.
    frames = {'enclosure'}
    for path in ANATOMY.flow_paths:
        for a, b in zip(path.points, path.points[1:]):
            for r in ANATOMY.regions:
                if r.id in frames:
                    continue
                assert not crosses(a, b, r), (path.id, r.id)
