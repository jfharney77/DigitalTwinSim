"""Geometry/data invariants for the DRIVE Hyperion map. The geometry is the
lesson: two identical channels, nothing shared in the path to the vehicle,
and no region whose loss alone leaves the vehicle without a controller."""

from typing import get_args

from app.anatomy import ANATOMY, CHANNELS, LANE_H, LANE_Y, SENSOR_COUNTS
from app.engine import can_drive, channel_of, count_single_points_of_failure
from app.models import (
    CHANNEL_KINDS,
    LONG_RANGE_KINDS,
    SENSOR_KINDS,
    RegionKind,
    VehicleRegion,
)

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}


def _lanes_crossed(r) -> set[str]:
    return {
        ch for ch in CHANNELS
        if r.y < LANE_Y[ch] + LANE_H and LANE_Y[ch] < r.y + r.h
    }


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


def test_the_lanes_do_not_touch():
    assert LANE_Y["a"] + LANE_H < LANE_Y["b"]


def test_there_are_two_computers_and_they_are_the_same_part():
    """NVIDIA: two DRIVE AGX Thor. Drawn the same size, one per lane."""
    thors = [r for r in ANATOMY.regions if r.kind == "compute"]
    assert sorted(channel_of(r.id) for r in thors) == CHANNELS
    assert len({(r.w, r.h, r.x) for r in thors}) == 1


def test_everything_a_channel_needs_sits_inside_its_own_lane():
    """A channel's feed, computer, software and command path are drawn
    wholly inside that channel's lane: nothing one channel depends on
    reaches into the other's."""
    for r in ANATOMY.regions:
        if r.kind not in CHANNEL_KINDS:
            continue
        ch = channel_of(r.id)
        assert ch in CHANNELS, f"{r.id} is a channel part that belongs to no channel"
        assert LANE_Y[ch] <= r.y and r.y + r.h <= LANE_Y[ch] + LANE_H, r.id
        assert _lanes_crossed(r) == {ch}, r.id


def test_the_two_channels_are_drawn_as_peers():
    """Same parts, same sizes, same x positions in each lane: neither
    channel is the lesser one."""
    def shape(ch):
        return sorted(
            (r.id.rpartition("-")[0], r.kind, r.x, r.w, r.h, r.y - LANE_Y[ch])
            for r in ANATOMY.regions if channel_of(r.id) == ch
        )
    assert len(shape("a")) == len(CHANNEL_KINDS)
    assert shape("a") == shape("b")
    for ch in CHANNELS:
        kinds = sorted(r.kind for r in ANATOMY.regions if channel_of(r.id) == ch)
        assert kinds == sorted(CHANNEL_KINDS)


def test_every_sensor_group_reaches_both_channels():
    sensors = [r for r in ANATOMY.regions if r.kind in SENSOR_KINDS]
    assert len(sensors) == 4
    for r in sensors:
        assert _lanes_crossed(r) == set(CHANNELS), r.id


def test_sensor_counts_are_nvidias_and_are_on_the_labels():
    """14 cameras, 9 radars, 1 lidar, 12 ultrasonics (October 2025)."""
    assert SENSOR_COUNTS == {"cameras": 14, "radars": 9, "lidar": 1, "ultrasonics": 12}
    assert sum(SENSOR_COUNTS.values()) == 36
    for rid, n in SENSOR_COUNTS.items():
        assert BY_ID[rid].label.startswith(f"{n} "), rid


def test_three_sensor_kinds_can_see_far_and_they_are_different_kinds():
    """Diversity, not duplication: the long-range groups are three
    different modalities."""
    far = [r.kind for r in ANATOMY.regions if r.kind in LONG_RANGE_KINDS]
    assert sorted(far) == sorted(LONG_RANGE_KINDS)


def test_the_map_reads_road_to_brakes_left_to_right():
    sensors = [r for r in ANATOMY.regions if r.kind in SENSOR_KINDS]
    vehicle = BY_ID["actuation"]
    assert vehicle.kind == "vehicle"
    for ch in CHANNELS:
        feed, thor, os_, link = (BY_ID[f"{p}-{ch}"] for p in ("feed", "thor", "os", "link"))
        assert max(s.x + s.w for s in sensors) <= feed.x
        assert feed.x + feed.w <= thor.x
        assert thor.x + thor.w <= os_.x
        assert os_.x + os_.w <= link.x
        assert link.x + link.w <= vehicle.x
    assert _lanes_crossed(vehicle) == set(CHANNELS)


def test_there_is_no_arbiter_between_the_computers_and_the_vehicle():
    """Nothing that crosses both lanes stands between the computers and the
    actuators: each channel reaches the vehicle on its own path."""
    left = max(r.x + r.w for r in ANATOMY.regions if r.kind == "compute")
    right = BY_ID["actuation"].x
    between = [
        r for r in ANATOMY.regions
        if r.x >= left and r.x + r.w <= right
    ]
    assert between, "nothing is drawn between the computers and the vehicle"
    for r in between:
        assert len(_lanes_crossed(r)) == 1, f"{r.id} is shared by both channels"


def test_the_only_things_both_channels_touch_are_sensors_and_the_vehicle():
    crossers = {r.kind for r in ANATOMY.regions if len(_lanes_crossed(r)) > 1}
    assert crossers == set(SENSOR_KINDS) | {"vehicle"}


def test_the_cross_check_is_small_and_in_neither_lane():
    """It carries no command, so it is drawn between the lanes, in the gap
    beside the computers, and smaller than any part of a channel."""
    cc = BY_ID["crosscheck"]
    assert _lanes_crossed(cc) == set()
    assert LANE_Y["a"] + LANE_H <= cc.y and cc.y + cc.h <= LANE_Y["b"]
    thor = BY_ID["thor-a"]
    assert cc.x >= thor.x and cc.x + cc.w <= thor.x + thor.w
    for r in ANATOMY.regions:
        if r.kind in CHANNEL_KINDS:
            assert cc.w * cc.h < r.w * r.h, r.id


def test_the_map_has_no_single_point_of_failure():
    assert count_single_points_of_failure(ANATOMY.regions) == 0
    for r in ANATOMY.regions:
        if r.kind not in ("vehicle", "crosscheck"):
            assert can_drive(ANATOMY.regions, {r.id}), r.id


def test_the_counter_would_count_a_single_point_of_failure():
    """The zero is not vacuous. Draw an arbiter both channels pass through,
    delete the second channel, or strip the sensor diversity, and the same
    function counts."""
    arbiter = VehicleRegion(
        id="arbiter", kind="link", label="selector", x=86, y=20, w=1, h=5,
        description="x",
    )
    assert count_single_points_of_failure([*ANATOMY.regions, arbiter]) == 1
    one_channel = [r for r in ANATOMY.regions if channel_of(r.id) != "b"]
    assert count_single_points_of_failure(one_channel) == len(CHANNEL_KINDS)
    cameras_only = [r for r in ANATOMY.regions if r.kind not in ("radar", "lidar")]
    assert count_single_points_of_failure(cameras_only) == 1
    shared_feed = [
        r for r in ANATOMY.regions if r.kind != "feed"
    ] + [VehicleRegion(id="feed", kind="feed", label="one fuse", x=27, y=4, w=8, h=42, description="x")]
    assert count_single_points_of_failure(shared_feed) == 1


def test_two_failures_can_stop_it_and_the_model_says_so():
    """One fault is survived; the model does not pretend two are."""
    assert not can_drive(ANATOMY.regions, {"thor-a", "thor-b"})
    assert not can_drive(ANATOMY.regions, {"thor-a", "feed-b"})
    assert not can_drive(ANATOMY.regions, {"cameras", "radars", "lidar"})
    assert can_drive(ANATOMY.regions, {"thor-a", "link-a"})
    assert can_drive(ANATOMY.regions, {"cameras", "radars"})


def test_ultrasonics_alone_cannot_drive():
    assert "ultrasonic" not in LONG_RANGE_KINDS
    assert not can_drive(ANATOMY.regions, {"cameras", "radars", "lidar"})


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"
            assert p.url.startswith("/"), "photos are local files only"


def test_the_illustration_exists_and_is_credited_as_ours():
    import pathlib

    public = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
    assert ANATOMY.photo is not None
    assert (public / ANATOMY.photo.url.lstrip("/")).is_file()
    assert "not an NVIDIA product image" in ANATOMY.photo.credit


def test_what_is_unpublished_is_said_on_the_map():
    """The handover is the twin's reading; the regions that carry it say so."""
    for rid in ("feed-a", "link-a", "crosscheck", "thor-a"):
        text = BY_ID[rid].description
        assert "not publish" in text or "not published" in text, rid
    assert "vehicle maker" in BY_ID["actuation"].description


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()
    for s in ANATOMY.sources:
        assert s.url.startswith("https://"), s.label


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "links" not in data
