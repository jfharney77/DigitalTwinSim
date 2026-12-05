"""Geometry/data invariants for the two-column map. The geometry is the
argument: the same file system on the left and the right, and different
things underneath it."""

from typing import get_args

from app.anatomy import ANATOMY, GAP_W, GAP_X, MIRROR_DX
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))

# Kinds that are identical on both sides, and the pairs that replace each other.
SHARED_KINDS = {"client", "protocol", "namespace"}
SUBSTITUTED = {"node": "vm", "media": "manageddisk", "facility": "platform"}
GAP_KINDS = {"replication", "link"}


def _by_kind():
    out: dict[str, list] = {}
    for r in ANATOMY.regions:
        out.setdefault(r.kind, []).append(r)
    return out


def _left():
    return [r for r in ANATOMY.regions if r.x + r.w <= GAP_X]


def _right():
    return [r for r in ANATOMY.regions if r.x >= GAP_X + GAP_W]


def _gap():
    return [r for r in ANATOMY.regions if r.kind in GAP_KINDS]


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


def test_every_region_is_in_a_column_or_the_gap_and_nothing_straddles():
    """Two sites and what joins them. No block may span both sites — there
    is no shared hardware, no shared namespace, no stretched cluster."""
    left, right, gap = _left(), _right(), _gap()
    assert len(left) + len(right) + len(gap) == len(ANATOMY.regions)
    for r in gap:
        assert GAP_X <= r.x and r.x + r.w <= GAP_X + GAP_W, r.id
    assert not any(r.kind in GAP_KINDS for r in left + right)


def test_every_left_block_has_an_identically_sized_twin_on_the_right():
    """The picture is a comparison, so it has to be a fair one: each
    on-premises block is matched at the mirrored position by a block of
    exactly the same size."""
    right = {(r.x, r.y): r for r in _right()}
    left = _left()
    assert len(left) == len(right)
    for a in left:
        b = right.get((a.x + MIRROR_DX, a.y))
        assert b is not None, f"{a.id} has no twin"
        assert (a.w, a.h) == (b.w, b.h), f"{a.id} and {b.id} differ in size"


def test_the_same_above_the_machines_and_replaced_from_the_machines_down():
    """THE lesson, drawn. Clients, protocols and the namespace are the same
    kind on both sides. Node, drives and building are replaced by virtual
    machine, managed disks and virtual network. And the boundary between
    'same' and 'replaced' is a single horizontal line: every shared block sits
    above every substituted one."""
    right = {(r.x, r.y): r for r in _right()}
    lowest_shared = 0.0
    highest_substituted = ANATOMY.height
    for a in _left():
        b = right[(a.x + MIRROR_DX, a.y)]
        if a.kind in SHARED_KINDS:
            assert b.kind == a.kind, f"{a.id}/{b.id}: should be the same kind"
            lowest_shared = max(lowest_shared, a.y + a.h)
        else:
            assert SUBSTITUTED[a.kind] == b.kind, f"{a.id}/{b.id}: wrong substitute"
            highest_substituted = min(highest_substituted, a.y)
    assert lowest_shared <= highest_substituted
    # Nothing Dell built is drawn in Azure, and nothing rented on-premises.
    assert not any(r.kind in SUBSTITUTED for r in _right())
    assert not any(r.kind in SUBSTITUTED.values() for r in _left())


def test_each_namespace_spans_every_node_of_its_own_cluster_and_no_other():
    """One file system per cluster, across all of that cluster's machines
    (the DellPowerScale geometry, twice) — and the two namespaces are drawn
    identically, because they are the same software."""
    by_kind = _by_kind()
    namespaces = sorted(by_kind["namespace"], key=lambda r: r.x)
    assert [n.id for n in namespaces] == ["ns-onprem", "ns-azure"]
    on, az = namespaces
    assert (on.w, on.h, on.y, on.label) == (az.w, az.h, az.y, az.label)
    for ns, machines in ((on, by_kind["node"]), (az, by_kind["vm"])):
        lo = min(m.x for m in machines)
        hi = max(m.x + m.w for m in machines)
        assert ns.x <= lo and hi <= ns.x + ns.w, f"{ns.id} does not span its nodes"
        assert all(ns.y + ns.h <= m.y for m in machines), f"{ns.id} not above its nodes"
    # Neither namespace reaches the other cluster's machines.
    assert on.x + on.w <= min(v.x for v in by_kind["vm"])
    assert az.x >= max(n.x + n.w for n in by_kind["node"])


def test_machines_are_uniform_and_each_has_its_storage_beneath():
    by_kind = _by_kind()
    for machine_kind, storage_kind in (("node", "media"), ("vm", "manageddisk")):
        machines, storage = by_kind[machine_kind], by_kind[storage_kind]
        assert len(machines) == len(storage) == 4, "four is the Azure minimum"
        first = machines[0]
        by_x = {m.x: m for m in machines}
        for m in machines:
            assert (m.w, m.h, m.y) == (first.w, first.h, first.y), m.id
        for s in storage:
            assert s.x in by_x and s.w == by_x[s.x].w, f"{s.id} not under a machine"
            assert s.y >= by_x[s.x].y + by_x[s.x].h, f"{s.id} not beneath"


def test_synciq_joins_the_namespaces_and_the_link_joins_the_machines():
    """Replication is a relationship between file systems; the link is a
    wire between sites. Each sits in the gap, level with what it joins."""
    by_kind = _by_kind()
    (synciq,) = by_kind["replication"]
    (link,) = by_kind["link"]
    ns = by_kind["namespace"][0]
    node = by_kind["node"][0]
    assert (synciq.y, synciq.h) == (ns.y, ns.h)
    assert (link.y, link.h) == (node.y, node.h)
    for r in (synciq, link):
        assert max(n.x + n.w for n in by_kind["node"]) <= r.x
        assert r.x + r.w <= min(v.x for v in by_kind["vm"])


def test_the_link_is_the_narrowest_thing_it_feeds():
    """Bounded by the link: it is drawn narrower than either namespace and
    narrower than either cluster's machine row."""
    by_kind = _by_kind()
    (link,) = by_kind["link"]
    for ns in by_kind["namespace"]:
        assert link.w < ns.w
    for kind in ("node", "vm"):
        row = by_kind[kind]
        assert link.w < max(m.x + m.w for m in row) - min(m.x for m in row)


def test_region_counts():
    by_kind = _by_kind()
    for kind in ("replication", "link", "facility", "platform"):
        assert len(by_kind[kind]) == 1, f"expected exactly one {kind} region"
    for kind in ("client", "protocol", "namespace"):
        assert len(by_kind[kind]) == 2, f"expected one {kind} per side"


def test_kinds_are_expected_set():
    kinds = {r.kind for r in ANATOMY.regions}
    assert kinds == EXPECTED_KINDS


def test_photos_have_credit_when_present():
    photos = [ANATOMY.photo] + [r.photo for r in ANATOMY.regions]
    for p in photos:
        if p is not None:
            assert p.credit.strip(), "a photo must always carry a credit line"


def test_the_only_image_is_a_local_credited_schematic():
    """No product photos and no external image URLs."""
    import pathlib

    public = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"
    assert all(r.photo is None for r in ANATOMY.regions)
    p = ANATOMY.photo
    assert p is not None and p.url.startswith("/") and "//" not in p.url
    assert (public / p.url.lstrip("/")).is_file()
    assert "not a Dell" in p.credit


def test_stats_sources_and_status_are_stated():
    assert ANATOMY.stats and ANATOMY.overview.strip()
    urls = " ".join(s.url for s in ANATOMY.sources)
    for host in ("delltechnologies.com", "dell.com", "microsoft.com", "blocksandfiles.com"):
        assert host in urls, f"no source from {host}"
    for s in ANATOMY.sources:
        assert s.url.startswith("https://")
    labels = {s.label: s.value for s in ANATOMY.stats}
    # The rename and the unpublished parts are said out loud.
    assert "APEX File Storage" in labels["Names"]
    assert "Not published" in labels
    assert "Microsoft" in labels["Dell-managed status"]


def test_vendor_figures_are_attributed():
    """8.4 PB is Microsoft's figure for the Dell-managed service; wherever the
    overview quotes it at the standard level it names the source."""
    assert "Microsoft" in ANATOMY.overview and "8.4 PB" not in ANATOMY.overview.split("Microsoft")[0]
    assert "stylized" in ANATOMY.overview


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "regions" in data and "description" in data["regions"][0]
    from app.engine import simulate

    state = simulate()[0].model_dump(by_alias=True)
    for key in (
        "activeRegions", "elapsedMinutes", "cycleCost", "cloudNodes",
        "rawCapacityTib", "replicatedPercent", "transferredTb", "linkGbps",
        "transferMinutes", "targetWritable", "formatConversions",
        "applicationChanges", "dellHardwareInAzure",
    ):
        assert key in state, key


def test_flow_paths_are_on_the_map_and_read_the_link_rate():
    """future_enhancements/11: the moving markers follow data. The rate
    behind both paths is ``link_gbps``: it exists, is a number, never goes
    negative, is above zero while a SyncIQ run is sending and zero before
    the first one. No path crosses a block, so no marker sits on a label."""
    from app.engine import simulate
    from twinkit.flow import flow_path_problems

    trace = simulate()
    assert ANATOMY.flow_paths
    assert flow_path_problems(
        ANATOMY.flow_paths, width=ANATOMY.width, height=ANATOMY.height, trace=trace
    ) == []
    assert {p.rate_field for p in ANATOMY.flow_paths} == {"link_gbps"}
    assert trace[0].link_gbps == 0 and any(s.link_gbps > 0 for s in trace)
    for path in ANATOMY.flow_paths:
        (x1, y1), (x2, y2) = path.points
        assert y1 == y2 and x1 < x2
        for r in ANATOMY.regions:
            inside = r.y < y1 < r.y + r.h and x1 < r.x + r.w and r.x < x2
            assert not inside, (path.id, r.id)
