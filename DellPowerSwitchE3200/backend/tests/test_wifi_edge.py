"""Which Multigig speed a Wi-Fi 7 access point needs (DCI-338): the planner's
figures, pinned and compared with ``tools/wifi_tables.py`` (which imports
nothing from here and works the cell mean by Monte Carlo, the fixed point by
bisection and the uplink tail from log-gamma terms), the three port verdicts
and where each stops holding, the ``wifi-edge`` boot scenario and the API."""

from __future__ import annotations

import ast
import importlib.util
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import twinkit.wifi
from app import wifi_edge as we
from app.engine import simulate
from app.leveling import leveled
from app.main import app
from app.wifi_edge import WifiRequest, report
from twinkit import wifi as w
from twinkit.testing import assert_engine_is_pure

ROOT = Path(__file__).resolve().parents[3]
_TOOL = ROOT / "tools" / "wifi_tables.py"
_spec = importlib.util.spec_from_file_location("wifi_tables", _TOOL)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

client = TestClient(app)


def ap(radius, window=256, fairness="airtime", **kw):
    return report(WifiRequest(radius_m=radius, window=window, fairness=fairness, **kw))


# --- the second implementation ----------------------------------------------

def test_the_tool_shares_no_code_with_the_twin():
    tree = ast.parse(_TOOL.read_text())
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.add((node.module or "").split(".")[0])
    assert names == {"__future__", "math", "sys"}


def test_phy_and_mac_agree_with_the_tool():
    for band, radio in ((5, w.RADIO_5), (6, w.RADIO_6)):
        for d in (1, 2, 5, 8, 12, 15, 25, 40):
            assert tool.snr_db(d, band) == pytest.approx(w.snr_db(d, radio), abs=1e-9)
            assert tool.mcs_at(d, band) == w.mcs_for(d, radio)
        for mcs in range(14):
            rate = w.phy_rate_mbps(mcs, radio)
            assert tool.phy_mbps(mcs, radio.width_mhz) == pytest.approx(rate, rel=1e-12)
            for window in (64, 256, 1024):
                mac = replace(w.DEFAULT_MAC, ba_window=window)
                for backoff in (True, False):
                    k, good, eff = tool.single_link(rate, window, backoff)
                    mine = w.link(rate, mac, backoff)
                    assert (k, good, eff) == pytest.approx((mine.mpdus, mine.goodput_mbps, mine.efficiency), rel=1e-12)


@pytest.mark.parametrize("n", [1, 2, 3, 5, 8, 10, 15, 20, 30, 40])
def test_the_fixed_point_agrees_with_bisection(n):
    rate = w.phy_rate_mbps(13, w.RADIO_5)
    p, good = tool.saturation(n, rate, 256)
    mine = w.saturation_goodput(n, rate)
    assert p == pytest.approx(mine.collision_p, abs=1e-9)
    assert good == pytest.approx(mine.goodput_mbps, rel=1e-9)


def test_the_slow_client_agrees_with_the_tool():
    rates = [tool.phy_mbps(13, 160)] * 9 + [tool.phy_mbps(0, 160)]
    for backoff in (True, False):
        frame, airtime = tool.fairness(rates, 256, backoff)
        mine = w.fairness(rates, backoff=backoff)
        assert (frame, airtime) == pytest.approx((mine.frame_mbps, mine.airtime_mbps), rel=1e-12)
    page = we.slow_client()
    assert round(page.frame_mbps) == 1634 and round(page.airtime_mbps) == 2128
    assert page.penalty_pct == pytest.approx(23.2, abs=0.05)
    assert page.slowest_air_share_pct == pytest.approx(32.3, abs=0.05)


@pytest.mark.parametrize("radius", [8, 12, 15])
@pytest.mark.parametrize("window", [256, 1024])
def test_the_cell_mean_agrees_with_monte_carlo(radius, window):
    """Exact integration here, 8,000 drawn layouts there: within 1% (the
    spec's tolerance; the draws' own standard error is about 0.1%)."""
    frame, airtime = tool.ap_mc(radius, 15, window, draws=8000)
    got = ap(radius, window)
    assert got.ap_frame_mbps == pytest.approx(frame, rel=0.01)
    assert got.ap_airtime_mbps == pytest.approx(airtime, rel=0.01)


def test_the_sweep_corners_agree_with_monte_carlo():
    got = ap(12)
    by = {(s.path_exp, s.window): s.ap_mbps for s in got.sweep}
    for exponent, window in ((3.0, 64), (4.0, 1024), (4.0, 64)):
        _, airtime = tool.ap_mc(12, 15, window, draws=6000, exponent=exponent)
        assert by[(exponent, window)] == pytest.approx(airtime, rel=0.01)
    for scale, mine in ((0.8, got.preamble_low_mbps), (1.2, got.preamble_high_mbps)):
        _, airtime = tool.ap_mc(12, 15, 256, draws=6000, t_pre=tool.T_PRE * scale)
        assert mine == pytest.approx(airtime, rel=0.01)
    assert got.preamble_low_mbps > got.ap_mbps > got.preamble_high_mbps


@pytest.mark.parametrize("q", [0.1, 0.3, 0.5, 0.8])
@pytest.mark.parametrize("rho", [0, 0.05, 0.3, 0.9])
@pytest.mark.parametrize("peak", [2.4, 3.5, 4.9])
def test_the_uplink_tail_agrees_with_the_tool(q, rho, peak):
    k, tail = tool.overflow(48, peak, q, 97.5, rho)
    mine = w.uplink_overflow(48, peak, q, 97.5, rho)
    assert mine.k_max == k
    assert mine.p_overflow == pytest.approx(tail, rel=1e-8, abs=1e-300)


def test_ethernet_agrees_with_the_tool():
    for speed in (2.5, 5, 10, 100, 300):
        assert tool.ethernet_ip_gbps(speed) == pytest.approx(w.ethernet_ip_goodput_gbps(speed), rel=1e-12)


# --- the access point against its port --------------------------------------

@pytest.mark.parametrize("radius,frame,airtime,airtime_1024,spec", [
    # Mb/s. The last column is the catalog spec's row, which leaves the
    # access point's own backoff out of every transmission.
    (8, 4120, 4284, 4873, (4347, 4542, 4979)),
    (12, 3341, 3533, 3922, (3491, 3714, 4000)),
    (15, 2684, 2986, 3261, (2784, 3124, 3326)),
])
def test_the_access_point_table(radius, frame, airtime, airtime_1024, spec):
    got = ap(radius)
    wide = ap(radius, 1024)
    assert (round(got.ap_frame_mbps), round(got.ap_airtime_mbps), round(wide.ap_airtime_mbps)) == (frame, airtime, airtime_1024)
    # The spec's figures are 2.0% to 6.0% above these...
    for mine, theirs in zip((got.ap_frame_mbps, got.ap_airtime_mbps, wide.ap_airtime_mbps), spec):
        assert 1.019 < theirs / mine < 1.061
    # ...and come back, to its 400-draw noise, once the backoff is removed.
    bare_frame, bare_air = tool.ap_mc(radius, 15, 256, draws=6000, with_backoff=False)
    assert spec[0] == pytest.approx(bare_frame, rel=0.01) and spec[1] == pytest.approx(bare_air, rel=0.01)


def test_the_three_port_verdicts_and_where_they_stop():
    """2.5 GbE caps, 5 GbE fits 12 m cells, 10 GbE for small cells with a
    1,024-frame window: each holds at the central estimates and each has an
    edge."""
    # 2.5 GbE caps the access point at 8, 12 and 15 m with a 256 or 1,024 window.
    for radius in (8, 12, 15):
        for window in (256, 1024):
            for fairness in ("frame", "airtime"):
                got = ap(radius, window, fairness)
                assert not got.ports[0].fits and got.smallest_port_gbe >= 5
    # It does not cap a 15 m cell on a 64-frame window, or one behind lossier walls.
    assert ap(15, 64).smallest_port_gbe == 2.5
    corner = {(s.path_exp, s.window): s for s in ap(15).sweep}
    assert corner[(4.0, 256)].smallest_port_gbe == 2.5 and round(corner[(4.0, 256)].ap_mbps) == 2212

    # 5 GbE fits 12 m and 15 m cells at every sweep corner.
    for radius in (12, 15):
        assert all(s.smallest_port_gbe <= 5 for s in ap(radius).sweep)
    # At 8 m with a 256 window it has 12.1% to spare (the spec says 7%).
    assert ap(8).ports[1].headroom_pct == pytest.approx(12.1, abs=0.05)

    # 8 m with a 1,024 window is a tie: 4,873 of 5 GbE's 4,876 Mb/s.
    tie = ap(8, 1024)
    assert tie.smallest_port_gbe == 5 and tie.ports[1].headroom_pct == pytest.approx(0.06, abs=0.01)
    assert 40 < tie.ports[1].layouts_over_pct < 60  # half the seeded layouts are over
    # The spec's 4,979 Mb/s (no backoff) put it over; a slightly smaller cell is.
    assert 4979 / 1000 > tie.ports[1].ip_goodput_gbps
    assert ap(7.5, 1024).smallest_port_gbe == 10
    # With walls that pass more signal (n = 3.0) the 8 m cell needs 10 GbE.
    assert {(s.path_exp, s.window): s for s in tie.sweep}[(3.0, 1024)].smallest_port_gbe == 10
    # 10 GbE always carries it: both radios flat out at the top rate stay below.
    best = sum(w.link(w.phy_rate_mbps(13, r), replace(w.DEFAULT_MAC, ba_window=1024)).goodput_mbps for r in w.DUAL_RADIO)
    assert best / 1000 < w.ethernet_ip_goodput_gbps(10)


def test_the_6_ghz_radio_alone_passes_2_5_gbe_only_in_small_cells():
    def six(radius):
        return next(r for r in ap(radius).radios if r.band_ghz == 6).airtime_mbps / 1000
    cap = w.ethernet_ip_goodput_gbps(2.5)
    assert six(8) > cap and six(9.5) > cap > six(10)


def test_the_report_is_consistent():
    for request in [p.request for p in we.PRESETS] + [WifiRequest(radius_m=25, clients=40, fairness="frame")]:
        got = report(request)
        assert got.ap_frame_mbps == pytest.approx(sum(r.frame_mbps for r in got.radios))
        assert got.ap_mbps == (got.ap_frame_mbps if request.fairness == "frame" else got.ap_airtime_mbps)
        for radio in got.radios:
            assert sum(r.share_pct for r in radio.rings) == pytest.approx(100)
            assert len(radio.clients) == request.clients
            assert all(c.x_m ** 2 + c.y_m ** 2 <= request.radius_m ** 2 + 1e-9 for c in radio.clients)
            assert radio.edge_mcs == radio.rings[-1].mcs
        fits = [p.fits for p in got.ports]
        assert fits == sorted(fits) and got.ports[-1].fits
        assert got.smallest_port_gbe == next(p.port_gbe for p in got.ports if p.fits)
        tails = [p.p_overflow for p in got.overflow_by_q]
        assert tails == sorted(tails)
        assert len(got.sweep) == 9
    assert report(WifiRequest()) == report(WifiRequest())


# --- the uplinks -------------------------------------------------------------

def test_the_uplink_counts_ip_bytes_on_both_sides():
    got = report(WifiRequest())
    up = got.uplink
    assert up.ip_goodput_gbps == pytest.approx(100 * 1500 / 1538)
    assert up.peak_gbps == pytest.approx(got.ap_mbps / 1000)
    assert up.k_max == 27 and up.p_overflow == pytest.approx(4.28e-5, rel=0.005)
    assert up.mean_peaking == pytest.approx(14.4)
    # The catalog spec divides the raw 100 Gb/s by the peak. For a 3.1 Gb/s
    # peak that is 32 access points; in IP bytes it is 31.
    assert int(100 // 3.1) == 32 and int(w.ethernet_ip_goodput_gbps(100) // 3.1) == 31


def test_a_slow_port_protects_the_uplinks():
    slow = report(WifiRequest(port_gbe=2.5))
    assert slow.uplink.peak_gbps == pytest.approx(w.ethernet_ip_goodput_gbps(2.5))
    # 48 ports at 2.5 GbE are 120 Gb/s against 100: 40 fit.
    assert slow.uplink.k_max == 40 and slow.uplink.p_overflow < 1e-12


def test_peaks_that_move_together():
    alone = report(WifiRequest(q=0.4))
    hall = report(we.PRESETS[3].request)
    assert hall.request.rho == 0.3 and hall.uplink.k_max == alone.uplink.k_max == 27
    assert alone.uplink.p_overflow == pytest.approx(0.0078, abs=0.00005)
    assert hall.uplink.p_overflow == pytest.approx(0.289, abs=0.0005)
    assert hall.uplink.p_overflow_independent == pytest.approx(alone.uplink.p_overflow)


def test_the_rear_ports():
    rear = report(WifiRequest(radius_m=5, window=1024, port_gbe=10, q=1.0, rear_uplinks=True))
    assert rear.uplink.capacity_gbps == 300
    # 48 access points at 6.18 Gb/s are 296 Gb/s; 300 Gb/s of Ethernet
    # carries 292.6 Gb/s of IP. The one corner where even the rear ports fall short.
    assert rear.uplink.all_peaking_gbps == pytest.approx(296.4, abs=0.05)
    assert rear.uplink.k_max == 47 and rear.uplink.p_overflow == 1.0
    assert report(WifiRequest(radius_m=8, window=1024, q=1.0, rear_uplinks=True)).uplink.p_overflow == 0.0
    assert report(WifiRequest(q=1.0)).uplink.p_overflow == 1.0


# --- the fixed tables --------------------------------------------------------

def test_the_fixed_tables():
    rows = we.contention()
    assert [r.stations for r in rows] == [1, 5, 10, 20, 40]
    assert [round(r.goodput_mbps) for r in rows] == [2349, 2070, 1901, 1737, 1570]
    # Uplink-heavy periods lose up to a third to collisions.
    assert 1 - rows[-1].goodput_mbps / rows[0].goodput_mbps == pytest.approx(0.332, abs=0.0005)
    windows = we.windows()
    assert [(r.window, r.mpdus) for r in windows] == [(64, 64), (256, 256), (1024, 1024)]
    # With the backoff: 0.38, 0.70 and 0.89 (0.48, 0.77, 0.91 before it).
    assert [round(r.efficiency, 2) for r in windows] == [0.38, 0.70, 0.89]


# --- the boot scenario -------------------------------------------------------

def test_the_scenario_adds_fields_and_changes_nothing_else():
    plain, wifi = simulate(), simulate("wifi-edge")
    share = we.boot_share()
    for a, b in zip(plain, wifi, strict=True):
        assert b.model_dump(include=set(type(a).model_fields)) == a.model_dump()
        if b.phase != "forwarding":
            assert b.ap_goodput_mbps is None and b.wifi_note is None
        else:
            assert b.ap_goodput_mbps == share.ap_goodput_mbps == report(WifiRequest()).ap_mbps
            assert (b.ap_port_gbe, b.uplink_k_max) == (5, 27)
    assert [s.step for s in wifi if s.wifi_note] == [11, 12]


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_the_note_quotes_the_planner_at_every_level(level):
    note = leveled(simulate("wifi-edge")[-1], level).wifi_note
    assert "3.5" in note and "27" in note and "Dell" in note
    assert "23,000" in note or level == 1
    assert "estimate" in note.lower()


def test_the_levels_differ():
    notes = [leveled(simulate("wifi-edge")[-1], level).wifi_note for level in (1, 2, 3, 4, 5)]
    assert len(set(notes)) == 5 and len(notes[0]) > len(notes[4])


# --- the API -----------------------------------------------------------------

def test_api():
    assert "wifi-edge" in [s["id"] for s in client.get("/api/scenarios").json()]
    step = client.get("/api/boot?scenario=wifi-edge").json()["trace"][12]
    assert step["apPortGbe"] == 5 and step["uplinkKMax"] == 27 and "3.5 Gb/s" in step["wifiNote"]
    assert "apGoodputMbps" not in client.get("/api/boot").json()["trace"][12]
    page = client.get("/api/wifi-edge").json()
    assert set(page) == {"report", "presets", "contention", "windows", "slowClient", "explains", "notes", "sources"}
    assert round(page["report"]["apMbps"]) == 3533 and page["report"]["smallestPortGbe"] == 5
    assert [p["id"] for p in page["presets"]] == ["office-12m", "dense-8m", "older-clients", "lecture-hall"]
    for preset in page["presets"]:
        got = client.post("/api/wifi-edge/plan", json=preset["request"])
        assert got.status_code == 200 and got.json()["request"] == preset["request"]
    assert client.post("/api/wifi-edge/plan", json=page["presets"][0]["request"]).json() == page["report"]
    assert client.post("/api/wifi-edge/plan", json={}).json() == page["report"]
    for bad in ({"radiusM": 2}, {"radiusM": 26}, {"window": 128}, {"clients": 0}, {"rho": 0.95}, {"portGbe": 1}):
        assert client.post("/api/wifi-edge/plan", json=bad).status_code == 422
    novice = client.get("/api/wifi-edge?level=1").json()
    assert novice["report"] == page["report"]
    assert novice["explains"][0]["text"] != page["explains"][0]["text"]
    assert novice["notes"] != page["notes"]


def test_purity():
    assert_engine_is_pure(we)
    assert_engine_is_pure(twinkit.wifi)


def test_one_planner_refuses_the_others_body():
    wifi = client.get("/api/wifi-edge").json()["report"]["request"]
    poe = client.get("/api/poe").json()["report"]["request"]
    assert client.post("/api/poe/plan", json=wifi).status_code == 422
    assert client.post("/api/wifi-edge/plan", json=poe).status_code == 422
    assert client.post("/api/poe/plan", json=poe).status_code == 200
