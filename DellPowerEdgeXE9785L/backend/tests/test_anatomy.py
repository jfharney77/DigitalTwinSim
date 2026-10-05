"""Geometry/data invariants for the XE9785L node floorplan and its mesh."""

import itertools
import math
from typing import get_args

from app.anatomy import ANATOMY, MESH_CX, MESH_CY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
GPUS = [f"g{i}" for i in range(1, 9)]
GPU_IDS = {f"gpu-{g}" for g in GPUS}


def _centre(r):
    return (r.x + r.w / 2, r.y + r.h / 2)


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


def test_eight_identical_gpus():
    """Eight OAM sockets on one baseboard, all drawn identically."""
    gpus = [r for r in ANATOMY.regions if r.kind == "gpu"]
    assert {r.id for r in gpus} == GPU_IDS
    first = gpus[0]
    for r in gpus[1:]:
        assert r.w == first.w and r.h == first.h, f"{r.id} differs in size"


def test_every_pair_of_gpus_has_exactly_one_direct_link():
    """The full mesh, as data: 28 links, one per unordered GPU pair, no
    duplicates, no self-links, and nothing but GPUs at either end."""
    pairs = [frozenset((l.a, l.b)) for l in ANATOMY.links]
    assert len(pairs) == 28
    assert len(set(pairs)) == 28, "a GPU pair is linked twice"
    expected = {frozenset(p) for p in itertools.combinations(sorted(GPU_IDS), 2)}
    assert set(pairs) == expected
    ids = [l.id for l in ANATOMY.links]
    assert len(ids) == len(set(ids))


def test_every_gpu_has_seven_links():
    """Seven Infinity Fabric links per MI355X (AMD), one to each peer."""
    degree = {g: 0 for g in GPU_IDS}
    for l in ANATOMY.links:
        degree[l.a] += 1
        degree[l.b] += 1
    assert set(degree.values()) == {7}


def test_there_is_no_switch_in_the_box():
    """No region kind is a switch, and every link ends on a GPU at both
    ends: a GPU-to-GPU path never passes through anything else."""
    kinds = {r.kind for r in ANATOMY.regions}
    assert not {k for k in kinds if "switch" in k}
    by_id = {r.id: r for r in ANATOMY.regions}
    for l in ANATOMY.links:
        assert by_id[l.a].kind == "gpu" and by_id[l.b].kind == "gpu", l.id


def test_the_centre_of_the_gpu_field_is_empty():
    """Where the XE9680 draws an NVSwitch strip, this drawing has nothing:
    no non-GPU region touches the GPU field's bounding box."""
    gpus = [r for r in ANATOMY.regions if r.kind == "gpu"]
    x0 = min(r.x for r in gpus)
    y0 = min(r.y for r in gpus)
    x1 = max(r.x + r.w for r in gpus)
    y1 = max(r.y + r.h for r in gpus)
    assert x0 < MESH_CX < x1 and y0 < MESH_CY < y1
    for r in ANATOMY.regions:
        if r.kind == "gpu":
            continue
        disjoint = r.x + r.w <= x0 or x1 <= r.x or r.y + r.h <= y0 or y1 <= r.y
        assert disjoint, f"{r.id} sits inside the GPU field"


def test_no_gpu_is_privileged():
    """Every GPU centre sits the same distance from the field's centre: in a
    full mesh no GPU is closer to the others than any other is."""
    dists = [
        math.dist(_centre(r), (MESH_CX, MESH_CY))
        for r in ANATOMY.regions
        if r.kind == "gpu"
    ]
    assert max(dists) - min(dists) < 0.05


def test_every_gpu_has_its_own_nic_behind_the_host():
    """One NIC per GPU, paired by id suffix, drawn uniformly at the rear,
    strictly right of the GPU field and the host."""
    nics = [r for r in ANATOMY.regions if r.kind == "network"]
    assert {r.id for r in nics} == {f"nic-{g}" for g in GPUS}
    first = nics[0]
    host = next(r for r in ANATOMY.regions if r.kind == "compute")
    for r in nics:
        assert r.w == first.w and r.h == first.h, f"{r.id} differs in size"
        assert host.x + host.w <= r.x, f"{r.id} not behind the host"
    for g in (r for r in ANATOMY.regions if r.kind == "gpu"):
        assert g.x + g.w <= host.x


def test_the_gpu_field_dominates_the_node():
    area: dict[str, float] = {}
    for r in ANATOMY.regions:
        area[r.kind] = area.get(r.kind, 0.0) + r.w * r.h
    gpu_area = area.pop("gpu")
    for kind, a in area.items():
        assert gpu_area > a, f"{kind} ({a}) out-draws the GPU field ({gpu_area})"


def test_coolant_brackets_the_gpu_field():
    """Supply above, return below: the loop spans the whole GPU field."""
    supply = next(r for r in ANATOMY.regions if r.id == "coolant-supply")
    ret = next(r for r in ANATOMY.regions if r.id == "coolant-return")
    for g in (r for r in ANATOMY.regions if r.kind == "gpu"):
        assert supply.y + supply.h <= g.y and g.y + g.h <= ret.y, g.id
        assert supply.x <= g.x and g.x + g.w <= supply.x + supply.w, g.id


def test_expected_shared_counts():
    assert sum(1 for r in ANATOMY.regions if r.kind == "airflow") == 2
    assert sum(1 for r in ANATOMY.regions if r.kind == "coolant") == 2
    for kind in ("compute", "storage", "power", "management"):
        assert sum(1 for r in ANATOMY.regions if r.kind == kind) == 1, kind


def test_kinds_are_expected_set():
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds == EXPECTED_KINDS


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "links" in data and set(data["links"][0]) == {"id", "a", "b"}
