"""Geometry/data invariants for the SN6600-LD rack map."""

from typing import get_args

from app.anatomy import ANATOMY, HEAT_KINDS, PLATE_GAP, SWITCHES_PER_RACK
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
OPENED_KINDS = {"optics", "asic", "cpu", "coldplate", "coupling"}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _one(kind: str):
    found = _of(kind)
    assert len(found) == 1, f"expected exactly one {kind}, got {len(found)}"
    return found[0]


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


def test_there_is_no_fan_and_no_air_path():
    """The switch lists no fan units, so the map has no fan, airflow or
    generic cooling kind to light, and no region is named for one."""
    for banned in ("fan", "air", "airflow", "cooling"):
        assert banned not in EXPECTED_KINDS
    for r in ANATOMY.regions:
        assert "fan" not in r.id and "air" not in r.id, r.id


def test_eight_uniform_switches_and_one_of_everything_else():
    switches = _of("switch")
    assert len(switches) == SWITCHES_PER_RACK == 8
    first = switches[0]
    for r in switches[1:]:
        assert (r.x, r.w, r.h) == (first.x, first.w, first.h), r.id
    ys = [r.y for r in switches]
    assert ys == sorted(ys) and len(set(ys)) == 8
    assert len(_of("manifold")) == 2
    for kind in EXPECTED_KINDS - {"switch", "manifold"}:
        _one(kind)


def test_every_switch_runs_manifold_to_manifold():
    """Each switch is a branch of the loop: its left edge reaches the
    supply manifold, its right edge the return, and both manifolds span
    every switch vertically."""
    supply, ret = sorted(_of("manifold"), key=lambda r: r.x)
    assert supply.id == "manifold-supply" and ret.id == "manifold-return"
    for sw in _of("switch"):
        assert 0 <= sw.x - (supply.x + supply.w) <= 3, sw.id
        assert 0 <= ret.x - (sw.x + sw.w) <= 3, sw.id
        for m in (supply, ret):
            assert m.y <= sw.y and sw.y + sw.h <= m.y + m.h, (m.id, sw.id)


def test_every_heat_source_sits_on_the_cold_plate():
    """Optics, ASIC and management board each have the plate directly under
    them, spanning their width. This is the geometry the heat ledger reads."""
    plate = _one("coldplate")
    heat = [r for r in ANATOMY.regions if r.kind in HEAT_KINDS]
    assert {r.kind for r in heat} == HEAT_KINDS
    for r in heat:
        assert 0 <= plate.y - (r.y + r.h) <= PLATE_GAP, r.id
        assert plate.x <= r.x and r.x + r.w <= plate.x + plate.w, r.id


def test_the_plate_reaches_the_couplers():
    """The couplers are the only way out: the plate circuit ends at them and
    they stand as tall as the parts and the plate together."""
    plate, uqd = _one("coldplate"), _one("coupling")
    assert 0 <= uqd.x - (plate.x + plate.w) <= 3
    assert uqd.y <= plate.y and plate.y + plate.h <= uqd.y + uqd.h
    for r in ANATOMY.regions:
        if r.kind in HEAT_KINDS:
            assert r.x + r.w <= uqd.x, r.id


def test_the_optics_are_the_widest_heat_source():
    """Sixty-four modules out-draw the ASIC, and the drawing says so."""
    cages = _one("optics")
    for kind in ("asic", "cpu"):
        assert cages.w * cages.h > _one(kind).w * _one(kind).h


def test_power_on_top_plant_below_and_the_opened_switch_at_the_bottom():
    bottom = lambda rs: max(r.y + r.h for r in rs)  # noqa: E731
    top = lambda rs: min(r.y for r in rs)  # noqa: E731
    head = [_one("power"), _one("management")]
    rack = [*_of("switch"), *_of("manifold")]
    plant = [_one("cdu"), _one("facility")]
    opened = [r for r in ANATOMY.regions if r.kind in OPENED_KINDS]
    assert bottom(head) <= top(rack)
    assert bottom(rack) <= top(plant)
    assert bottom(plant) <= top(opened)


def test_the_rack_controller_is_small_and_beside_the_busbar():
    mgmt, bar = _one("management"), _one("power")
    assert mgmt.w * mgmt.h < bar.w * bar.h
    assert mgmt.x >= bar.x + bar.w and mgmt.y == bar.y


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"
            assert p.url.startswith("/") and "//" not in p.url, "no hotlinking"


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_availability_is_stated_as_announced():
    text = ANATOMY.generation + " ".join(s.value for s in ANATOMY.stats)
    assert "September 2026" in text and "announced" in text.lower()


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
    frames: set[str] = set()
    for path in ANATOMY.flow_paths:
        for a, b in zip(path.points, path.points[1:]):
            for r in ANATOMY.regions:
                if r.id in frames:
                    continue
                assert not crosses(a, b, r), (path.id, r.id)
