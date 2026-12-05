"""Geometry/data invariants for the Area-51 airflow map (front at x = 0)."""

from typing import get_args

from app.anatomy import ANATOMY
from app.engine import EXHAUST_FANS, FANS, INTAKE_FANS, VENT_SHARE
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BOXES = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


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
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds == EXPECTED_KINDS


REAR_BAND_X = 90  # everything at or beyond this x is the rear face
HEAT_KINDS = ("cpu", "gpu", "memory", "board", "supply")


def _in_rear_band(r) -> bool:
    return r.x + r.w > REAR_BAND_X


def test_there_is_no_fan_at_the_rear():
    """The one idea as geometry: nothing that moves air is drawn on the rear
    face. No fan, no filter (a filter marks an intake), no radiator."""
    for r in ANATOMY.regions:
        if r.kind in ("fan", "filter", "radiator"):
            assert not _in_rear_band(r), f"{r.id} is drawn at the rear"


def test_the_vents_are_alone_on_the_rear_face():
    rear = [r for r in ANATOMY.regions if _in_rear_band(r)]
    assert rear and all(r.kind == "vent" for r in rear), [r.id for r in rear]
    assert {r.id for r in _of("vent")} == {r.id for r in rear}
    for v in _of("vent"):
        # touching the rear edge of the case, within the drawing's margin
        assert v.x + v.w >= ANATOMY.width - 3, v.id


def test_the_vents_are_the_engines_vents():
    assert {r.id for r in _of("vent")} == set(VENT_SHARE)
    areas = {r.id: r.w * r.h for r in _of("vent")}
    # the opening given the larger share of the flow is drawn the larger
    big = max(VENT_SHARE, key=VENT_SHARE.get)
    assert areas[big] == max(areas.values())


def test_the_fan_regions_are_the_engines_fan_banks_and_all_blow_in():
    assert {r.id for r in _of("fan")} == {f.id for f in FANS}
    assert all(f.direction == "in" for f in FANS)
    assert (INTAKE_FANS, EXHAUST_FANS) == (7, 0)
    for f in FANS:
        assert "in" in BOXES[f.id].label.split(" · ")[-1], f.id


def _face(r) -> str:
    """Which outer face a region belongs to, from its position alone."""
    if r.x + r.w <= 15:
        return "front"
    if r.y + r.h <= 15:
        return "top"
    if r.y >= ANATOMY.height - 15:
        return "bottom"
    return "inside"


def test_every_fan_bank_is_on_an_intake_face_one_per_face():
    faces = [_face(r) for r in _of("fan")]
    assert sorted(faces) == ["bottom", "front", "top"]


def test_every_fan_bank_has_exactly_one_filter_between_it_and_the_outside():
    """All incoming air crosses a filter: each bank's filter (the one the
    engine names for it) lies outward of the bank, covers its whole span and
    sits within two units of it."""
    assert len(_of("filter")) == len(FANS)
    assert {f.filter_id for f in FANS} == {r.id for r in _of("filter")}
    for f in FANS:
        fan, filt = BOXES[f.id], BOXES[f.filter_id]
        face = _face(fan)
        if face == "front":
            assert filt.x + filt.w <= fan.x and fan.x - (filt.x + filt.w) <= 2
            assert filt.y <= fan.y and fan.y + fan.h <= filt.y + filt.h
        elif face == "top":
            assert filt.y + filt.h <= fan.y and fan.y - (filt.y + filt.h) <= 2
            assert filt.x <= fan.x and fan.x + fan.w <= filt.x + filt.w
        else:
            assert fan.y + fan.h <= filt.y and filt.y - (fan.y + fan.h) <= 2
            assert filt.x <= fan.x and fan.x + fan.w <= filt.x + filt.w


def test_every_heat_source_lies_between_the_intakes_and_the_vents():
    """Air enters on three faces and leaves on the fourth, and everything
    that makes heat is in between: right of the front fans, below the top
    bank, above the bottom filter, and left of the vents."""
    front = next(r for r in _of("fan") if _face(r) == "front")
    top = next(r for r in _of("fan") if _face(r) == "top")
    bottom_filter = next(r for r in _of("filter") if _face(r) == "bottom")
    vent_x = min(v.x for v in _of("vent"))
    for kind in HEAT_KINDS:
        for r in _of(kind):
            assert r.x >= front.x + front.w, r.id
            assert r.y >= top.y + top.h, r.id
            assert r.y + r.h <= bottom_filter.y, r.id
            assert r.x + r.w <= vent_x, r.id


def test_the_radiator_sits_directly_inside_the_top_fans():
    """The top fans blow room air through the radiator and into the case:
    filter, then fans, then radiator, reading inward."""
    (rad,) = _of("radiator")
    top = next(r for r in _of("fan") if _face(r) == "top")
    assert rad.y >= top.y + top.h and rad.y - (top.y + top.h) <= 2
    assert (rad.x, rad.w) == (top.x, top.w)
    (cpu,) = _of("cpu")
    assert cpu.y >= rad.y + rad.h  # the processor it cools is further in


def test_the_graphics_card_is_the_largest_heat_source_and_lines_up_with_its_vent():
    (gpu,) = _of("gpu")
    for kind in HEAT_KINDS:
        for r in _of(kind):
            assert r.w * r.h <= gpu.w * gpu.h, r.id
    slot = BOXES["slot-vent"]
    assert slot.y < gpu.y + gpu.h and gpu.y < slot.y + slot.h
    # the floor fans are under the card
    floor = next(r for r in _of("fan") if _face(r) == "bottom")
    assert floor.y >= gpu.y + gpu.h
    assert gpu.x <= floor.x and floor.x + floor.w <= gpu.x + gpu.w


def test_photo_is_local_and_credited():
    assert ANATOMY.photo is not None
    assert ANATOMY.photo.url.startswith("/")
    assert "not a Dell" in ANATOMY.photo.credit
    for r in ANATOMY.regions:
        assert r.photo is None


def test_sources_are_listed():
    assert len(ANATOMY.sources) >= 6
    assert all(s.url.startswith("https://") for s in ANATOMY.sources)


def test_dells_percentages_are_labelled_as_dells():
    from app.leveling import LEVELS, leveled

    for level in LEVELS:
        text = leveled(ANATOMY, level).overview
        if "45%" in text or "13%" in text:
            assert "Dell" in text and "claim" in text, level
    (stat,) = [s for s in ANATOMY.stats if "45%" in s.value]
    assert "Dell's claim" in stat.value


def test_unopened_sources_say_so():
    """Four listed sources could not be opened when the twin was written;
    their labels admit it, and the opened ones do not carry the note."""
    note = "not opened when this twin was written"
    unopened = {s.url for s in ANATOMY.sources if note in s.label}
    assert len(unopened) == 4
    assert any("amd.com" in u for u in unopened)
    assert not any("nvidia.com" in u or "dell.com" in u for u in unopened)
    (cpu_stat,) = [s for s in ANATOMY.stats if s.label.startswith("Processor")]
    assert "not opened" in cpu_stat.value


def test_flow_paths_are_on_the_map_and_read_a_real_trace_field():
    """future_enhancements/11: the moving markers follow data. The rate
    behind each path is a trace field that exists, is a number, never goes
    negative, is above zero somewhere and is zero somewhere (so the no-flow
    drawing is reachable)."""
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


def test_no_flow_line_runs_through_the_middle_of_a_labelled_block():
    """A marker must not sit on a region's label. Labels are drawn about a
    block's centre, so no segment may pass within a line's width of the
    centre of any block it crosses."""
    for path in ANATOMY.flow_paths:
        for (x1, y1), (x2, y2) in zip(path.points, path.points[1:]):
            for r in ANATOMY.regions:
                cx, cy = r.x + r.w / 2, r.y + r.h / 2
                if x1 == x2:
                    crosses = r.x < x1 < r.x + r.w and min(y1, y2) < r.y + r.h and max(y1, y2) > r.y
                    off = abs(x1 - cx)
                else:
                    assert y1 == y2, "flow segments are axis-aligned"
                    crosses = r.y < y1 < r.y + r.h and min(x1, x2) < r.x + r.w and max(x1, x2) > r.x
                    off = abs(y1 - cy)
                if crosses:
                    assert off >= 1.5, (path.id, r.id, off)
