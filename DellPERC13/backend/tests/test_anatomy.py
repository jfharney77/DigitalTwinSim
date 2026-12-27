"""Geometry/data invariants for the PERC H975i block map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.engine import CACHE_GB, FLASH_GB
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _zone(zone: str):
    return [r for r in ANATOMY.regions if r.zone == zone]


def _box(regions):
    return (
        min(r.x for r in regions), min(r.y for r in regions),
        max(r.x + r.w for r in regions), max(r.y + r.h for r in regions),
    )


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


def test_one_of_everything_except_the_drives():
    for kind in EXPECTED_KINDS - {"drive"}:
        assert len(_of(kind)) == 1, kind
    assert {r.id for r in _of("drive")} == {f"drive-{n}" for n in (1, 2, 3, 4)}


def test_zones_are_server_link_controller_drives():
    assert {r.zone for r in ANATOMY.regions} == {"server", "link", "controller", "drives"}
    assert {r.id for r in _zone("server")} == {"idrac", "host", "server-power"}
    assert [r.id for r in _zone("link")] == ["host-link"]
    assert {r.id for r in _zone("controller")} == {"cache", "flash", "roc", "energy-pack"}


def test_the_map_reads_left_to_right_server_link_controller_drives():
    """The zones are four disjoint columns in the order a write travels."""
    s, l, c, d = (_box(_zone(z)) for z in ("server", "link", "controller", "drives"))
    assert s[2] <= l[0] and l[2] <= c[0] and c[2] <= d[0]
    (backplane,) = _of("backplane")
    for drive in _of("drive"):
        assert backplane.x + backplane.w <= drive.x


def test_a_write_travels_one_row():
    """Host, link, RAID-on-chip and backplane share a horizontal line: the
    link's row lies inside each of them. The drives fan out from the
    backplane."""
    (link,) = _of("link")
    (host,) = _of("host")
    (roc,) = _of("roc")
    (backplane,) = _of("backplane")
    for r in (host, roc, backplane):
        assert r.y <= link.y and link.y + link.h <= r.y + r.h, r.id


def test_the_chip_spans_the_controller_from_the_link_to_the_backplane_side():
    (roc,) = _of("roc")
    box = _box(_zone("controller"))
    assert (roc.x, roc.x + roc.w) == (box[0], box[2])


def test_what_keeps_the_promise_is_inside_the_controller_and_off_the_data_row():
    """The geometry lesson. Cache, flash and energy pack sit strictly between
    the link and the backplane, and none of them is on the row a write
    travels: cache and flash above the chip, the pack below."""
    (link,) = _of("link")
    (backplane,) = _of("backplane")
    (roc,) = _of("roc")
    (cache,) = _of("cache")
    (flash,) = _of("flash")
    (pack,) = _of("energy")
    for r in (cache, flash, pack):
        assert r.zone == "controller"
        assert link.x + link.w <= r.x and r.x + r.w <= backplane.x, r.id
        assert r.x >= roc.x and r.x + r.w <= roc.x + roc.w, r.id
    assert cache.y + cache.h <= roc.y and flash.y + flash.h <= roc.y
    assert pack.y >= roc.y + roc.h


def test_the_save_path_is_a_short_hop_that_never_leaves_the_controller():
    """Flash is the cache's immediate neighbour on the same row, with nothing
    between them, and the gap is smaller than either block: the copy never
    crosses the link, the chip's row or the backplane."""
    (cache,) = _of("cache")
    (flash,) = _of("flash")
    assert (cache.y, cache.h) == (flash.y, flash.h)
    gap = flash.x - (cache.x + cache.w)
    assert 0 < gap < min(cache.w, flash.w)
    for r in ANATOMY.regions:
        if r.id in (cache.id, flash.id):
            continue
        between_x = r.x < flash.x and r.x + r.w > cache.x + cache.w
        between_y = r.y < cache.y + cache.h and r.y + r.h > cache.y
        assert not (between_x and between_y), r.id


def test_the_flash_is_drawn_at_least_as_large_as_the_cache_it_must_hold():
    (cache,) = _of("cache")
    (flash,) = _of("flash")
    assert flash.w * flash.h >= cache.w * cache.h
    assert FLASH_GB >= CACHE_GB


def test_server_power_and_idrac_are_outside_the_controller():
    """What the cut takes away is drawn outside the outline, on the far side
    from the drives; what survives it is inside."""
    box = _box(_zone("controller"))
    for rid in ("server-power", "idrac", "host"):
        r = BY_ID[rid]
        assert r.x + r.w <= box[0], rid
    (pack,) = _of("energy")
    assert box[0] <= pack.x and pack.x + pack.w <= box[2]
    assert box[1] <= pack.y and pack.y + pack.h <= box[3]


def test_the_link_is_the_thinnest_thing_drawn():
    (link,) = _of("link")
    for r in ANATOMY.regions:
        if r.id != link.id:
            assert link.h < r.h, r.id


def test_four_identical_drives_in_one_column():
    drives = sorted(_of("drive"), key=lambda r: r.y)
    first = drives[0]
    for r in drives[1:]:
        assert (r.x, r.w, r.h) == (first.x, first.w, first.h), r.id
    ys = [r.y for r in drives]
    assert all(b >= a + first.h for a, b in zip(ys, ys[1:]))
    (backplane,) = _of("backplane")
    assert backplane.y <= ys[0] and ys[-1] + first.h <= backplane.y + backplane.h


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


def test_every_stat_says_whose_figure_it_is():
    for s in ANATOMY.stats:
        assert "(Dell)" in s.label or s.value == "Illustrative", s.label


def test_the_unpublished_figures_are_stated_as_unpublished():
    values = " | ".join(s.value for s in ANATOMY.stats)
    assert "size not published" in values
    assert "capacity not published" in values
    assert "gives no size" in BY_ID["cache"].description
    assert "H965i" in BY_ID["cache"].description
    assert "publishes no capacity" in BY_ID["energy-pack"].description.replace("\n", " ")
    assert "illustrative" in BY_ID["energy-pack"].description


def test_sources_cover_dell_broadcom_and_the_review():
    urls = " ".join(s.url for s in ANATOMY.sources)
    assert "dell.com" in urls and "broadcom.com" in urls and "storagereview.com" in urls
    for s in ANATOMY.sources:
        assert s.url.startswith("https://") and " " not in s.url
    mirror = next(s for s in ANATOMY.sources if "accentuate" in s.url)
    assert "mirror" in mirror.label


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "zone" in data["regions"][0]
