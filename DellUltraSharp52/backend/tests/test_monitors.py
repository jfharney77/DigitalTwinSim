"""The second monitor (DCI-187): the U3225QE desk and the two power ledgers."""

from __future__ import annotations

import dataclasses

import pytest
from fastapi.testclient import TestClient

from app.anatomy32 import ANATOMY_32
from app import engine, monitors, steps32
from app.engine import (
    DP14_HBR3_GBPS,
    LOSS_FRACTION,
    compression_needed,
    layout_table,
    raw_gbps,
    simulate,
)
from app.main import app
from app.monitors import (
    MONITORS,
    U3225QE,
    U3225QE_4K120_CLOCK_MHZ,
    U3225QE_SOURCES,
    U5226KW,
    power_split,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASES = ["standby", "attach", "display", "hub", "second", "split", "kvm", "chain", "steady"]
client = TestClient(app)
TRACE = simulate("u3225qe")


def test_trace_invariants():
    assert_trace_invariants(TRACE, TraceProfile(phases=PHASES, anatomy=ANATOMY_32))
    assert_deterministic(lambda: simulate("u3225qe"))


def test_the_new_modules_are_pure():
    for module in (engine, monitors, steps32):
        assert_engine_is_pure(module)


def test_the_default_is_the_52_inch_desk():
    assert simulate() == simulate("u5226kw")
    assert client.get("/api/desk").json() == client.get("/api/desk?monitor=u5226kw").json()


def test_unknown_monitor_is_404():
    with pytest.raises(KeyError):
        simulate("u9999")
    for path in ("/api/desk", "/api/anatomy"):
        assert client.get(f"{path}?monitor=u9999").status_code == 404


def test_watts_per_megapixel_and_the_max_over_typical_ratio():
    assert U3225QE.watts_per_megapixel == 3.68
    assert U5226KW.watts_per_megapixel == 4.04
    assert U3225QE.max_over_typical == 10.98
    assert U5226KW.max_over_typical == 6.76
    assert round(U3225QE.max_w - U3225QE.pd_up_w - U3225QE.pd_down_w, 1) == 180.0


@pytest.mark.parametrize("m", MONITORS.values(), ids=MONITORS)
def test_the_power_split_sums_to_the_maximum_exactly(m):
    parts = power_split(m)
    assert round(sum(w for _i, _l, w in parts), 6) == m.max_w
    assert all(w >= 0 for _i, _l, w in parts)
    assert parts[0][2] == m.operating_w


def test_the_full_4k_panel_needs_compression_on_displayport_14():
    raw = raw_gbps(U3225QE.width_px, U3225QE.height_px)
    assert round(raw, 2) == 29.86
    assert raw > DP14_HBR3_GBPS
    assert compression_needed(raw, DP14_HBR3_GBPS) > 1
    # The guide's own 4K 120 Hz timing, blanking included, is higher still.
    assert U3225QE_4K120_CLOCK_MHZ * 30 / 1000 > raw
    whole = layout_table("u3225qe")[0]
    assert whole.raw_gbps == raw and whole.dp14_compression > 1


def test_every_u3225qe_number_carries_a_source():
    fields = {f.name for f in dataclasses.fields(U3225QE)} - {"id", "name", "short"}
    assert fields <= set(U3225QE_SOURCES)
    for says, source, _url in U3225QE_SOURCES.values():
        assert says and source
    assert not any("per port" in k or "usb_a" in k for k in U3225QE_SOURCES)


def test_the_screen_never_draws_more_than_the_typical_figure():
    assert max(s.display_watts for s in TRACE) == U3225QE.operating_w


def test_the_ledger_closes_inside_the_maximum():
    for s in TRACE:
        assert s.loss_watts == pytest.approx(LOSS_FRACTION * (s.host_watts + s.downstream_watts))
        assert s.wall_watts == pytest.approx(
            s.display_watts + s.host_watts + s.downstream_watts + s.loss_watts
        )
        assert s.wall_watts <= U3225QE.max_w
        assert s.host_watts <= U3225QE.pd_up_w


def test_pixels_cables_keyboard_and_the_chained_screen():
    for s in TRACE:
        assert s.pixels_assigned in (0, U3225QE.pixels)
        assert s.sources_connected <= len(U3225QE.kvm_upstreams)
        assert s.cables_to_monitor == sum(src.cables for src in s.sources)
        chained = "screen-2" in s.active_regions
        assert s.extra_monitors == int(chained)
        assert s.cf_monitors == s.sources_shown + int(chained)
    assert [s.extra_monitors for s in TRACE][-2:] == [1, 1]
    # Dell's guide: the KVM switch works only in PBP or PIP.
    first_switch = next(s for s in TRACE if s.kvm_owner == "pc-b")
    assert first_switch.layout == "2x1"


def test_the_32_inch_map():
    ids = [r.id for r in ANATOMY_32.regions]
    assert len(ids) == len(set(ids))
    for r in ANATOMY_32.regions:
        assert 0 <= r.x and r.x + r.w <= ANATOMY_32.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY_32.height, r.id
    for i, a in enumerate(ANATOMY_32.regions):
        for b in ANATOMY_32.regions[i + 1:]:
            assert not (a.x < b.x + b.w and b.x < a.x + a.w and a.y < b.y + b.h and b.y < a.y + a.h), (a.id, b.id)
    assert [r.id for r in ANATOMY_32.regions if r.kind == "sensor"] == ["light-sensor"]
    halves = [r for r in ANATOMY_32.regions if r.kind == "panel"]
    assert sum(r.w for r in halves) / halves[0].h == pytest.approx(16 / 9)


def test_the_monitors_endpoint():
    both = {m["id"]: m for m in client.get("/api/monitors").json()}
    assert list(both) == ["u5226kw", "u3225qe"]
    assert both["u3225qe"]["maxLessPassedOnWatts"] == 180.0
    assert both["u5226kw"]["maxLessPassedOnWatts"] == 290.0
    assert both["u3225qe"]["figures"] and not both["u5226kw"]["figures"]
