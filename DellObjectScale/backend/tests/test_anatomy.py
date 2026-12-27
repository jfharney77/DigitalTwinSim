"""Geometry/data invariants for the ObjectScale object-path map."""

from typing import get_args

from app.anatomy import ANATOMY, INITIAL_NODES, LINKS, NODE_COUNT, NODE_IDS
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}
TOP_ROW = ("client", "api", "router", "search", "management")


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _one(kind: str):
    found = _of(kind)
    assert len(found) == 1, f"expected exactly one {kind}, got {len(found)}"
    return found[0]


def _inside(inner, outer) -> bool:
    return (
        outer.x <= inner.x
        and inner.x + inner.w <= outer.x + outer.w
        and outer.y <= inner.y
        and inner.y + inner.h <= outer.y + outer.h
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
    for kind in EXPECTED_KINDS - {"datanode"}:
        _one(kind)


# --- the one idea, in space --------------------------------------------------


def test_the_namespace_is_flat():
    """The lesson in geometry: the namespace is one band, far wider than it
    is tall, because it has breadth and no depth."""
    ns = _one("namespace")
    assert ns.w >= 10 * ns.h
    assert ns.w >= 0.75 * ANATOMY.width
    for r in ANATOMY.regions:
        if r.kind != "namespace":
            assert r.w / r.h < ns.w / ns.h, f"{r.id} is drawn flatter than the namespace"


def test_nothing_is_drawn_inside_anything_else():
    """No region contains another. The non-overlap test already implies
    this; it is stated on its own because here it is the product's claim: a
    namespace with nothing nested in it. A box inside the namespace band
    would be a directory."""
    rs = ANATOMY.regions
    for a in rs:
        for b in rs:
            if a is not b:
                assert not _inside(a, b), f"{a.id} is drawn inside {b.id}"


def test_the_namespace_spans_every_node():
    """One table, cut across all the nodes: the band covers every node
    column, including the eight that join later, and so does the chunk
    band beneath it."""
    nodes = _of("datanode")
    left = min(r.x for r in nodes)
    right = max(r.x + r.w for r in nodes)
    for kind in ("namespace", "erasure"):
        band = _one(kind)
        assert band.x <= left and band.x + band.w >= right, kind
    spanning = [
        r for r in ANATOMY.regions
        if r.kind != "datanode" and r.x <= left and r.x + r.w >= right
    ]
    assert {r.kind for r in spanning} == {"namespace", "erasure"}


def test_sixteen_identical_nodes_in_one_row():
    nodes = _of("datanode")
    assert len(nodes) == NODE_COUNT == 16 and INITIAL_NODES == 8
    assert [r.id for r in nodes] == NODE_IDS
    assert len({(r.y, r.w, r.h) for r in nodes}) == 1
    xs = [r.x for r in nodes]
    assert xs == sorted(xs) and len(set(xs)) == NODE_COUNT
    gaps = {round(b - a, 6) for a, b in zip(xs, xs[1:])}
    assert len(gaps) == 1
    assert len({r.description for r in nodes}) == 1


def test_the_path_reads_top_to_bottom():
    """Request handling above the namespace, the namespace above the chunk
    layer, the chunk layer above the nodes: the order a key is resolved in."""
    ns, chunks = _one("namespace"), _one("erasure")
    for kind in TOP_ROW:
        r = _one(kind)
        assert r.y + r.h <= ns.y, kind
    assert ns.y + ns.h <= chunks.y
    for node in _of("datanode"):
        assert chunks.y + chunks.h <= node.y


def test_the_top_row_reads_left_to_right():
    row = [_one(k) for k in TOP_ROW]
    assert len({(r.y, r.h) for r in row}) == 1
    for a, b in zip(row, row[1:]):
        assert a.x + a.w <= b.x, (a.id, b.id)


def test_the_tree_is_drawn_deep_and_beside_the_namespace():
    """The directory tree that is not there: tall and narrow where the
    namespace is wide and flat, beside the bands and never over them."""
    tree, ns = _one("ghost"), _one("namespace")
    assert tree.h >= 3 * tree.w
    assert tree.x >= ns.x + ns.w
    assert tree.y <= ns.y and tree.y + tree.h >= max(r.y + r.h for r in _of("datanode"))
    assert "not here" in tree.label.lower()


# --- the path as a graph -----------------------------------------------------


def _reach(start: str, kinds: set[str]) -> set[str]:
    seen, frontier = set(), [start]
    while frontier:
        here = frontier.pop()
        for link in LINKS:
            if link.kind in kinds and link.a == here and link.b not in seen:
                seen.add(link.b)
                frontier.append(link.b)
    return seen


def test_links_join_real_regions():
    assert ANATOMY.links == LINKS
    for link in LINKS:
        assert link.a in BY_ID and link.b in BY_ID, link
        assert link.a != link.b
    assert len({(l.a, l.b, l.kind) for l in LINKS}) == len(LINKS)


def test_a_key_passes_through_one_namespace_region_and_no_other_table():
    """Resolving a key: request in, handler, the namespace, the chunk
    layer. One namespace hop, however the key is spelled."""
    path = _reach("client", {"request", "name"})
    assert path == {"api", "router", "namespace", "chunks"}
    assert sum(BY_ID[r].kind == "namespace" for r in path) == 1


def test_data_reaches_every_node_and_never_the_namespace():
    path = _reach("router", {"data"})
    assert path == {"chunks", *NODE_IDS}
    assert "namespace" not in path


def test_a_listing_reaches_the_namespace_and_a_search_does_not():
    assert _reach("client", {"request", "list"}) == {"api", "router", "namespace"}
    assert _reach("client", {"request", "search"}) == {"api", "router", "search"}


def test_the_tree_and_management_are_on_no_path():
    for link in LINKS:
        assert "tree" not in (link.a, link.b)
        assert "mgmt" not in (link.a, link.b)


# --- provenance --------------------------------------------------------------


def test_photo_is_local_and_credited():
    import pathlib

    assert ANATOMY.photo is not None
    assert ANATOMY.photo.url.startswith("/") and "//" not in ANATOMY.photo.url
    assert "not a Dell product image" in ANATOMY.photo.credit
    public = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
    assert (public / ANATOMY.photo.url.lstrip("/")).is_file()
    for r in ANATOMY.regions:
        assert r.photo is None, r.id


def test_sources_and_stats_present():
    assert len(ANATOMY.sources) >= 6
    for s in ANATOMY.sources:
        assert s.url.startswith("https://") and s.label.strip()
    assert sum("dell" in s.url for s in ANATOMY.sources) >= 6
    assert len(ANATOMY.stats) >= 8


def test_vendor_figures_and_unpublished_ones_are_labelled():
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert "Dell's figure" in stats["Durability"]
    assert "Not published" in stats["Partition rule and count"]
    assert "illustrative" in stats["Partition rule and count"]
    assert "illustrative" in stats["This twin's example"]
    assert "this twin's illustration" in BY_ID["router"].description
    assert "No Dell source found" in BY_ID["search"].description


def test_the_related_twins_are_named_on_the_map():
    blob = " ".join(r.description for r in ANATOMY.regions)
    for twin in ("DellPowerScale ", "DellPowerFlex", "DellPowerScaleMetadataIQ", "DellCloudIQ"):
        assert twin in blob, twin


def test_camel_case_wire_format():
    from app.engine import simulate

    an = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in an and "form_factor" not in an
    assert set(an["links"][0]) == {"a", "b", "kind"}
    state = simulate()[-1].model_dump(by_alias=True)
    for key in (
        "activeRegions", "objects", "namespaceDepth", "directories",
        "lookupsPerKey", "treeLookupsPerKey", "partition", "nodes",
        "chunksSealed", "fragmentsStored", "mirrorCopies",
        "fragmentLossesTolerated", "nodeLossesTolerated", "logicalTb",
        "rawTb", "listRequests", "keysEnumerated", "listSeconds",
        "searchRequests", "keysReturned", "searchMs", "fragmentsMoved",
        "keysChanged", "elapsedSeconds", "cycleCost",
    ):
        assert key in state, key
