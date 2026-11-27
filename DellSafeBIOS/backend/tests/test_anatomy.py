"""Geometry/data invariants for the SafeBIOS map. The drawing carries the
twin's idea: the reference and the decision are on the far side of the
device's edge, and the firmware's own check sits in the same row as the
firmware it checks."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import DEVICE_KINDS, FIRMWARE_KINDS, OFF_HOST_KINDS, RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))


def _by_kind(kind):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _one(rid):
    return next(r for r in ANATOMY.regions if r.id == rid)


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
    """Every kind is exercised, and there is exactly one of each: one
    reference, one verifier, one edge."""
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS
    for kind in EXPECTED_KINDS:
        assert len(_by_kind(kind)) == 1, kind
    assert DEVICE_KINDS | OFF_HOST_KINDS | {"link"} == EXPECTED_KINDS
    assert not DEVICE_KINDS & OFF_HOST_KINDS


def test_the_reference_and_the_verifier_are_off_the_device():
    """The twin's idea, drawn: every device region lies strictly left of the
    device's edge, and the reference, the comparison and the console lie
    strictly right of it."""
    edge = _one("device-edge")
    for r in ANATOMY.regions:
        if r.kind in DEVICE_KINDS:
            assert r.x + r.w < edge.x, f"{r.id} is not inside the device"
        elif r.kind in OFF_HOST_KINDS:
            assert edge.x + edge.w < r.x, f"{r.id} is not off the device"
    assert _one("known-good").kind == "reference"
    assert _one("verifier").kind == "verifier"


def test_nothing_crosses_except_through_the_edge():
    """The edge spans the full height of everything drawn on either side, so
    no line from a device region to an off-host region can miss it, and it
    is the only region in the gap between the two sides."""
    edge = _one("device-edge")
    others = [r for r in ANATOMY.regions if r.id != edge.id]
    assert edge.y <= min(r.y for r in others)
    assert edge.y + edge.h >= max(r.y + r.h for r in others)
    device_right = max(r.x + r.w for r in ANATOMY.regions if r.kind in DEVICE_KINDS)
    off_left = min(r.x for r in ANATOMY.regions if r.kind in OFF_HOST_KINDS)
    for r in others:
        assert not (r.x < off_left and r.x + r.w > device_right), r.id


def test_the_firmware_sits_below_the_operating_system():
    """Below the OS, literally: every firmware-layer region is drawn
    strictly beneath every operating-system-layer region, with a gap."""
    firmware = [r for r in ANATOMY.regions if r.kind in FIRMWARE_KINDS]
    os_layer = [r for r in ANATOMY.regions if r.kind in DEVICE_KINDS - FIRMWARE_KINDS]
    assert len(firmware) == 3 and len(os_layer) == 4
    lowest_os = max(r.y + r.h for r in os_layer)
    assert all(lowest_os < r.y for r in firmware)
    # Windows is the top band and spans the whole device.
    win = _one("windows")
    assert win.y == min(r.y for r in os_layer)
    left = min(r.x for r in firmware + os_layer)
    right = max(r.x + r.w for r in firmware + os_layer)
    assert (win.x, win.x + win.w) == (left, right)


def test_the_self_check_is_in_the_same_row_as_the_image_it_judges():
    """An on-host check is part of the firmware layer: same row, same
    height as the BIOS image, right beside it. The off-host comparison
    shares no horizontal extent with the image at all."""
    image = _one("bios-image")
    check = _one("self-check")
    assert (check.y, check.h) == (image.y, image.h)
    assert image.x + image.w <= check.x
    assert check.x - (image.x + image.w) <= 3
    verifier = _one("verifier")
    assert verifier.x >= image.x + image.w
    assert verifier.x >= check.x + check.w


def test_the_image_is_the_biggest_thing_on_the_device():
    """The thing being judged is drawn larger than anything that reports on
    it from the device, including its own checks and the agent."""
    image = _one("bios-image")
    for r in ANATOMY.regions:
        if r.kind in DEVICE_KINDS and r.id != image.id:
            assert r.w * r.h < image.w * image.h, r.id


def test_the_off_host_column_reads_reference_then_verdict_then_console():
    """Top to bottom on the right: what Dell knows, what Dell decides, who
    is told. All three the same width."""
    ref, ver, con = _one("known-good"), _one("verifier"), _one("fleet-console")
    assert ref.y + ref.h <= ver.y and ver.y + ver.h <= con.y
    assert ref.x == ver.x == con.x and ref.w == ver.w == con.w


def test_photos_have_credit_and_are_local():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"
            assert p.url.startswith("/"), "no external image URLs"
            assert "not a Dell product image" in p.credit
    assert all(r.photo is None for r in ANATOMY.regions)


def test_the_schematic_ships():
    import pathlib

    public = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
    assert (public / ANATOMY.photo.url.lstrip("/")).is_file()


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert len(ANATOMY.sources) >= 5
    assert ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://"), s.label
    assert any("dell.com" in s.url for s in ANATOMY.sources)


def test_the_honest_limit_is_on_the_map():
    """The measurement is taken on the device. The overview and the agent's
    own description both say so, and say what Dell does not publish."""
    assert "measurement is still taken on the device" in ANATOMY.overview
    agent = _one("dtd-agent")
    assert "does not publish" in agent.description
    assert "does not publish" in _one("known-good").description


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
