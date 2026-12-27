"""``tools/qxp_ring_tables.py`` against the backend (DCI-238). The tool walks
fields, states and time steps; the backend uses closed forms. They share no
code, so agreement is a check on both."""

from __future__ import annotations

import ast
import importlib.util
from pathlib import Path

import pytest

from app.lock import hold, lag_kelvin
from app.package_thermal import AIR, LIQUID, band, ramp
from app.ring import bias_offset, flip_kelvin, reach_kelvin, tolerance_kelvin
from app.ringlock import RING_LOCK, RINGS
from app.thermal import simulate_thermal

TOOL = Path(__file__).resolve().parents[3] / "tools" / "qxp_ring_tables.py"


@pytest.fixture(scope="module")
def tool():
    spec = importlib.util.spec_from_file_location("qxp_ring_tables", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def tables(tool):
    return tool.tables()


def test_the_tool_shares_no_code():
    names = set()
    for node in ast.walk(ast.parse(TOOL.read_text())):
        if isinstance(node, ast.Import):
            names |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            names.add(node.module)
    assert names == {"__future__", "json", "math", "sys"}


def test_rings_agree(tables):
    for rid, _, r, _ in RINGS:
        t = tables["rings"][rid]
        assert t["bias"] == pytest.approx(bias_offset(r), abs=0.02), rid
        assert t["flip"] == pytest.approx(flip_kelvin(r), abs=1e-3), rid
        assert t["flip_unheated"] == pytest.approx(
            flip_kelvin(r.with_(bus_mw=0)), abs=1e-3), rid
        assert t["reach"] == pytest.approx(reach_kelvin(r)), rid
        for key, db, cooling in (
            ("cooling_half_db", 0.5, True), ("warming_half_db", 0.5, False),
            ("cooling_one_db", 1.0, True),
        ):
            assert t[key] == pytest.approx(
                tolerance_kelvin(r, db, cooling), abs=2e-3), (rid, key)
    assert tables["spec_heater_watts"] == pytest.approx(5.53, abs=0.005)


def test_packages_agree(tables):
    for name, p in (("liquid", LIQUID), ("air", AIR)):
        assert tables["packages"][name]["band"] == pytest.approx(band(p), abs=1e-3)
        assert tables["packages"][name]["ramp"] == pytest.approx(ramp(p), rel=1e-3)


def test_lane_counts_agree(tables):
    for row in RING_LOCK.power_rows:
        assert tables["air_lanes_by_light"][str(row.bus_mw)] == [
            row.air_out_of_range, row.air_faded, row.air_flipped]
    hot = next(s for s in simulate_thermal() if s.phase == "hotsoak")
    assert tables["air_hot_worst_db"] == pytest.approx(
        hot.thermal.air.worst_penalty_db, abs=1e-3)


def test_the_lock_in_time_stays_inside_the_steady_lag(tool):
    """r / (2 pi f) is the lag of a ramp that goes on for ever. This one
    decays, so the integrated worst error is under it, and close."""
    worst, mw, gap = tool.lock_run(tool.LATERAL, tool.LIQUID, 100, 20, -1)
    assert 0.9 * lag_kelvin(ramp(LIQUID)) < worst < lag_kelvin(ramp(LIQUID))
    settled = hold(RINGS[0][2], 0, -(band(LIQUID) - 2))
    assert mw == pytest.approx(settled.heater_mw, abs=0.01)
    assert gap == pytest.approx(bias_offset(RINGS[0][2]), abs=0.05)


def test_the_lock_in_time_saturates_where_the_closed_form_does(tool):
    """Air, starting from the top of its band: the heater runs to full power
    and the ring ends unlocked where the closed form puts it."""
    r = RINGS[0][2]
    swing = band(AIR) - 10
    _, mw, gap = tool.lock_run(
        tool.LATERAL, tool.AIR, 20, 600, -1, start=-5, dt=1e-3, heat_tau=1e-2)
    end = hold(r, 0, -5 - swing)
    assert mw == pytest.approx(r.heater_max) == end.heater_mw
    from app.ring import offset_after
    assert gap == pytest.approx(offset_after(r, end.unlocked_kelvin), abs=0.5)
