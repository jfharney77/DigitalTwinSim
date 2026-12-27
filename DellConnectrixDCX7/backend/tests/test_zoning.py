"""The zoning planner (TI-056): the counts, the peer rule and the route."""

from __future__ import annotations

from itertools import permutations

import pytest
from fastapi.testclient import TestClient
from twinkit.testing import assert_engine_is_pure

from app import zoning as z
from app.engine import ZONES, deliver, simulate, zoned
from app.main import app
from app.usecases import USE_CASES

H3, T2 = z.host_ids(3), z.target_ids(2)
H64, T4 = z.host_ids(64), z.target_ids(4)


def zs(style, hosts=H3, targets=T2):
    return z.zones_for(style, hosts, targets)


def test_the_planner_is_pure():
    assert_engine_is_pure(z)


def test_todays_zones_give_the_first_table_row():
    zones = zs("today")
    assert {p.name: p.members for p in zones} == ZONES
    pairs = z.addressable_pairs(zones)
    assert (pairs.total, pairs.host_host) == (3, 0)
    assert len(z.rscn_recipients("host-h3", zones)) == 1
    assert len(z.rscn_recipients("stor-s2", zones)) == 2
    # The planner's pair rule and the engine's zoned() agree on the trace.
    for a, b in permutations([*H3, *T2], 2):
        assert zoned(a, b) == zoned(a, b, z.pair_zones(zones))


def test_one_zone_row():
    zones = zs("one-zone")
    pairs = z.addressable_pairs(zones)
    assert (pairs.total, pairs.host_host, pairs.host_target, pairs.target_target) == (10, 3, 6, 1)
    assert len(z.rscn_recipients("host-h3", zones)) == 4
    assert len(z.rscn_recipients("stor-s2", zones)) == 4


@pytest.mark.parametrize("hosts,targets", [(1, 1), (3, 2), (10, 3), (64, 4)])
def test_one_zone_is_all_pairs_at_any_size(hosts, targets):
    n = hosts + targets
    plan = z.plan("one-zone", hosts, targets)
    assert plan.pairs.total == n * (n - 1) // 2
    assert {len(v) for v in plan.recipients.values()} == {n - 1}


@pytest.mark.parametrize("style", ["single-initiator", "single-initiator-single-target", "peer"])
@pytest.mark.parametrize("hosts,targets", [(1, 1), (3, 2), (10, 3), (64, 4)])
def test_no_host_to_host_pairs(style, hosts, targets):
    assert z.plan(style, hosts, targets).pairs.host_host == 0


def test_64_by_4():
    assert z.plan("one-zone", 64, 4).pairs.total == 2278
    assert len(z.plan("one-zone", 64, 4).recipients["host-h64"]) == 67
    sist = z.plan("single-initiator-single-target", 64, 4)
    peer = z.plan("peer", 64, 4)
    assert (sist.zone_count, peer.zone_count) == (256, 4)
    for plan in (sist, peer):
        assert plan.pairs.total == 256
        assert len(plan.recipients["host-h64"]) == 4
        assert len(plan.recipients["stor-s4"]) == 64
    # One host with every array port also co-zones the array ports.
    si = z.plan("single-initiator", 64, 4)
    assert (si.zone_count, si.pairs.total, si.pairs.target_target) == (64, 262, 6)
    assert len(si.recipients["stor-s4"]) == 67


@pytest.mark.parametrize("hosts,targets", [(1, 1), (3, 2), (12, 4)])
def test_peer_and_single_target_permit_the_same_pairs(hosts, targets):
    h, t = z.host_ids(hosts), z.target_ids(targets)
    peer = set(z.permitted_pairs(zs("peer", h, t)))
    assert peer == set(z.permitted_pairs(zs("single-initiator-single-target", h, t)))


def test_a_peer_zone_is_not_a_plain_zone():
    zone = zs("peer")[0]
    assert zone.principal == "stor-s1" and len(zone.members) == 4
    plain = {zone.name: zone.members}
    assert zoned("host-h1", "host-h2", plain)  # the engine's plain rule would allow it
    assert not zoned("host-h1", "host-h2", z.pair_zones([zone]))


@pytest.mark.parametrize("style", z.STYLES)
def test_no_frame_is_delivered_outside_a_zone_under_any_style(style):
    zones = z.pair_zones(zs(style))
    offers = [(a, b, 1) for a, b in permutations([*H3, *T2], 2)]
    out = deliver(offers, zones)
    assert out["outside_zone"] == 0
    assert out["in_zone"] == 2 * len(zones)
    assert out["discarded"] == len(offers) - out["in_zone"]


def test_the_refused_probe_is_allowed_by_every_planner_style_but_todays():
    assert {s: z.plan(s).probe_allowed for s in z.STYLES} == {
        s: s != "today" for s in z.STYLES
    }
    assert simulate()[-1].frames_discarded_by_zoning == 1


def test_route():
    client = TestClient(app)
    body = client.get("/api/zoning").json()
    assert body["style"] == "today" and body["zoneCount"] == 3
    assert [r["style"] for r in body["comparison"]] == z.STYLES
    big = client.get("/api/zoning?style=peer&hosts=64&targets=4").json()
    assert (big["zoneCount"], big["pairs"]["total"]) == (4, 256)
    assert "today" not in [r["style"] for r in big["comparison"]]
    # The trace's zone set exists at the trace's size only.
    assert client.get("/api/zoning?style=today&hosts=64").json()["hosts"] == 3
    assert client.get("/api/zoning?style=nope").status_code == 422
    assert client.get("/api/zoning?hosts=0").status_code == 422
    novice = client.get("/api/zoning?style=peer&level=1").json()["explanation"]
    expert = client.get("/api/zoning?style=peer&level=5").json()["explanation"]
    assert len(novice) > len(expert)


def test_the_use_case_sentence_quotes_the_planner():
    text = " ".join(next(u for u in USE_CASES if u.id == "shared-san-slow-drain").narrative)
    flat, peer = z.plan("one-zone", 64, 4), z.plan("peer", 64, 4)
    for number in (
        f"{flat.pairs.total:,}",
        f"each flap to {len(flat.recipients['host-h64'])} ports",
        f"allows {peer.pairs.total} pairs",
        f"reaches {len(peer.recipients['host-h64'])}.",
    ):
        assert number in text
