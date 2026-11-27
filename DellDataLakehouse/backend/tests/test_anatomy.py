"""Geometry/data invariants for the Data Lakehouse query-path map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
ENGINE_KINDS = {"client", "coordinator", "catalog", "worker", "ghost"}
SOURCE_KINDS = {"lake", "objectstore", "database", "files"}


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
    assert ENGINE_KINDS | SOURCE_KINDS | {"network"} == EXPECTED_KINDS


def test_one_of_everything_but_the_workers():
    for kind in EXPECTED_KINDS - {"worker"}:
        _one(kind)
    assert len(_of("worker")) == 4


def test_the_network_is_the_one_boundary():
    """The lesson in space: every source lies strictly right of the network
    strip and every part of the engine strictly left. Data lives on one
    side; the engine, which stores none, on the other."""
    net = _one("network")
    for r in ANATOMY.regions:
        if r.kind in SOURCE_KINDS:
            assert r.x >= net.x + net.w, f"{r.id} is not right of the network"
        elif r.kind in ENGINE_KINDS:
            assert r.x + r.w <= net.x, f"{r.id} is not left of the network"
    # And the strip runs the full height of everything it separates.
    top = min(r.y for r in ANATOMY.regions if r.kind != "network")
    bottom = max(r.y + r.h for r in ANATOMY.regions if r.kind != "network")
    assert net.y <= top and net.y + net.h >= bottom


def test_the_coordinator_is_off_the_scan_path():
    """Workers read from sources directly. The coordinator is drawn left of
    every worker, so no straight line from a worker to a source crosses it."""
    coord = _one("coordinator")
    catalog = _one("catalog")
    for w in _of("worker"):
        assert coord.x + coord.w <= w.x, w.id
        assert catalog.x + catalog.w <= w.x, w.id
    # The catalog sits directly under the coordinator that consults it.
    assert catalog.x == coord.x and catalog.w == coord.w
    assert catalog.y >= coord.y + coord.h


def test_the_path_reads_left_to_right():
    client, coord = _one("client"), _one("coordinator")
    workers, net = _of("worker"), _one("network")
    assert client.x + client.w <= coord.x
    assert all(coord.x + coord.w <= w.x for w in workers)
    assert all(w.x + w.w <= net.x for w in workers)


def test_workers_are_identical_and_stacked():
    workers = _of("worker")
    assert len({(w.w, w.h, w.x) for w in workers}) == 1
    ys = [w.y for w in workers]
    assert ys == sorted(ys) and len(set(ys)) == 4
    assert [w.id for w in workers] == [f"worker-w{i}" for i in range(1, 5)]


def test_the_object_store_lies_directly_under_its_table():
    """The lake table is files on object storage: same column, same width,
    touching distance, with nothing between."""
    lake, store = _one("lake"), _one("objectstore")
    assert store.x == lake.x and store.w == lake.w
    assert 0 <= store.y - (lake.y + lake.h) <= 2
    for r in ANATOMY.regions:
        if r.id in (lake.id, store.id) or r.kind not in SOURCE_KINDS:
            continue
        assert r.y >= store.y + store.h, f"{r.id} sits between the table and its storage"


def test_the_sources_are_three_separate_systems():
    """Stacked in one column, disjoint, the same width: three peers, none
    of them inside another."""
    lake, db, files = _one("lake"), _one("database"), _one("files")
    assert lake.x == db.x == files.x and lake.w == db.w == files.w
    assert lake.y + lake.h < db.y and db.y + db.h < files.y


def test_the_ghost_warehouse_is_on_the_engine_side_and_under_it():
    """The copy an extract-and-load design makes would sit with the engine,
    across the network from the sources. It is drawn there, under the
    coordinator and the workers, and wide enough to span both."""
    ghost, net = _one("ghost"), _one("network")
    coord = _one("coordinator")
    workers = _of("worker")
    assert ghost.x + ghost.w <= net.x
    assert ghost.y >= max(w.y + w.h for w in workers)
    assert ghost.x <= coord.x
    assert ghost.x + ghost.w >= max(w.x + w.w for w in workers)
    assert "never" in ghost.label.lower()


def test_photo_is_local_and_credited():
    assert ANATOMY.photo is not None
    assert ANATOMY.photo.url.startswith("/") and "//" not in ANATOMY.photo.url
    assert "not a Dell product image" in ANATOMY.photo.credit
    for r in ANATOMY.regions:
        if r.photo is not None:
            assert r.photo.credit.strip(), r.id


def test_sources_and_stats_present():
    assert len(ANATOMY.sources) >= 8
    for s in ANATOMY.sources:
        assert s.url.startswith("https://") and s.label.strip()
    hosts = " ".join(s.url for s in ANATOMY.sources)
    assert "dell" in hosts and "starburst.io" in hosts and "trino.io" in hosts
    assert len(ANATOMY.stats) >= 6


def test_vendor_claims_are_labelled_as_claims():
    """The 90% / 53% figures are Starburst's and Dell's, never the twin's."""
    import json

    from app.catalog import CATALOG

    blobs = [json.dumps(ANATOMY.model_dump())]
    blobs += [json.dumps(c.model_dump()) for c in CATALOG]
    for stat in ANATOMY.stats:
        if "90%" in stat.value or "53%" in stat.value:
            assert "Starburst" in stat.value or "Dell" in stat.value
    for cat in CATALOG:
        for opt in cat.options:
            text = opt.summary + " " + opt.details
            if "90%" in text or "53%" in text or "6x" in text or "3x" in text:
                assert any(w in text for w in ("Dell", "Starburst", "GigaOm")), opt.id
                assert "claim" in text.lower() or "cites" in text or "states" in text, opt.id


def test_camel_case_wire_format():
    from app.engine import simulate

    an = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in an and "form_factor" not in an
    state = simulate()[-1].model_dump(by_alias=True)
    for key in (
        "activeRegions", "rowsInScopeM", "rowsLeftAtSourceM",
        "rowsMovedToEngineM", "movedToEngineGb", "rowsDiscardedAtEngineM",
        "rowsJoinedM", "resultRows", "sourcesWithPushdown", "splitsPlanned",
        "splitsDone", "workersScanning", "copiedToWarehouseGb",
        "warehouseCopyAvoidedGb", "elapsedMs", "cycleCost",
    ):
        assert key in state, key
