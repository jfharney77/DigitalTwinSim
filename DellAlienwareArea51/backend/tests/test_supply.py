"""DCI-333 on this machine: the supply block, opt-in beside the trace.

``twinkit/tests/test_psu.py`` tests the arithmetic. This file pins the
Area-51's read-out and compares it with ``tools/psu_tables.py``, which shares
no code with twinkit or this backend."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from twinkit import psu
from twinkit.testing import assert_engine_is_pure

from app import supply
from app.anatomy import ANATOMY
from app.engine import GPU_PEAK_W, PEAK_HEAT_W, REST_PEAK_W, simulate
from app.leveling import LEVELS, leveled
from app.main import app

REPO = Path(__file__).resolve().parents[3]
api = TestClient(app)
RESPONSE = supply.supply_response()
OPTION = {o.id: o for o in RESPONSE.options}


def row(option: str, load: str):
    return next(l for l in OPTION[option].loads if l.load_id == load)


@pytest.fixture(scope="module")
def tool():
    path = REPO / "tools" / "psu_tables.py"
    spec = importlib.util.spec_from_file_location("psu_tables_a51", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_module_is_pure():
    assert_engine_is_pure(supply)


def test_the_loads_are_the_engines():
    peak = next(s for s in simulate() if s.phase == "peak")
    assert supply.LOADS[0].dc_w == peak.cpu_watts + peak.gpu_watts + peak.rest_watts == PEAK_HEAT_W == 770
    assert supply.LOADS[1].dc_w == 162 + 575 + 75 == 812
    assert RESPONSE.card_w == GPU_PEAK_W == 575
    assert RESPONSE.required_system_w == 1000


def test_dells_two_supplies_are_the_anatomys():
    text = " ".join(r.description for r in ANATOMY.regions if r.id == "psu")
    assert "850 W" in text and "1,500 W" in text
    assert [o.id for o in RESPONSE.options if o.dell_option] == ["gold-850", "platinum-1500"]
    reference = OPTION["reference-1000"]
    assert not reference.dell_option and "Not a Dell option" in reference.note


def test_pinned_figures():
    a = row("gold-850", "session-peak")
    assert (a.load_percent, a.wall_w, a.heat_w, a.hold_up_ms) == (90.6, 879.3, 109.3, 18.8)
    assert a.worst_trips_per_hour == pytest.approx(26.7, rel=0.01)
    assert a.best_trips_per_hour == pytest.approx(2.08, rel=0.01)
    b = row("gold-850", "both-limits")
    assert (b.worst_trips_per_hour, b.best_trips_per_hour) == (
        pytest.approx(57.8, rel=0.01), pytest.approx(6.79, rel=0.01))
    c = row("platinum-1500", "session-peak")
    assert (c.load_percent, c.wall_w, c.heat_w, c.hold_up_ms) == (51.3, 837.7, 67.7, 33.1)
    assert [f.min_opp_percent for f in a.frontier] == [160.0, 159.4, 147.7, 127.7, 119.7]
    assert [o.bulk_uf for o in RESPONSE.options] == [490, 576, 864]


def test_the_supply_nvidia_asks_for_cannot_be_tripped_by_one_allowed_spike():
    """The lesson: at 1,000 W and at 1,500 W a supply that passes Intel's
    test sits above the PCI-SIG ceiling for a 575 W card at every length."""
    for option in ("reference-1000", "platinum-1500"):
        for load in ("session-peak", "both-limits"):
            r = row(option, load)
            assert r.worst_trips_per_hour == 0.0
            assert all(f.pessimistic_trips_per_hour == 0.0 for f in r.frontier)
        env = OPTION[option].envelope
        assert all(t.percent > c.percent for t, c in zip(env.tolerance, env.card_limit))
    env = OPTION["gold-850"].envelope
    assert any(t.percent < c.percent for t, c in zip(env.tolerance, env.card_limit))
    assert row("gold-850", "session-peak").best_trips_per_hour > 1.0


def test_the_lesson_quotes_these_figures():
    a = row("gold-850", "session-peak")
    assert (round(a.best_trips_per_hour), round(a.worst_trips_per_hour), round(a.load_percent)) == (2, 27, 91)
    for level in LEVELS:
        lesson = leveled(RESPONSE, level).lesson
        assert "2" in lesson and "27" in lesson and "850" in lesson


def test_against_the_independent_tool(tool):
    floors = {ms: tool.min_compliant_ratio(ms / 1000.0) for ms in tool.A51_FILTER_MS}
    for name, (rated, tier) in tool.A51_SUPPLIES.items():
        for load_id, base in (("session-peak", tool.A51_GAMING), ("both-limits", tool.A51_LIMITS)):
            r = row(name, load_id)
            assert r.dc_w == base
            wall, heat = tool.wall_and_heat(tier, rated, base)
            assert (r.wall_w, r.heat_w) == (pytest.approx(wall, abs=0.06), pytest.approx(heat, abs=0.06))
            uf = tool.bulk_uf_for(rated, 17.0)
            hold = 0.5 * uf * 1e-6 * (tool.V_BULK ** 2 - tool.V_MIN ** 2) * tool.DC_EFF / base * 1000.0
            assert r.hold_up_ms == pytest.approx(hold, abs=0.06)
            for point in r.frontier:
                assert point.min_opp_percent == pytest.approx(floors[point.filter_ms] * 100.0, abs=0.2)
                for stats, got in ((tool.WORKING, point.trips_per_hour),
                                   (tool.PESSIMISTIC, point.pessimistic_trips_per_hour)):
                    want = tool.trips_per_hour(stats, rated, floors[point.filter_ms],
                                               point.filter_ms / 1000.0, base, tool.A51_TGP, clip=True)
                    # The clip puts a step in the integrand; the two
                    # quadratures place it a fraction of a panel apart.
                    assert got == pytest.approx(want, rel=0.02, abs=1e-12)


def test_hold_up_meets_intels_requirement_because_the_capacitor_was_sized_to():
    for option in supply.OPTIONS:
        spec = supply.supply_spec(option)
        assert psu.hold_up_ms(spec, option.rated_w) == pytest.approx(17.0)
        for r in OPTION[option.id].loads:
            assert r.hold_up_ms >= RESPONSE.hold_up_required_ms == 17.0


def test_the_supplys_heat_is_more_than_the_trace_allows_for():
    """Recorded, not fixed: the trace's 75 W for everything but the
    processor and card is said to include the supply's losses, and at the
    80 PLUS minimums the supply alone loses 68 to 109 W at the peak."""
    assert RESPONSE.trace_rest_w == REST_PEAK_W == 75
    assert row("platinum-1500", "session-peak").heat_w == 67.7
    assert row("gold-850", "session-peak").heat_w > REST_PEAK_W
    for o in RESPONSE.options:
        for r in o.loads:
            assert r.wall_w - r.dc_w == pytest.approx(r.heat_w, abs=0.11)


def test_the_margin_map():
    m = OPTION["gold-850"].margin_map
    assert (len(m.rows), len(m.rows[0])) == (len(supply.FILTER_MS), len(supply.OPP_RATIOS))
    for line in m.rows:
        rates = [c.trips_per_hour for c in line]
        assert rates == sorted(rates, reverse=True)           # a higher trip point trips less
        passes = [c.passes_excursion_test for c in line]
        assert passes == sorted(passes)                       # and passes Intel's test once high enough
    # No cell that fails Intel's test is quiet on the 850 W supply.
    assert all(c.trips_per_hour > 0 for line in m.rows for c in line if not c.passes_excursion_test)
    big = OPTION["platinum-1500"].margin_map
    assert all(c.trips_per_hour == 0 for line in big.rows for c in line)


def test_the_envelope_chart():
    for o in RESPONSE.options:
        env = o.envelope
        ms = [p.ms for p in env.tolerance]
        assert ms == sorted(ms) and len(env.spikes) == supply.SAMPLE_COUNT
        tolerance = [p.percent for p in env.tolerance]
        assert tolerance == sorted(tolerance, reverse=True)
        assert tolerance[-1] == pytest.approx(env.opp_percent, abs=0.1)
        assert [(p.ms, p.percent) for p in env.intel_rows] == [(100.0, 120.0), (10.0, 160.0), (1.0, 180.0), (0.1, 200.0)]
        assert env.sampled_trips == sum(1 for s in env.spikes if s.trips)


def test_the_served_answer():
    r = api.get("/api/supply")
    assert r.status_code == 200
    body = r.json()
    assert [o["id"] for o in body["options"]] == ["gold-850", "reference-1000", "platinum-1500"]
    assert body["options"][0]["loads"][0]["frontier"][0]["tripsPerHour"] == pytest.approx(26.7, rel=0.01)
    assert {a["url"] for a in body["assumptions"] if a["url"]} == {
        supply.NVIDIA_RTX_5090, supply.INTEL_EXCURSION, supply.INTEL_CARD_LIMITS,
        supply.INTEL_HOLD_UP, supply.EIGHTY_PLUS,
    }
    estimates = [a for a in body["assumptions"] if not a["url"]]
    assert estimates and all("stimate" in a["basis"] or "npublished" in a["basis"] for a in estimates)
    texts = {api.get(f"/api/supply?level={n}").json()["intro"] for n in LEVELS}
    assert len(texts) == len(LEVELS)


def test_the_trace_does_not_read_the_supply():
    before = [s.model_dump() for s in simulate()]
    supply.supply_response()
    assert [s.model_dump() for s in simulate()] == before
    source = (Path(supply.__file__).parent / "engine.py").read_text()
    assert "supply" not in [line.split()[1] for line in source.splitlines() if line.startswith(("from .", "import "))]
