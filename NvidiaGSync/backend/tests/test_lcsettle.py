"""DCI-313, second pass: the per-frame settle time. The answers are data
written by ``scripts/gen_lc_settle.py``; a sample is recomputed here from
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

from app import lc_settle_tables, lcsettle
from app.blur import BLUR_SPEED_PX_S
from app.engine import ALL_FRAMES, SCAN_TICKS, TICKS_PER_MS, simulate
from app.lc_settle_tables import SETTLE
from app.main import app
from app.overdrive import scan_gaps

ROOT = Path(__file__).resolve().parents[3]
_spec = importlib.util.spec_from_file_location(
    "lc_response_tables", ROOT / "tools" / "lc_response_tables.py")
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

PAIRS = {"0-63": (0, 63), "63-127": (63, 127), "0-255": (0, 255), "255-0": (255, 0)}
# Every 25th stored row of each transition: a spread of policies and holds.
SAMPLE = [(key, e, h) for key in PAIRS for (e, h) in list(SETTLE[key]["rows"])[::25]]

client = TestClient(app)


@pytest.fixture(scope="module")
def panel():
    return lc.Panel(lc.BASELINE, (0, 63, 127, 191, 255))


@pytest.fixture(scope="module")
def study():
    return tool.Study()


def test_every_hold_of_every_trace_is_stored():
    for frames in lcsettle_traces():
        for before, after in scan_gaps(frames):
            if after is None:
                continue
            for e in (None, SCAN_TICKS, before):
                for key in PAIRS:
                    assert (e, after) in SETTLE[key]["rows"]


def lcsettle_traces():
    from app.scenarios import ALL_FRAMES as FLOOR, BLUR_CLIFF_FRAMES
    return [ALL_FRAMES, FLOOR, [d for _, b in BLUR_CLIFF_FRAMES for d in b]]


@pytest.mark.parametrize("key,e,h", SAMPLE)
def test_stored_rows_are_what_twinkit_computes(panel, key, e, h):
    a, b = PAIRS[key]
    row = SETTLE[key]["rows"][(e, h)]
    volts = panel.volts[b] if e is None else panel.overdrive_voltage(a, b, e / TICKS_PER_MS / 1000)[0]
    assert row["volts"] == pytest.approx(volts, abs=1e-3)
    got = lc.settle(panel, a, b, volts, h / TICKS_PER_MS / 1000)
    assert row["settle_ms"] == pytest.approx(got.settle_ms, abs=0.01)
    assert row["overshoot"] == pytest.approx(got.overshoot_of_white, abs=0.01)
    assert row["in_hold"] == got.settled_in_hold


@pytest.mark.parametrize("key,e,h", SAMPLE[::2])
def test_stored_rows_agree_with_the_independent_working(study, key, e, h):
    """Sine series and RK4 with a backward scan, against finite differences
    with an early stop: settle within 2 % (or 0.5 ms) where the pixel does
    not overshoot and 6 % where it does, overshoot within one point of white.
    A small overshoot onto a dark grey recovers slowly, so a 0.2-point
    difference in the peak moves the settle time by a few percent (worst seen
    over every third stored row: 3.0 %, and 5.4 % at 0 to 63, 6 V, 3.6 ms)."""
    a, b = PAIRS[key]
    row = SETTLE[key]["rows"][(e, h)]
    ms, past = tool.settle_ms(study, a, b, row["volts"], h / TICKS_PER_MS / 1000)
    rel = 0.06 if row["overshoot"] > 0 else 0.02
    assert ms == pytest.approx(row["settle_ms"], rel=rel, abs=0.5)
    assert past == pytest.approx(row["overshoot"], abs=1.0)


def test_physics_of_the_rows():
    for key, (a, b) in PAIRS.items():
        rows = SETTLE[key]["rows"]
        off = {h: r for (e, h), r in rows.items() if e is None}
        # With no overdrive the drive never changes, so the hold cannot matter.
        assert max(r["settle_ms"] for r in off.values()) - min(
            r["settle_ms"] for r in off.values()) <= 0.02   # step splitting only
        assert all(r["overshoot"] == 0.0 for r in off.values())
        for (e, h), r in rows.items():
            if e == h and r["reachable"] and b > a:
                # Driven for exactly the hold it gets: on target at the next scan.
                assert r["at_next_scan"] == pytest.approx(SETTLE[key]["target_of_white"], abs=0.5)
    # A fall into black cannot be overdriven: every policy is the same.
    falls = [r["settle_ms"] for r in SETTLE["255-0"]["rows"].values()]
    assert max(falls) - min(falls) <= 0.02
    # The dark rise is the slow one unaided, the fall the quick one.
    unaided = {k: next(r["settle_ms"] for (e, _), r in SETTLE[k]["rows"].items() if e is None)
               for k in PAIRS}
    assert unaided["0-63"] > unaided["63-127"] > unaided["255-0"] > unaided["0-255"]


def test_the_endpoint_adds_settle_to_persistence_and_leaves_the_trace_alone():
    before = hashlib.sha256(
        json.dumps(client.get("/api/frames").json(), sort_keys=True).encode()).hexdigest()
    body = client.get("/api/lcsettle").json()
    assert body["transition"] == "0-63" and body["transitions"] == list(PAIRS)
    assert [p["policy"] for p in body["policies"]] == ["off", "fixed", "variable"]
    records = [f for s in simulate() for f in s.frames]
    for run in body["policies"]:
        assert len(run["frames"]) == len(ALL_FRAMES) - 1
        for f in run["frames"]:
            rec = records[f["index"]]
            assert f["blurPx"] == pytest.approx(rec.blur_px, abs=0.01)
            assert f["blurWithSettlePx"] == pytest.approx(
                BLUR_SPEED_PX_S * (f["persistenceMs"] + f["pixelSettleMs"]) / 1000, abs=0.01)
            assert f["blurWithSettlePx"] >= f["blurPx"]
    off, fixed, variable = body["policies"]
    assert off["framesSettledInHold"] == 0
    assert variable["framesSettledInHold"] > fixed["framesSettledInHold"] >= 0
    assert fixed["worstOvershootOfWhite"] > 90
    after = hashlib.sha256(
        json.dumps(client.get("/api/frames").json(), sort_keys=True).encode()).hexdigest()
    assert before == after


def test_scenarios_policy_filter_and_unknowns():
    for sc in ("frames", "below-the-floor", "blur-cliff"):
        body = client.get(f"/api/lcsettle?scenario={sc}&step=63-127&policy=variable").json()
        assert body["scenario"] == sc and len(body["policies"]) == 1
    assert client.get("/api/lcsettle?scenario=nope").status_code == 404
    assert client.get("/api/lcsettle?step=0-1").status_code == 422


def test_copy_is_leveled_and_the_modules_are_pure():
    assert_engine_is_pure(lcsettle, also_ban=("random",))
    assert_engine_is_pure(lc_settle_tables, also_ban=("random",))
    notes = [client.get(f"/api/lcsettle?level={n}").json()["note"] for n in range(1, 6)]
    assert len(set(notes)) == 5 and len(notes[0]) > len(notes[4])
    f = lcsettle.FIGURES
    assert f"{f['dark_settle']:.0f} ms" in notes[2]
    limits = client.get("/api/lcsettle").json()["limits"]
    assert "unfitted" in limits and "over-counts" in limits
