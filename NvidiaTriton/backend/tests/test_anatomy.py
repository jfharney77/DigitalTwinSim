"""Geometry/data invariants for the Dynamo-Triton request-path map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _one(kind: str):
    found = _of(kind)
    assert len(found) == 1, f"expected exactly one {kind}, got {len(found)}"
    return found[0]


def _right(r) -> float:
    return r.x + r.w


def _bottom(r) -> float:
    return r.y + r.h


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


def test_one_of_everything_and_two_baseline_blocks():
    for kind in EXPECTED_KINDS - {"baseline"}:
        _one(kind)
    assert {r.id for r in _of("baseline")} == {"single-queue", "single-instance"}


def test_the_request_path_reads_left_to_right():
    """Client, frontend, queue, batcher, instance, GPU: each strictly right
    of the one before, so the map reads in the direction a request goes."""
    path = [_one(k) for k in ("client", "frontend", "queue", "batcher", "instance", "gpu")]
    for a, b in zip(path, path[1:]):
        assert _right(a) <= b.x, f"{b.id} is not right of {a.id}"


def test_the_batcher_is_the_only_thing_between_the_queue_and_the_instance():
    """The lesson in space: the deliberate wait happens in one place, after
    the queue and before the GPU, and nothing else sits there."""
    queue, batcher, instance = _one("queue"), _one("batcher"), _one("instance")
    assert _right(queue) <= batcher.x and _right(batcher) <= instance.x
    assert (batcher.y, batcher.h) == (queue.y, queue.h) == (instance.y, instance.h)
    for r in ANATOMY.regions:
        if r.id == batcher.id:
            continue
        in_gap_x = r.x < instance.x and _right(r) > _right(queue)
        in_lane_y = r.y < _bottom(queue) and _bottom(r) > queue.y
        assert not (in_gap_x and in_lane_y), f"{r.id} sits between queue and instance"


def test_the_baseline_lane_is_the_same_model_minus_the_batcher():
    """One model, two configurations: the queues match and the instances
    match, in size and column, and where the top lane has a batcher the
    bottom lane has nothing at all."""
    queue, instance = _one("queue"), _one("instance")
    sq, si = BY_ID["single-queue"], BY_ID["single-instance"]
    assert (sq.x, sq.w, sq.h) == (queue.x, queue.w, queue.h)
    assert (si.x, si.w, si.h) == (instance.x, instance.w, instance.h)
    assert sq.y == si.y and sq.y >= _bottom(queue)
    for r in ANATOMY.regions:
        in_gap_x = r.x < si.x and _right(r) > _right(sq)
        in_lane_y = r.y < _bottom(sq) and _bottom(r) > sq.y
        assert not (in_gap_x and in_lane_y), f"{r.id} sits in the baseline lane's gap"


def test_the_shared_parts_span_both_lanes():
    """The same clients, the same endpoints and the same GPU serve both
    configurations, so each spans from the top lane to the bottom one."""
    top, bottom = _one("queue").y, _bottom(BY_ID["single-queue"])
    for kind in ("client", "frontend", "gpu"):
        r = _one(kind)
        assert r.y <= top and _bottom(r) >= bottom, r.id


def test_configuration_and_metrics_are_off_the_request_path():
    """They set the path up and observe it; no request passes through them."""
    lanes_bottom = _bottom(BY_ID["single-queue"])
    for kind in ("config", "metrics"):
        assert _one(kind).y >= lanes_bottom, kind


def test_the_queue_is_drawn_larger_than_the_batcher():
    """Requests spend their waiting time in the queue; the batcher is a
    decision, not a place."""
    queue, batcher = _one("queue"), _one("batcher")
    assert queue.w * queue.h > batcher.w * batcher.h


def test_photo_is_local_and_credited():
    photo = ANATOMY.photo
    assert photo is not None
    assert photo.url.startswith("/") and "://" not in photo.url
    assert photo.credit.strip() and "not an NVIDIA image" in photo.credit
    for r in ANATOMY.regions:
        if r.photo is not None:
            assert r.photo.credit.strip()


def test_sources_are_listed_and_the_name_is_current():
    assert len(ANATOMY.sources) >= 5
    assert all(s.url.startswith("https://") for s in ANATOMY.sources)
    assert "Dynamo-Triton" in ANATOMY.name
    assert "Triton Inference Server" in ANATOMY.generation
