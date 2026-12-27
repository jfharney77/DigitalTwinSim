"""Dell's listed memory configurations, as the manual's Table 6 gives them."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.layouts import layouts, rows
from app.main import app as api
from app.profiles import DELL, LISTED_CONFIGURATIONS, WHAT_IF_CONFIGURATIONS

ROWS = {r.id: r for r in rows()}


def test_nine_listed_and_two_what_ifs():
    assert len(LISTED_CONFIGURATIONS) == 9 and len(WHAT_IF_CONFIGURATIONS) == 2
    assert [r.listed_by_dell for r in rows()] == [True] * 9 + [False] * 2
    assert len(ROWS) == 11


def test_every_row_is_inside_the_manuals_limits():
    for r in rows():
        modules, each = (int(x) for x in r.layout.replace(" GB", "").split(" x "))
        assert modules <= DELL["slots"] and each in DELL["slot_sizes_gb"]
        assert r.total_gb == modules * each <= DELL["max_memory_gb"]
        assert r.channels == modules
        assert r.peak_gbps == round(modules * r.speed_mts * 8 / 1000, 4)


def test_dell_lists_no_two_module_ddr5_build():
    dual = [r for r in rows() if r.listed_by_dell and r.channels == 2]
    assert {r.memory_type for r in dual} == {"DDR4"}
    assert all(r.note == "only for Brazil" for r in dual)
    assert all(not r.listed_by_dell for r in rows()
               if r.memory_type == "DDR5" and r.channels == 2)


def test_the_brand_follows_the_channel_count():
    for r in rows():
        assert r.graphics_brand == (
            "Intel Iris Xe Graphics" if r.channels == 2 else "Intel UHD Graphics")


def test_two_ddr4_modules_out_read_one_ddr5_module():
    assert ROWS["ddr4-3200-2x8"].peak_gbps == 51.2
    assert ROWS["ddr5-5200-1x16"].peak_gbps == 41.6
    assert ROWS["ddr5-5200-1x8"].peak_gbps == ROWS["ddr5-5200-1x16"].peak_gbps
    assert ROWS["ddr5-5200-2x8"].peak_gbps == 83.2
    assert ROWS["ddr5-5200-2x8"].ridge_flop_per_byte == 24.0
    assert ROWS["ddr5-5200-1x16"].attainable_gflops == 416.0


def test_findings_are_computed():
    f = {s.label: s.value for s in layouts().findings}
    assert f["Two-module DDR5 builds in Dell's list"] == "0"
    assert f["1 x 16 GB DDR5 at 5200 MT/s"] == "41.6 GB/s, Intel UHD Graphics"
    assert f["2 x 8 GB DDR4 at 3200 MT/s (Brazil only)"] == "51.2 GB/s, Intel Iris Xe Graphics"


def test_endpoints():
    client = TestClient(api)
    body = client.get("/api/layouts").json()
    assert len(body["rows"]) == 11 and body["peakGflops"] == 1996.8
    assert body["conflicts"] and body["notRead"]
    scenarios = client.get("/api/scenarios").json()
    assert [s["id"] for s in scenarios] == ["as-sold", "data-only-type-c", "compute-bound-pass"]
    default = client.get("/api/channels").json()
    assert default["scenario"] == "as-sold"
    assert default == client.get("/api/channels?scenario=as-sold").json()
    assert client.get("/api/channels?scenario=nope").status_code == 404
    for s in scenarios:
        body = client.get(f"/api/channels?scenario={s['id']}").json()
        assert len(body["trace"]) == 9 and body["roofline"]["points"]
    assert client.get("/api/channels?scenario=data-only-type-c").json()["trace"][2]["peakGbps"] == 35.2
