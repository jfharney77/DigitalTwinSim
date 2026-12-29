#!/usr/bin/env python3
"""Which lessons hinge on a guess: a sensitivity sweep over model constants.

Every physics app (and DellPowerEdgeR760Thermal) keeps its constants in
``backend/app/constants.py`` as ``CONSTANTS: dict[str, Constant]`` and its
engine reads them through ``value(name)`` at call time. So one run can be
re-graded with one constant moved by swapping that dict entry, with no engine
change. This script does that for every constant of every such app that also
has graded labs, four steps each, and records what changes:

* **lab outcomes**: each lab's reference solution must pass and each gaming
  attempt must fail. A flip is either of those turning over. For every
  (lab, attempt) pair the record keeps the margin: how far the tightest
  criterion sits from its threshold, relative to the threshold.
* **guided scenarios**: the story each guided scenario tells. Every guided
  scenario carries explicit headline checks written from its narration
  (``HEADLINES`` below for PhysicsCDU and PhysicsFabric, the rest in
  ``scripts/sensitivity_headlines.py``). Every guided scenario also gets a generic event
  signature (which boolean trace fields are ever true or ever false, and which
  summary counters are non-zero): if a perturbation changes it, an event the
  narration describes (a trip, capping, a drop, a status change) appeared or
  disappeared.
* **course-quoted numbers**: every ``scenarioPins`` entry in ``Learn/course.js``
  for a swept app is read again and compared with the tolerance the course
  test uses (0.5 by default).

How a constant is moved (``perturb``):

* plain: ``value × f`` for f in 0.5, 0.8, 1.25, 2.
* absolute temperatures (unit ``°C`` and value ≥ 25, i.e. targets, trips and
  limits): shifted by −5, −2, +2, +5 K instead, because 2 × 87 °C is not a
  plausible error for a trip point.
* bounded fractions (unit starting ``fraction``, a percentage of a whole, or a
  name meaning an efficiency, a power factor or a clamp, with 0 < v < 1):
  moved in logit space, odds × f, so the result stays inside (0, 1). The ones
  where plain multiplication would have left the range are listed as clipped.
* multipliers above one (unit starting ``×``, PUE, or a ``fraction`` above 1):
  the excess is scaled, ``1 + (v − 1) × f``, so a 1.05 trip ratio moves to
  1.025 or 1.1 rather than 0.525 or 2.1.
* zero: not swept (no factor moves it).

The supply's estimated light-load points (DCI-275) are swept with them. They
are not in ``CONSTANTS``: ``constants.PSU_SUPPLY.light_load`` declares them
and ``PSU_EFFICIENCY_CURVE`` holds them, so ``curve_points`` gives each one a
name (``psu_efficiency_at_0pct_load``) and moving it edits that list in place.

The middle two steps (0.8, 1.25; or ±2 K) are the "plausible error" range used
for the load-bearing classification; the outer two are the moderate range.

Usage::

    python3 scripts/sensitivity.py                 # every app, writes docs/
    python3 scripts/sensitivity.py --check         # regenerate, compare with docs/
    python3 scripts/sensitivity.py --twin PhysicsCDU --out-dir /tmp/x
    python3 scripts/sensitivity.py --fail-on-sourced   # CI: exit 1 if a sourced
                                                       # constant is load-bearing

It is a developer tool and a scheduled job, not part of the test suite. The
output is deterministic: a second run writes the same bytes.
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import hashlib
import json
import math
import os
import subprocess
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
DOCS_MD = ROOT / "docs" / "ESTIMATE_SENSITIVITY.md"
DOCS_JSON = ROOT / "docs" / "estimate_sensitivity.json"
COURSE_JS = ROOT / "Learn" / "course.js"
COURSE_PREFIX = "window.COURSE = "

FACTORS = (0.5, 0.8, 1.25, 2.0)
PLAUSIBLE = (0.8, 1.25)            # the load-bearing range
TEMP_OFFSETS = {0.5: -5.0, 0.8: -2.0, 1.25: 2.0, 2.0: 5.0}
NEAR = 0.01                        # a margin within 1 % of a threshold is a near miss
CONSTANTS_PER_SHARD = 5            # one worker process per this many constants
PERCENT_UNITS = ("%", "% rpm", "% of nominal", "% throughput lost")


# --------------------------------------------------------------------------
# The override and the perturbation rules (imported by the test)
# --------------------------------------------------------------------------

@contextlib.contextmanager
def override(constants: dict, name: str, new_value: float):
    """Swap ``constants[name]`` for a copy at ``new_value`` for the duration of
    the block and put the original object back in ``finally``, also when the
    block raises. Works on any mapping whose values have ``model_copy`` (the
    pydantic ``Constant``) or are plain numbers."""
    original = constants[name]
    if hasattr(original, "model_copy"):
        constants[name] = original.model_copy(update={"value": new_value})
    else:
        constants[name] = new_value
    try:
        yield constants[name]
    finally:
        constants[name] = original


class CurvePoint(NamedTuple):
    """One point of a supply's curve, dressed as a constant."""

    value: float
    unit: str
    estimated: bool
    index: int


def curve_points(constants_module) -> dict[str, CurvePoint]:
    """The supply-efficiency points an app estimates, by name: every
    ``PSU_SUPPLY.light_load`` point, at its place in ``PSU_EFFICIENCY_CURVE``.
    Empty for an app with no such curve."""
    supply = getattr(constants_module, "PSU_SUPPLY", None)
    curve = getattr(constants_module, "PSU_EFFICIENCY_CURVE", None)
    if supply is None or curve is None:
        return {}
    loads = [x for x, _ in curve]
    return {
        f"psu_efficiency_at_{x * 100:g}pct_load":
            CurvePoint(y, "fraction", supply.light_load_estimated, loads.index(x))
        for x, y in supply.light_load
    }


@contextlib.contextmanager
def override_point(curve: list, index: int, new_value: float):
    """``override`` for one point of a curve: the engines hold the same list
    object, so it is edited in place and put back in ``finally``."""
    original = curve[index]
    curve[index] = (original[0], new_value)
    try:
        yield curve[index]
    finally:
        curve[index] = original


def _is_bounded_fraction(name: str, unit: str, v: float) -> bool:
    if not 0 < v < 1:
        return False
    if unit.startswith("fraction"):
        return True
    return any(k in name for k in ("power_factor", "efficiency")) or name.endswith(("_eff", "_clamp"))


def _logit_scale(p: float, f: float) -> float:
    odds = p / (1 - p) * f
    return odds / (1 + odds)


def perturb(name: str, unit: str, v: float, f: float) -> tuple[float | None, str, bool]:
    """(new value, mode, clipped). ``None`` means the constant is not swept."""
    if v == 0:
        return None, "zero", False
    if unit == "°C" and v >= 25:
        return v + TEMP_OFFSETS[f], "offset-K", False
    if _is_bounded_fraction(name, unit, v):
        naive = v * f
        return _logit_scale(v, f), "logit", not 0 < naive < 1
    if unit in PERCENT_UNITS and 0 < v < 100:
        naive = v * f
        return 100 * _logit_scale(v / 100, f), "logit-%", not 0 < naive < 100
    if v > 1 and (unit.startswith("×") or unit == "PUE" or unit.startswith("fraction")):
        return 1 + (v - 1) * f, "excess", False
    return v * f, "scale", False


# --------------------------------------------------------------------------
# Explicit headlines: the claim each guided scenario's narration makes
# --------------------------------------------------------------------------

def _at(trace, t):
    return trace[min(t, len(trace) - 1)]


def _cdu(resp):
    return resp["trace"], resp.get("summary") or {}


HEADLINES = {
    "PhysicsCDU": {
        "size-the-cdu": [
            ("all six banks run uncapped",
             lambda r: _cdu(r)[1]["cappedSeconds"] == 0 and _cdu(r)[0][-1]["heatRemovedKw"] >= 239.5),
            ("the supply holds its 32 °C setpoint",
             lambda r: abs(_cdu(r)[0][-1]["secSupplyC"] - 32.0) <= 0.05),
            ("silicon stays under the 85 °C target",
             lambda r: _cdu(r)[0][-1]["chipTempC"] < 85),
        ],
        "warm-water-day": [
            ("40 °C water is absorbed: nothing shed before the branch starves",
             lambda r: _at(r["trace"], r_events(r)[1] - 1)["capPct"] == 100),
            ("the starved branch caps the load",
             lambda r: any(s["capping"] for s in r["trace"])),
            ("coordinated capping trips nothing",
             lambda r: r["summary"]["trips"] == 0),
        ],
        "warm-water-panic": [
            ("the uncoordinated cascade trips racks",
             lambda r: r["summary"]["trips"] > 0),
        ],
        "one-pump-down": [
            ("N+1: losing one pump caps nothing",
             lambda r: r["summary"]["cappedSeconds"] == 0),
        ],
        "no-spare": [
            ("with no spare pump the loop still carries the load uncapped",
             lambda r: r["summary"]["cappedSeconds"] == 0),
        ],
        "fouled-exchanger": [
            ("at the last fouling step the facility valve is wide open",
             lambda r: r["trace"][-1]["facValveSaturated"]),
            ("and the supply drifts above its setpoint",
             lambda r: r["trace"][-1]["secSupplyC"] > 32.05),
        ],
    },
    "PhysicsFabric": {
        "wire-a-floor": [
            ("the PSU loss sheds devices",
             lambda r: r["trace"][-1]["devicesPowered"] < _at(r["trace"], 179)["devicesPowered"]),
            ("before it, PoE budget, not port count, binds",
             lambda r: _at(r["trace"], 179)["devicesPowered"] <= _at(r["trace"], 179)["devicesTotal"]),
        ],
        "uplink-down": [
            ("the uplink loss is a visible outage (delivered reaches zero)",
             lambda r: any(s["deliveredGbps"] == 0 for s in r["trace"][180:])),
            ("then the survivor runs at doubled utilization",
             lambda r: abs(r["trace"][-1]["worstLinkPct"] - 2 * _at(r["trace"], 179)["worstLinkPct"]) <= 1),
        ],
        "hash-collision": [
            ("static ECMP overloads the worst link",
             lambda r: _at(r["trace"], 299)["worstLinkPct"] > 100),
            ("adaptive routing brings it under 100 %",
             lambda r: r["trace"][-1]["worstLinkPct"] < 100),
            ("and delivered recovers",
             lambda r: r["trace"][-1]["deliveredGbps"] > _at(r["trace"], 299)["deliveredGbps"]),
        ],
        "lossless-vs-drop": [
            ("16 senders make PFC fire",
             lambda r: any(s["pauseEventsS"] > 0 for s in r["trace"])),
            ("and nothing is dropped",
             lambda r: all(s["droppedPps"] == 0 for s in r["trace"])),
        ],
        "dt-incast": [
            ("with the buffer shared, the same 16 senders cause no pause",
             lambda r: all(s["pauseEventsS"] == 0 for s in r["trace"])),
            ("and nothing is dropped",
             lambda r: all(s["droppedPps"] == 0 for s in r["trace"])),
        ],
        "ib-vs-ethernet": [
            ("credit flow control drops nothing",
             lambda r: all(s["droppedPps"] == 0 for s in r["trace"])),
            ("congestion shows only as stall time",
             lambda r: any(s["stallUsPerS"] > 0 for s in r["trace"])),
        ],
        "sharp": [
            ("SHARP raises the all-reduce rate",
             lambda r: r["trace"][-1]["allreduceGbps"] > _at(r["trace"], 299)["allreduceGbps"]),
            ("while fewer bytes cross the links",
             lambda r: r["trace"][-1]["meanLinkPct"] < _at(r["trace"], 299)["meanLinkPct"]),
        ],
        "gray-failure": [
            ("the status light stays green the whole run",
             lambda r: all(s["statusAllGreen"] for s in r["trace"])),
            ("the switch reports no drops",
             lambda r: all(s["droppedPps"] == 0 for s in r["trace"])),
            ("yet the affected flows lose goodput at t=300",
             lambda r: _at(r["trace"], 300)["affectedFlowPenaltyPct"] > 0),
            ("and lose more after the margin slips at t=400",
             lambda r: _at(r["trace"], 500)["affectedFlowPenaltyPct"]
             > _at(r["trace"], 300)["affectedFlowPenaltyPct"]),
        ],
    },
}


def _load_more_headlines() -> None:
    """The other fifteen apps' headlines live in scripts/sensitivity_headlines.py."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from sensitivity_headlines import all_headlines
    for app, scenarios in all_headlines().items():
        assert app not in HEADLINES, f"{app} has headlines in two places"
        HEADLINES[app] = scenarios


_load_more_headlines()


#: Claims a guided scenario's narration makes that its own trace does not
#: show, found while writing the headlines (2026-12-05). Not encoded as
#: headlines; listed in the report so the copy or the scenario gets fixed.
DISAGREEMENTS = [
    ("PhysicsFabric", "uplink-down", "says the survivor lands \"near the queue-onset knee\"; it runs at 150 % and drops a third of the demand from t=182 to the end"),
    ("PhysicsClient", "benchmark-lie", "says the CPU opens at PL2 and the skin zone claws power back; the state is never pl2-boost and skin peaks at 43.4 °C under the 46 °C cap"),
    ("PhysicsClient", "quiet-cost", "says component temperatures rise toward their throttle lines; after quiet mode the CPU falls from about 50 to 27 °C and the GPU holds at 80 °C"),
    ("PhysicsClient", "undersized-charger", "says the validation panel warned; the charger rule reads ok (it checks the configured 330 W charger, not the 180 W swap)"),
    ("PhysicsClient", "render-on-battery", "says about 85 to 95 W system draw; the trace holds 109 W"),
    ("PhysicsCompute", "warm-water", "calls the panel's warm-water warning this scenario in rule form; this run's panel shows only the weight warning"),
    ("PhysicsFleet", "failed-in-test", "says the day-40 change runs without the gate and costs 240 outage minutes; testGate is on all run, both bad changes are caught, outage stays 0"),
    ("PhysicsFleet", "roll-out-500", "title says 500 stores; the run goes 50, 100, 200, 300 sites"),
    ("PhysicsFleet", "rolling-upgrade", "says version currency snaps back within days; it never leaves 100 %"),
    ("PhysicsFleet", "disconnected", "says HA absorbs a mid-outage fault; the fault is on day 29, the outage starts on day 30"),
    ("PhysicsDataDomain", "thirty-fulls", "says the dedupe ratio ends near 30x; the trace ends at 38.0x"),
    ("PhysicsLifecycle", "hundred-sites", "says 100 sites; sitesUp goes 100, 150, 200"),
    ("PhysicsLifecycle", "friday-patch", "says the update rolls in 2 days; updating is true on 3 days"),
    ("PhysicsME5", "second-failure", "says the index falls only when the first rebuild completes; it eases from 100 to 89 about 14 h before that, then drops to 22"),
    ("PhysicsStorage", "sync-distance", "says three runs at 0, 300 and 800 km; the scenario has no events and stays at 800 km"),
    ("PhysicsStorage", "find-the-knee", "says the delivered-vs-demanded gap opens after saturation; peak demand is 97.5 % of the ceiling, nothing saturates, no gap opens"),
    ("PhysicsStorage", "network-is-the-array", "says the fabric block saturates first; nodes and network read the same 163.8 % on every tick"),
    ("PhysicsStorage", "scale-out-rebuild", "minor: the log and lastRebuildH say 0.45 h, summary.rebuildHours says 1.0"),
    ("PhysicsRackPower", "self-test-truth", "says the self-test transfers to battery for ten seconds; onBattery stays false, only a one-tick charge dip at t=30"),
    ("PhysicsResilience", "alert-fatigue", "asks how long containment waited; it never happens in the 336 h run and timeToContainH reads 0.0"),
]


def r_events(resp):
    """Event times of the scenario a response was run from (stashed by the worker)."""
    return [e["atS"] for e in resp["_scenario"].get("events", [])]


# --------------------------------------------------------------------------
# Static checks on the app's source (no import)
# --------------------------------------------------------------------------

def _static_reads(app_dir: Path, names: set[str]) -> tuple[list[str], list[str]]:
    """(constants read at import time, constants never named outside constants.py)."""
    import_time: set[str] = set()
    mentioned: set[str] = set()
    for py in sorted(app_dir.glob("*.py")):
        if py.name == "constants.py":
            continue
        tree = ast.parse(py.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in names:
                mentioned.add(node.value)

        def visit(node, in_func):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                in_func = True
            if not in_func and isinstance(node, ast.Call) and node.args:
                a = node.args[0]
                if isinstance(a, ast.Constant) and a.value in names:
                    import_time.add(a.value)
            if not in_func and isinstance(node, ast.Subscript):
                s = node.slice
                if isinstance(s, ast.Constant) and s.value in names:
                    import_time.add(s.value)
            for child in ast.iter_child_nodes(node):
                visit(child, in_func)

        visit(tree, False)
    return sorted(import_time), sorted(names - mentioned)


# --------------------------------------------------------------------------
# Worker: one app, a shard of its constants, in its own process
# --------------------------------------------------------------------------

def _course():
    text = COURSE_JS.read_text()
    start = text.index(COURSE_PREFIX) + len(COURSE_PREFIX)
    return json.loads(text[start:].rstrip()[:-1])


def _merge(a, b):
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(a.get(k), dict):
            _merge(a[k], v)
        else:
            a[k] = v


def _rel_margin(measured: float, op: str, threshold: float) -> float:
    scale = abs(threshold) if abs(threshold) > 1e-9 else 1.0
    if op in (">=", ">"):
        return (measured - threshold) / scale
    if op in ("<=", "<"):
        return (threshold - measured) / scale
    return -abs(measured - threshold) / scale


def _signature(resp) -> dict:
    """The events a guided scenario's narration can mention: for every boolean
    trace field, whether it is ever true and ever false; for every numeric
    summary field, whether it is non-zero."""
    sig = {}
    trace = resp.get("trace") or []
    if trace:
        for k, v in trace[0].items():
            if isinstance(v, bool):
                vals = [s.get(k) for s in trace]
                sig[f"trace.{k}"] = [any(x is True for x in vals), any(x is False for x in vals)]
    summary = resp.get("summary")
    if isinstance(summary, dict):
        for k, v in summary.items():
            if isinstance(v, bool):
                sig[f"summary.{k}"] = v
            elif isinstance(v, (int, float)):
                sig[f"summary.{k}>0"] = v > 0
    return sig


def _r(x: float) -> float:
    """Round for the report: 4 significant digits, stable across runs."""
    if x == 0 or not math.isfinite(x):
        return x
    return float(f"{x:.4g}")


def worker(twin: str, shard: int, shards: int) -> dict:
    backend = ROOT / twin / "backend"
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(backend))
    os.chdir(backend)
    warnings.simplefilter("ignore")

    from app import constants as K  # noqa: E402
    from app import labs  # noqa: E402

    CONST = K.CONSTANTS
    originals = {n: c.value for n, c in CONST.items()}
    points = curve_points(K)
    curve_before = list(getattr(K, "PSU_EFFICIENCY_CURVE", []))
    all_names = list(CONST) + list(points)
    names = all_names[shard::shards]

    # Every (lab, attempt) pair.
    pairs = [(lid, "reference", sc) for lid, sc in labs.REFERENCE_SOLUTIONS.items()]
    for lid, attempts in labs.GAMING_ATTEMPTS.items():
        for aid, sc in attempts.items():
            pairs.append((lid, aid, sc))

    # Guided scenarios and course pins, through the app's own routes.
    from fastapi.testclient import TestClient  # noqa: E402
    from app.main import app as fastapi_app  # noqa: E402

    client = TestClient(fastapi_app)
    guided = {g["id"]: g["scenario"] for g in client.get("/api/scenarios").json()}
    pins = []
    for m in _course()["modules"]:
        for p in m.get("scenarioPins", []):
            if p["twin"] == twin:
                pins.append({**p, "module": m["id"]})
    runs = {gid: (gid, {}) for gid in guided}
    for p in pins:
        if p.get("patch"):
            key = p["scenario"] + "+" + json.dumps(p["patch"], sort_keys=True)
            runs[key] = (p["scenario"], p["patch"])
            p["_run"] = key
        else:
            p["_run"] = p["scenario"]
    heads = HEADLINES.get(twin, {})

    def run_all() -> dict:
        out = {"labs": {}, "guided": {}, "pins": [], "fingerprint": None}
        h = hashlib.sha256()
        for lid, aid, sc in pairs:
            key = f"{lid}|{aid}"
            try:
                res = labs.grade_scenario(lid, sc)
            except Exception as e:  # an engine that raises is an outcome too
                out["labs"][key] = {"error": type(e).__name__}
                h.update(f"{key}:error:{type(e).__name__}".encode())
                continue
            crit = {c.id: _rel_margin(c.measured, c.op, c.threshold) for c in res.criteria}
            out["labs"][key] = {"passed": res.passed, "crit": crit,
                                "failing": sorted(c.id for c in res.criteria if not c.passed)}
            h.update(json.dumps([key, res.metrics], sort_keys=True).encode())
        responses = {}
        for key, (gid, patch) in runs.items():
            body = json.loads(json.dumps(guided[gid]))
            _merge(body, patch)
            try:
                r = client.post("/api/simulate", json=body)
                resp = r.json() if r.status_code == 200 else {"error": r.status_code}
            except Exception as e:
                resp = {"error": type(e).__name__}
            resp["_scenario"] = body
            responses[key] = resp
            h.update(json.dumps([key, resp.get("trace"), resp.get("summary")], sort_keys=True).encode())
        for gid in guided:
            resp = responses[gid]
            if "error" in resp:
                out["guided"][gid] = {"error": str(resp["error"])}
                continue
            entry = {"signature": _signature(resp)}
            if gid in heads:
                hs = {}
                for label, fn in heads[gid]:
                    try:
                        hs[label] = bool(fn(resp))
                    except Exception as e:
                        hs[label] = f"error: {type(e).__name__}"
                entry["headlines"] = hs
            out["guided"][gid] = entry
        for p in pins:
            resp = responses[p["_run"]]
            trace = resp.get("trace") or []
            step = p["step"]
            got = trace[step].get(p["field"]) if trace and -len(trace) <= step < len(trace) else None
            out["pins"].append(got)
        out["fingerprint"] = h.hexdigest()
        return out

    baseline = run_all()
    pin_meta = [{k: p[k] for k in ("module", "scenario", "step", "field", "value") if k in p}
                | ({"patch": p["patch"]} if p.get("patch") else {})
                | {"tol": p.get("tol", 0.5)} for p in pins]

    def pin_ok(want, got, tol):
        if isinstance(want, (bool, str)) or want is None:
            return got == want
        return isinstance(got, (int, float)) and not isinstance(got, bool) and abs(got - want) <= tol

    results = {}
    for name in names:
        c = points[name] if name in points else CONST[name]
        rec = {"value": _r(c.value), "unit": c.unit, "estimated": bool(c.estimated), "steps": {}}
        for f in FACTORS:
            nv, mode, clipped = perturb(name, c.unit, c.value, f)
            rec["mode"] = mode
            if nv is None:
                break
            if clipped:
                rec["clipped"] = True
            with (override_point(K.PSU_EFFICIENCY_CURVE, c.index, nv) if name in points
                  else override(CONST, name, nv)):
                after = run_all()
            step = {"value": _r(nv), "moved": after["fingerprint"] != baseline["fingerprint"]}
            flips, near, errors = [], [], []
            for key, b in baseline["labs"].items():
                a = after["labs"][key]
                if "error" in a or "error" in b:
                    if a != b:
                        errors.append({"pair": key, "error": a.get("error", "recovered")})
                    continue
                if a["passed"] != b["passed"]:
                    # Which lines turned: the ones failing now (a reference that
                    # broke) or the ones that were failing (a gaming attempt that
                    # got through).
                    turned = a["failing"] if b["passed"] else b["failing"]
                    flips.append({"pair": key, "to": "pass" if a["passed"] else "fail",
                                  "criteria": {cid: [_r(b["crit"][cid]), _r(a["crit"][cid])] for cid in turned}})
                    continue
                for cid, am in a["crit"].items():
                    bm = b["crit"][cid]
                    if am == bm or abs(bm) < NEAR or abs(am) >= NEAR:
                        continue
                    if (b["passed"] and am > 0) or (not b["passed"] and a["failing"] == [cid]):
                        near.append({"pair": key, "criterion": cid, "margin": [_r(bm), _r(am)]})
            heads_flipped, story = [], []
            for gid, b in baseline["guided"].items():
                a = after["guided"][gid]
                if "error" in a or "error" in b:
                    if a != b:
                        errors.append({"guided": gid, "error": a.get("error", "recovered")})
                    continue
                for label, bv in b.get("headlines", {}).items():
                    if a["headlines"][label] != bv:
                        heads_flipped.append({"scenario": gid, "headline": label,
                                              "from": bv, "to": a["headlines"][label]})
                changed = sorted(k for k in set(a["signature"]) | set(b["signature"])
                                 if a["signature"].get(k) != b["signature"].get(k))
                if changed:
                    story.append({"scenario": gid, "events": changed})
            pin_moves = []
            for i, meta in enumerate(pin_meta):
                bv, av = baseline["pins"][i], after["pins"][i]
                if av != bv:
                    entry = {"pin": i, "from": bv if not isinstance(bv, float) else _r(bv),
                             "to": av if not isinstance(av, float) else _r(av),
                             "outsideTol": not pin_ok(meta["value"], av, meta["tol"])}
                    if isinstance(av, (int, float)) and isinstance(bv, (int, float)) \
                            and not isinstance(av, bool) and bv != 0:
                        entry["rel"] = _r((av - bv) / abs(bv))
                    pin_moves.append(entry)
            for k, v in (("labFlips", flips), ("nearMisses", near), ("errors", errors),
                         ("headlineFlips", heads_flipped), ("storyChanges", story),
                         ("pinMoves", pin_moves)):
                if v:
                    step[k] = v
            rec["steps"][str(f)] = step
        results[name] = rec

    # Restoration: every constant is the original object value again, and a
    # final run reproduces the baseline exactly.
    final = run_all()
    restored = (final["fingerprint"] == baseline["fingerprint"]
                and all(CONST[n].value == v for n, v in originals.items())
                and list(getattr(K, "PSU_EFFICIENCY_CURVE", [])) == curve_before)

    lab_titles = {lab.id: lab.title for lab in labs.LABS}
    base_labs = {}
    for k, v in baseline["labs"].items():
        if "error" in v:
            base_labs[k] = {"error": v["error"]}
            continue
        edge = {cid: _r(m) for cid, m in v["crit"].items()
                if (v["passed"] and 0 < m < NEAR) or (not v["passed"] and v["failing"] == [cid] and -NEAR < m < 0)}
        base_labs[k] = {"passed": v["passed"], "failing": v["failing"], **({"knifeEdge": edge} if edge else {})}
    import_time, never = _static_reads(backend / "app", set(CONST))
    return {
        "twin": twin, "shard": shard, "restored": restored,
        "baselineFingerprint": baseline["fingerprint"],
        "constantsTotal": len(all_names),
        "estimatedTotal": sum(1 for c in [*CONST.values(), *points.values()] if c.estimated),
        "labTitles": lab_titles, "baselineLabs": base_labs,
        "baselineGuided": baseline["guided"],
        "pins": [{**m, "baseline": baseline["pins"][i]} for i, m in enumerate(pin_meta)],
        "importTimeReads": import_time, "neverReadByName": never,
        "constants": results,
    }


# --------------------------------------------------------------------------
# Parent: discover, fan out, merge, classify, render
# --------------------------------------------------------------------------

def discover() -> tuple[list[str], dict[str, str]]:
    swept, skipped = [], {}
    for labs_py in sorted(ROOT.glob("*/backend/app/labs.py")):
        twin = labs_py.parts[-4]
        const = labs_py.parent / "constants.py"
        if const.exists() and "CONSTANTS" in const.read_text():
            swept.append(twin)
        else:
            skipped[twin] = "has graded labs but no constants registry (constants live in the engine)"
    return swept, skipped


def _run_shard(twin: str, shard: int, shards: int) -> dict:
    cmd = [sys.executable, str(Path(__file__).resolve()), "--worker", twin, str(shard), str(shards)]
    for attempt in range(2):  # a constants file mid-edit by another session: retry once
        p = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT))
        if p.returncode == 0:
            return json.loads(p.stdout.strip().splitlines()[-1])
    raise RuntimeError(f"{twin} shard {shard} failed:\n{p.stderr[-3000:]}")


def classify(rec: dict) -> str:
    def hits(step):
        return bool(step.get("labFlips") or step.get("headlineFlips"))
    steps = rec.get("steps", {})
    if not steps:
        return "not-swept"
    if any(hits(steps.get(str(f), {})) for f in PLAUSIBLE):
        return "load-bearing"
    if any(hits(s) for s in steps.values()):
        return "moderate"
    if any(s.get("moved") for s in steps.values()):
        return "inert"
    return "unread"


def merge(parts: list[dict], skipped: dict[str, str]) -> dict:
    twins: dict[str, dict] = {}
    for part in sorted(parts, key=lambda p: (p["twin"], p["shard"])):
        t = twins.get(part["twin"])
        if t is None:
            t = twins[part["twin"]] = {k: part[k] for k in (
                "constantsTotal", "estimatedTotal", "labTitles", "baselineLabs", "baselineGuided",
                "pins", "importTimeReads", "neverReadByName", "baselineFingerprint")}
            t["restored"] = True
            t["constants"] = {}
        if part["baselineFingerprint"] != t["baselineFingerprint"]:
            raise RuntimeError(f"{part['twin']}: shards disagree on the baseline (nondeterministic engine?)")
        t["restored"] = t["restored"] and part["restored"]
        t["constants"].update(part["constants"])
    for t in twins.values():
        t["constants"] = dict(sorted(t["constants"].items()))
        for rec in t["constants"].values():
            rec["class"] = classify(rec)
        del t["baselineFingerprint"]
    return {
        "factors": list(FACTORS), "plausible": list(PLAUSIBLE), "tempOffsetsK": {str(k): v for k, v in TEMP_OFFSETS.items()},
        "nearMiss": NEAR, "twins": twins, "notSwept": skipped,
        "courseLabs": sorted([tw, lab, mod] for (tw, lab), mod in _course_labs().items() if tw in twins),
    }


# ---- Markdown ------------------------------------------------------------

def _fx(f: str, rec: dict) -> str:
    if rec.get("mode") == "offset-K":
        off = TEMP_OFFSETS[float(f)]
        return f"{off:+g} K"
    return f"{float(f):g}×"


def _pair(twin_data, pair: str) -> str:
    lid, aid = pair.split("|", 1)
    return f"`{lid}` {'reference' if aid == 'reference' else 'gaming `' + aid + '`'}"


def _crits(fl: dict) -> str:
    """The criteria that turned in a flip, with their margins before → after."""
    return "; ".join(f"`{c}` {m[0]:+.3g} → {m[1]:+.3g}" for c, m in sorted(fl["criteria"].items()))


def _course_labs() -> dict[tuple[str, str], str]:
    out = {}
    for m in _course()["modules"]:
        lab = m.get("lab")
        if lab:
            out[(lab["twin"], lab["id"])] = m["id"]
    return out


def render(data: dict) -> str:
    twins = data["twins"]
    course_labs = {(tw, lab): mod for tw, lab, mod in data.get("courseLabs", [])}
    rows = []  # (twin, name, rec)
    for tw, t in twins.items():
        for n, rec in t["constants"].items():
            rows.append((tw, n, rec))

    def n_hits(rec, fs):
        k = 0
        for f in fs:
            s = rec["steps"].get(str(f), {})
            k += len(s.get("labFlips", [])) + len(s.get("headlineFlips", []))
        return k

    L: list[str] = []
    add = L.append
    add("# Which lessons hinge on a guess")
    add("")
    add("Generated by `python3 scripts/sensitivity.py`; do not edit by hand. The same data is in "
        "`docs/estimate_sensitivity.json`. Spec: `duet_claw_improvements/DCI-050-estimate-sensitivity-sweep.md`.")
    add("")
    add("Each constant of each physics app with graded labs was moved one at a time, four steps each, "
        "and every lab's reference solution and gaming attempts were graded again, every guided "
        "scenario was run again, and every number the course quotes from a guided scenario was read again. "
        "This is the sourcing queue: a constant listed as load-bearing is a guess a lesson rests on, "
        "so it is the first one to source.")
    add("")
    add("How a constant moves: plain constants by ×0.5, ×0.8, ×1.25 and ×2. Absolute temperatures "
        "(targets, trips, limits in °C) by −5, −2, +2 and +5 K. Bounded fractions and percentages in "
        "logit space (odds × the factor), so they stay inside their range. Multipliers above one "
        "(a 1.05 trip ratio, a PUE) by scaling the part above one. The middle two steps are the "
        "plausible-error range.")
    add("")
    add("Five apps also estimate how efficient a power supply is at light load, below the first load "
        "80 PLUS certifies. Those points are swept too, under names like "
        "`psu_efficiency_at_0pct_load` (DCI-275).")
    add("")
    add("- **Load-bearing**: a lab outcome or a scenario headline flips at ×0.8 or ×1.25 (or ±2 K).")
    add("- **Moderate**: flips only at ×0.5 or ×2 (or ±5 K).")
    add("- **Inert**: numbers move, no lab outcome or headline flips.")
    add("- **Unread**: no number anywhere moves, at any step. The constant is not read by any lab "
        "or guided scenario run (or is read only by code those runs never reach); a candidate to delete, "
        "or a sign that it is read at import time.")
    add("")
    add("A lab outcome flips when a reference solution stops passing or a gaming attempt starts passing. "
        "A margin is how far the tightest criterion sits from its threshold, as a fraction of the threshold "
        "(positive passes). A near miss is a margin that comes within 1 % without flipping.")
    add("")
    add("How to read a flip. Most references are the leanest build that passes (the fewest pumps, the "
        "lowest fan floor), so they sit within a few percent of a threshold by design and many of them "
        "fail when a constant moves. That usually means the answer moves (one more pump, one more "
        "appliance), not that the lesson breaks. A gaming attempt that starts passing is the stronger "
        "signal: the shortcut the lab exists to refuse would be accepted. A headline that flips means "
        "the story the narration tells would not happen.")
    add("")

    # Summary table
    add("## Per app")
    add("")
    add("| App | Constants | Estimated | Load-bearing (estimated) | Load-bearing (sourced) | Moderate | Inert | Unread | Restored |")
    add("|---|---|---|---|---|---|---|---|---|")
    tot = [0] * 7
    for tw, t in twins.items():
        cs = t["constants"].values()
        lb_e = sum(1 for r in cs if r["class"] == "load-bearing" and r["estimated"])
        lb_s = sum(1 for r in cs if r["class"] == "load-bearing" and not r["estimated"])
        mod = sum(1 for r in cs if r["class"] == "moderate")
        ine = sum(1 for r in cs if r["class"] == "inert")
        unr = sum(1 for r in cs if r["class"] in ("unread", "not-swept"))
        vals = [t["constantsTotal"], t["estimatedTotal"], lb_e, lb_s, mod, ine, unr]
        tot = [a + b for a, b in zip(tot, vals)]
        add(f"| {tw} | " + " | ".join(str(v) for v in vals) + f" | {'yes' if t['restored'] else '**NO**'} |")
    add(f"| **All** | " + " | ".join(f"**{v}**" for v in tot) + " | |")
    add("")
    if data["notSwept"]:
        add("Apps with graded labs that were not swept, because their constants are not in a registry "
            "the sweep can move: " + ", ".join(f"{k}" for k in sorted(data["notSwept"])) + ". "
            "Their engines hold their numbers inline; covering them means moving those numbers into a "
            "`constants.py` first.")
        add("")

    # Lessons that hinge on a guess, by lab / scenario
    add("## Lessons that hinge on a guess")
    add("")
    add("For each lab and each scenario headline, the estimated constants that flip it inside the "
        "plausible range (×0.8 / ×1.25, or ±2 K). A lab marked *course* is a lab stop in `Learn/`.")
    add("")
    by_lesson: dict[tuple[str, str], list[str]] = {}
    for tw, n, rec in rows:
        for f in PLAUSIBLE:
            s = rec["steps"].get(str(f), {})
            for fl in s.get("labFlips", []):
                lid, aid = fl["pair"].split("|", 1)
                what = "reference fails" if aid == "reference" else f"gaming `{aid}` passes"
                tag = "estimate" if rec["estimated"] else "**sourced**"
                by_lesson.setdefault((tw, f"lab `{lid}`"), []).append(f"`{n}` {_fx(str(f), rec)} ({what}; {tag})")
            for hf in s.get("headlineFlips", []):
                tag = "estimate" if rec["estimated"] else "**sourced**"
                by_lesson.setdefault((tw, f"scenario `{hf['scenario']}`"), []).append(
                    f"`{n}` {_fx(str(f), rec)} (\"{hf['headline']}\" becomes {hf['to']}; {tag})")
    if not by_lesson:
        add("None: no lab outcome or headline flips inside the plausible range.")
    for (tw, lesson), items in sorted(by_lesson.items()):
        lab_id = lesson[5:-1] if lesson.startswith("lab ") else None
        course = f" (*course {course_labs[(tw, lab_id)]}*)" if lab_id and (tw, lab_id) in course_labs else ""
        title = f" ({twins[tw]['labTitles'].get(lab_id, '')})" if lab_id else ""
        add(f"- **{tw}** {lesson}{title}{course}: " + "; ".join(sorted(set(items))) + ".")
    add("")

    # Gaming attempts that get through
    add("## Shortcuts that would get through")
    add("")
    add("Gaming attempts that pass when one estimate moves inside the plausible range.")
    add("")
    gm = set()
    for tw, n, rec in rows:
        if not rec["estimated"]:
            continue
        for f in PLAUSIBLE:
            for fl in rec["steps"].get(str(f), {}).get("labFlips", []):
                if not fl["pair"].endswith("|reference"):
                    gm.add(f"- {tw} {_pair(None, fl['pair'])}: `{n}` {_fx(str(f), rec)}")
    L.extend(sorted(gm) or ["None."])
    add("")

    # Robust lessons
    add("## Lessons that hold")
    add("")
    add("Labs and headlines that no constant flips at any step, out to ×0.5 and ×2.")
    add("")
    for tw, t in twins.items():
        lab_ids = sorted({k.split("|")[0] for k in t["baselineLabs"]})
        flipped_any = set()
        heads_any = set()
        for rec in t["constants"].values():
            for s in rec["steps"].values():
                for fl in s.get("labFlips", []):
                    flipped_any.add(fl["pair"].split("|")[0])
                for hf in s.get("headlineFlips", []):
                    heads_any.add(hf["scenario"])
        robust = [l for l in lab_ids if l not in flipped_any]
        heads = [g for g, v in t["baselineGuided"].items() if "headlines" in v and g not in heads_any]
        parts = []
        if robust:
            parts.append("labs " + ", ".join(f"`{l}`" for l in robust))
        if heads:
            parts.append("scenarios " + ", ".join(f"`{g}`" for g in heads))
        add(f"- **{tw}**: " + ("; ".join(parts) if parts else "none") + ".")
    add("")

    # Load-bearing table
    add("## Load-bearing guesses")
    add("")
    add("Estimated constants that flip a lab outcome or a headline at ×0.8 or ×1.25 (±2 K), most "
        "outcomes first.")
    add("")
    add("| App | Constant | Value | Step | Lab / headline | Flip | Criteria that turned: margin before → after |")
    add("|---|---|---|---|---|---|---|")
    lb = [(tw, n, r) for tw, n, r in rows if r["class"] == "load-bearing" and r["estimated"]]
    lb.sort(key=lambda x: (-n_hits(x[2], PLAUSIBLE), x[0], x[1]))
    for tw, n, rec in lb:
        for f in FACTORS:
            s = rec["steps"].get(str(f), {})
            for fl in s.get("labFlips", []):
                add(f"| {tw} | `{n}` | {rec['value']:g} {rec['unit']} | {_fx(str(f), rec)} | {_pair(None, fl['pair'])} | "
                    f"{'now passes' if fl['to'] == 'pass' else 'now fails'} | {_crits(fl)} |")
            for hf in s.get("headlineFlips", []):
                add(f"| {tw} | `{n}` | {rec['value']:g} {rec['unit']} | {_fx(str(f), rec)} | `{hf['scenario']}`: {hf['headline']} | "
                    f"{hf['from']} → {hf['to']} | |")
    if not lb:
        add("| | none | | | | | |")
    add("")

    sourced = [(tw, n, r) for tw, n, r in rows if r["class"] == "load-bearing" and not r["estimated"]]
    add("## Sourced constants a lesson is tuned close to")
    add("")
    add("Constants marked as sourced (`estimated=False`) that flip an outcome at ×0.8 or ×1.25. The "
        "number is not a guess, but the lab sits within 20 to 25 % of it, so a correction to the source "
        "or a different product generation would flip it. The weekly job fails on a new entry here "
        "(`--fail-on-sourced`).")
    add("")
    for tw, n, rec in sorted(sourced):
        flips = []
        for f in PLAUSIBLE:
            s = rec["steps"].get(str(f), {})
            flips += [f"{_fx(str(f), rec)}: {_pair(None, fl['pair'])}" for fl in s.get("labFlips", [])]
            flips += [f"{_fx(str(f), rec)}: `{hf['scenario']}` {hf['headline']}" for hf in s.get("headlineFlips", [])]
        add(f"- {tw} `{n}` = {rec['value']:g} {rec['unit']}: " + "; ".join(flips) + ".")
    if not sourced:
        add("None.")
    add("")

    # Moderate
    add("## Moderate")
    add("")
    add("Flip an outcome only at ×0.5 or ×2 (±5 K).")
    add("")
    mod = [(tw, n, r) for tw, n, r in rows if r["class"] == "moderate"]
    for tw, n, rec in sorted(mod, key=lambda x: (x[0], x[1])):
        items = []
        for f in ("0.5", "2.0"):
            s = rec["steps"].get(f, {})
            items += [f"{_fx(f, rec)} {_pair(None, fl['pair'])} {'passes' if fl['to'] == 'pass' else 'fails'}"
                      for fl in s.get("labFlips", [])]
            items += [f"{_fx(f, rec)} `{hf['scenario']}` \"{hf['headline']}\" → {hf['to']}"
                      for hf in s.get("headlineFlips", [])]
        tag = "" if rec["estimated"] else " (sourced)"
        add(f"- {tw} `{n}`{tag}: " + "; ".join(items) + ".")
    if not mod:
        add("None.")
    add("")

    # Near misses inside the plausible range
    add("## Near misses inside the plausible range")
    add("")
    add("No flip, but a lab's tightest margin comes within 1 % of its threshold at ×0.8 or ×1.25.")
    add("")
    nm = []
    for tw, n, rec in rows:
        for f in PLAUSIBLE:
            for x in rec["steps"].get(str(f), {}).get("nearMisses", []):
                nm.append(f"- {tw} `{n}` {_fx(str(f), rec)}: {_pair(None, x['pair'])}, `{x['criterion']}` "
                          f"{x['margin'][0]:+.3g} → {x['margin'][1]:+.3g}")
    L.extend(sorted(nm) or ["None."])
    add("")
    add("## Already within 1 % at the baseline")
    add("")
    add("Before any constant moves: a reference whose criterion passes by less than 1 %, or a gaming "
        "attempt that fails on one criterion alone by less than 1 %. Criteria met with exactly zero "
        "margin are left out, because those are constraints the solution sets directly (a supply "
        "temperature, a run length).")
    add("")
    ke = []
    for tw, t in twins.items():
        for pair, v in t["baselineLabs"].items():
            for c, m in sorted(v.get("knifeEdge", {}).items()):
                ke.append(f"- {tw} {_pair(None, pair)}: `{c}` margin {m:+.3g}")
    L.extend(ke or ["None."])
    add("")

    # Guided-scenario stories
    add("## Guided scenarios whose events change")
    add("")
    add("Every guided scenario's event signature (each boolean trace field ever true or ever false, each "
        "summary counter zero or not) under the plausible-range steps. A change means an event the "
        "narration may describe (a trip, capping, a drop, a status change) appeared or disappeared; "
        "read the narration to see whether it is the claim. Apps without explicit headlines are covered "
        "only by this proxy.")
    add("")
    story: dict[tuple[str, str], set[str]] = {}
    for tw, n, rec in rows:
        for f in PLAUSIBLE:
            for sc in rec["steps"].get(str(f), {}).get("storyChanges", []):
                story.setdefault((tw, sc["scenario"]), set()).add(
                    f"`{n}` {_fx(str(f), rec)} ({', '.join(e.split('.', 1)[1] for e in sc['events'])})")
    for (tw, sc), items in sorted(story.items()):
        add(f"- **{tw}** `{sc}`: " + "; ".join(sorted(items)) + ".")
    if not story:
        add("None.")
    add("")
    no_heads = sorted(f"{tw} `{g}`" for tw, t in twins.items() for g, v in t["baselineGuided"].items()
                      if "headlines" not in v)
    n_heads = sum(len(v.get("headlines", {})) for t in twins.values() for v in t["baselineGuided"].values())
    add(f"Explicit headlines: {n_heads}, one to four per guided scenario, each a claim the narration makes "
        "(`HEADLINES` in `scripts/sensitivity.py` and `scripts/sensitivity_headlines.py`). Guided scenarios "
        "with no headline, covered by the event signature only: " + (", ".join(no_heads) or "none") + ".")
    add("")
    add("## Narration the trace does not bear out")
    add("")
    add("Found while writing the headlines, at the baseline, before any constant moves. Not encoded; "
        "each is copy or a scenario to fix.")
    add("")
    for tw, g, what in DISAGREEMENTS:
        add(f"- {tw} `{g}`: {what}.")
    add("")

    # Course-quoted numbers
    add("## Numbers the course quotes")
    add("")
    add("Every `scenarioPins` entry in `Learn/course.js` for a swept app, and the constants that move it "
        "outside the course test's tolerance at ×0.8 or ×1.25 (±2 K). A quoted number that moves is "
        "copy to edit if the constant is corrected, not a broken lesson; a quoted boolean or "
        "category that changes is a lesson change.")
    add("")
    add("| Module | App | Scenario | Tick | Field | Quoted | Constants that move it past tolerance (largest relative move) |")
    add("|---|---|---|---|---|---|---|")
    for tw, t in twins.items():
        for i, p in enumerate(t["pins"]):
            movers = []
            for n, rec in t["constants"].items():
                best = None
                for f in PLAUSIBLE:
                    for pm in rec["steps"].get(str(f), {}).get("pinMoves", []):
                        if pm["pin"] == i and pm["outsideTol"]:
                            rel = abs(pm.get("rel", 0) or 0)
                            if best is None or rel > best[0]:
                                best = (rel, f)
                if best:
                    movers.append((best[0], n, best[1], rec))
            movers.sort(key=lambda x: (-x[0], x[1]))
            cell = ", ".join(f"`{n}` {_fx(str(f), rec)} ({rel:.0%})" for rel, n, f, rec in movers[:6])
            if len(movers) > 6:
                cell += f", and {len(movers) - 6} more"
            patch = " (patched)" if p.get("patch") else ""
            add(f"| {p['module']} | {tw} | `{p['scenario']}`{patch} | {p['step']} | `{p['field']}` | "
                f"{json.dumps(p['value'])} | {cell or 'none: robust'} |")
    add("")

    # Inert / unread
    add("## Inert and unread")
    add("")
    add("Inert constants move numbers but flip nothing at any step. Unread constants move nothing in "
        "any lab run or guided scenario; they are candidates to delete or merge, or are read only by "
        "code the runs never reach.")
    add("")
    for tw, t in twins.items():
        inert = [n for n, r in t["constants"].items() if r["class"] == "inert" and r["estimated"]]
        unread = [n for n, r in t["constants"].items() if r["class"] in ("unread", "not-swept")]
        add(f"- **{tw}**: inert estimates {len(inert)}; unread {len(unread)}"
            + (": " + ", ".join(f"`{n}`" for n in unread) if unread else "") + ".")
    add("")

    # Mechanics
    add("## Mechanics")
    add("")
    for tw, t in twins.items():
        logit = sorted(n for n, r in t["constants"].items() if r.get("mode", "").startswith("logit"))
        clipped = sorted(n for n, r in t["constants"].items() if r.get("clipped"))
        offs = sorted(n for n, r in t["constants"].items() if r.get("mode") == "offset-K")
        excess = sorted(n for n, r in t["constants"].items() if r.get("mode") == "excess")
        zero = sorted(n for n, r in t["constants"].items() if r.get("mode") == "zero")
        bits = []
        if logit:
            bits.append(f"logit space {len(logit)}" + (f" (plain scaling would have left the range: "
                        + ", ".join(f"`{n}`" for n in clipped) + ")" if clipped else ""))
        if offs:
            bits.append(f"shifted in kelvin {len(offs)}")
        if excess:
            bits.append("excess over one " + ", ".join(f"`{n}`" for n in excess))
        if zero:
            bits.append("zero, not swept " + ", ".join(f"`{n}`" for n in zero))
        if t["importTimeReads"]:
            bits.append("**read at import time, so the sweep cannot move them**: "
                        + ", ".join(f"`{n}`" for n in t["importTimeReads"]))
        if t["neverReadByName"]:
            bits.append("never named outside constants.py: " + ", ".join(f"`{n}`" for n in t["neverReadByName"]))
        add(f"- **{tw}**: " + ("; ".join(bits) if bits else "all plain scaling") + ".")
    add("")
    add("Restoration: after each shard's sweep the original constants were checked back in place and a "
        "final run of every lab and guided scenario reproduced the baseline fingerprint exactly "
        "(the Restored column). Every shard of an app computed the same baseline, which is also a "
        "determinism check.")
    add("")
    add("Not captured: one constant moves at a time, so two guesses wrong in the same direction are not "
        "tried. The plausible range is a fixed ±20 to 25 %, not each constant's own documented range.")
    add("")

    # Next: sourcing queue
    add("## Next: the sourcing queue")
    add("")
    add("One line per load-bearing estimate, most outcomes first. Source it, or say in the lab that the "
        "outcome rests on it.")
    add("")
    for tw, n, rec in lb:
        add(f"- {tw} `{n}` ({rec['value']:g} {rec['unit']}): {n_hits(rec, PLAUSIBLE)} outcome(s) flip "
            "inside the plausible range.")
    if not lb:
        add("- Nothing: no estimate is load-bearing.")
    add("")
    return "\n".join(L)


def dump_json(data: dict) -> str:
    return json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--twin", action="append", help="sweep only this app (repeatable)")
    ap.add_argument("--jobs", type=int, default=max(1, min(12, (os.cpu_count() or 2) - 2)))
    ap.add_argument("--out-dir", type=Path, help="write here instead of docs/")
    ap.add_argument("--check", action="store_true", help="regenerate and compare with the committed report")
    ap.add_argument("--fail-on-sourced", action="store_true",
                    help="exit 1 if a sourced constant is load-bearing")
    ap.add_argument("--worker", nargs=3, metavar=("TWIN", "SHARD", "SHARDS"), help=argparse.SUPPRESS)
    ap.add_argument("--render", type=Path, help="re-render the Markdown from a JSON file and print it")
    a = ap.parse_args(argv)

    if a.worker:
        twin, shard, shards = a.worker
        print(json.dumps(worker(twin, int(shard), int(shards)), sort_keys=True))
        return 0
    if a.render:
        sys.stdout.write(render(json.loads(a.render.read_text())))
        return 0

    swept, skipped = discover()
    if a.twin:
        unknown = set(a.twin) - set(swept)
        if unknown:
            ap.error(f"not a sweepable app: {', '.join(sorted(unknown))}")
        swept = [t for t in swept if t in a.twin]
        skipped = {}
        if not a.out_dir and not a.check:
            ap.error("--twin writes a partial report: give --out-dir")
    tasks = []
    for t in swept:
        n = (ROOT / t / "backend" / "app" / "constants.py").read_text().count("Constant(")
        k = max(1, math.ceil(n / CONSTANTS_PER_SHARD))
        tasks += [(t, i, k) for i in range(k)]
    # Longest first, so the slow apps do not start last.
    tasks.sort(key=lambda x: -x[2])
    with ThreadPoolExecutor(max_workers=a.jobs) as ex:
        parts = list(ex.map(lambda x: _run_shard(*x), tasks))
    data = merge(parts, skipped)
    js, md = dump_json(data), render(data)

    status = 0
    if not all(t["restored"] for t in data["twins"].values()):
        print("constants were not restored for: "
              + ", ".join(k for k, t in data["twins"].items() if not t["restored"]), file=sys.stderr)
        status = 1
    if a.check:
        if DOCS_JSON.read_text() != js or DOCS_MD.read_text() != md:
            print("docs/ESTIMATE_SENSITIVITY.md is out of date: rerun scripts/sensitivity.py", file=sys.stderr)
            status = 1
    else:
        out_md = (a.out_dir / DOCS_MD.name) if a.out_dir else DOCS_MD
        out_js = (a.out_dir / DOCS_JSON.name) if a.out_dir else DOCS_JSON
        out_md.parent.mkdir(parents=True, exist_ok=True)
        out_js.write_text(js)
        out_md.write_text(md)
        print(f"wrote {out_md} and {out_js}")
    if a.fail_on_sourced:
        # Fail only on a sourced constant that has *become* load-bearing since
        # the committed report: the ones already listed there are known.
        known = set()
        if DOCS_JSON.exists():
            old = json.loads(DOCS_JSON.read_text())
            known = {(tw, n) for tw, t in old["twins"].items() for n, r in t["constants"].items()
                     if r["class"] == "load-bearing" and not r["estimated"]}
        bad = [(tw, n) for tw, t in data["twins"].items() for n, r in t["constants"].items()
               if r["class"] == "load-bearing" and not r["estimated"] and (tw, n) not in known]
        if bad:
            print("sourced constants that have become load-bearing: " + ", ".join(f"{t}.{n}" for t, n in bad),
                  file=sys.stderr)
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
