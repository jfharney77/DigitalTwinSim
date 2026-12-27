"""TI-013: the supply's 1,600 W is an output; a circuit is judged on wall watts."""

from __future__ import annotations

import json
import re

from fastapi.testclient import TestClient

from app.circuits import (
    EFFICIENCY,
    NAMEPLATE_DC_W,
    circuit_table,
    circuits_response,
    wall_watts,
)
from app.engine import simulate
from app.main import app

TRACE = simulate()
BY_PHASE = {s.phase: s for s in TRACE}
# The routes that serve prose or trace figures.
ROUTES = ["anatomy", "inference", "catalog", "usecases", "tour", "circuits", "placement"]


def _by_id(dc: float, **kw) -> dict:
    return {c.id: c for c in circuit_table(dc, **kw)}


def test_wall_watts_is_dc_over_efficiency_and_zero_when_off():
    for s in TRACE:
        assert s.wall_watts == round(s.power_watts / EFFICIENCY), s.step
    assert TRACE[0].power_watts == 0 and TRACE[0].wall_watts == 0
    assert wall_watts(0) == 0


def test_the_specs_figures():
    for dc, wall, amps in [(1600, 1739, 14.5), (1450, 1576, 13.1), (1150, 1250, 10.4)]:
        row = _by_id(dc)["120v-15a"]
        assert (row.wall_watts, row.amps) == (wall, amps)


def test_continuous_limits_are_four_fifths_of_the_breaker():
    assert {c.id: c.continuous_watts for c in circuit_table(0)} == {
        "120v-15a": 1440, "120v-20a": 1920, "230v-16a": 2944,
    }


def test_which_loads_fit_which_circuit():
    nameplate = _by_id(NAMEPLATE_DC_W)
    prefill = _by_id(BY_PHASE["prefill"].power_watts)
    decode = _by_id(BY_PHASE["decode"].power_watts)
    assert not nameplate["120v-15a"].fits and not prefill["120v-15a"].fits
    assert decode["120v-15a"].fits and decode["120v-15a"].margin_w == 190
    for load in (nameplate, prefill, decode):
        assert load["120v-20a"].fits and load["230v-16a"].fits


def test_the_15a_verdicts_hold_across_plausible_efficiencies():
    """92% is an estimate; the three verdicts do not depend on it."""
    for eff in (0.88, 0.90, 0.92, 0.94, 0.96):
        assert not _by_id(1600, efficiency=eff)["120v-15a"].fits
        assert not _by_id(1450, efficiency=eff)["120v-15a"].fits
        assert _by_id(1150, efficiency=eff)["120v-15a"].fits


def test_other_equipment_on_the_breaker_uses_the_margin():
    base = _by_id(1150)["120v-15a"]
    shared = _by_id(1150, other_watts=200)["120v-15a"]
    assert shared.margin_w == base.margin_w - 200 and not shared.fits
    assert shared.amps == round((1250 + 200) / 120, 1)


def test_the_response_reads_the_trace():
    loads = {l.id: l.dc_watts for l in circuits_response(TRACE).loads}
    assert loads == {
        "nameplate": 1600,
        "prefill": BY_PHASE["prefill"].power_watts,
        "decode": BY_PHASE["decode"].power_watts,
    }


def test_no_served_string_says_an_outlet_sustains_the_rating():
    """The old sentence: 1,600 W is what a 15 A or unspecified 120 V outlet
    sustains. No answer at any level says it."""
    client = TestClient(app)
    bad = re.compile(
        r"(about|roughly|ceiling|most)[^.]{0,80}(outlet|socket)[^.]{0,40}"
        r"(sustain|give|deliver|supply)|outlet can sustain|outlet sustains|"
        r"socket can give|socket that can supply",
        re.I,
    )
    for route in ROUTES:
        for level in range(1, 6):
            body = client.get(f"/api/{route}?level={level}")
            assert body.status_code == 200, route
            text = json.dumps(body.json(), ensure_ascii=False)
            assert not bad.search(text), (route, level, bad.search(text).group(0))


def test_labels_rates_and_memory_are_unchanged():
    assert [s.power_watts for s in TRACE] == [0, 45, 380, 420, 520, 1450, 1150, 1150]
    assert [s.tokens_per_second for s in TRACE] == [0, 0, 0, 0, 0, 0, 64, 64]
