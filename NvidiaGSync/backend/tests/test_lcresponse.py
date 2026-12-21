"""DCI-313: the director-model strip. The tables are data written by
``scripts/gen_lc_tables.py``; a sample is recomputed here from
``twinkit.lcresponse`` and from the independent ``tools/lc_response_tables.py``
so the stored figures cannot drift from either."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from twinkit import lcresponse as lc
from twinkit.testing import assert_engine_is_pure

from app import lc_tables, lcresponse
from app.engine import MAX_REFRESH_HZ, MIN_REFRESH_HZ, simulate
from app.lc_tables import TABLES
from app.main import app

ROOT = Path(__file__).resolve().parents[3]
_spec = importlib.util.spec_from_file_location(
    "lc_response_tables", ROOT / "tools" / "lc_response_tables.py")
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

SHORT, LONG = 1 / lc_tables.SHORT_HZ, 1 / lc_tables.LONG_HZ


@pytest.fixture(scope="module")
def panel():
    return lc.Panel(lc.BASELINE, tuple(TABLES["levels"]))


def _row(table, a, b):
    return next(r for r in TABLES[table] if (r["a"], r["b"]) == (a, b))


def test_the_stored_tables_are_what_twinkit_computes(panel):
    assert TABLES["threshold_v"] == round(lc.threshold_v(lc.BASELINE), 3)
    assert TABLES["tau0_ms"] == round(lc.tau0_s(lc.BASELINE) * 1e3, 3)
    assert TABLES["volts"] == {g: round(v, 3) for g, v in panel.volts.items()}
    for a, b in ((0, 63), (0, 255), (255, 0), (127, 63)):
        assert _row("plain", a, b)["ms"] == round(panel.plain(a, b).t10_90_ms, 2)
    for a, b in ((0, 63), (255, 191)):
        volts, _ = panel.overdrive_voltage(a, b, SHORT)
        assert _row("overdrive_short", a, b)["volts"] == round(volts, 3)
        held = _row("held", a, b)
        assert held["reached"] == round(panel.end_of_frame(a, volts, LONG) / panel.white * 100, 1)
        assert held["volts_long"] == round(panel.overdrive_voltage(a, b, LONG)[0], 2)
    study = lc.vrr_study(panel, 63, 127, SHORT, LONG)
    stored = _row("vrr", 63, 127)
    assert stored["one_table_miss"] == round(study.one_table_miss, 2)
    assert stored["interpolated3_miss"] == round(study.interpolated3_miss, 2)
    volts, _ = panel.overdrive_voltage(0, 63, 1 / lc_tables.CEILING_HZ)
    left = panel.overdriven(0, 63, volts, 1 / lc_tables.CEILING_HZ).residual_percent
    assert _row("ceiling", 0, 63)["residual_percent"] == round(left, 1)


def test_the_stored_tables_agree_with_the_independent_working():
    study = tool.Study()
    for g in TABLES["levels"]:
        assert TABLES["volts"][g] == pytest.approx(study.volts[g], abs=0.035)
    for a, b in ((0, 255), (255, 0)):
        assert _row("plain", a, b)["ms"] == pytest.approx(study.plain_ms(a, b), rel=0.015)
    reached, v_short, v_long = study.held(0, 63, SHORT, LONG)
    held = _row("held", 0, 63)
    assert held["reached"] == pytest.approx(reached, abs=0.3)
    assert held["volts_short"] == pytest.approx(v_short, abs=0.015)
    assert held["volts_long"] == pytest.approx(v_long, abs=0.015)
    assert _row("overdrive_short", 255, 0)["residual_percent"] == pytest.approx(
        study.residual(255, 0, SHORT), abs=0.2)


def test_the_three_findings():
    # 1. Dark rises are slow: 118 ms where the spec's unconverged grey
    #    voltage gave 100.7 ms; black to white is fifty times faster.
    assert _row("plain", 0, 63)["ms"] == pytest.approx(118.2, abs=0.2)
    assert _row("plain", 0, 63)["ms"] != pytest.approx(100.7, rel=0.1)
    assert _row("plain", 0, 255)["ms"] == pytest.approx(2.07, rel=0.02)
    # 2. One frame of overdrive lands every rise and no fall into black.
    for r in TABLES["overdrive_short"]:
        if r["b"] > r["a"]:
            assert r["lands"], r
        if r["b"] == 0:
            assert not r["lands"] and r["volts"] == 0.0
    assert _row("overdrive_short", 255, 0)["residual_percent"] == pytest.approx(26.2, abs=0.2)
    assert _row("overdrive_short", 255, 63)["residual_percent"] == pytest.approx(22.7, abs=0.2)
    # 3. The 120 Hz table held for a 48 Hz frame.
    held = _row("held", 0, 63)
    assert held["target"] == 4.6 and held["reached"] == pytest.approx(94.6, abs=0.2)
    assert (held["volts_short"], held["volts_long"]) == (4.07, 2.89)


def test_variable_refresh_study_and_the_twins_ceiling():
    for r in TABLES["vrr"]:
        assert (r["short_table_miss"] > r["one_table_miss"] > r["two_table_miss"]
                > r["interpolated_miss"] > r["interpolated3_miss"])
    assert max(r["one_table_miss"] for r in TABLES["vrr"]) == pytest.approx(43.3, abs=0.2)
    assert max(r["interpolated3_miss"] for r in TABLES["vrr"]) == pytest.approx(2.1, abs=0.1)
    # The twin's own range: the long frame is its floor, the ceiling its own.
    assert lc_tables.LONG_HZ == MIN_REFRESH_HZ and lc_tables.CEILING_HZ == MAX_REFRESH_HZ
    from_black = [r for r in TABLES["ceiling"] if r["a"] == 0]
    assert len(from_black) == 4 and not any(r["lands"] for r in from_black)
    assert all(r["volts"] == lc.BASELINE.v_max for r in from_black)


def test_each_refinement_moves_the_figures_the_way_its_physics_says():
    rows = {r["key"]: r for r in TABLES["refinements"]}
    base = rows["one-constant"]
    # A stiffer bend constant raises the threshold and speeds the fall.
    assert rows["two-constants"]["threshold_v"] > base["threshold_v"]
    assert rows["two-constants"]["fall_255_0_ms"] < base["fall_255_0_ms"]
    # The field is strongest where the director is least tilted, so the
    # threshold stays and the grey voltages rise.
    assert rows["field"]["threshold_v"] == base["threshold_v"]
    assert rows["field"]["volts_63"] > base["volts_63"]
    # Holding charge changes no steady state and softens the overshoot.
    assert rows["charge"]["volts_63"] == base["volts_63"]
    assert rows["charge"]["reached_0_63"] < base["reached_0_63"]
    assert rows["charge"]["fall_255_0_ms"] == base["fall_255_0_ms"]
    # The finding survives all three: a 4.6% grey still flashes past 60%.
    assert rows["all"]["reached_0_63"] > 60


def test_the_endpoint_serves_the_tables_and_leaves_the_trace_alone():
    client = TestClient(app)
    before = hashlib.sha256(
        json.dumps(client.get("/api/frames").json(), sort_keys=True).encode()).hexdigest()
    body = client.get("/api/lcresponse").json()
    assert body["levels"] == [0, 63, 127, 191, 255]
    assert len(body["plain"]) == 20 and len(body["overdriven"]) == 20
    assert len(body["held"]) == 6 and len(body["vrr"]) == 6 and len(body["refinements"]) == 5
    assert body["curveShort"][-1][0] == pytest.approx(1000 / 48, abs=0.01)
    assert body["curveShort"][-1][1] == body["held"][0]["reached"] or \
        body["curveShort"][-1][1] == pytest.approx(body["held"][0]["reached"], abs=0.06)
    assert {s["url"] for s in body["sources"]} == {s.url for s in lcresponse.SOURCES}
    after = hashlib.sha256(
        json.dumps(client.get("/api/frames").json(), sort_keys=True).encode()).hexdigest()
    assert before == after and simulate() == simulate()


def test_the_copy_is_labelled_at_every_level_and_the_modules_are_pure():
    assert_engine_is_pure(lcresponse, also_ban=("random",))
    assert_engine_is_pure(lc_tables, also_ban=("random",))
    client = TestClient(app)
    notes = []
    for level in range(1, 6):
        body = client.get(f"/api/lcresponse?level={level}").json()
        notes.append(body["note"])
        assert "estimate" in body["note"].lower() or "estimate" in body["limits"].lower()
        assert "118 ms" in body["note"] and "100.7" not in body["note"]
    assert len(set(notes)) == 5 and len(notes[0]) > len(notes[4])
    standard = client.get("/api/lcresponse").json()
    assert "not this twin's panel or any monitor" in standard["note"]
    assert "not fitted" in standard["limits"]
