"""Geometry/data invariants for the thin-client map."""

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


def test_kinds_are_expected_set_and_each_appears_once():
    kinds = [r.kind for r in ANATOMY.regions]
    assert set(kinds) == EXPECTED_KINDS
    assert len(kinds) == len(set(kinds)), "one region per kind"


def test_the_link_is_the_boundary_and_the_sides_are_separate():
    """The twin's geometry lesson. Everything on the desk is strictly left
    of the network link and everything else strictly right of it."""
    (link,) = _of("link")
    assert link.zone == "network" and _zone("network") == [link]
    assert _zone("endpoint") and _zone("control") and _zone("datacentre")
    for r in _zone("endpoint"):
        assert r.x + r.w < link.x, f"{r.id} reaches the link"
    for r in _zone("control") + _zone("datacentre"):
        assert r.x > link.x + link.w, f"{r.id} reaches the link"


def test_the_link_is_narrow_and_spans_both_sides():
    """One thin strip, the full height of both sides: everything that
    crosses, crosses there."""
    (link,) = _of("link")
    assert link.w <= 0.08 * ANATOMY.width
    others = [r for r in ANATOMY.regions if r.id != link.id]
    assert link.y <= min(r.y for r in others)
    assert link.y + link.h >= max(r.y + r.h for r in others)
    for r in others:
        assert r.w > link.w, f"{r.id} is narrower than the link"


def test_user_data_is_drawn_only_in_the_datacentre():
    """There is exactly one place on the map where the user's work is kept,
    and it is on the far side of the link."""
    (store,) = _of("userdata")
    (link,) = _of("link")
    assert store.zone == "datacentre" and store.x > link.x + link.w
    assert "userdata" not in {r.kind for r in _zone("endpoint")}


def test_the_desktop_is_the_biggest_thing_drawn():
    """The computer the user is using is over there."""
    (desktop,) = _of("desktop")
    assert desktop.zone == "datacentre"
    for r in ANATOMY.regions:
        if r.id != desktop.id:
            assert r.w * r.h < desktop.w * desktop.h, r.id


def test_the_devices_storage_is_smaller_than_the_datacentres():
    (flash,) = _of("flash")
    (store,) = _of("userdata")
    assert flash.zone == "endpoint"
    assert flash.w * flash.h < 0.5 * store.w * store.h


def test_the_far_side_outweighs_the_desk():
    area = lambda rs: sum(r.w * r.h for r in rs)  # noqa: E731
    assert area(_zone("datacentre")) > area(_zone("endpoint"))


def test_wms_sits_beside_the_session_path_not_in_it():
    """The management console is in the control row, above every region a
    pixel or keystroke passes through; it is never between the link and the
    desktop."""
    wms = BY_ID["wms"]
    assert wms.zone == "control"
    for kind in ("gateway", "desktop", "host", "userdata"):
        (r,) = _of(kind)
        assert wms.y + wms.h < r.y, f"wms is not above {r.id}"
    for r in _zone("control"):
        assert r.y == wms.y and r.h == wms.h, "the control plane is one row"


def test_the_gateway_stands_between_the_link_and_the_desktop():
    (link,) = _of("link")
    (gw,) = _of("gateway")
    (desktop,) = _of("desktop")
    assert link.x + link.w < gw.x and gw.x + gw.w <= desktop.x
    assert gw.y <= desktop.y and gw.y + gw.h >= desktop.y + desktop.h


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip()


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert len(ANATOMY.sources) >= 6
    assert ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://")


def test_the_no_local_data_claim_is_labelled_as_dells():
    for s in ANATOMY.stats:
        if "user data" in s.label.lower():
            assert "Dell" in s.label
    assert "Dell" in BY_ID["thinos"].description


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "zone" in data["regions"][0]
