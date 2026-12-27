"""Geometry/data invariants for the Jetson AGX Thor robot-and-module map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind, Zone

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}
ON_ROBOT_ZONES = {"robot", "carrier", "module", "radio"}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _zone(zone: str):
    return [r for r in ANATOMY.regions if r.tile == zone]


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


def test_every_zone_is_drawn():
    assert {r.tile for r in ANATOMY.regions} == set(get_args(Zone))


def test_there_is_a_gap_between_the_robot_and_everything_else():
    """The twin's geometry lesson. Everything on the robot, the radio
    included, lies strictly left of everything off it, with a visible gap
    that no region enters. The loop closes on the left of that gap."""
    on = [r for r in ANATOMY.regions if r.tile in ON_ROBOT_ZONES]
    off = _zone("offboard")
    assert off, "the remote computer must be drawn so there is something not to use"
    robot_edge = max(r.x + r.w for r in on)
    world_edge = min(r.x for r in off)
    assert world_edge - robot_edge >= 4, "the gap must be visible"
    for r in ANATOMY.regions:
        inside_gap = r.x < world_edge and r.x + r.w > robot_edge
        assert not inside_gap, f"{r.id} is drawn in the gap"


def test_the_radio_is_the_last_thing_on_the_robot():
    """Wi-Fi is drawn at the robot's edge: right of every other on-robot
    region, left of the gap."""
    (radio,) = _of("radio")
    assert radio.tile == "radio"
    for r in ANATOMY.regions:
        if r.tile in {"robot", "carrier", "module"}:
            assert r.x + r.w <= radio.x, r.id


def test_the_network_and_the_remote_gpu_are_off_the_robot():
    for kind in ("network", "offboard"):
        (r,) = _of(kind)
        assert r.tile == "offboard", r.id
    for r in _zone("offboard"):
        assert r.kind in {"network", "offboard"}, r.id


def test_the_zones_read_left_to_right():
    """Body, carrier board, module, radio, world: the order a signal would
    travel if it left, with no zone overlapping the next."""
    order = ["robot", "carrier", "module", "radio", "offboard"]
    spans = []
    for z in order:
        rs = _zone(z)
        spans.append((min(r.x for r in rs), max(r.x + r.w for r in rs)))
    for (_, a_right), (b_left, _) in zip(spans, spans[1:]):
        assert a_right <= b_left


def test_the_gpu_is_the_biggest_block_on_the_module():
    """Inference is the largest share of the cycle, and it is drawn so."""
    gpu = BY_ID["gpu"]
    for r in _zone("module"):
        if r.id != "gpu":
            assert r.w * r.h < gpu.w * gpu.h, r.id


def test_the_memory_spans_the_cpu_and_the_gpu():
    """One pool, shared: the memory strip is as wide as the GPU and reaches
    across the vision engines and the CPU, and nothing else on the module
    row does."""
    (mem,) = _of("memory")
    gpu, cpu, pva = BY_ID["gpu"], BY_ID["cpu"], BY_ID["pva"]
    assert mem.tile == "module"
    assert (mem.x, mem.w) == (gpu.x, gpu.w)
    assert mem.x <= pva.x and cpu.x + cpu.w <= mem.x + mem.w
    assert mem.y >= max(cpu.y + cpu.h, pva.y + pva.h)


def test_sensors_sit_above_the_actuators_and_the_bus_spans_both():
    """The loop starts and ends in the body. The CAN bus is drawn beside the
    joint sensors and the joint drives because it carries both directions."""
    proprio, drives, can = BY_ID["proprio"], BY_ID["actuators"], BY_ID["can"]
    for s in _of("sensor"):
        assert s.tile == "robot" and s.y + s.h <= drives.y, s.id
    assert can.y <= proprio.y and drives.y + drives.h <= can.y + can.h
    cam, bridge = BY_ID["cameras"], BY_ID["sensor-bridge"]
    assert (cam.y, cam.h) == (bridge.y, bridge.h)


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip()


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_vendor_figures_are_labelled_as_nvidias():
    """Any stat quoting the rating, the power range or the price says whose
    figure it is; the twin's own loop numbers say they are illustrative."""
    for s in ANATOMY.stats:
        if any(t in s.value for t in ("TFLOPS", "40–130 W", "$3,499")):
            assert "NVIDIA" in s.label, s.label
        if "50,000" in s.value:
            assert "illustrative" in s.label, s.label


def test_every_source_says_how_it_was_read():
    """After the November 2026 verification pass every listed source was
    read as raw text (page text, PDF text or raw Markdown) and says so with
    the date; the older markers stay valid for any source added unread."""
    for s in ANATOMY.sources:
        assert any(t in s.label for t in (
            "Read as raw", "Read as PDF text", "search excerpts only.", "not opened.",
        )), s.label
        if "Read as" in s.label:
            assert "2026" in s.label, s.label


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "tile" in data["regions"][0]
