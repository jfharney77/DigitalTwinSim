"""Geometry/data invariants for the PowerScale Cybersecurity Suite map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
PRODUCTION_KINDS = EXPECTED_KINDS - {"gap", "vault"}


def _of(*kinds: str):
    return [r for r in ANATOMY.regions if r.kind in kinds]


def _one(kind: str):
    found = _of(kind)
    assert len(found) == 1, f"expected exactly one {kind}, got {len(found)}"
    return found[0]


def _span(regions):
    return min(r.x for r in regions), max(r.x + r.w for r in regions)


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


def test_one_of_each_singular_kind():
    for kind in ("namespace", "audit", "detector", "snapshot", "siem", "dr", "gap", "vault"):
        _one(kind)


def test_no_identity_is_drawn_differently_from_another():
    """The detector has no list of suspects: six identical boxes in one row,
    left to right. The one that gets locked is told apart by the trace, never
    by the drawing."""
    users = _of("user")
    assert len(users) == 6
    assert len({(u.w, u.h, u.y) for u in users}) == 1
    xs = [u.x for u in users]
    assert xs == sorted(xs) and len(set(xs)) == len(xs)


def test_shares_are_uniform_and_in_one_row():
    shares = _of("share")
    assert len(shares) == 3
    assert len({(s.w, s.h, s.y) for s in shares}) == 1


def test_the_data_path_reads_top_to_bottom():
    """Identities above shares above the cluster: the order a request
    travels."""
    cluster = _one("namespace")
    for u in _of("user"):
        for s in _of("share"):
            assert u.y + u.h <= s.y, (u.id, s.id)
    for s in _of("share"):
        assert s.y + s.h <= cluster.y, s.id


def test_one_file_system_lies_under_every_share_and_every_identity():
    """The cluster is one namespace: every share and every identity sits
    within its width, and it is the only production region that wide."""
    cluster = _one("namespace")
    for r in _of("user", "share"):
        assert cluster.x <= r.x and r.x + r.w <= cluster.x + cluster.w, r.id
    for r in ANATOMY.regions:
        if r.kind in PRODUCTION_KINDS and r.id != cluster.id:
            assert r.w < cluster.w, r.id


def test_the_detector_is_beside_the_data_path_not_in_it():
    """The lesson the honest cost rests on. Nothing but shares sits between
    the identities and the cluster; the audit stream is below the cluster and
    the detector below the audit stream. A request never passes through the
    detector, so it adds no latency and sees every write after the fact."""
    cluster = _one("namespace")
    audit = _one("audit")
    detector = _one("detector")
    top = min(u.y for u in _of("user"))
    for r in ANATOMY.regions:
        if r.kind in PRODUCTION_KINDS - {"user", "share", "namespace"}:
            assert r.y >= cluster.y + cluster.h, f"{r.id} is drawn in the data path"
    assert top < cluster.y
    assert cluster.y + cluster.h <= audit.y
    assert audit.y + audit.h <= detector.y
    # The detector reads the stream directly above it.
    assert detector.x < audit.x + audit.w and audit.x < detector.x + detector.w


def test_the_vault_is_behind_a_gap_that_nothing_goes_around():
    """Every production region is strictly left of the gap, the vault
    strictly right, and the gap is at least as tall as production."""
    gap = _one("gap")
    vault = _one("vault")
    production = [r for r in ANATOMY.regions if r.kind in PRODUCTION_KINDS]
    for r in production:
        assert r.x + r.w <= gap.x, r.id
    assert vault.x >= gap.x + gap.w
    assert gap.y <= min(r.y for r in production)
    assert gap.y + gap.h >= max(r.y + r.h for r in production)
    assert gap.y <= vault.y and vault.y + vault.h <= gap.y + gap.h


def test_the_dr_cluster_is_on_the_production_side():
    """Failover is not isolation: the DR target is reachable, the vault is
    not."""
    assert _one("dr").x + _one("dr").w <= _one("gap").x


def test_photo_credited_and_local():
    assert ANATOMY.photo is not None
    assert ANATOMY.photo.credit.strip()
    assert ANATOMY.photo.url.startswith("/"), "no external images"
    assert "not a Dell product image" in ANATOMY.photo.credit
    for r in ANATOMY.regions:
        # a region may carry a licensed photograph, locked in photos.lock.json
        if r.photo is not None:
            assert r.photo.url.startswith("/photos/"), r.id
            assert r.photo.caption.strip() and r.photo.credit.strip(), r.id


def test_sources_and_stats_present():
    assert len(ANATOMY.sources) >= 3
    for s in ANATOMY.sources:
        assert s.url.startswith("http") and s.label.strip()
    assert ANATOMY.stats


def test_what_is_not_dells_statement_is_labelled():
    """Dell does not name the engine's maker; the copy says so and says
    whose documentation the mechanics follow."""
    text = ANATOMY.overview + " ".join(s.value for s in ANATOMY.stats)
    assert "Superna" in text
    assert "illustrative" in text
    assert "not announced Cyber Detect for PowerScale" in ANATOMY.overview
