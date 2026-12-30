"""twinkit.golden and scripts/golden.py (DCI-025): the canonical form, the
diff that says where an answer moved, the store, agreement with
build_static.py's enumeration, coverage, size, and a real constant mutated in
a copy of a real twin."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from twinkit import fastapi_stub, golden
from twinkit.models import CamelModel

REPO = Path(__file__).resolve().parents[2]

#: Built components with no store yet, and why. Everything else must have one.
NOT_RECORDED = {
    "compose": "compose keeps its tests in compose/tests with its own conftest, not in "
               "backend/tests; scripts/golden.py assumes the usual layout. Its numbers are "
               "pinned by compose/tests instead",
}
#: The spec's budget is 200 KB a component and 10 MB in all, which was 48 KiB each
#: for the 210 components of that time. The average is kept, so the total grows with
#: the number of twins and not with their size. The hard limit for one is 256 KiB;
#: a store that would be larger is written packed.
COMPONENT_LIMIT = 256 * 1024
AVERAGE_LIMIT = 48 * 1024


# --- canonical form ---------------------------------------------------------------

def test_floats_are_rounded_to_nine_significant_digits():
    assert golden.normalise(0.1 + 0.2) == 0.3
    assert golden.normalise(123456789.123) == 123456789.0
    assert golden.normalise(-0.0) == 0.0 and str(golden.normalise(-1e-30 * 0)) == "0.0"
    assert golden.normalise((1, 2.0000000001)) == [1, 2.0]
    assert golden.normalise(True) is True and golden.normalise(None) is None


def test_the_digest_ignores_key_order_and_last_bit_noise_but_not_content():
    a = {"b": [1.0, 2.0], "a": "x"}
    assert golden.digest(a) == golden.digest({"a": "x", "b": [1.0 + 1e-15, 2.0]})
    assert golden.digest(a) != golden.digest({"a": "y", "b": [1.0, 2.0]})
    assert golden.digest(a) != golden.digest({"a": "x", "b": [1.0, 2.001]})


# --- where an answer moved ----------------------------------------------------------

def trace(n=10, bump_at=None, field="power_w"):
    rows = [{"phase": "run", "t": i, "power_w": 100.0 + i, "label": f"s{i}"} for i in range(n)]
    if bump_at is not None:
        rows[bump_at][field] = rows[bump_at][field] + 1 if field == "power_w" else "changed"
    return {"trace": rows, "summary": {"total": 1}}


def test_a_change_names_the_route_the_first_step_and_the_field():
    store = golden.build_store("Toy", [("GET /api/simulate?level=3", trace())])
    problems = golden.check(store, "Toy", [("GET /api/simulate?level=3", trace(bump_at=6))])
    assert len(problems) == 1
    text = problems[0]
    assert "Toy: GET /api/simulate?level=3: answer changed" in text
    assert "first differing step of trace: 6" in text
    assert "fields that differ somewhere in the trace: power_w" in text
    assert '"t":6' in text  # the step is described by its head fields


def test_a_prose_change_is_a_change():
    store = golden.build_store("Toy", [("GET /api/x", trace())])
    problems = golden.check(store, "Toy", [("GET /api/x", trace(bump_at=2, field="label"))])
    assert problems and "fields that differ somewhere in the trace: label" in problems[0]


def test_steps_added_or_removed_are_reported():
    store = golden.build_store("Toy", [("GET /api/x", trace(10))])
    (problem,) = golden.check(store, "Toy", [("GET /api/x", trace(12))])
    assert "steps: 10 -> 12" in problem and "first differing step of trace: 10" in problem


def test_routes_that_appear_or_vanish_are_reported():
    store = golden.build_store("Toy", [("GET /api/a", {"x": 1})])
    problems = golden.check(store, "Toy", [("GET /api/b", {"x": 1})])
    assert problems == ["Toy: GET /api/a: no longer answered",
                        "Toy: GET /api/b: new route, not in the store"]


def test_identical_answers_are_stored_once_and_reported_once():
    pairs = [(f"GET /api/x?level={lv}", trace()) for lv in "12345"]
    store = golden.build_store("Toy", pairs)
    assert sum("same" in e for e in store["routes"]) == 4
    moved = [(r, trace(bump_at=1)) for r, _ in pairs]
    (problem,) = golden.check(store, "Toy", moved)
    assert "and 4 more that gave the same answer" in problem


def test_matching_answers_report_nothing_and_the_store_round_trips(tmp_path):
    pairs = [("GET /api/x", trace()), ("GET /api/y?level=1", {"a": [1, 2]})]
    store = golden.build_store("Toy", pairs)
    assert golden.check(store, "Toy", pairs) == []
    path = tmp_path / "golden.json"
    golden.dump_store(path, store)
    assert golden.load_store(path) == store
    assert golden.compare(store, golden.load_store(path)) == []


def test_a_large_store_is_packed_and_reads_back_exactly(tmp_path, monkeypatch):
    pairs = [(f"GET /api/x?scenario={i}", trace(bump_at=i % 3) | {"n": i}) for i in range(6)]
    pairs += [("GET /api/x?scenario=again", pairs[0][1]), ("GET /api/y", {"a": 1}), ("GET /api/z", [])]
    store = golden.build_store("Toy", pairs)
    path = tmp_path / "golden.json"
    golden.dump_store(path, store)
    plain = path.stat().st_size
    monkeypatch.setattr(golden, "COMPACT_OVER", 0)
    golden.dump_store(path, store)
    text = path.read_text()
    assert path.stat().st_size < plain and '"like":' in text and '"rows64":' in text and '"same":' in text
    assert golden.load_store(path) == store
    assert golden.check(golden.load_store(path), "Toy", pairs) == []
    # A change in a packed entry is still reported, with the same detail.
    moved = [(r, trace(bump_at=1) | {"n": 99}) if r.endswith("=5") else (r, p) for r, p in pairs]
    assert golden.check(golden.load_store(path), "Toy", moved) == golden.check(store, "Toy", moved) != []


def test_golden_skip_leaves_a_machine_dependent_answer_out():
    from fastapi import FastAPI

    app = FastAPI()
    app.get("/api/health")(lambda: {"files": 8})
    app.get("/api/a")(lambda: {"x": 1})
    assert [r for r, _ in golden.answers(app, {"goldenSkip": ["/api/health"]})] == ["GET /api/a"]


def test_a_store_in_another_format_is_refused():
    store = {**golden.build_store("Toy", []), "format": golden.FORMAT + 1}
    assert "re-record" in golden.check(store, "Toy", [])[0]


# --- enumeration -----------------------------------------------------------------

class Body(CamelModel):
    load_pct: int = 50


def toy_app():
    app = fastapi_stub.FastAPI(title="toy")

    @app.get("/api/scenarios")
    def scenarios() -> list:
        return [{"id": "happy"}, {"id": "broken"}]

    @app.get("/api/trace")
    def get_trace(level: int = fastapi_stub.Query(3, ge=1, le=5), scenario: str = "happy") -> dict:
        if scenario == "broken" and level == 5:
            raise fastapi_stub.HTTPException(status_code=404, detail="no")
        return {"level": level, "scenario": scenario, "scenario_body": {"loadPct": 70}}

    @app.get("/api/live/now")
    def live() -> dict:
        return {"t": "never snapshotted"}

    @app.post("/api/simulate")
    def simulate(body: Body) -> dict:
        return {"doubled": body.load_pct * 2}

    return app


def test_answers_enumerates_levels_scenarios_and_known_bodies():
    routes = dict(golden.answers(toy_app(), {"skip": ["/api/live"],
                                             "postBodies": {"/api/simulate": [{"loadPct": 10}]}}))
    gets = sorted(r for r in routes if r.startswith("GET /api/trace"))
    # default + 5 levels, crossed with default + 2 scenarios, minus the one 404
    assert len(gets) == 6 * 3 - 1
    assert "GET /api/trace?level=5&scenario=broken" not in routes
    assert not any("/api/live" in r for r in routes)
    posts = {r: v for r, v in routes.items() if r.startswith("POST")}
    assert sorted(v["doubled"] for v in posts.values()) == [20]  # 'scenario_body' is not a body key
    assert "GET /api/scenarios" in routes


def test_the_enumeration_agrees_with_build_static(tmp_path):
    """Both scripts must agree on what exists: every file build_static.py
    writes is a route in the store, and the other way round."""
    component = "PhysicsME5"
    env = {**os.environ, "BUILD_STATIC_NO_REEXEC": "1"}
    subprocess.run([sys.executable, str(REPO / "scripts" / "build_static.py"), component,
                    "--out", str(tmp_path)], check=True, capture_output=True, env=env)
    api = tmp_path / "api-static"
    written = {str(p.relative_to(api)) for p in api.rglob("*.json")} - {"index.json"}

    def safe(v):
        return re.sub(r"[^A-Za-z0-9._-]", "_", v)

    expected = set()
    for e in golden.load_store(REPO / component / "backend" / "tests" / "golden.json")["routes"]:
        method, rest = e["route"].split(" ", 1)
        if method == "POST":
            path, key = rest.split(" body=")
            expected.add(f"_post/{path[len('/api/'):]}/{key}.json")
        else:
            path, _, q = rest.partition("?")
            pairs = sorted(tuple(kv.split("=", 1)) for kv in q.split("&")) if q else []
            name = "__".join(f"{safe(k)}-{safe(v)}" for k, v in pairs) or "_"
            expected.add(f"{path[len('/api/'):] or '_root'}/{name}.json")
    assert written == expected


# --- the committed stores ---------------------------------------------------------

def built_components():
    data = json.loads((REPO / "components.json").read_text())["components"]
    return sorted(c["directory"] for c in data if c["status"] in ("reference", "built", "partial"))


def test_every_built_component_has_a_store_and_a_test():
    missing, stray = [], []
    for c in built_components():
        tests = REPO / c / "backend" / "tests"
        has = (tests / "golden.json").exists() and (tests / "test_golden.py").exists()
        if not has and c not in NOT_RECORDED:
            missing.append(c)
        if has and c in NOT_RECORDED:
            stray.append(c)
    assert not missing, f"no golden store: {missing}; run python3 scripts/golden.py --accept <Component>"
    assert not stray, f"recorded now, drop from NOT_RECORDED: {stray}"


def test_the_stores_stay_small():
    stores = sorted(REPO.glob("*/backend/tests/golden.json"))
    sizes = {p.parts[-4]: p.stat().st_size for p in stores}
    over = {c: s for c, s in sizes.items() if s > COMPONENT_LIMIT}
    assert not over, f"golden stores over {COMPONENT_LIMIT // 1024} KiB: {over}"
    assert sum(sizes.values()) < AVERAGE_LIMIT * len(sizes)


def test_every_store_names_its_component_and_format():
    for p in REPO.glob("*/backend/tests/golden.json"):
        store = golden.load_store(p)
        assert store["component"] == p.parts[-4] and store["format"] == golden.FORMAT, p


# --- a real constant, changed in a copy of a real twin ---------------------------------

def test_changing_one_constant_fails_the_check_and_says_where(tmp_path):
    component = "PhysicsME5"
    backend = tmp_path / "backend"
    shutil.copytree(REPO / component / "backend" / "app", backend / "app",
                    ignore=shutil.ignore_patterns("__pycache__"))
    const = backend / "app" / "constants.py"
    src = const.read_text()
    pattern = r'("hdd_rebuild_mbps":\s*Constant\(\s*value=)(\d+)'
    assert re.search(pattern, src), "the constant this test mutates moved; pick another"
    const.write_text(re.sub(pattern, lambda m: m.group(1) + str(int(m.group(2)) + 5), src, count=1))
    probe = (
        "import sys, os\n"
        f"sys.path[:0] = [{str(backend)!r}, {str(REPO)!r}]\n"
        f"os.chdir({str(backend)!r})\n"
        "from twinkit import golden\n"
        "app = golden._load_app('.')\n"
        f"pairs = golden.answers(app, golden.static_config({str(REPO / component / 'frontend')!r}))\n"
        f"store = golden.load_store({str(REPO / component / 'backend' / 'tests' / 'golden.json')!r})\n"
        f"print('\\n'.join(golden.check(store, {component!r}, pairs)))\n"
    )
    out = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True,
                         check=True).stdout
    assert f"{component}: GET /api/constants" in out
    trace_hits = [b for b in out.split(f"{component}: ") if "first differing step" in b]
    assert trace_hits, out
    assert "fields that differ somewhere in the trace:" in trace_hits[0]


def test_the_script_check_passes_on_one_component():
    out = subprocess.run([sys.executable, str(REPO / "scripts" / "golden.py"), "--check", "PhysicsME5"],
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr
    assert "PhysicsME5: ok" in out.stdout
