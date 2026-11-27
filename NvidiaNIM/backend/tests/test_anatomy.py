"""Geometry/data invariants for the NIM container map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}
VARIES_WITH_HARDWARE = ("manifest", "selector", "downloader", "backend", "gpu", "cache")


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


def test_the_api_stands_between_the_application_and_everything_that_varies():
    """The first geometry lesson, and the reason applicationCodeChanges can
    be zero. The application is strictly left of the proxy strip; the
    manifest, selector, downloader, backend, GPUs and cache are strictly
    right of it; and the strip is tall enough that nothing goes round it."""
    (client,) = _of("client")
    (proxy,) = _of("proxy")
    assert client.x + client.w < proxy.x
    for kind in VARIES_WITH_HARDWARE + ("edge", "registry"):
        (r,) = _of(kind)
        assert proxy.x + proxy.w < r.x, f"{r.id} is not behind the API"
        assert proxy.y <= r.y and r.y + r.h <= proxy.y + proxy.h, (
            f"{r.id} reaches past the proxy strip"
        )
    assert proxy.y <= client.y and client.y + client.h <= proxy.y + proxy.h


def test_nothing_else_sits_between_the_application_and_the_proxy():
    (client,) = _of("client")
    (proxy,) = _of("proxy")
    for r in ANATOMY.regions:
        if r.id not in (client.id, proxy.id):
            assert r.x >= proxy.x + proxy.w, r.id
    assert proxy.zone == "api" and _zone("api") == [proxy]
    assert proxy.w < client.w


def test_the_selector_sits_between_the_manifest_and_the_gpus():
    """The second lesson: what could run is above the selector, what is
    there is below it, in one column."""
    (manifest,) = _of("manifest")
    (selector,) = _of("selector")
    (gpu,) = _of("gpu")
    assert manifest.y + manifest.h <= selector.y
    assert selector.y + selector.h <= gpu.y
    assert (selector.x, selector.w) == (gpu.x, gpu.w)
    assert manifest.x <= selector.x and selector.x + selector.w <= manifest.x + manifest.w


def test_the_cache_is_on_the_host_not_in_the_container():
    """The third lesson, and the reason bytesDownloadedOnRestart can be
    zero: the cache is in the host zone, below everything in the container
    zone, so removing the container does not remove it."""
    (cache,) = _of("cache")
    assert cache.zone == "host"
    assert {r.kind for r in _zone("host")} == {"gpu", "cache"}
    assert {r.kind for r in _zone("container")} == {"manifest", "selector", "downloader", "backend"}
    container_bottom = max(r.y + r.h for r in _zone("container"))
    for r in _zone("host"):
        assert r.y > container_bottom, f"{r.id} is drawn inside the container"
    assert len({(r.y, r.h) for r in _zone("host")}) == 1, "one host row"


def test_the_downloader_is_directly_above_the_cache():
    """A download goes straight down into the host directory."""
    (downloader,) = _of("downloader")
    (cache,) = _of("cache")
    assert (downloader.x, downloader.w) == (cache.x, cache.w)
    assert downloader.y + downloader.h <= cache.y
    (selector,) = _of("selector")
    assert (selector.y, selector.h) == (downloader.y, downloader.h)
    assert selector.x + selector.w < downloader.x


def test_the_backend_spans_the_gpus_and_the_cache():
    """It reads one and fills the other, and sits between the choosing and
    the host."""
    (backend,) = _of("backend")
    (gpu,) = _of("gpu")
    (cache,) = _of("cache")
    (selector,) = _of("selector")
    assert backend.x <= gpu.x and cache.x + cache.w <= backend.x + backend.w
    assert selector.y + selector.h <= backend.y and backend.y + backend.h <= gpu.y


def test_the_network_edge_is_a_narrow_full_height_strip():
    (edge,) = _of("edge")
    assert edge.zone == "edge" and _zone("edge") == [edge]
    assert edge.w <= 0.04 * ANATOMY.width
    others = [r for r in ANATOMY.regions if r.id != edge.id]
    assert edge.y <= min(r.y for r in others)
    assert edge.y + edge.h >= max(r.y + r.h for r in others)


def test_the_registry_is_the_only_thing_beyond_the_network_edge():
    (edge,) = _of("edge")
    (registry,) = _of("registry")
    assert _zone("outside") == [registry]
    assert registry.x > edge.x + edge.w
    for r in ANATOMY.regions:
        if r.id not in (registry.id, edge.id):
            assert r.x + r.w < edge.x, f"{r.id} reaches the network edge"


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
        assert "nvidia.com" in s.url


def test_what_is_unpublished_or_illustrative_is_stated():
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert "Not published" in stats["Ordering among compatible profiles"]
    assert stats["Model, manifest, sizes and timings in this twin"] == "Illustrative"
    assert "NVIDIA's NIM FAQ" in stats["NVIDIA AI Enterprise list price"]
    assert "simplification" in BY_ID["selector"].description
    assert "illustrative" in BY_ID["manifest"].description
    assert "illustrative" in BY_ID["gpu"].description
    assert "removed" in BY_ID["backend"].description


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "zone" in data["regions"][0]
