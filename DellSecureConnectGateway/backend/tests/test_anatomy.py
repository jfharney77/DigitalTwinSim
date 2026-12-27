"""Geometry/data invariants for the Secure Connect Gateway map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}
ZONE = {r.id: r.zone for r in ANATOMY.regions}
CUSTOMER = ("site", "gateway")


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _zone(zone: str):
    return [r for r in ANATOMY.regions if r.zone == zone]


def _crossing():
    """Flows whose two ends are on opposite sides of the firewall."""
    return [
        f for f in ANATOMY.flows
        if (ZONE[f.source] in CUSTOMER) != (ZONE[f.target] in CUSTOMER)
    ]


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


def test_kinds_are_the_expected_set():
    kinds = [r.kind for r in ANATOMY.regions]
    assert set(kinds) == EXPECTED_KINDS
    # One region per kind, except the monitored devices: there are two, to
    # show the gateway aggregating.
    for kind in EXPECTED_KINDS - {"device"}:
        assert len(_of(kind)) == 1, kind
    assert len(_of("device")) == 2


def test_the_firewall_is_the_boundary_and_the_sides_are_separate():
    """The twin's geometry lesson. Everything the customer owns is strictly
    left of the firewall and everything of Dell's strictly right of it."""
    (fw,) = _of("firewall")
    assert fw.zone == "boundary" and _zone("boundary") == [fw]
    assert _zone("site") and _zone("gateway") and _zone("dell")
    for r in _zone("site") + _zone("gateway"):
        assert r.x + r.w < fw.x, f"{r.id} reaches the firewall"
    for r in _zone("dell"):
        assert r.x > fw.x + fw.w, f"{r.id} reaches the firewall"


def test_the_firewall_is_narrow_and_spans_both_sides():
    (fw,) = _of("firewall")
    assert fw.w <= 0.08 * ANATOMY.width
    others = [r for r in ANATOMY.regions if r.id != fw.id]
    assert fw.y <= min(r.y for r in others)
    assert fw.y + fw.h >= max(r.y + r.h for r in others)
    for r in others:
        assert r.w > fw.w, f"{r.id} is narrower than the firewall"


def test_the_gateway_stands_between_the_devices_and_the_firewall():
    """Nothing the customer monitors is drawn next to the firewall: the
    gateway's parts fill the whole gap."""
    (fw,) = _of("firewall")
    site_right = max(r.x + r.w for r in _zone("site"))
    gw_left = min(r.x for r in _zone("gateway"))
    gw_right = max(r.x + r.w for r in _zone("gateway"))
    assert site_right < gw_left and gw_right < fw.x
    for r in _zone("site"):
        assert r.x + r.w < gw_left, r.id


def test_flows_reference_real_regions_and_are_unique():
    ids = [f.id for f in ANATOMY.flows]
    assert len(ids) == len(set(ids))
    for f in ANATOMY.flows:
        assert f.source in BY_ID and f.target in BY_ID, f.id
        assert f.source != f.target, f.id
        assert f.protocol.strip() and f.label.strip(), f.id


def test_every_flow_across_the_firewall_starts_on_the_customers_side():
    """The one idea, checked against the drawing: no flow on this map is
    opened from Dell's side towards the customer's."""
    crossing = _crossing()
    assert len(crossing) >= 3, "the claim is empty if nothing crosses"
    for f in crossing:
        assert ZONE[f.source] in CUSTOMER and ZONE[f.target] == "dell", f.id
        # Drawn left to right as well: source strictly left of target.
        s, t = BY_ID[f.source], BY_ID[f.target]
        assert s.x + s.w < t.x, f.id


def test_only_the_gateway_dials_out():
    """Dell's FAQ: the gateway is the only thing connecting outbound over
    the internet. No monitored device, and not Policy Manager, has a flow
    to Dell."""
    for f in _crossing():
        assert ZONE[f.source] == "gateway", f.id
    for f in ANATOMY.flows:
        if ZONE[f.source] == "site" or ZONE[f.target] == "site":
            assert ZONE[f.source] != "dell" and ZONE[f.target] != "dell", f.id


def test_the_outbound_ports_are_443_and_8443():
    """Research changed the brief here: not one outbound port, two."""
    assert {f.port for f in _crossing()} == {443, 8443}


def test_the_parts_that_dial_out_face_the_firewall():
    """The communications manager and the remote access proxy are the
    gateway's right-hand edge; the listener and collector face the devices."""
    gw_right = max(r.x + r.w for r in _zone("gateway"))
    gw_left = min(r.x for r in _zone("gateway"))
    for f in _crossing():
        r = BY_ID[f.source]
        assert r.x + r.w == gw_right, f.source
    for kind in ("listener", "collector"):
        (r,) = _of(kind)
        assert r.x == gw_left, kind


def test_every_device_flow_ends_at_the_gateway():
    """A device talks to the gateway and to nothing else; a remote session
    reaches a device only from the gateway's proxy."""
    for f in ANATOMY.flows:
        for end, other in ((f.source, f.target), (f.target, f.source)):
            if BY_ID[end].kind in ("device", "bmc"):
                assert ZONE[other] == "gateway", f.id


def test_policy_manager_is_separate_software_and_the_gateway_polls_it():
    """Policy Manager is drawn outside the gateway (it is optional and
    separately installed), the cache is drawn inside, and the flow between
    them is opened by the gateway."""
    (pm,) = _of("policy")
    (cache,) = _of("policycache")
    assert pm.zone == "site" and cache.zone == "gateway"
    (poll,) = [f for f in ANATOMY.flows if {f.source, f.target} == {pm.id, cache.id}]
    assert poll.source == cache.id and poll.port == 8443


def test_the_decision_sits_above_the_tunnel():
    """Policy cache and audit log are the gateway's top row; the remote
    access proxy is its bottom row. The rule is drawn over the thing it
    governs."""
    (cache,) = _of("policycache")
    (audit,) = _of("audit")
    (proxy,) = _of("remote")
    assert cache.y == audit.y and cache.h == audit.h
    for r in _zone("gateway"):
        if r.id not in (cache.id, audit.id):
            assert r.y >= cache.y + cache.h, r.id
        if r.id != proxy.id:
            assert r.y + r.h <= proxy.y, r.id


def test_the_relay_is_where_both_halves_of_a_session_meet():
    (gas,) = _of("relay")
    into = {f.source for f in ANATOMY.flows if f.target == gas.id}
    assert into == {"gw-remote", "engineer"}
    assert not [f for f in ANATOMY.flows if f.source == gas.id]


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


def test_the_outbound_only_claim_is_labelled_as_dells():
    assert any("Dell's statement" in s.label for s in ANATOMY.stats)
    assert "Dell's security paper states" in ANATOMY.overview


def test_policy_manager_is_described_as_optional():
    assert "optional" in BY_ID["policy-manager"].description
    assert "optional" in ANATOMY.overview


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data and "flows" in data
    assert "zone" in data["regions"][0]
    assert set(data["flows"][0]) == {"id", "source", "target", "port", "protocol", "label"}
