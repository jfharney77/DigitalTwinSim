"""The to-scale busbar cross-section (DCI-041).

Two halves. The backend block (``app/crosssection.py``) must be the engine's
own busbar loss, tied to the ledger's busbar row on every step. The drawing's
geometry is computed in the frontend by one pure helper
(``frontend/src/crossSection.ts``); it is run here under node on the trace the
API serves, so the side lengths, the ratio and the glow are tested against the
real numbers and not against a copy of them.
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.anatomy import BUS_VOLTS, CF_BUS_VOLTS
import app.crosssection as crosssection_module
from app.crosssection import caption, cross_section, current_ratio
from app.engine import (
    CURRENT_DENSITY_A_PER_MM2,
    IDLE_BUSBAR_WATTS,
    RATED_BUSBAR_WATTS,
    STAGES_54,
    STAGES_800,
    ledger,
    scenario_ledger,
    simulate,
    simulate_scenario,
)
from app.leveling import variant_for
from app.main import app as api
from app.models import Scenario
from app.scenarios import SCENARIO_ID, simulate_rectifier_trips
from twinkit.testing import assert_engine_is_pure

client = TestClient(api)
HELPER = Path(__file__).resolve().parents[2] / "frontend/src/crossSection.ts"


def _busbar_row(rows):
    return next(r for r in rows if r.kind == "conductor" and r.efficiency_permille is None)


# --- the backend block --------------------------------------------------------


def test_the_module_is_pure():
    assert_engine_is_pure(crosssection_module)


def test_each_steps_loss_is_the_ledgers_busbar_row():
    """The drawing's loss is the ledger's rack-busbar row at that step's
    busbar power, for both designs, on the default and the failure trace."""
    for trace in (simulate(), simulate_rectifier_trips()):
        block = cross_section(trace, BUS_VOLTS)
        assert len(block.loss_watts) == len(block.cf_loss_watts) == len(trace)
        for i, s in enumerate(trace):
            want = _busbar_row(ledger(s.busbar_watts, STAGES_800, BUS_VOLTS)).loss_watts
            cf = _busbar_row(ledger(s.busbar_watts, STAGES_54, CF_BUS_VOLTS)).loss_watts
            assert block.loss_watts[i] == want, i
            assert block.cf_loss_watts[i] == cf, i


def test_a_lab_runs_loss_is_its_own_ledgers_busbar_row():
    for volts in (48, 54, 400, 800):
        sc = Scenario(bus_volts=volts, busbar_watts=640_000)
        trace = simulate_scenario(sc)
        block = cross_section(trace, volts)
        assert block.volts == volts
        for i, s in enumerate(trace):
            want = _busbar_row(scenario_ledger(sc, s.busbar_watts)).loss_watts
            assert block.loss_watts[i] == want, (volts, i)


def test_the_rated_losses_are_the_ones_the_readme_quotes():
    trace = simulate()
    block = cross_section(trace, BUS_VOLTS)
    rated = next(i for i, s in enumerate(trace) if s.busbar_watts == RATED_BUSBAR_WATTS)
    assert (block.loss_watts[rated], block.cf_loss_watts[rated]) == (258, 3822)
    assert block.reference_loss_watts == 3822


def test_loss_follows_the_square_of_the_current_by_hand():
    """Independent arithmetic: R = rho * 2L / A with A = I_rated / J, so
    P = I^2 * rho * 2L * J / I_rated. At the megawatt and 800 V:
    1250 * 1.72e-8 * 4 * 3e6 = 258 W."""
    rho, length, j = 1.72e-8, 2.0, CURRENT_DENSITY_A_PER_MM2 * 1e6
    for volts in (BUS_VOLTS, CF_BUS_VOLTS):
        i_rated = RATED_BUSBAR_WATTS / volts
        for watts in (IDLE_BUSBAR_WATTS, RATED_BUSBAR_WATTS):
            amps = watts / volts
            by_hand = amps * amps * rho * 2 * length * j / i_rated
            got = cross_section([type("S", (), {"busbar_watts": watts})()], volts)
            assert abs(got.loss_watts[0] - by_hand) <= 0.5


def test_the_ratio_is_computed_from_the_voltages():
    assert math.isclose(current_ratio(BUS_VOLTS), BUS_VOLTS / CF_BUS_VOLTS)
    assert current_ratio(CF_BUS_VOLTS) == 1.0
    assert cross_section(simulate(), BUS_VOLTS).current_ratio == round(800 / 54, 3)


def test_the_caption_carries_the_computed_ratio_and_says_illustrative():
    text = caption(BUS_VOLTS)
    for level in (1, 3, 5):
        shown = variant_for(text, level)
        assert "14.8" in shown, level
        assert "illustrat" in shown, level
        assert "—" not in shown
    assert len(variant_for(text, 1)) > len(text) > len(variant_for(text, 5))
    same = caption(CF_BUS_VOLTS)
    assert "14.8" not in same and "same" in same


# --- the API ------------------------------------------------------------------


def test_every_trace_response_carries_the_block():
    default = client.get("/api/powerpath").json()
    failure = client.get(f"/api/powerpath?scenario={SCENARIO_ID}").json()
    run = client.post("/api/powerpath", json={"busVolts": 54}).json()
    for body in (default, failure, run):
        block = body["crossSection"]
        assert len(block["lossWatts"]) == len(body["trace"])
        assert block["currentDensityAPerMm2"] == CURRENT_DENSITY_A_PER_MM2
    assert run["crossSection"]["volts"] == 54
    assert run["crossSection"]["lossWatts"] == run["crossSection"]["cfLossWatts"]


def test_the_caption_is_leveled_by_the_endpoint():
    texts = {
        level: client.get(f"/api/powerpath?level={level}").json()["crossSection"]["caption"]
        for level in (1, 3, 5)
    }
    assert len(set(texts.values())) == 3
    assert len(texts[1]) > len(texts[3]) > len(texts[5])


# --- the frontend helper, run on the served trace ------------------------------

_SCRIPT = """
import { crossSections, describeCrossSections, GLOW_FLOOR } from %s;
const body = JSON.parse(await new Promise((res) => {
  let s = ""; process.stdin.on("data", (d) => (s += d)); process.stdin.on("end", () => res(s));
}));
const out = body.trace.map((state, i) => {
  const x = crossSections(state, body.crossSection, i, 30);
  return { ...x, name: describeCrossSections(x) };
});
console.log(JSON.stringify({ steps: out, floor: GLOW_FLOOR }));
"""


def _helper(body: dict) -> dict:
    node = shutil.which("node")
    if node is None:
        if os.environ.get("CI"):
            raise AssertionError("node is required to run crossSection.ts")
        pytest.skip("node is required to run crossSection.ts")
    done = subprocess.run(
        [node, "--experimental-strip-types", "--no-warnings", "--input-type=module",
         "-e", _SCRIPT % json.dumps(HELPER.as_uri())],
        input=json.dumps(body), capture_output=True, text=True, timeout=60,
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_the_squares_are_to_scale_on_every_step():
    body = client.get("/api/powerpath").json()
    result = _helper(body)
    for state, x in zip(body["trace"], result["steps"]):
        want = math.sqrt(state["cfConductorMm2"] / state["conductorMm2"])
        assert round(x["sideRatio"], 3) == round(want, 3) == 3.849
        assert round(x["bar"]["sideMm"], 1) == 20.4
        assert round(x["cf"]["sideMm"], 1) == 78.6
        # One scale for both squares and the scale bar.
        assert math.isclose(x["cf"]["side"], 30.0)
        assert math.isclose(x["bar"]["side"] / x["cf"]["side"], 1 / x["sideRatio"])
        assert math.isclose(x["scaleBar"], x["scaleBarMm"] * x["unitsPerMm"])
        # Area ratio is the current ratio, 800/54.
        assert round(x["sideRatio"] ** 2, 1) == 14.8


def test_the_rated_step_reads_the_engines_numbers():
    body = client.get("/api/powerpath").json()
    x = _helper(body)["steps"][7]
    assert body["trace"][7]["phase"] == "load"
    # The trace rounds amps to one decimal (18,518.5); the page rounds half up.
    assert (x["bar"]["amps"], x["cf"]["amps"]) == (1250.0, 18518.5)
    assert (round(x["bar"]["mm2"]), round(x["cf"]["mm2"])) == (417, 6173)
    assert (round(x["bar"]["copperKg"]), round(x["cf"]["copperKg"])) == (15, 221)
    assert (x["bar"]["lossWatts"], x["cf"]["lossWatts"]) == (258, 3822)
    for text in ("1,250 A", "18,519 A", "417 mm²", "6,173 mm²", "15 kg", "221 kg",
                 "258 W", "3,822 W", "20.4 mm", "78.6 mm"):
        assert text in x["name"], text


def test_the_glow_falls_with_the_square_of_the_current():
    body = client.get("/api/powerpath").json()
    steps = _helper(body)
    floor = steps["floor"]
    idle, rated = steps["steps"][6], steps["steps"][7]
    ratio = body["trace"][6]["busbarAmps"] / body["trace"][7]["busbarAmps"]
    assert math.isclose(ratio, IDLE_BUSBAR_WATTS / RATED_BUSBAR_WATTS)
    for key in ("bar", "cf"):
        # Loss is rounded to whole watts, so allow one watt on the reference.
        assert abs(idle[key]["intensity"] / rated[key]["intensity"] - ratio**2) < 0.003, key
    # The 54 V square is fully lit at the megawatt and its drawn glow is the
    # unclamped intensity at both steps, so the drawn ratio is the square too.
    assert rated["cf"]["glow"] == 1.0
    assert idle["cf"]["glow"] == idle["cf"]["intensity"] > floor
    # The 800 V bar's loss is under the floor at both steps: drawn at the floor.
    assert rated["bar"]["intensity"] < floor and rated["bar"]["glow"] == floor
    # Nothing flows before the load: every glow sits at the floor.
    for x in steps["steps"][:6]:
        assert x["bar"]["glow"] == x["cf"]["glow"] == floor


def test_a_lab_run_at_54_volts_draws_two_equal_squares():
    body = client.post("/api/powerpath", json={"busVolts": 54}).json()
    for x in _helper(body)["steps"]:
        assert math.isclose(x["sideRatio"], 1.0)
        assert x["bar"]["lossWatts"] == x["cf"]["lossWatts"]
