"""PoE in the cable (DCI-163): the physics identities, the planner, the
``poe-plan`` scenario, the API and the lab."""

from __future__ import annotations

import itertools
import sys
from collections import Counter
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import labs as labs_module
from app import poe as poe_module
from app.engine import simulate
from app.leveling import registry
from app.main import app
from app.poe import PRESETS, PoeRequest, budget_w, mix_share, report, run_plan
from twinkit.poe import (
    CLASSES,
    COLD,
    DEFAULT_THERMAL,
    HOT,
    BundleSpec,
    PortRequest,
    ThermalModel,
    TSB_POINT_CABLES,
    TSB_POINT_Q,
    bundle_fixed_point,
    plan,
    port_current,
    port_power,
)
from twinkit.testing import assert_engine_is_pure, assert_lab_invariants

ROOT = Path(__file__).resolve().parents[3]
client = TestClient(app)


def _ports(n=48, cls=8, metres=100.0, bundle="b"):
    return [PortRequest(i + 1, cls, metres, bundle) for i in range(n)]


# --- one port ---------------------------------------------------------------

def test_the_type_4_identity():
    """90 W sourced = 71.3 W at the device + 18.7 W in the cable."""
    i = port_current(71.3, 6.25)
    assert i == pytest.approx(1.7315, abs=5e-5)
    assert i * i * 6.25 == pytest.approx(18.74, abs=0.005)
    assert 52 * i == pytest.approx(90.0, abs=0.05)
    assert 52 * i == pytest.approx(71.3 + i * i * 6.25, abs=1e-9)


@pytest.mark.parametrize("ohm,amps,watts", [
    # Table 1 of the draft Annex 145C.
    (0.5, 1.39, 0.97), (1, 1.41, 1.99), (3, 1.50, 6.76), (5, 1.63, 13.20), (6.25, 1.73, 18.74),
])
def test_current_matches_the_annex_table(ohm, amps, watts):
    i = port_current(71.3, ohm)
    assert i == pytest.approx(amps, abs=0.006)
    assert i * i * ohm == pytest.approx(watts, abs=0.011)


def test_no_current_past_maximum_power_transfer():
    assert port_current(108.0, 6.25) is not None
    assert port_current(108.3, 6.25) is None


def test_the_hot_model_is_the_annex_figure():
    assert HOT.pairset_ohm(100, 65) == pytest.approx(12.56, abs=0.01)
    assert HOT.pairset_ohm(100, 20) == pytest.approx(11.04, abs=0.01)


def test_the_cold_reading_breaks_the_class_8_allocation():
    """Why the other reading is not the one served."""
    req = PortRequest(1, 8, 100, "b")
    assert port_power(req, 8, 40, COLD).pse_w > 90.05
    assert port_power(req, 8, 60, HOT).pse_w < 90.0


def test_halving_the_cable_halves_the_loss_at_the_same_current():
    assert HOT.port_ohm(50, 40, 2) == pytest.approx(HOT.port_ohm(100, 40, 2) / 2)


# --- the bundle -------------------------------------------------------------

def _rise(n, thermal=DEFAULT_THERMAL, amps_class=8, ambient=40.0):
    ports = [(p, amps_class) for p in _ports(n)]
    return bundle_fixed_point(ports, ambient, n, HOT, thermal) - ambient


def test_rise_is_monotone_in_cables_heat_k_and_h():
    rises = [_rise(n) for n in (6, 12, 24, 48, 96)]
    assert rises == sorted(rises) and len(set(rises)) == 5
    assert _rise(24, amps_class=6) < _rise(24)
    base = ThermalModel(0.0052, 0.9, 0.15, 8)
    assert _rise(24, ThermalModel(0.0052, 0.9, 0.20, 8)) < _rise(24, base)
    assert _rise(24, ThermalModel(0.0052, 0.9, 0.15, 10)) < _rise(24, base)


def test_the_fit_hits_the_tsb_point():
    assert DEFAULT_THERMAL.theta(TSB_POINT_CABLES) * TSB_POINT_Q == pytest.approx(15.0, abs=0.01)


def test_the_tsb_127_cable_row_is_within_twelve_percent():
    q = 127 * 1.2**2 * 0.0938 / 2
    assert DEFAULT_THERMAL.theta(127) * q == pytest.approx(13.44, rel=0.12)


# --- the planner ------------------------------------------------------------

def _closes(p):
    assert p.pse_total_w == pytest.approx(p.pd_total_w + p.cable_total_w, abs=1e-9)
    for port in p.ports:
        assert port.pse_w == pytest.approx(port.pd_w + port.cable_loss_w, abs=1e-9)
    assert p.pse_total_w <= p.budget_w + 1e-9
    assert all(x.granted_class <= x.requested_class for x in p.ports)


@pytest.mark.parametrize("preset", PRESETS, ids=lambda p: p.id)
def test_every_preset_closes(preset):
    p = run_plan(preset.request)
    _closes(p)
    for port in p.ports:
        assert (port.limited_by == "") == (port.granted_class == port.requested_class)
        if port.granted_class:
            assert port.pse_w <= CLASSES[port.granted_class].allocation_w + 0.05
    for b in p.bundles:
        assert b.core_c <= b.rating_c + 1e-6
        assert b.core_c_low <= b.core_c <= b.core_c_high


def test_each_limit_shows_up():
    by_id = {p.id: run_plan(p.request) for p in PRESETS}
    limits = {k: set(x.limited_by for x in v.ports) - {""} for k, v in by_id.items()}
    assert limits == {
        "full-class-8": set(), "hot-plenum": {"bundle"},
        "one-supply": {"budget"}, "cold-reading": {"current"},
    }


def test_fourteen_class_8_ports_at_the_standards_worst_case():
    r = report(PoeRequest(internal_psus=1, shelf_psus=0))
    assert (r.budget_class8_ports, r.budget_class6_ports) == (14, 22)
    assert budget_w(PoeRequest(internal_psus=2, shelf_psus=3)) == 4320


def _exhaustive(reqs, bundles, budget, rating):
    """Best (fewest Class 4, then most Class 8) over all 3**12 class choices."""
    seen: dict = {}
    best = None
    for combo in itertools.product((8, 6, 4), repeat=len(reqs)):
        key = tuple(sorted((r.bundle, r.cable_m, c) for r, c in zip(reqs, combo)))
        score = (-combo.count(4), combo.count(8))
        if key not in seen:
            ok, temps = True, {}
            for b in bundles:
                members = [(r, c) for r, c in zip(reqs, combo) if r.bundle == b.id]
                t = bundle_fixed_point(members, b.ambient_c, b.cables)
                if t is None or t > rating:
                    ok = False
                    break
                temps[b.id] = t
            if ok:
                powers = [(port_power(r, c, temps[r.bundle], HOT), c) for r, c in zip(reqs, combo)]
                ok = sum(p.pse_w for p, _ in powers) <= budget + 1e-9 and all(
                    p.pse_w <= CLASSES[c].allocation_w + 0.05 for p, c in powers
                )
            seen[key] = ok
        if seen[key] and (best is None or score > best):
            best = score
    return best


FIXTURES = {
    "budget": ([100] * 4 + [60] * 4 + [20] * 4, [("A", 24, 40)], 760),
    "bundle": ([100] * 6 + [50] * 6, [("A", 144, 58.3)], 2000),
    "both": ([90] * 4 + [70] * 4 + [30] * 4, [("A", 96, 54), ("B", 96, 45)], 700),
}


@pytest.mark.parametrize("name", FIXTURES)
def test_greedy_equals_exhaustive_search_on_12_ports(name):
    lengths, specs, budget = FIXTURES[name]
    bundles = [BundleSpec(*s) for s in specs]
    reqs = [PortRequest(i + 1, 8, m, bundles[i % len(bundles)].id) for i, m in enumerate(lengths)]
    p = plan(reqs, bundles, budget, 60)
    got = Counter(x.granted_class for x in p.ports)
    assert got[0] == 0 and got[8] < 12, "the fixture must bind without switching anything off"
    assert (-got[4], got[8]) == _exhaustive(reqs, bundles, budget, 60)


# --- the tables -------------------------------------------------------------

def _tables():
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import poe_tables
    finally:
        sys.path.pop(0)
    return poe_tables


def test_the_specs_tables_regenerate():
    """The DCI-163 spec's own numbers, from its own parameters."""
    t = _tables()
    cable, thermal = t.SETS["spec"]
    rises = {
        30: [(3.8, 16.1), (6.1, 16.3), (10.1, 16.7), (17.5, 17.4)],
        40: [(4.1, 17.1), (6.5, 17.3), (10.7, 17.8), (18.6, 18.6)],
        45: [(4.2, 17.6), (6.7, 17.9), (11.0, 18.3), (19.3, 19.2)],
    }
    for ambient, row in rises.items():
        for n, (rise, loss) in zip(t.SIZES, row):
            got = t.rise_and_loss(cable, thermal, ambient, n)
            assert got == (pytest.approx(rise, abs=0.05), pytest.approx(loss, abs=0.05))
    for ambient, (c8, c6) in {30: (175, 491), 40: (104, 302), 45: (70, 212), 50: (40, 126)}.items():
        row = t.limits(cable, thermal, ambient)
        assert (row["class8"], row["class6"]) == (c8, c6)
        assert 68 <= row["class8_15k"] <= 79
    assert sum(x.granted_class == 8 for x in t.full_switch(cable, thermal, 50).ports) == 38


def test_the_served_tables_are_pinned():
    t = _tables()
    cable, thermal = t.SETS["twin"]
    assert t.rise_and_loss(cable, thermal, 40, 48) == (
        pytest.approx(13.5, abs=0.05), pytest.approx(17.9, abs=0.05))
    assert t.limits(cable, thermal, 40) == {"class8": 78, "class6": 232, "class8_15k": 54}
    assert sum(x.granted_class == 8 for x in t.full_switch(cable, thermal, 50).ports) == 23


# --- the boot scenario ------------------------------------------------------

def test_default_boot_answer_carries_no_new_fields():
    """The digests in golden.json pin the values; this pins the shape."""
    body = client.get("/api/boot").json()
    assert set(body["trace"][10]) == {
        "step", "phase", "label", "description", "activeRegions", "powerWatts",
        "fanPercent", "dataRateGbps", "elapsedSeconds", "cycleCost",
    }


def test_scenario_adds_fields_and_changes_nothing_else():
    plain, cabled = simulate(), simulate("poe-plan")
    for a, b in zip(plain, cabled, strict=True):
        assert b.model_dump(include=set(type(a).model_fields)) == a.model_dump()
        if b.step < 10:
            assert b.pd_total_w is None and b.cable_note is None
        else:
            poe_w = plain[10].power_watts - plain[9].power_watts
            assert poe_w == 650
            assert b.pd_total_w + b.cable_total_w == pytest.approx(poe_w, abs=1e-9)
            assert 40 < b.bundle_core_c < 60


def test_the_mix_is_what_the_planner_would_source():
    share = mix_share(650)
    assert 0 < share.last_device_w <= 25.5
    assert 0 < share.cable_total_w < share.pd_total_w


# --- the API ----------------------------------------------------------------

def test_api():
    assert [s["id"] for s in client.get("/api/scenarios").json()] == ["poe-plan", "reload", "wifi-edge"]
    assert client.get("/api/boot?scenario=nope").status_code == 404
    step = client.get("/api/boot?scenario=poe-plan").json()["trace"][10]
    assert step["pdTotalW"] + step["cableTotalW"] == pytest.approx(650)
    assert "580" in step["cableNote"] or "585" in step["cableNote"]
    page = client.get("/api/poe").json()
    assert page["report"]["plan"]["pseTotalW"] > 4000
    body = PRESETS[1].request.model_dump(by_alias=True)
    got = client.post("/api/poe/plan", json=body).json()
    assert got["plan"]["bundles"][0]["coreC"] <= 60
    too_many = {"groups": [{"count": 48, "requestedClass": 8, "cableM": 100}] * 2}
    assert client.post("/api/poe/plan", json=too_many).status_code == 422
    assert client.post("/api/labs/nope/grade", json=body).status_code == 404
    listed = client.get("/api/labs").text
    assert "where-90-watts-go" in listed and "REFERENCE" not in listed


# --- the lab ----------------------------------------------------------------

def test_lab_invariants():
    assert_lab_invariants(
        labs_module.LABS, labs_module.grade_scenario, labs_module.REFERENCE_SOLUTIONS,
        explain_ids=[e.id for e in poe_module.EXPLAINS], registry=registry(),
        parse_start=PoeRequest.model_validate,
        gaming_attempts=labs_module.GAMING_ATTEMPTS, module=labs_module,
    )


def test_labs_equations_are_the_explain_entries_verbatim():
    eq = {e.id: e.equation for e in poe_module.EXPLAINS}
    for lab in labs_module.LABS:
        for c in lab.criteria:
            assert c.equation == eq[c.explain_id]


def test_the_labs_aha_two_bundles_pass_the_nominal_figure_only():
    result = labs_module.grade_scenario(
        "where-90-watts-go", labs_module.GAMING_ATTEMPTS["where-90-watts-go"]["two bundles, nominal only"])
    assert [c.id for c in result.criteria if not c.passed] == ["pessimistic-core"]
    assert result.metrics["hottestCoreC"] <= 60 < result.metrics["hottestCoreHighC"]


def test_planner_modules_are_pure():
    import twinkit.poe

    assert_engine_is_pure(poe_module)
    assert_engine_is_pure(twinkit.poe)
