"""Geometry/data invariants for the SD25TB5 plug-in map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _zone(zone: str):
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
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds == EXPECTED_KINDS


def test_one_of_everything_except_the_display_outputs():
    for kind in EXPECTED_KINDS - {"display"}:
        assert len(_of(kind)) == 1, kind
    assert {r.id for r in _of("display")} == {"dp-1", "dp-2", "hdmi", "usbc-dp"}


def test_zones_are_host_cable_dock_wall():
    assert {r.zone for r in ANATOMY.regions} == {"host", "cable", "dock", "wall"}
    assert [r.id for r in _zone("host")] == ["host"]
    assert [r.id for r in _zone("cable")] == ["host-cable"]
    assert [r.id for r in _zone("wall")] == ["adapter"]


def test_exactly_one_thing_lies_between_the_laptop_and_the_dock():
    """The twin's geometry lesson. The laptop is strictly left, the dock
    strictly right, and the only region in the gap between them is the one
    host cable, which spans the gap and touches neither."""
    (host,) = _of("host")
    (cable,) = _of("cable")
    dock_left = min(r.x for r in _zone("dock"))
    gap = (host.x + host.w, dock_left)
    assert gap[0] < gap[1]
    assert gap[0] <= cable.x and cable.x + cable.w <= gap[1]
    for r in ANATOMY.regions:
        if r.id in (host.id, cable.id):
            continue
        assert r.x >= gap[1], f"{r.id} reaches into the gap between laptop and dock"
    # The cable sits within the laptop's height: it is drawn as plugged in.
    assert host.y <= cable.y and cable.y + cable.h <= host.y + host.h


def test_the_cable_is_the_thinnest_thing_drawn():
    """Everything the laptop gets passes through the smallest shape on the map."""
    (cable,) = _of("cable")
    for r in ANATOMY.regions:
        if r.id != cable.id:
            assert cable.h < r.h, r.id
            assert cable.w * cable.h < r.w * r.h, r.id


def test_the_two_negotiators_face_the_cable_and_every_port_sits_behind_them():
    """The PD controller and the Thunderbolt router are the dock's first
    column, the only dock blocks at the cable's end; every port, the power
    stage and management are further right, behind them."""
    (pd,) = _of("pd")
    (router,) = _of("router")
    dock_left = min(r.x for r in _zone("dock"))
    assert pd.x == router.x == dock_left
    assert pd.w == router.w
    for r in _zone("dock"):
        if r.id not in (pd.id, router.id):
            assert r.x >= pd.x + pd.w, r.id


def test_the_power_handshake_is_drawn_above_the_data_link():
    """The wattage is decided before a single tunnelled bit moves: the PD
    controller sits above the router, and the cable meets the router's row."""
    (pd,) = _of("pd")
    (router,) = _of("router")
    (cable,) = _of("cable")
    assert pd.y + pd.h <= router.y
    assert router.y <= cable.y and cable.y + cable.h <= router.y + router.h


def test_power_crosses_the_dock_from_the_wall_to_the_cable():
    """The adapter is at the far side from the laptop, beyond every dock
    block; the power stage lies between it and the PD controller, on the PD
    controller's row."""
    (adapter,) = _of("adapter")
    (stage,) = _of("power")
    (pd,) = _of("pd")
    dock_right = max(r.x + r.w for r in _zone("dock"))
    assert adapter.x >= dock_right
    assert pd.x + pd.w <= stage.x and stage.x + stage.w <= adapter.x
    assert stage.y == pd.y == adapter.y


def test_four_identical_display_outputs_in_one_column():
    outs = sorted(_of("display"), key=lambda r: r.y)
    assert len(outs) == 4
    first = outs[0]
    for r in outs[1:]:
        assert (r.x, r.w, r.h) == (first.x, first.w, first.h), r.id
    ys = [r.y for r in outs]
    assert all(b >= a + first.h for a, b in zip(ys, ys[1:]))


def test_every_data_port_is_right_of_the_router_and_within_its_rows():
    """Displays, USB, downstream Thunderbolt and Ethernet all hang off the
    router: drawn to its right and inside its vertical extent."""
    (router,) = _of("router")
    for kind in ("display", "usb", "downstream", "network"):
        for r in _of(kind):
            assert r.x >= router.x + router.w, r.id
            assert router.y - 5 <= r.y and r.y + r.h <= router.y + router.h, r.id


def test_only_licensed_credited_photos_ship():
    """The map as a whole carries no photo. A region may carry a licensed
    photograph: a local file under /photos/ with a caption and a credit (the
    lock and the licence are checked in twinkit/tests/test_images.py)."""
    assert ANATOMY.photo is None
    for r in ANATOMY.regions:
        if r.photo is not None:
            assert r.photo.url.startswith("/photos/"), r.id
            assert r.photo.caption.strip() and r.photo.credit.strip(), r.id


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_the_wattage_figures_are_labelled_as_dells():
    for s in ANATOMY.stats:
        if "300 W" in s.value or s.value == "Up to 240 W":
            assert "Dell" in s.label, s.label


def test_the_unpublished_step_is_stated_as_unpublished():
    assert any(s.value == "Not published" for s in ANATOMY.stats)
    assert "not publish" in BY_ID["pd-controller"].description
    assert "not published" in BY_ID["adapter"].description


def test_sources_cover_dell_the_usb_standard_and_intel():
    urls = " ".join(s.url for s in ANATOMY.sources)
    assert "dell.com" in urls and "usb.org" in urls and "intel.com" in urls
    for s in ANATOMY.sources:
        assert s.url.startswith("https://") and " " not in s.url


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "zone" in data["regions"][0]
