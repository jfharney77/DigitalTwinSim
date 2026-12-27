"""Geometry/data invariants for the S5448F-ON rack map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))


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


def test_there_are_exactly_two_leaves_and_neither_is_privileged():
    """A VLT domain or MC-LAG is two switches, and the role of primary does
    not decide who forwards. So the leaves are drawn the same size, on the
    same row, mirrored about the centre of the map."""
    a, b = sorted(_of("leaf"), key=lambda r: r.x)
    assert len(_of("leaf")) == 2
    assert (a.w, a.h, a.y) == (b.w, b.h, b.y)
    assert a.x + a.w / 2 + b.x + b.w / 2 == ANATOMY.width
    assert {a.id, b.id} == {"leaf-a", "leaf-b"}


def test_the_interconnect_and_heartbeat_sit_strictly_between_the_leaves():
    """The two paths that join the pair are drawn in the gap between the
    leaves and nowhere else. The heartbeat is the smaller of the two: it
    carries a liveness check and nothing more."""
    a, b = sorted(_of("leaf"), key=lambda r: r.x)
    vlti, hb = _one("interconnect"), _one("backup")
    for r in (vlti, hb):
        assert a.x + a.w <= r.x and r.x + r.w <= b.x, r.id
        assert a.y <= r.y and r.y + r.h <= a.y + a.h, r.id
    assert vlti.y + vlti.h <= hb.y, "the heartbeat is a separate path, drawn apart"
    assert hb.w * hb.h < vlti.w * vlti.h


def test_the_logical_switch_spans_both_leaves_and_sits_between_them_and_the_bonds():
    """The lesson in one shape: what the servers see is one partner made of
    both leaves. The band covers both leaves' full width, lies under them,
    and lies over every bond, so no bond is drawn attached to one leaf."""
    a, b = sorted(_of("leaf"), key=lambda r: r.x)
    band = _one("logical")
    assert band.x <= a.x and band.x + band.w >= b.x + b.w
    assert band.y >= a.y + a.h
    for bond in _of("bond"):
        assert band.y + band.h <= bond.y, bond.id
        assert band.x <= bond.x and bond.x + bond.w <= band.x + band.w, bond.id
    # Neither leaf alone is as wide as what the servers see.
    assert band.w > a.w and band.w > b.w


def test_every_server_has_exactly_one_bond_directly_above_it():
    servers, bonds = _of("server"), _of("bond")
    assert len(servers) == len(bonds) == 4
    for s in servers:
        mine = [b for b in bonds if (b.x, b.w) == (s.x, s.w) and b.y + b.h <= s.y]
        assert len(mine) == 1, s.id
        assert mine[0].id == s.id.replace("server-", "bond-")
    first = servers[0]
    for s in servers[1:]:
        assert (s.w, s.h, s.y) == (first.w, first.h, first.y), s.id


def test_servers_sit_under_both_leaves_not_under_one():
    """The drawn servers are spread across the rack's width, half under
    each leaf, so the picture cannot be read as 'these servers belong to
    that switch'."""
    a, b = sorted(_of("leaf"), key=lambda r: r.x)
    centre = ANATOMY.width / 2
    left = [s for s in _of("server") if s.x + s.w / 2 < centre]
    right = [s for s in _of("server") if s.x + s.w / 2 > centre]
    assert len(left) == len(right) == 2
    assert a.x + a.w <= centre <= b.x


def test_the_rack_is_vertically_ordered():
    """Top to bottom: spines, uplinks, leaves, the logical switch, bonds,
    servers. The pairing lives below the leaves; above them is routing."""
    bottom = lambda rs: max(r.y + r.h for r in rs)  # noqa: E731
    top = lambda rs: min(r.y for r in rs)  # noqa: E731
    rows = [_of("spine"), _of("uplink"), _of("leaf"), _of("logical"), _of("bond"), _of("server")]
    for upper, lower in zip(rows, rows[1:]):
        assert bottom(upper) <= top(lower)


def test_the_uplink_band_spans_both_leaves():
    """Each leaf has its own uplinks, so the band covers both."""
    band = _one("uplink")
    for r in _of("leaf"):
        assert band.x <= r.x and r.x + r.w <= band.x + band.w, r.id
    spines = _of("spine")
    assert len(spines) == 2
    assert (spines[0].w, spines[0].h, spines[0].y) == (spines[1].w, spines[1].h, spines[1].y)


def test_photos_have_credit_when_present():
    import pathlib

    public = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"
            assert "not a Dell product image" in p.credit
            assert p.url.startswith("/") and "//" not in p.url, "no hotlinking"
            assert (public / p.url.lstrip("/")).is_file(), p.url


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "regions" in data and "description" in data["regions"][0]


def test_trace_wire_keys_match_the_frontend_types():
    """Alias gotcha guard: the keys types.ts expects, exactly."""
    from app.engine import ARITHMETIC, simulate

    state = simulate()[0].model_dump(by_alias=True)
    assert {
        "activeRegions", "leavesUp", "leavesForwarding", "primaryLeaf",
        "pairFormed", "versionsInDomain", "bondMembersUp", "bondsUp",
        "bondsDown", "singleSwitchServersDown", "serverFacingGbps",
        "uplinkGbps", "capacityPercent", "elapsedSeconds", "cycleCost",
    } <= set(state)
    arith = ARITHMETIC.model_dump(by_alias=True)
    assert {
        "serverPorts", "serverPortGbps", "uplinkPorts", "uplinkPortGbps",
        "interconnectPorts", "spineUplinkPorts", "servers", "bondGbps",
        "switchFabricGbps", "oversubscription", "delayRestoreSeconds",
        "heartbeatSeconds",
    } == set(arith)
