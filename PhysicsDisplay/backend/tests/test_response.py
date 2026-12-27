"""DCI-313: the va-34c response matrix. The tables are data written by
``scripts/gen_response_tables.py``; a sample is recomputed here from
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

from app import response, response_tables
from app.main import app
from app.response import MODES
from app.response_tables import AFTER_S, FRAME_HZ, TABLES

ROOT = Path(__file__).resolve().parents[3]
_spec = importlib.util.spec_from_file_location(
    "lc_response_tables", ROOT / "tools" / "lc_response_tables.py")
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

client = TestClient(app)
SAMPLE = [("normal", 0, 63), ("fast", 63, 127), ("fast", 255, 191), ("extreme", 0, 63),
          ("extreme", 255, 0), ("extreme", 191, 127)]


def _cell(mode, a, b):
    return next(c for c in TABLES["modes"][mode]["cells"] if (c["a"], c["b"]) == (a, b))


@pytest.fixture(scope="module")
def panel():
    return lc.Panel(lc.BASELINE, tuple(TABLES["levels"]))


@pytest.mark.parametrize("mode,a,b", SAMPLE)
def test_stored_cells_are_what_twinkit_computes(panel, mode, a, b):
    c = _cell(mode, a, b)
    od, _ = panel.overdrive_voltage(a, b, 1 / FRAME_HZ)
    v = lc.scaled_volts(panel, b, od, TABLES["modes"][mode]["strength"])
    assert c["volts"] == pytest.approx(v, abs=1e-3)
    got = panel.overdriven(a, b, v, 1 / FRAME_HZ, AFTER_S)
    assert c["ms"] == pytest.approx(got.t10_90_ms, abs=0.01)
    assert c["residual_percent"] == pytest.approx(got.residual_percent, abs=0.06)


@pytest.mark.parametrize("mode,a,b", SAMPLE[1:5])
def test_stored_cells_agree_with_the_independent_working(mode, a, b):
    """Sine series and RK4, its own grey and overdrive voltages: 10 to 90 %
    within 3 % (or 0.1 ms)."""
    study = tool.Study()
    ms, over = tool.mode_cell(study, a, b, TABLES["modes"][mode]["strength"], 1 / FRAME_HZ)
    assert ms == pytest.approx(_cell(mode, a, b)["ms"], rel=0.03, abs=0.1)
    assert over == pytest.approx(_cell(mode, a, b)["overshoot_percent"], abs=1.0)


def test_strength_zero_is_the_plain_matrix(panel):
    for a, b in ((0, 63), (255, 0), (127, 191)):
        assert _cell("normal", a, b)["ms"] == pytest.approx(panel.plain(a, b).t10_90_ms, abs=0.01)


def test_the_physics_of_the_three_settings():
    normal, fast, extreme = MODES
    assert normal.strength < fast.strength < extreme.strength
    # More push, faster in the middle of the matrix.
    assert normal.median_ms > fast.median_ms > extreme.median_ms
    # Falls into black cannot be pushed: identical in every setting.
    for a in (63, 127, 191, 255):
        assert len({_cell(m, a, 0)["ms"] for m in ("normal", "fast", "extreme")}) == 1
        assert _cell("extreme", a, 0)["residual_percent"] > 0
    # Half the push does nothing for a rise from black to a dark grey.
    assert _cell("fast", 0, 63)["ms"] == pytest.approx(_cell("normal", 0, 63)["ms"], rel=0.01)
    # The full push lands every rise inside the frame and never overshoots.
    for c in extreme.cells:
        assert c.overshoot_percent == 0.0
        if c.end > c.start:
            assert abs(c.residual_percent) < 0.5
    # Dell's figures run the same way as the strengths.
    assert normal.dell_ms > fast.dell_ms > extreme.dell_ms


def test_the_route_is_leveled_and_leaves_the_simulation_alone():
    before = hashlib.sha256(json.dumps(client.get("/api/simulate").json()).encode()).hexdigest()
    notes = [client.get(f"/api/response?level={n}").json()["note"] for n in range(1, 6)]
    assert len(set(notes)) == 5 and len(notes[0]) > len(notes[4])
    body = client.get("/api/response").json()
    assert body["model"] == "va-34c" and body["estimated"] is True
    assert [m["key"] for m in body["modes"]] == ["normal", "fast", "extreme"]
    assert all(len(m["cells"]) == 20 for m in body["modes"])
    assert "read 2026-12-26" in body["dellSource"]
    assert "Unfitted" in body["limits"]
    after = hashlib.sha256(json.dumps(client.get("/api/simulate").json()).encode()).hexdigest()
    assert before == after


def test_modules_are_pure():
    assert_engine_is_pure(response, also_ban=("random",))
    assert_engine_is_pure(response_tables, also_ban=("random",))


def test_the_printed_rows_match_the_cells():
    for m in MODES:
        assert len(m.rows) == 5 and all(len(r) == 5 for r in m.rows)
        for i in range(5):
            assert m.rows[i][i] == ["", ""]
        assert f"{m.landed} of 20 on target" in m.summary and m.dell_words in m.summary
    extreme = MODES[2]
    assert extreme.rows[0][1] == ["1.99 ms", ""]          # 0 -> 63 lands
    assert extreme.rows[4][0] == ["9.6 ms", "26% left"]   # 255 -> 0 cannot be pushed
