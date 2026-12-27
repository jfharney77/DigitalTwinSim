"""DCI-324: the boot storm and the link bounce under each zoning style."""

from __future__ import annotations

import random
from itertools import combinations

import pytest
from fastapi.testclient import TestClient
from twinkit.testing import assert_engine_is_pure

from app import rscn as r
from app.engine import DEVICES, HOSTS, TARGETS, ZONES, simulate, zoned
from app.main import app

N, M, T = r.DEFAULT_HOSTS, r.ARRAY_PORTS, r.TARGETS_PER_HOST


def order(n, m):
    return [*r.arrays_of(m), *r.hosts_of(n)]


def test_the_module_is_pure():
    assert_engine_is_pure(r)


def test_the_default_fabric_fills_the_chassis():
    assert N + M == r.CHASSIS_PORTS == 384
    assert (N, M, T) == (320, 64, 2)


def test_the_default_table():
    rows = {x.style: x for x in r.rscn_model().rows}
    flat = rows["one-zone"]
    assert (flat.zones, flat.rscn_boot, flat.entries_boot, flat.rscn_per_bounce) == (
        1, 73_536, 18_874_240, 766,
    )
    for style, zones in (("peer", 64), ("single-initiator-single-target", 640)):
        row = rows[style]
        assert (row.zones, row.rscn_boot, row.entries_boot, row.rscn_per_bounce) == (
            zones, 640, 4_160, 4,
        )
    assert round(flat.rscn_boot / rows["peer"].rscn_boot) == 115


def test_the_specs_single_initiator_row_and_the_real_one():
    """DCI-324 gives the zone-per-host row as 640 notices and 4,160 entries,
    reasoning that the array ports share no zone. A zone holding a host and its
    two array ports is a plain zone, so those two ports do share it."""
    spec = {"zones": 320, "rscn_boot": 640, "entries_boot": 4_160, "rscn_per_bounce": 4}
    row = next(x for x in r.rscn_model().rows if x.style == "single-initiator")
    assert row.zones == spec["zones"] and row.rscn_per_bounce == spec["rscn_per_bounce"]
    # 32 pairs of array ports each hear one login: 640 + 32.
    assert row.rscn_boot == 672 == spec["rscn_boot"] + M // T
    assert row.entries_boot == 4_864 != spec["entries_boot"]
    zones = r.build_zones("single-initiator", N, M, T)
    assert r.notified("a1", "a2", zones) and not r.notified("a2", "a3", zones)
    assert not r.notified("a1", "a2", r.build_zones("peer", N, M, T))


@pytest.mark.parametrize("style", r.STYLES)
def test_the_closed_form_is_the_replay_on_the_full_chassis(style):
    zones = r.build_zones(style, N, M, T)
    assert r.closed_form(style, N, M, T) == r.brute_force(zones, order(N, M))


def test_the_closed_form_is_the_replay_on_every_small_fabric():
    checked = 0
    for n in range(1, 13):
        for m in range(1, 7):
            for t in range(1, m + 1):
                ports = order(n, m)
                for style in r.STYLES:
                    zones = r.build_zones(style, n, m, t)
                    assert r.closed_form(style, n, m, t) == r.brute_force(zones, ports), (
                        style, n, m, t,
                    )
                    assert r.zone_count(style, n, m, t) == len(zones)
                    assert r.host_bounce(style, n, m, t) == r.brute_force_bounce(
                        zones, ports, "h1"
                    )
                    busiest = max(
                        r.brute_force_bounce(zones, ports, a) for a in r.arrays_of(m)
                    )
                    assert r.array_bounce(style, n, m, t) == busiest
                    checked += 1
    assert checked == 12 * 21 * 4


def test_the_fast_neighbour_table_is_the_notified_rule():
    for style in r.STYLES:
        zones = r.build_zones(style, 7, 4, 3)
        ports = order(7, 4)
        near = r._neighbours(ports, zones)
        for a, b in combinations(ports, 2):
            assert (b in near[a]) == r.notified(a, b, zones) == r.notified(b, a, zones)
        assert all(not r.notified(p, p, zones) for p in ports)


def test_login_order_changes_entries_but_never_the_notice_count():
    rng = random.Random(324)
    for style in r.STYLES:
        zones = r.build_zones(style, 12, 6, 2)
        ports = order(12, 6)
        base = r.brute_force(zones, ports)
        entries = set()
        for _ in range(20):
            shuffled = ports[:]
            rng.shuffle(shuffled)
            storm = r.brute_force(zones, shuffled)
            # Each pair that may talk is notified once, whichever logs in second.
            assert storm.rscn == base.rscn
            entries.add(storm.entries)
        if style != "one-zone":
            assert len(entries) > 1


def test_one_zone_grows_with_the_square_and_the_others_with_the_host_count():
    def rscn(style, n):
        return r.closed_form(style, n, M, T).rscn

    for n in (40, 80, 160):
        assert rscn("peer", 2 * n) == 2 * rscn("peer", n) == 2 * n * T
        p, q = n + M, 2 * n + M
        assert rscn("one-zone", n) == p * (p - 1) // 2
        assert rscn("one-zone", 2 * n) == q * (q - 1) // 2
    # Doubling the ports quadruples the notices, to within the linear term.
    assert rscn("one-zone", 320) / rscn("one-zone", 128) == pytest.approx(4, rel=0.01)


def test_peer_and_one_pair_per_zone_differ_only_in_the_zone_count():
    rows = {x.style: x for x in r.rscn_model().rows}
    a, b = rows["peer"], rows["single-initiator-single-target"]
    same = ("rscn_boot", "entries_boot", "queries_boot", "rscn_per_bounce",
            "rscn_per_array_bounce", "drain_seconds")
    assert all(getattr(a, f) == getattr(b, f) for f in same)
    assert (a.zones, b.zones) == (64, 640)


def test_the_twins_own_cast():
    """Three hosts and two array ports: 3 notices with the trace's zones, and
    1 + 6 + 3 = 10 if all five ports shared one zone."""
    short = {"host-h1": "h1", "host-h2": "h2", "host-h3": "h3", "stor-s1": "a1", "stor-s2": "a2"}
    zones = [r.StormZone(tuple(short[m] for m in members)) for members in ZONES.values()]
    ports = [short[t] for t in TARGETS] + [short[h] for h in HOSTS]
    assert r.brute_force(zones, ports).rscn == 3
    assert r.brute_force([r.StormZone(tuple(ports))], ports).rscn == 10
    back = {v: k for k, v in short.items()}
    for a, b in combinations(ports, 2):
        assert r.notified(a, b, zones) == zoned(back[a], back[b])
    assert len(DEVICES) == 5


def test_the_drain_time_is_the_queries_at_the_estimated_rate():
    model = r.rscn_model()
    assert model.ns_queries_per_sec == 1000.0 and model.ns_queries_per_sec_is_estimate
    rows = {x.style: x for x in model.rows}
    # One query per notice and one per port that logs in.
    assert rows["one-zone"].queries_boot == 73_536 + 384
    assert rows["one-zone"].drain_seconds == 73.9
    assert rows["peer"].drain_seconds == 1.0
    assert r.rscn_model(rate=2000.0).rows[0].drain_seconds == 37.0
    assert any("estimate" in n for n in model.notes)


def test_route():
    client = TestClient(app)
    body = client.get("/api/rscn").json()
    assert [x["style"] for x in body["rows"]] == r.STYLES
    assert body["rows"][0]["rscnBoot"] == 73_536
    assert body["nsQueriesPerSecIsEstimate"] is True
    assert "766" in body["lead"]
    small = client.get("/api/rscn?storm_hosts=8").json()
    assert small["hosts"] == 8 and small["rows"][3]["zones"] == 16
    assert client.get("/api/rscn?storm_hosts=7").status_code == 422
    assert client.get("/api/rscn?storm_hosts=321").status_code == 422
    leads = [client.get(f"/api/rscn?level={n}").json()["lead"] for n in range(1, 6)]
    assert len(set(leads)) == 5 and len(leads[0]) > len(leads[4])


def test_the_trace_is_untouched():
    assert not hasattr(simulate()[0], "rscn")
    assert "rscn" not in TestClient(app).get("/api/fabric").json()
