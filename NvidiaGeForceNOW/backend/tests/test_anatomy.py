"""Geometry/data invariants for the GeForce NOW map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}

#: Kinds that run, render, encode, store or power the game.
RIG_KINDS = {"edge", "encoder", "gpu", "facility", "game", "storage"}


def _of(kind: str):
    (r,) = [r for r in ANATOMY.regions if r.kind == kind]
    return r


def _zone(zone: str):
    return [r for r in ANATOMY.regions if r.zone == zone]


def _y_overlap(a, b) -> float:
    return min(a.y + a.h, b.y + b.h) - max(a.y, b.y)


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


def test_the_network_is_between_and_the_sides_are_separate():
    """Everything on the device is strictly left of both network regions and
    the whole rig strictly right of them."""
    net = _zone("network")
    assert {r.kind for r in net} == {"uplink", "downlink"}
    left = min(r.x for r in net)
    right = max(r.x + r.w for r in net)
    assert _zone("device") and _zone("cloud")
    for r in _zone("device"):
        assert r.x + r.w < left, f"{r.id} reaches the network"
    for r in _zone("cloud"):
        assert r.x > right, f"{r.id} reaches the network"


def test_the_gpu_has_left_the_device():
    """Nothing that runs, renders, encodes or stores the game is drawn on
    the device: it holds a screen, a decoder, controls and an empty space."""
    assert {r.kind for r in _zone("device")} == {"display", "decoder", "input", "ghost"}
    assert {r.kind for r in _zone("cloud")} == RIG_KINDS


def test_the_round_trip_is_drawn_as_a_loop():
    """The twin's geometry lesson. The click leaves along the bottom and the
    frame returns along the top: controls, uplink and the game's processor
    share the bottom row; encoder, downlink, app and display share the top;
    and the GPU sits between the game and the encoder on the way up."""
    up, down = _of("uplink"), _of("downlink")
    controls, game = _of("input"), _of("game")
    encoder, app, display = _of("encoder"), _of("decoder"), _of("display")
    gpu = _of("gpu")
    # The outbound row.
    assert _y_overlap(controls, up) > 0 and _y_overlap(up, game) > 0
    assert controls.x < up.x < game.x
    # The return row, strictly above the outbound one.
    assert _y_overlap(encoder, down) > 0
    assert _y_overlap(down, app) > 0 and _y_overlap(down, display) > 0
    assert display.x < down.x < encoder.x
    assert down.y + down.h < up.y, "the return row is above the outbound row"
    # Up the right side: game, then GPU, then encoder.
    assert game.y > gpu.y + gpu.h - 1e-9 and gpu.y >= encoder.y + encoder.h
    # Down the left side the frame ends where it is seen.
    assert display.y < app.y < controls.y


def test_the_network_is_on_the_loop_twice_and_the_downlink_is_the_thick_one():
    """Megabits come back and kilobits go out: the downlink is drawn several
    times taller than the uplink. They are the same width, because distance
    costs the same in both directions."""
    up, down = _of("uplink"), _of("downlink")
    assert down.x == up.x and down.w == up.w
    assert down.h >= 3 * up.h


def test_the_downlink_is_the_biggest_thing_drawn():
    """The largest entry in the budget is the largest region on the map, and
    each network crossing is wider than any single stage beside it."""
    down, up = _of("downlink"), _of("uplink")
    for r in ANATOMY.regions:
        if r.id != down.id:
            assert r.w * r.h < down.w * down.h, r.id
        if r.zone != "network":
            assert r.w < up.w, f"{r.id} is wider than a network crossing"


def test_both_directions_pass_through_the_data_center_network():
    """The edge strip spans the full height of the rig, from the encoder's
    row to the game's, and stands between the network and everything else."""
    edge = _of("edge")
    others = [r for r in _zone("cloud") if r.id != edge.id]
    assert edge.y <= min(r.y for r in others)
    assert edge.y + edge.h >= max(r.y + r.h for r in others)
    for r in others:
        assert edge.x + edge.w <= r.x, r.id


def test_the_empty_space_is_where_a_gaming_gpu_would_be():
    """The ghost is on the device, between the decoder and the controls, and
    no smaller than the decoder that stands in for it."""
    ghost, app, controls = _of("ghost"), _of("decoder"), _of("input")
    assert ghost.zone == "device"
    assert app.y + app.h <= ghost.y and ghost.y + ghost.h <= controls.y
    assert ghost.w * ghost.h > app.w * app.h
    assert "NvidiaGeForceRTX5090" in ghost.description


def test_the_only_storage_is_in_the_data_center():
    assert _of("storage").zone == "cloud"
    assert "storage" not in {r.kind for r in _zone("device")}


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip()


def test_region_photos_are_local_and_the_map_has_none():
    assert ANATOMY.photo is None
    # Region photographs come through the image pipeline (images.json,
    # photos.lock.json): local files, always credited.
    for r in ANATOMY.regions:
        if r.photo is not None:
            assert r.photo.url.startswith("/photos/"), r.id
            assert r.photo.credit.strip(), r.id


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert len(ANATOMY.sources) >= 6
    assert ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://")


def test_vendor_claims_and_gaps_are_labelled():
    """NVIDIA's figures are attributed to NVIDIA; what it does not publish
    is stated as unpublished, not invented; a source read from an archive
    copy says so. (Every listed source was opened in the November 2026
    verification pass, so none is labelled "not opened" any more.)"""
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert any("80 ms" in v and "NVIDIA" in k for k, v in stats.items())
    assert any("30 ms" in v and "NVIDIA" in k for k, v in stats.items())
    assert any("5080-class" in v and "NVIDIA" in k for k, v in stats.items())
    for label in ("Stage-by-stage latency", "Stream bitrate", "Power per session", "Adaptation rules"):
        assert stats[label].startswith("Not published by NVIDIA"), label
    assert "illustrative" in BY_ID["facility"].description
    assert "NVIDIA describes" in BY_ID["gpu"].description
    assert any("30 ms" in v and "NVIDIA" in k and "Click-to-pixel" in k for k, v in stats.items())
    assert "membership terms" in BY_ID["gpu"].description
    assert not [s for s in ANATOMY.sources if "not opened" in s.label]
    archived = [s for s in ANATOMY.sources if "web.archive.org" in s.url]
    assert archived and all("Internet Archive" in s.label for s in archived)


def test_related_twins_are_cross_referenced():
    text = " ".join(r.description for r in ANATOMY.regions)
    assert "DellXPS14" in text and "NvidiaGeForceRTX5090" in text


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "zone" in data["regions"][0]
