"""The file-size view on the protection page (TI-134): a small file is
mirrored, not erasure coded, so it keeps far less of the raw space than the
table's stripe figure. Hand-computed, from MODEL.md "File size"."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import protection as P
from app.main import app
from app.models import ProtectionQuery

client = TestClient(app)
K = 1024


def test_the_three_figures_on_six_nodes():
    small = P.file_footprint(4 * K, "+2d:1n", 6)
    assert (small.disk_bytes, small.mirrored, small.copies) == (24 * K, True, 3)
    assert small.efficiency == pytest.approx(1 / 6)
    edge = P.file_footprint(128 * K, "+2d:1n", 6)
    assert edge.disk_bytes == 384 * K
    assert edge.efficiency == pytest.approx(1 / 3)
    large = P.file_footprint(10 * 128 * K, "+2d:1n", 6)   # exactly one stripe
    assert (large.width, large.parity, large.stripes) == (10, 2, 1)
    assert large.efficiency == pytest.approx(10 / 12)


def test_dells_24_kb_example():
    """Dell: three 8 KB blocks, two mirrors, nine blocks, 72 KB."""
    assert P.file_footprint(24 * K, "+2d:1n", 6).disk_bytes == 72 * K


def test_a_short_stripe_carries_its_own_parity():
    # 136 KiB: units of 16 and 1 blocks, two parity units of 16 blocks.
    assert P.file_footprint(136 * K, "+2d:1n", 6).disk_bytes == (17 + 32) * 8 * K
    # 11 units: a full stripe of ten, then one unit of 2 blocks with parity 2.
    f = P.file_footprint((10 * 16 + 2) * 8 * K, "+2d:1n", 6)
    assert f.stripes == 2
    assert f.disk_bytes == (160 + 32 + 2 + 4) * 8 * K


def test_dells_mid_size_figure_is_in_reach():
    """Dell: files of 150 KB to 300 KB "typically see utilization of around
    50%". A consistency check on the stripe model, not a calibration."""
    for kib in (150, 300):
        assert 0.35 < P.file_footprint(kib * K, "+2d:1n", 6).efficiency < 0.55


@pytest.mark.parametrize("nodes", [3, 6, 9, 20, 40])
def test_every_policy_every_pool(nodes):
    rows = P.explore(ProtectionQuery(nodes=nodes)).rows
    for r in rows:
        if not r.supported:
            continue
        copies = P.mirror_copies(r.id)
        for kib in P.CURVE_KIB:
            if kib > 128:
                continue
            assert P.file_footprint(kib * K, r.id, nodes).efficiency <= 1 / copies
        big = P.file_footprint(1024 * 1024 * K, r.id, nodes)
        assert abs(100 * big.efficiency - r.efficiency_pct) < 0.5


def test_mirror_counts_follow_the_failures_tolerated():
    got = {p[0]: P.mirror_copies(p[0]) for p in P.POLICIES}
    assert got == {"+1n": 2, "+2d:1n": 3, "+2n": 3, "+3d:1n": 4, "+3d:1n1d": 4,
                   "+3n": 4, "+4d:1n": 5, "+4d:2n": 5, "+4n": 5}


def test_more_protection_lowers_small_file_efficiency():
    eff = [P.file_footprint(4 * K, pid, 9).efficiency
           for pid in ("+1n", "+2n", "+3n", "+4n")]
    assert eff == sorted(eff, reverse=True) and len(set(eff)) == 4


def test_without_file_kib_the_response_is_unchanged():
    g = client.get("/api/protection").json()
    assert "atSize" not in g
    assert set(g["scenario"]) == {
        "nodes", "drivesPerNode", "driveTb", "fillPct", "nodeAfrPct",
        "reprotectMbpsPerDrive"}


def test_get_with_a_file_size():
    g = client.get("/api/protection?file_kib=4").json()
    a = g["atSize"]
    assert g["scenario"]["fileKib"] == 4
    assert a["efficiencyAtSizePct"] == pytest.approx(100 / 6)
    assert (a["diskKib"], a["copies"], a["mirrored"]) == (24, 3, True)
    assert [t["node"] for t in a["tiles"]] == [0, 1, 2]
    assert a["curve"][0]["fileKib"] == 1 and a["curve"][-1]["fileKib"] == 1_048_576
    assert client.get("/api/protection?file_kib=0").status_code == 422
    base = client.get("/api/protection").json()
    assert g["rows"] == base["rows"]


def test_the_mix_by_hand():
    """10 % at 1/6, 20 % at 1/3, 70 % in 1 GiB files (819 stripes of 10+2 and a
    short one of 2+2): raw per logical byte = 0.6 + 0.6 + 0.7 x (1 + 820 x 256
    / 1048576) = 2.0401, so 600 TB holds 294 TB."""
    m = client.get("/api/protection?file_kib=4").json()["atSize"]["mix"]
    assert m["usableTb"] == pytest.approx(600 / (0.6 + 0.6 + 0.7 * (1 + 820 * 256 / 1048576)))
    assert m["largeFileUsableTb"] == pytest.approx(500)
    body = {"fileKib": 4, "mix": [{"fileKib": 4, "sharePct": 50},
                                  {"fileKib": 128, "sharePct": 50}]}
    m = client.post("/api/protection", json=body).json()["atSize"]["mix"]
    assert m["usableTb"] == pytest.approx(600 / (0.5 * 6 + 0.5 * 3))


def test_drawn_tiles():
    a = client.post("/api/protection", json={"fileKib": 1_048_576}).json()["atSize"]
    assert (a["stripes"], a["stripesDrawn"], len(a["tiles"])) == (820, 2, 12 + 4)
    last = [t for t in a["tiles"] if t["stripe"] == 819]
    assert [(t["kind"], t["blocks"]) for t in last] == [
        ("data", 16), ("data", 16), ("parity", 16), ("parity", 16)]


def test_a_policy_too_wide_for_the_pool_says_so():
    a = client.post("/api/protection", json={"fileKib": 4, "policy": "+3n"}).json()["atSize"]
    assert a["whyNot"] == "needs at least 7 nodes"
    assert a["efficiencyAtSizePct"] is None and a["tiles"] == []
    with pytest.raises(ValueError):
        P.file_footprint(4 * K, "+3n", 6)


def test_bad_requests():
    for body in ({"policy": "+2n"}, {"fileKib": 4, "policy": "2x"},
                 {"fileKib": 4, "mix": [{"fileKib": 4, "sharePct": 60},
                                        {"fileKib": 8, "sharePct": 60}]}):
        assert client.post("/api/protection", json=body).status_code == 422, body


def test_the_prose_is_leveled():
    notes = [client.get(f"/api/protection?file_kib=4&level={n}").json()["atSize"]["note"]
             for n in (1, 3, 5)]
    assert len(set(notes)) == 3 and len(notes[0]) > len(notes[2])
