"""Geometry/data invariants for the MetadataIQ metadata-path map."""

from typing import get_args

from app.anatomy import ANATOMY, CLUSTER_COUNT, LINKS
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
CLUSTER_KINDS = {"namespace", "snapshot", "changelist", "transfer"}
OFF_CLUSTER_KINDS = {"index", "dashboard", "client"}
BY_ID = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _one(kind: str):
    found = _of(kind)
    assert len(found) == 1, f"expected exactly one {kind}, got {len(found)}"
    return found[0]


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
    assert CLUSTER_KINDS | OFF_CLUSTER_KINDS | {"boundary", "ghost"} == EXPECTED_KINDS


def test_three_identical_clusters_and_one_of_everything_else():
    """Every cluster carries the same four parts, the same size, in the
    same columns: MetadataIQ is the same pipeline on each."""
    for kind in CLUSTER_KINDS:
        found = _of(kind)
        assert len(found) == CLUSTER_COUNT == 3, kind
        assert len({(r.x, r.w, r.h) for r in found}) == 1, kind
        ys = [r.y for r in found]
        assert ys == sorted(ys) and len(set(ys)) == 3
        assert {r.id.rsplit("-", 1)[1] for r in found} == {"c1", "c2", "c3"}
    for kind in EXPECTED_KINDS - CLUSTER_KINDS:
        _one(kind)


def test_each_cluster_is_one_row_read_left_to_right():
    """Path, snapshots, changelist, transfer: the order the metadata moves
    in, drawn in that order, each cluster on its own row."""
    for i in range(1, CLUSTER_COUNT + 1):
        row = [BY_ID[f"{p}-c{i}"] for p in ("fs", "snap", "changelist", "transfer")]
        assert len({(r.y, r.h) for r in row}) == 1
        for a, b in zip(row, row[1:]):
            assert a.x + a.w <= b.x, (a.id, b.id)


def test_the_index_lives_off_the_cluster():
    """The lesson in space: every cluster part lies strictly left of the
    boundary strip, and the index, Kibana and the client strictly right."""
    wan = _one("boundary")
    for r in ANATOMY.regions:
        if r.kind in CLUSTER_KINDS:
            assert r.x + r.w <= wan.x, f"{r.id} is not left of the boundary"
        elif r.kind in OFF_CLUSTER_KINDS:
            assert r.x >= wan.x + wan.w, f"{r.id} is not right of the boundary"
    separated = [r for r in ANATOMY.regions if r.kind not in ("boundary", "ghost")]
    assert wan.y <= min(r.y for r in separated)
    assert wan.y + wan.h >= max(r.y + r.h for r in separated)


def test_the_index_stands_between_the_asker_and_the_clusters():
    """Whoever asks is on the far side of the index from every cluster, so
    no straight line from the client or Kibana to a cluster misses it; and
    the index is tall enough to face all three clusters."""
    index, wan = _one("index"), _one("boundary")
    for kind in ("dashboard", "client"):
        r = _one(kind)
        assert r.x >= index.x + index.w, kind
        assert index.y <= r.y and r.y + r.h <= index.y + index.h, kind
    assert wan.x + wan.w <= index.x
    centres = [r.y + r.h / 2 for r in _of("transfer")]
    assert index.y <= min(centres) and max(centres) <= index.y + index.h


def test_the_index_is_the_biggest_thing_off_the_cluster():
    index = _one("index")
    for kind in ("dashboard", "client"):
        r = _one(kind)
        assert index.w * index.h > r.w * r.h


def test_the_tree_walk_is_the_only_thing_that_crosses_the_boundary():
    """A walk goes from the asker into every cluster. It is drawn as one
    dashed bar under everything, spanning from the clusters' file systems to
    the client, and it is the only region on both sides of the strip."""
    ghost, wan = _one("ghost"), _one("boundary")
    assert ghost.x < wan.x and ghost.x + ghost.w > wan.x + wan.w
    assert ghost.y >= wan.y + wan.h
    assert ghost.x <= min(r.x for r in _of("namespace"))
    assert ghost.x + ghost.w >= _one("client").x + _one("client").w
    assert "never" in ghost.label.lower()
    for r in ANATOMY.regions:
        if r.kind in ("ghost", "boundary"):
            continue
        assert r.x + r.w <= wan.x or r.x >= wan.x + wan.w, r.id
        assert r.y + r.h <= ghost.y, f"{r.id} is not above the ghost"


# --- the path as a graph -----------------------------------------------------


def _reach(start: str, kind: str) -> set[str]:
    seen, frontier = set(), [start]
    while frontier:
        here = frontier.pop()
        for link in LINKS:
            if link.kind == kind and link.a == here and link.b not in seen:
                seen.add(link.b)
                frontier.append(link.b)
    return seen


def test_links_join_real_regions():
    assert ANATOMY.links == LINKS
    for link in LINKS:
        assert link.a in BY_ID and link.b in BY_ID, link
        assert link.a != link.b


def test_a_question_reaches_the_index_and_stops():
    """Follow the ask hops from the client: Kibana and the index, and
    nothing on the cluster side. No ask hop touches the boundary."""
    assert _reach("client", "ask") == {"kibana", "index"}
    for link in LINKS:
        if link.kind == "ask":
            assert BY_ID[link.a].kind in OFF_CLUSTER_KINDS
            assert BY_ID[link.b].kind in OFF_CLUSTER_KINDS


def test_every_clusters_metadata_reaches_the_index():
    """The metadata did travel: from each file system, the export hops lead
    through that cluster's own snapshot, changelist and transfer, across the
    boundary, to the index, and no further."""
    for i in range(1, CLUSTER_COUNT + 1):
        assert _reach(f"fs-c{i}", "export") == {
            f"snap-c{i}", f"changelist-c{i}", f"transfer-c{i}", "wan", "index",
        }
    assert _reach("index", "export") == set()


def test_nothing_flows_from_the_index_back_to_a_cluster():
    for link in LINKS:
        if BY_ID[link.a].kind in OFF_CLUSTER_KINDS | {"boundary"}:
            assert BY_ID[link.b].kind not in CLUSTER_KINDS, link


def test_the_ghost_is_not_on_any_path():
    for link in LINKS:
        assert "tree-walk" not in (link.a, link.b)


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
    assert len(ANATOMY.sources) >= 5
    for s in ANATOMY.sources:
        assert s.url.startswith("https://") and s.label.strip()
        assert "dell" in s.url
    assert len(ANATOMY.stats) >= 6


def test_unpublished_figures_are_said_to_be_unpublished():
    """Dell publishes no scale, throughput or freshness figure. The map
    says so, and labels its own example as illustrative."""
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert "Not published" in stats["Scale and throughput"]
    assert "illustrative" in stats["This twin's example"]
    assert "Not published" not in stats["Batch size"]
    index = BY_ID["index"].description
    assert "publishes no" in index


def test_ownership_is_never_described_as_names():
    """The schema holds numeric uid and gid. The copy must not promise
    'whose' as a name."""
    assert "not names" in BY_ID["index"].description
    assert "numeric" in {s.label: s.value for s in ANATOMY.stats}["Ownership fields"].lower()


def test_camel_case_wire_format():
    from app.engine import simulate

    an = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in an and "form_factor" not in an
    assert set(an["links"][0]) == {"a", "b", "kind"}
    state = simulate()[-1].model_dump(by_alias=True)
    for key in (
        "activeRegions", "clustersIndexed", "entriesOnClustersK",
        "docsInIndexK", "changelistEntriesK", "batchesSent", "snapshotsHeld",
        "clusterFullPasses", "indexAgeMinutes", "changesNotInIndexK",
        "directoriesWalkedByQuery", "treeWalkAvoidedDirsK", "docsMatchedK",
        "queryMs", "elapsedMinutes", "cycleCost",
    ):
        assert key in state, key
