"""DCI-202: the Pro Dock WD25 beside the Thunderbolt dock."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.docks import (
    FHD60, HD60, QHD60, QHD120, SD25TB5, SXGA60, TABLE, UHD60, UHD60_RB, UW6K60,
    WD25, WQHD60, WUHD60, display_fit, mode_gbps, stream_budget_gbps,
)
from app.engine import ADAPTER_RATING_W, DOWNSTREAM_BUDGET_W, simulate
from app.leveling import LEVELS, leveled, registry
from app.main import app as api
from app.wd25 import WD25_NOTES, contract_for, fit_rows, host_contracts, simulate_wd25
from app.wd25_extras import WD25_ANATOMY, WD25_CATALOG
from twinkit.testing import (
    TraceProfile, assert_deterministic, assert_engine_is_pure, assert_trace_invariants,
)
from twinkit.viz import assert_viz

PHASES = ["idle", "attach", "vsafe", "contract", "link", "tunnels", "displays", "network", "steady"]


def test_the_thunderbolt_constants_did_not_move():
    assert (ADAPTER_RATING_W, DOWNSTREAM_BUDGET_W) == (330.0, 70.5)
    assert (SD25TB5.dell_host_w, SD25TB5.other_host_w, SD25TB5.dp_lanes) == (300.0, 240.0, None)


def test_two_lanes_give_12_758():
    assert stream_budget_gbps(2) == pytest.approx(12.7575, abs=1e-4)
    assert stream_budget_gbps(4) == pytest.approx(25.515, abs=1e-4)


@pytest.mark.parametrize("modes, need, fits", [
    # Dell's four no-DSC rows ...
    ([UHD60], 12.618, True),
    ([QHD60] * 2, 11.662, True),
    ([FHD60] * 3, 10.032, True),
    ([HD60] * 4, 7.171, True),
    # ... the three next steps up ...
    ([UHD60] * 2, 25.236, False),
    ([QHD60] * 3, 17.492, False),
    ([FHD60] * 4, 13.376, False),
    # ... and the older 4K timing, which does not fit.
    ([UHD60_RB], 12.875, False),
    # The user's guide's own quad row and its single 120 Hz row.
    ([SXGA60] * 4, 10.43, True),
    ([QHD120], 11.664, True),
])
def test_the_table_two_lanes_allow(modes, need, fits):
    got = display_fit(WD25, modes)
    assert got.need_gbps == pytest.approx(need, abs=1e-3)
    assert got.fits is fits


@pytest.mark.parametrize("modes", [[UHD60] * 2, [QHD60] * 3, [FHD60] * 4])
def test_four_lanes_would_have_offered_the_refused_steps(modes):
    assert display_fit(WD25, modes, lanes=4).fits


@pytest.mark.parametrize("modes", [[UW6K60], [WUHD60] * 2, [WQHD60] * 3, [WQHD60] * 4])
def test_dells_dsc_rows_fit_at_the_assumed_ratio_and_need_compression(modes):
    assert display_fit(WD25, modes, dsc=True).fits
    assert not display_fit(WD25, modes).fits


def test_dsc_alone_does_not_give_dells_upper_limits():
    """Said on the page: a set Dell does not list still fits the arithmetic."""
    assert display_fit(WD25, [UHD60] * 3, dsc=True).fits
    assert "three 4K screens" in WD25_NOTES[3]


def test_a_tunnelled_dock_has_no_fixed_lane_count():
    with pytest.raises(ValueError):
        display_fit(SD25TB5, [FHD60])


def test_fit_rows_match_the_table():
    assert len(fit_rows()) == len(TABLE)


@pytest.mark.parametrize("host, watts", [("dell", 100.0), ("other", 96.0)])
def test_both_ledgers_close_on_every_step(host, watts):
    trace = simulate_wd25(host)
    for s in trace:
        assert s.adapter_watts == pytest.approx(s.host_watts + s.downstream_watts + s.dock_watts)
        assert s.adapter_watts <= WD25.adapter_w
        assert s.host_watts <= s.contract_watts or s.contract_watts == 0
        assert s.downstream_watts <= WD25.downstream_budget_w
        assert s.stream_gbps <= s.dp_lanes * 6.48 * 63 / 64 + 1e-9
        assert s.stream_gbps == s.display_gbps
        assert s.tunnelled_gbps == pytest.approx(s.display_gbps + s.usb_gbps + s.ethernet_gbps)
        assert s.tunnelled_gbps <= s.link_down_gbps + 1e-9
        assert s.usb_gbps + s.ethernet_gbps <= WD25.usb_data_gbps
        assert s.upstream_gbps <= s.link_up_gbps
    assert max(s.contract_watts for s in trace) == watts
    assert [s.cables_to_host for s in trace][1:] == [1] * (len(trace) - 1)
    assert trace[0].cables_to_host == 0


def test_the_other_host_contract_is_20v_at_4_8a():
    assert contract_for("other") == ("spr", 20.0, 4.8, 96.0)
    with pytest.raises(ValueError):
        contract_for("epr")
    assert [r.contract_watts for r in host_contracts()] == [100.0, 96.0]
    assert [r.shortfall_watts for r in host_contracts()] == [0.0, 4.0]
    assert all(r.adapter_watts <= WD25.adapter_w for r in host_contracts())


def test_screens_light_one_to_four_and_the_fifth_is_refused():
    trace = simulate_wd25()
    lit = [s.displays_lit for s in trace]
    assert lit == sorted(lit) and max(lit) == 4
    refused = [s for s in trace if s.refused]
    assert [s.displays_lit for s in refused] == [3, 4]
    assert "13.38" in refused[0].refused and "four screens" in refused[1].refused
    assert "13.04" in refused[1].refused


def test_trace_invariants():
    assert_trace_invariants(simulate_wd25(), TraceProfile(phases=PHASES, anatomy=WD25_ANATOMY))
    assert_deterministic(simulate_wd25)
    import app.docks
    import app.wd25
    assert_engine_is_pure(app.wd25)
    assert_engine_is_pure(app.docks)


def test_the_map_is_sound():
    rs = WD25_ANATOMY.regions
    assert len({r.id for r in rs}) == len(rs)
    for i, a in enumerate(rs):
        assert a.x >= 0 and a.x + a.w <= WD25_ANATOMY.width
        assert a.y >= 0 and a.y + a.h <= WD25_ANATOMY.height
        for b in rs[i + 1:]:
            assert a.x + a.w <= b.x or b.x + b.w <= a.x or a.y + a.h <= b.y or b.y + b.h <= a.y, (a.id, b.id)
    ids = {r.id for r in rs}
    assert all(set(c.region_ids) <= ids for c in WD25_CATALOG)


def test_prose_is_leveled():
    simulate_wd25()
    for s in simulate_wd25():
        variants = registry()[s.description]
        assert {1, 3, 5} <= set(variants)
        assert len(variants[1]) > len(variants[5]), s.label
    for level in LEVELS:
        assert leveled(WD25_ANATOMY, level).overview


def test_the_default_answers_are_the_thunderbolt_dock():
    client = TestClient(api)
    for path in ("/api/dock", "/api/anatomy", "/api/catalog"):
        assert client.get(path).json() == client.get(path + "?model=sd25tb5").json()
    assert client.get("/api/dock").json()["adapterRatingWatts"] == 330.0
    assert len(client.get("/api/dock").json()["trace"]) == len(simulate())
    assert "dpLanes" not in client.get("/api/dock").json()["trace"][0]


def test_the_wd25_answers():
    client = TestClient(api)
    body = client.get("/api/dock?model=wd25").json()
    assert body["adapterRatingWatts"] == 130.0 and body["streamBudgetGbps"] == 12.758
    assert {"dpLanes", "streamGbps", "streamBudgetGbps", "refused"} <= set(body["trace"][0])
    assert_viz(body)
    assert client.get("/api/anatomy?model=wd25").json()["id"] == "wd25"
    assert client.get("/api/catalog?model=wd25").json()[0]["id"] == "wd25-power"
    assert client.get("/api/dock?model=nope").status_code in (404, 422)
