"""Geometry and data invariants for the H710 and A310 cluster map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.engine import pools
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BOXES = {r.id: r for r in ANATOMY.regions}
POOL_IDS = ["flash", "h710", "a310"]
ROWS = ["pool", "cpu", "media", "ceil"]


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


def test_the_namespace_is_the_only_region_spanning_every_pool():
    """One file system over three pools, drawn: the namespace covers every
    pool column and nothing else does."""
    ns = BOXES["namespace"]
    left = min(BOXES[f"pool-{p}"].x for p in POOL_IDS)
    right = max(BOXES[f"pool-{p}"].x + BOXES[f"pool-{p}"].w for p in POOL_IDS)
    assert ns.x <= left and ns.x + ns.w >= right
    for r in ANATOMY.regions:
        if r.id != "namespace":
            assert not (r.x <= left and r.x + r.w >= right), r.id
    top = min(BOXES[f"pool-{p}"].y for p in POOL_IDS)
    assert ns.y + ns.h <= top, "the namespace sits above the pools"


def test_three_pools_are_three_columns_with_the_same_rows():
    for row in ROWS:
        first = BOXES[f"{row}-flash"]
        for p in POOL_IDS:
            r = BOXES[f"{row}-{p}"]
            assert (r.y, r.w, r.h) == (first.y, first.w, first.h), r.id
            assert r.x == BOXES[f"pool-{p}"].x, f"{r.id} not in its pool's column"
    xs = [BOXES[f"pool-{p}"].x for p in POOL_IDS]
    assert xs == sorted(xs), "flash, then H710, then A310: the order the file travels"


def test_the_h710_and_a310_columns_are_drawn_identically():
    """The lesson, drawn: the two hard-disk pools have the same geometry in
    every row. The only thing that tells them apart is the data in the
    processor row."""
    for row in [*ROWS, "cache"]:
        h, a = BOXES[f"{row}-h710"], BOXES[f"{row}-a310"]
        assert (h.y, h.w, h.h, h.kind) == (a.y, a.w, a.h, a.kind), row
    assert BOXES["media-h710"].label == BOXES["media-a310"].label
    assert BOXES["cache-h710"].label == BOXES["cache-a310"].label
    assert BOXES["cpu-h710"].label != BOXES["cpu-a310"].label
    assert "16" in BOXES["cpu-h710"].label and "8" in BOXES["cpu-a310"].label


def test_only_the_hard_disk_pools_have_cache_ssds():
    assert "cache-flash" not in BOXES
    assert {"cache-h710", "cache-a310"} <= set(BOXES)


def test_the_map_carries_the_engines_pools():
    """Numbers on the drawing come from the backend: the anatomy's pools are
    the engine's, and the labels quote them."""
    assert [p.model_dump() for p in ANATOMY.pools] == [p.model_dump() for p in pools()]
    for p in ANATOMY.pools:
        assert str(p.nodes) in BOXES[f"pool-{p.id}"].label
        assert str(p.cores_per_node) in BOXES[f"cpu-{p.id}"].label
        assert str(p.drives) in BOXES[f"media-{p.id}"].label


def test_region_counts():
    by_kind: dict[str, list] = {}
    for r in ANATOMY.regions:
        by_kind.setdefault(r.kind, []).append(r)
    for kind in ("namespace", "interconnect", "policy"):
        assert len(by_kind[kind]) == 1, kind
    for kind in ("pool", "cpu", "media", "metrics"):
        assert len(by_kind[kind]) == 3, kind
    assert len(by_kind["cache"]) == 2


def test_kinds_are_expected_set():
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS


def test_no_photographs_are_shown():
    """None are licensed for these products (the photo test the template
    carried is deleted for that reason)."""
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_unpublished_figures_are_not_stated_as_facts():
    """Dell publishes no throughput and no PSU count for either product: the
    spec table says so in words and never gives a number for them."""
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert "illustrative" in stats["Throughput"] and "Unpublished" in stats["Throughput"]
    assert "count unpublished" in stats["Power supply"]
    for text in [ANATOMY.overview, *(r.description for r in ANATOMY.regions)]:
        assert "All-flash, all-NVMe" not in text
        assert "1U" not in text


def test_spec_sheets_that_could_not_be_opened_say_so():
    for s in ANATOMY.sources:
        if s.url.endswith(".pdf"):
            assert "not opened" in s.label, s.url


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "regions" in data and "description" in data["regions"][0]
    assert {"drivesPerNode", "coresPerNode", "diskCeilingMbps", "readLimiter"} <= set(data["pools"][0])
