"""The Aurora's supply read-out (the panel DCI-333 asked for on this twin).

``twinkit/tests/test_psu.py`` tests the arithmetic. This file pins the
Aurora's figures, checks them against the catalog item's table, and compares
them with ``tools/psu_tables.py``, which shares no code with twinkit or this
backend."""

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
from app.engine import GPU_REQUIRED_SYSTEM_W, GPU_TGP_W, simulate
from app.leveling import LEVELS, leveled
from app.main import app

REPO = Path(__file__).resolve().parents[3]
api = TestClient(app)
RESPONSE = supply.supply_response()
OPTION = {o.id: o for o in RESPONSE.options}


def row(option: str, load: str):
    return next(l for l in OPTION[option].loads if l.load_id == load)


def by_load(items, load: str):
    return next(i for i in items if i.load_id == load)


@pytest.fixture(scope="module")
def tool():
    path = REPO / "tools" / "psu_tables.py"
    spec = importlib.util.spec_from_file_location("psu_tables_aurora", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_module_is_pure():
    assert_engine_is_pure(supply)


def test_the_loads_are_the_traces():
    both = next(s for s in simulate() if s.phase == "both-limits")
    game = next(s for s in simulate() if s.phase == "game-load")
    assert [l.id for l in supply.LOADS] == ["both-limits", "gaming"]
    assert supply.LOADS[0].dc_w == both.dc_load_watts == 422
    assert supply.LOADS[1].dc_w == game.dc_load_watts == 320
    assert RESPONSE.card_w == GPU_TGP_W == 180
    assert RESPONSE.required_system_w == GPU_REQUIRED_SYSTEM_W == 600


def test_dells_one_supply_is_the_anatomys():
    text = next(r.description for r in ANATOMY.regions if r.id == "psu")
    assert "500 W" in text and "Platinum" in text
    assert [o.id for o in RESPONSE.options if o.dell_option] == ["platinum-500"]
    reference = OPTION["reference-600"]
    assert not reference.dell_option and "Not a Dell option" in reference.note


def test_steady_figures_agree_with_the_trace():
    """The supply page and the budget trace state the same wall watts and
    heat for the same step."""
    for load_id, phase in (("both-limits", "both-limits"), ("gaming", "game-load")):
        state = next(s for s in simulate() if s.phase == phase)
        r = row("platinum-500", load_id)
        assert (r.wall_w, r.heat_w) == (state.wall_watts, state.supply_heat_watts)
        assert r.load_percent == state.load_percent
        assert r.efficiency_percent == state.efficiency_percent


def test_pinned_figures():
    a = row("platinum-500", "both-limits")
    assert (a.load_percent, a.wall_w, a.heat_w, a.hold_up_ms, a.catalog_hold_up_ms) == (
        84.4, 469.2, 47.2, 20.1, 27.3)
    g = row("platinum-500", "gaming")
    assert (g.load_percent, g.wall_w, g.heat_w, g.hold_up_ms, g.catalog_hold_up_ms) == (
        64.0, 351.0, 31.0, 26.6, 36.0)
    assert [f.min_opp_percent for f in a.frontier] == [160.0, 159.4, 147.7, 127.7, 119.7]
    assert [f.min_opp_percent for f in a.lower_frontier] == [135.0, 134.7, 128.3, 117.3, 109.9]
    assert (a.best_trips_per_hour, a.worst_trips_per_hour) == (
        pytest.approx(0.0533, rel=0.01), pytest.approx(0.450, rel=0.01))
    assert g.worst_trips_per_hour == pytest.approx(5.65e-4, rel=0.01)
    assert [o.bulk_uf for o in RESPONSE.options] == [288, 346]


def test_the_catalog_items_table_is_reproduced():
    """DCI-333's table for this build, spike estimates as drawn (no ceiling):
    320 W at 125 / 140 / 150 % and 5 ms: 1.8e-4, 1.0e-6, 3.3e-8 trips an hour;
    422 W: 0.15, 1.1e-3, 3.7e-5; 422 W at 125 % with 1 / 2 / 10 / 20 ms:
    9.6, 2.1, 0.013, 7.5e-4; minimum trip point about 147 %; hold-up 36 and
    27 ms on a 390 µF capacitor; heat 31 and 47 W."""
    m = by_load(OPTION["platinum-500"].margin_maps, "both-limits")
    col = {p: i for i, p in enumerate(m.opp_percents)}
    line = {ms: r for ms, r in zip(m.filter_ms, m.rows)}
    assert line[5.0][col[125]].trips_per_hour == pytest.approx(0.15, rel=0.02)
    assert line[5.0][col[140]].trips_per_hour == pytest.approx(1.1e-3, rel=0.02)
    assert line[5.0][col[150]].trips_per_hour == pytest.approx(3.7e-5, rel=0.02)
    for ms, want in ((1.0, 9.6), (2.0, 2.1), (10.0, 0.013), (20.0, 7.5e-4)):
        assert line[ms][col[125]].trips_per_hour == pytest.approx(want, rel=0.02), ms
    g = by_load(OPTION["platinum-500"].margin_maps, "gaming")
    gl = dict(zip(g.filter_ms, g.rows))[5.0]
    assert gl[col[125]].trips_per_hour == pytest.approx(1.8e-4, rel=0.02)
    assert gl[col[140]].trips_per_hour == pytest.approx(1.0e-6, rel=0.05)
    assert gl[col[150]].trips_per_hour == pytest.approx(3.3e-8, rel=0.02)
    a = row("platinum-500", "both-limits")
    assert a.opp_percent_for_target == 147.1
    assert (round(a.catalog_hold_up_ms), round(row("platinum-500", "gaming").catalog_hold_up_ms)) == (27, 36)
    assert (round(a.heat_w), round(row("platinum-500", "gaming").heat_w)) == (47, 31)


def test_a_card_inside_the_pci_sig_ceiling_cannot_trip_a_compliant_supply():
    """The lesson: clipped at the ceiling, a 180 W card's single spike trips
    no supply that passes either column of Intel's table, at either load."""
    for option in OPTION:
        for load in ("both-limits", "gaming"):
            r = row(option, load)
            assert r.worst_within_limit_trips_per_hour == 0.0
            for f in r.frontier + r.lower_frontier:
                assert f.within_limit_trips_per_hour == 0.0
            for line in by_load(OPTION[option].margin_maps, load).rows:
                for cell in line:
                    if cell.passes_lower_test:
                        assert cell.within_limit_trips_per_hour == 0.0
            env = by_load(OPTION[option].envelopes, load)
            assert all(t.percent > c.percent for t, c in zip(env.tolerance, env.card_limit))
    # Unclipped, the same estimates do trip the least forgiving supply.
    assert row("platinum-500", "both-limits").best_trips_per_hour > 0.0


def test_the_lesson_quotes_these_figures():
    a = row("platinum-500", "both-limits")
    g = row("platinum-500", "gaming")
    assert (round(1 / a.best_trips_per_hour), round(1 / a.worst_trips_per_hour)) == (19, 2)
    assert 1 / g.worst_trips_per_hour > 1700
    for level in (1, 2, 3):
        lesson = leveled(RESPONSE, level).lesson
        assert "19 hours" in lesson and "2 hours" in lesson
    assert "0.05 to 0.45" in leveled(RESPONSE, 4).lesson and "0.05 to 0.45" in leveled(RESPONSE, 5).lesson
    assert "1,700" in leveled(RESPONSE, 3).lesson


def test_a_larger_supply_trips_less_at_the_same_load():
    for load in ("both-limits", "gaming"):
        small, big = row("platinum-500", load), row("reference-600", load)
        assert big.worst_trips_per_hour < small.worst_trips_per_hour
        assert big.hold_up_ms > small.hold_up_ms
        assert big.load_percent < small.load_percent


def test_against_the_independent_tool(tool):
    for option in supply.OPTIONS:
        for load in supply.LOADS:
            r = row(option.id, load.id)
            wall, heat = tool.wall_and_heat(option.tier, option.rated_w, load.dc_w)
            assert (r.wall_w, r.heat_w) == (pytest.approx(wall, abs=0.06), pytest.approx(heat, abs=0.06))
            uf = tool.bulk_uf_for(option.rated_w, 17.0)
            hold = 0.5 * uf * 1e-6 * (tool.V_BULK ** 2 - tool.V_MIN ** 2) * tool.DC_EFF / load.dc_w * 1000.0
            assert r.hold_up_ms == pytest.approx(hold, abs=0.06)
            assert r.catalog_hold_up_ms == pytest.approx(tool.hold_up_ms(load.dc_w), abs=0.06)
            for points, table in ((r.frontier, psu.EXCURSION_TABLE),
                                  (r.lower_frontier, supply.LOWER_EXCURSION_TABLE)):
                for point in points:
                    tau = point.filter_ms / 1000.0
                    floor = max(tool.stepped_test_peak(e.percent, e.seconds, e.duty, tau) for e in table)
                    assert point.min_opp_percent == pytest.approx(floor * 100.0, abs=0.2)
                    for stats, got in ((tool.WORKING, point.trips_per_hour),
                                       (tool.PESSIMISTIC, point.pessimistic_trips_per_hour)):
                        want = tool.trips_per_hour(stats, option.rated_w, floor, tau, load.dc_w, 180.0)
                        assert got == pytest.approx(want, rel=0.02, abs=1e-12)
                    clipped = tool.trips_per_hour(tool.WORKING, option.rated_w, floor, tau,
                                                  load.dc_w, 180.0, clip=True)
                    assert point.within_limit_trips_per_hour == clipped == 0.0


def test_the_lower_column_is_intels_and_easier_than_the_upper():
    assert [(r.percent, r.seconds, r.duty) for r in supply.LOWER_EXCURSION_TABLE] == [
        (110.0, 0.1, 0.5), (135.0, 0.01, 0.25), (145.0, 0.001, 0.2), (150.0, 0.0001, 0.1)]
    for low, high in zip(supply.LOWER_EXCURSION_TABLE, psu.EXCURSION_TABLE):
        assert (low.seconds, low.duty) == (high.seconds, high.duty) and low.percent < high.percent
    a = row("platinum-500", "both-limits")
    for lo, hi in zip(a.lower_frontier, a.frontier):
        assert lo.min_opp_percent < hi.min_opp_percent
        assert lo.trips_per_hour > hi.trips_per_hour


def test_hold_up_meets_intels_requirement_because_the_capacitor_was_sized_to():
    for option in supply.OPTIONS:
        spec = supply.supply_spec(option)
        assert psu.hold_up_ms(spec, option.rated_w) == pytest.approx(17.0)
        for r in OPTION[option.id].loads:
            assert r.hold_up_ms >= RESPONSE.hold_up_required_ms == 17.0
            assert r.wall_w - r.dc_w == pytest.approx(r.heat_w, abs=0.11)


def test_the_margin_maps():
    for o in RESPONSE.options:
        assert [m.load_id for m in o.margin_maps] == [l.id for l in supply.LOADS]
        for m in o.margin_maps:
            assert (len(m.rows), len(m.rows[0])) == (len(supply.FILTER_MS), len(supply.OPP_RATIOS))
            for line in m.rows:
                rates = [c.trips_per_hour for c in line]
                assert rates == sorted(rates, reverse=True)
                for flag in ("passes_excursion_test", "passes_lower_test"):
                    passes = [getattr(c, flag) for c in line]
                    assert passes == sorted(passes)
                for c in line:
                    assert c.within_limit_trips_per_hour <= c.trips_per_hour
                    assert c.passes_lower_test or not c.passes_excursion_test


def test_the_envelope_charts():
    for o in RESPONSE.options:
        for env in o.envelopes:
            ms = [p.ms for p in env.tolerance]
            assert ms == sorted(ms) and len(env.spikes) == supply.SAMPLE_COUNT
            tolerance = [p.percent for p in env.tolerance]
            assert tolerance == sorted(tolerance, reverse=True)
            assert env.opp_percent == 128.3
            assert tolerance[-1] == pytest.approx(env.opp_percent, abs=0.1)
            assert [(p.ms, p.percent) for p in env.intel_rows] == [
                (100.0, 110.0), (10.0, 135.0), (1.0, 145.0), (0.1, 150.0)]
            assert env.sampled_trips == sum(1 for s in env.spikes if s.trips)
            assert env.sampled_over_card_limit == sum(1 for s in env.spikes if s.over_card_limit)


def test_the_served_answer():
    r = api.get("/api/supply")
    assert r.status_code == 200
    body = r.json()
    assert [o["id"] for o in body["options"]] == ["platinum-500", "reference-600"]
    first = body["options"][0]["loads"][0]
    assert first["lowerFrontier"][0]["tripsPerHour"] == pytest.approx(0.450, rel=0.01)
    assert first["withinLimitOppPercentForTarget"] == 115.9
    assert {a["url"] for a in body["assumptions"] if a["url"]} == {
        supply.NVIDIA_RTX_5060, supply.INTEL_EXCURSION, supply.INTEL_CARD_LIMITS,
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
