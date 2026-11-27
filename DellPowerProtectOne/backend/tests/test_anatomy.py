"""Geometry/data invariants for the PowerProtect One platform map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
STORAGE_KINDS = {"storage", "lock", "storageunit", "boost"}
SERVICE_KINDS = {"access", "insight", "lifecycle"}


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


def test_counts_per_kind():
    for kind in ("ghost", "control", "access", "insight", "lifecycle",
                 "storage", "lock", "boost", "thirdparty", "platform"):
        _one(kind)
    assert len(_of("orchestration")) == 3
    assert len(_of("storageunit")) == 2
    assert len(_of("asset")) == 3


def test_one_control_plane_spans_both_engines_and_nothing_else_does():
    """The claim, drawn: exactly one shape reaches across the orchestration
    half and the storage half."""
    o0, o1 = _span(_of("orchestration"))
    s0, s1 = _span(_of(*STORAGE_KINDS))
    spanning = [
        r.id for r in ANATOMY.regions if r.x <= o0 and r.x + r.w >= s1
    ]
    assert spanning == ["control-plane"]
    assert o1 < s0, "the two engines must be separate columns"


def test_nothing_is_drawn_between_the_engines():
    """A hand-off is not a place on this map: the gap between the two engine
    columns is empty at the engines' own height."""
    orch = _of("orchestration")
    store = _of(*STORAGE_KINDS)
    gap0 = max(r.x + r.w for r in orch)
    gap1 = min(r.x for r in store)
    assert gap1 - gap0 >= 4, "the gap must be visible"
    top = min(r.y for r in orch + store)
    bottom = max(r.y + r.h for r in orch + store)
    for r in ANATOMY.regions:
        in_rows = r.y < bottom and r.y + r.h > top
        in_gap = r.x < gap1 and r.x + r.w > gap0
        assert not (in_rows and in_gap), f"{r.id} sits between the engines"


def test_the_control_plane_is_above_everything_it_governs():
    control = _one("control")
    for r in ANATOMY.regions:
        if r.kind in ("ghost", "control"):
            continue
        assert r.y >= control.y + control.h, r.id
    # Its services sit directly beneath it, above both engines.
    engines_top = min(r.y for r in _of("orchestration", *STORAGE_KINDS))
    for r in _of(*SERVICE_KINDS):
        assert r.y + r.h <= engines_top, r.id


def test_the_ghost_console_covers_storage_only():
    """The second console is the Data Domain's: it is drawn over the storage
    column, never reaches the orchestration column, and is narrower than the
    real control plane."""
    ghost = _one("ghost")
    control = _one("control")
    _, o1 = _span(_of("orchestration"))
    s0, s1 = _span(_of(*STORAGE_KINDS))
    assert ghost.y + ghost.h <= control.y
    assert ghost.x >= s0 and ghost.x + ghost.w <= s1
    assert ghost.x > o1
    assert ghost.w < control.w


def test_orchestration_blocks_are_one_uniform_row():
    orch = _of("orchestration")
    assert len({(r.w, r.h, r.y) for r in orch}) == 1


def test_storage_units_are_drawn_identically():
    """A storage unit serving a policy and one opened to a third-party tool
    are the same kind of thing with the same limits."""
    units = _of("storageunit")
    assert len({(r.w, r.h, r.y) for r in units}) == 1
    store = _one("storage")
    for u in units:
        assert u.y >= store.y + store.h, "units sit on the store"


def test_dd_boost_sits_between_the_storage_units_and_the_writers():
    boost = _one("boost")
    for u in _of("storageunit"):
        assert u.y + u.h <= boost.y
        assert boost.x <= u.x and u.x + u.w <= boost.x + boost.w
    for w in _of("asset", "thirdparty"):
        assert w.y >= boost.y + boost.h, w.id


def test_assets_are_uniform_and_under_the_orchestration_column():
    assets = _of("asset")
    assert len({(r.w, r.h, r.y) for r in assets}) == 1
    o0, o1 = _span(_of("orchestration"))
    for a in assets:
        assert o0 <= a.x and a.x + a.w <= o1, a.id


def test_the_third_party_tool_reaches_storage_without_the_orchestration_column():
    """It sits under the storage column, clear of Dell's orchestration, and
    directly beneath the storage unit opened for it."""
    tool = _one("thirdparty")
    _, o1 = _span(_of("orchestration"))
    assert tool.x > o1
    opened = next(r for r in ANATOMY.regions if r.id == "su-open")
    assert (tool.x, tool.w) == (opened.x, opened.w)


def test_photo_is_local_and_credited():
    assert ANATOMY.photo is not None
    assert ANATOMY.photo.url.startswith("/") and "//" not in ANATOMY.photo.url
    assert "not a Dell product image" in ANATOMY.photo.credit
    for r in ANATOMY.regions:
        if r.photo is not None:
            assert r.photo.credit.strip() and r.photo.url.startswith("/")


def test_sources_are_carried_and_dell_claims_are_labelled():
    urls = [s.url for s in ANATOMY.sources]
    assert any("dell.com" in u for u in urls)
    assert any("storagereview.com" in u for u in urls)
    assert all(u.startswith("https://") for u in urls)
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert "Dell internal analysis" in stats["Dell's claims"]
    assert "not Dell's count" in stats["Hand-offs in this twin"]
