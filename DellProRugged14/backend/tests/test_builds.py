"""The other builds (DCI-217): the panel figures, the airbay ledger, and the
default left alone."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.builds import (
    BUILDS,
    CAB_DISPLAY_13_W,
    FACTS,
    RB14250_PANEL_MAX_W,
    RA13250_PANEL_MAX_W,
    build_shift,
    power_lost_at,
    scaled_panel_watts,
)
from app.engine import _CAB, _SUN, run_shift, simulate
from app.main import app as api


def _total(load):
    return load["compute"] + load["display"] + load["radio"]


def test_the_rugged_13_loads():
    build = BUILDS["ra13250"]
    assert build.sun["display"] == RA13250_PANEL_MAX_W == 7.5
    assert CAB_DISPLAY_13_W == 2.256
    assert _total(build.sun) == 17.0
    assert _total(build.cab) == pytest.approx(8.256)
    assert _total(BUILDS["rb14250"].sun) == 17.0


def test_the_catalog_items_estimate_is_reproduced_and_is_above_dells_maximum():
    """DCI-217 estimated 8.615 W before Dell's manual was read."""
    est = scaled_panel_watts(7.5, 1400, 1100, 13.3, 14.0)
    assert est == pytest.approx(8.615, abs=0.0005) and est > RA13250_PANEL_MAX_W
    sun = {**_SUN, "display": round(est, 3)}
    cab = {**_CAB, "display": CAB_DISPLAY_13_W}
    assert _total(sun) == pytest.approx(18.115)
    assert _total(sun) - round(est, 3) + scaled_panel_watts(7.5, 1, 1, 13.3, 14.0) == pytest.approx(16.269, abs=0.001)
    two = run_shift(sun=sun, cab=cab)
    assert two[-1].delivered_wh_total == pytest.approx(119.59, abs=0.005)
    assert two[-1].power_interruptions == 0
    one = run_shift(sun=sun, cab=cab, airbay=True)
    # The item counts seconds from the boot; the trace's first 5 s are standby.
    assert power_lost_at(one) - 5 == pytest.approx(16499, abs=1)
    assert sum(s.unserved_wh for s in one) == pytest.approx(66.09, abs=0.01)
    # The twin's own panel figure is above what Dell publishes for that panel.
    assert _SUN["display"] > RB14250_PANEL_MAX_W


@pytest.mark.parametrize("model,lost,unserved", [
    ("rb14250", 16721, 64.90), ("ra13250", 16876, 62.90), ("pr713260", 16876, 62.90),
])
def test_one_pack_and_a_cover_loses_power_once(model, lost, unserved):
    states = build_shift(model, "airbay")
    assert states[-1].power_interruptions == 1
    assert power_lost_at(states) == lost
    assert sum(s.unserved_wh for s in states) == pytest.approx(unserved, abs=0.01)
    assert states[-1].delivered_wh_total == pytest.approx(53.5)
    for s in states:
        assert s.right_bay_pack is None and s.right_bay_drawn_wh == 0
        assert s.swaps_completed == 0 and s.batteries_present == 1
        assert not any(r.startswith("latch-") for r in s.active_regions)
        if s.elapsed_seconds > lost:
            assert s.active_regions == [] and s.supplying_bay == "none" and not s.powered


@pytest.mark.parametrize("model", BUILDS)
def test_two_packs_never_turn_off(model):
    states = build_shift(model, "pack")
    assert states[-1].power_interruptions == 0
    assert all(s.powered and s.unserved_wh == 0 for s in states)
    assert states[-1].swaps_completed == 2
    for s in states:
        for bay, other in (("left", "right"), ("right", "left")):
            if getattr(s, f"{bay}_bay_pack") is None:
                assert s.supplying_bay == other, "the load is off the pack that is out"


def test_default_words_and_numbers_are_the_engines():
    built = build_shift("rb14250", "pack")
    for a, b in zip(simulate(), built, strict=True):
        assert {k: v for k, v in b.model_dump().items() if k != "powered"} == a.model_dump()


def test_every_constant_has_a_provenance_and_dells_have_an_address():
    for facts in FACTS.values():
        for f in facts:
            assert f.provenance in ("Dell", "reported", "estimate", "illustrative")
            if f.provenance in ("Dell", "reported"):
                assert f.url and f.read


def test_the_route():
    client = TestClient(api)
    default = client.get("/api/shift").json()
    assert "model" not in default and "powered" not in default["trace"][0]
    assert client.get("/api/shift?model=rb14250&second_bay=pack").json() == default
    assert client.get("/api/shift?model=xps").status_code == 404
    assert client.get("/api/shift?second_bay=two").status_code == 404
    body = client.get("/api/shift?model=ra13250&second_bay=airbay").json()
    assert body["secondBay"] == "airbay" and body["powerLostAtSeconds"] == 16876
    assert body["installedWhAtStart"] == 53.5
    for level in (1, 3, 5):
        for model in BUILDS:
            for bay in ("pack", "airbay"):
                r = client.get(f"/api/shift?level={level}&model={model}&second_bay={bay}")
                assert r.status_code == 200
