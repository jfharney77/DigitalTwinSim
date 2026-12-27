"""Geometry/data invariants for the 800 VDC power-path map."""

from typing import get_args

from app.anatomy import ANATOMY, BUS_VOLTS, CF_BUS_VOLTS
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}
ZONE_ORDER = ["facility", "row", "rack"]


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _in_zone(zone: str):
    return [r for r in ANATOMY.regions if r.zone == zone]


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
    """Every kind is exercised: one region of each, and two ghosts (the
    54 V design's two in-rack parts)."""
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds == EXPECTED_KINDS
    for kind in EXPECTED_KINDS - {"ghost"}:
        assert len(_of(kind)) == 1, kind
    assert {r.id for r in _of("ghost")} == {"ghost-busbar", "ghost-shelf"}


def test_the_zones_read_left_to_right_and_do_not_interleave():
    """Facility, then row, then rack: the megawatt's direction of travel.
    Every region of one zone ends before any region of the next begins."""
    assert {r.zone for r in ANATOMY.regions} == set(ZONE_ORDER)
    for left, right in zip(ZONE_ORDER, ZONE_ORDER[1:]):
        left_edge = max(r.x + r.w for r in _in_zone(left))
        right_edge = min(r.x for r in _in_zone(right))
        assert left_edge < right_edge, f"{left} runs into {right}"


def test_the_power_path_runs_grid_to_gpu_and_never_turns_back():
    path = [BY_ID[rid] for rid in ANATOMY.power_path]
    assert path[0].kind == "grid" and path[-1].kind == "load"
    assert len(set(ANATOMY.power_path)) == len(ANATOMY.power_path)
    centres = [r.x + r.w / 2 for r in path]
    assert centres == sorted(centres), "the path doubles back"
    zones = [ZONE_ORDER.index(r.zone) for r in path]
    assert zones == sorted(zones)
    # Everything real is on the path except storage, which hangs on the bus.
    real = {r.id for r in ANATOMY.regions if r.kind != "ghost"}
    assert real - set(ANATOMY.power_path) == {"storage"}


def test_the_only_ac_to_dc_conversion_is_in_the_facility():
    """The one idea, in space: the rectifier is in the facility zone, and
    no real block of that kind is in the row or the rack."""
    acdc = _of("acdc")
    assert [r.zone for r in acdc] == ["facility"]
    assert BY_ID["grid"].zone == "facility"
    for r in _in_zone("rack"):
        assert r.kind not in {"acdc", "grid"}, r.id


def test_the_54v_parts_are_ghosts_in_the_rack_and_off_the_path():
    """What is missing is drawn where it would have been: the power
    shelves and the 54 V busbar sit in the rack zone, are ghosts, and are
    never on the power path."""
    for ghost in _of("ghost"):
        assert ghost.zone == "rack", ghost.id
        assert ghost.id not in ANATOMY.power_path
        assert "not here" in ghost.label


def test_the_ghost_busbar_is_drawn_to_scale_beside_the_real_one():
    """At one current density the copper cross-section scales with the
    current, and the current with 1/V. The ghost is drawn 800/54 times as
    wide as the real busbar (within 2%), the same height, right beside it."""
    real, ghost = BY_ID["rack-busbar"], BY_ID["ghost-busbar"]
    ratio = ghost.w / real.w
    assert abs(ratio - BUS_VOLTS / CF_BUS_VOLTS) / (BUS_VOLTS / CF_BUS_VOLTS) < 0.02
    assert (ghost.y, ghost.h) == (real.y, real.h)
    assert 0 < ghost.x - (real.x + real.w) <= 3
    # The real busbar is the narrowest thing on the map.
    assert real.w == min(r.w for r in ANATOMY.regions)


def test_storage_hangs_on_the_busway():
    """Storage attaches to the DC bus directly: in the row, under the
    busway, within its span."""
    bus, store = BY_ID["busway"], BY_ID["storage"]
    assert store.zone == "row"
    assert bus.x <= store.x and store.x + store.w <= bus.x + bus.w
    assert store.y >= bus.y + bus.h


def test_protection_sits_between_the_rectifier_and_the_busway():
    rect, prot, bus = BY_ID["rectifier"], BY_ID["protection"], BY_ID["busway"]
    assert rect.x + rect.w <= prot.x and prot.x + prot.w <= bus.x


def test_the_step_down_is_beside_the_load_not_beside_the_feed():
    """The 64:1 converter, the regulator and the GPUs share one column at
    the far end of the rack, past both busbars: the high current exists
    only there."""
    dcdc, vrm, gpu = BY_ID["dcdc"], BY_ID["vrm"], BY_ID["gpu"]
    assert (dcdc.x, dcdc.w) == (vrm.x, vrm.w) == (gpu.x, gpu.w)
    assert dcdc.y < vrm.y < gpu.y
    ghost = BY_ID["ghost-busbar"]
    assert dcdc.x >= ghost.x + ghost.w
    feed = BY_ID["rack-feed"]
    assert abs(dcdc.x - gpu.x) < abs(dcdc.x - feed.x)


def test_photos_are_local_and_credited_and_sources_present():
    assert ANATOMY.photo is None
    # Region photographs come through the image pipeline (images.json,
    # photos.lock.json): local files, always credited.
    for r in ANATOMY.regions:
        if r.photo is not None:
            assert r.photo.url.startswith("/photos/"), r.id
            assert r.photo.credit.strip(), r.id
    assert len(ANATOMY.sources) >= 4
    assert all(s.url.startswith("https://") for s in ANATOMY.sources)


def test_status_is_stated_as_announced():
    """Announced, not shipping: the overview and the stats both say so."""
    assert "announced" in ANATOMY.overview.lower()
    assert "2028" in ANATOMY.overview
    status = next(s for s in ANATOMY.stats if s.label == "Status")
    assert "Announced" in status.value


def test_nvidias_figures_are_labelled_as_claims():
    for stat in ANATOMY.stats:
        if any(tok in stat.value for tok in ("200 kg", "85%", "45%", "5%")):
            assert "NVIDIA" in stat.value and "claim" in stat.value, stat


def test_flow_paths_are_on_the_map_and_read_a_real_trace_field():
    """future_enhancements/11: the moving markers follow data, and the rate
    behind each path is a trace field that exists, is a number, never goes
    negative, is above zero somewhere and is zero somewhere (so the no-flow
    drawing is reachable)."""
    from app.engine import simulate
    from twinkit.flow import flow_path_problems

    trace = simulate()
    assert ANATOMY.flow_paths, "this twin is a FlowLayer pilot"
    assert flow_path_problems(
        ANATOMY.flow_paths, width=ANATOMY.width, height=ANATOMY.height, trace=trace
    ) == []
    for path in ANATOMY.flow_paths:
        assert min(getattr(s, path.rate_field) for s in trace) == 0, path.id
        assert path.rate_key in trace[0].model_dump(by_alias=True), path.id


def test_no_flow_path_runs_along_a_label():
    """The markers must not cover a region's label. The busway and the feed
    carry their labels above the block (frontend PathView), so the route
    through their centre lines is clear; in the load column the route runs
    inside the right edge, clear of the regulator's full-width label."""
    by_id = {r.id: r for r in ANATOMY.regions}
    path = next(p for p in ANATOMY.flow_paths if p.id == "to-the-gpus")
    vrm = by_id["vrm"]
    crossing = [
        (a, b) for a, b in zip(path.points, path.points[1:])
        if min(a[1], b[1]) <= vrm.y + vrm.h / 2 <= max(a[1], b[1])
    ]
    assert crossing, "the path no longer passes the regulator"
    for a, b in crossing:
        assert a[0] == b[0] and a[0] >= vrm.x + vrm.w - 1.0, "it crosses the label's span"
    for x, y in path.points:
        assert any(r.x <= x <= r.x + r.w and r.y <= y <= r.y + r.h
                   for r in (by_id[i] for i in ("dcdc", "vrm", "gpu")))
