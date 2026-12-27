"""The budgets check has teeth, shown without building anything.

scripts/check_budgets.py weighs each frontend's built bundle and each trace
endpoint's default response against budgets.json. The CI job `budgets` runs it
after the frontend build; these tests feed the same measuring and checking
functions a deliberately bloated trace and an oversized bundle, so a check that
could never fail is caught here, with no dist/ and no backend.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cb = _load("check_budgets")
gen_ci = _load("gen_ci")

BUNDLE, TRACE = cb.BUNDLE, cb.TRACE


def _trace(steps: int, table_rows: int = 0) -> dict:
    """A trace-shaped payload; `table_rows` puts a full table on every step,
    which is how the spec says a trace reaches megabytes."""
    return {"trace": [
        {
            "step": i, "phase": "compute", "clockMs": i * 10, "label": f"step {i}",
            "table": [{"row": r, "watts": 100.0 + r, "note": "unchanged"} for r in range(table_rows)],
        }
        for i in range(steps)
    ]}


def _noise(n: int) -> bytes:
    """Deterministic bytes gzip cannot shrink."""
    out, i = b"", 0
    while len(out) < n:
        out += hashlib.sha256(str(i).encode()).hexdigest().encode()
        i += 1
    return out[:n]


def _dist(tmp_path, js_bytes: int) -> pathlib.Path:
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><script src=assets/index.js></script>")
    (dist / "assets" / "index.js").write_bytes(_noise(js_bytes))
    (dist / "assets" / "index.css").write_text("body{margin:0}" * 50)
    (dist / "photo.webp").write_bytes(_noise(500_000))  # not JS or CSS: not weighed
    return dist


def _budgets_for(figures: dict) -> dict:
    return cb.updated_budgets(figures, {}, replace_all=True)


def _kinds(problems):
    return [(p["component"], p["kind"], p["figure"]) for p in problems]


# ---- the two acceptance cases ------------------------------------------------------

def test_a_deliberately_bloated_trace_fails():
    honest = cb.payload_bytes(_trace(40))
    budgets = _budgets_for({"Twin": {BUNDLE: 80_000, TRACE: honest}})
    assert cb.check({"Twin": {BUNDLE: 80_000, TRACE: honest}}, budgets) == []

    bloated = cb.payload_bytes(_trace(40, table_rows=200))
    assert bloated > 10 * honest
    problems = cb.check({"Twin": {BUNDLE: 80_000, TRACE: bloated}}, budgets)
    assert _kinds(problems) == [("Twin", "over", TRACE)]
    assert f"{bloated:,}" in problems[0]["message"]


def test_an_oversized_bundle_fails(tmp_path):
    built = cb.bundle_gzip_bytes(_dist(tmp_path / "a", 60_000))
    budgets = _budgets_for({"Twin": {BUNDLE: built["total"], TRACE: 5_000}})
    assert cb.check({"Twin": {BUNDLE: built["total"], TRACE: 5_000}}, budgets) == []

    fat = cb.bundle_gzip_bytes(_dist(tmp_path / "b", 120_000))
    assert fat["total"] > budgets["components"]["Twin"][BUNDLE]["ceiling"]
    problems = cb.check({"Twin": {BUNDLE: fat["total"], TRACE: 5_000}}, budgets)
    assert _kinds(problems) == [("Twin", "over", BUNDLE)]


def test_a_missing_row_is_reported():
    budgets = _budgets_for({"Twin": {BUNDLE: 80_000, TRACE: 5_000}})
    figures = {"Twin": {BUNDLE: 80_000, TRACE: 5_000}, "NewTwin": {BUNDLE: 70_000, TRACE: 4_000}}
    problems = cb.check(figures, budgets)
    assert _kinds(problems) == [("NewTwin", "no-row", None)]
    assert "--update NewTwin" in problems[0]["message"]


# ---- the edges of the check -----------------------------------------------------------

def test_growth_inside_the_headroom_passes_and_one_byte_past_it_fails():
    budgets = _budgets_for({"Twin": {BUNDLE: 80_000, TRACE: 500_000}})
    row = budgets["components"]["Twin"]
    assert row[BUNDLE] == {"current": 80_000, "ceiling": 96_000}
    assert row[TRACE] == {"current": 500_000, "ceiling": 600_000}
    assert cb.check({"Twin": {BUNDLE: 96_000, TRACE: 600_000}}, budgets) == []
    assert _kinds(cb.check({"Twin": {BUNDLE: 96_001, TRACE: 600_001}}, budgets)) == [
        ("Twin", "over", BUNDLE), ("Twin", "over", TRACE),
    ]


def test_a_small_figure_gets_a_floor_of_slack_not_a_fifth_of_nothing():
    assert cb.ceiling_for(1_000) == 1_000 + cb.MIN_SLACK_BYTES
    assert cb.ceiling_for(1_000_000) == 1_200_000


def test_an_unbuilt_frontend_and_an_unreadable_trace_are_reported_not_passed(tmp_path):
    assert cb.bundle_gzip_bytes(tmp_path / "nothing-here") is None
    (tmp_path / "empty").mkdir()
    assert cb.bundle_gzip_bytes(tmp_path / "empty") is None

    measured = {"Twin": {"bundle": None, "trace": {"error": "worker failed"}}}
    figures = cb.figures_of(measured)
    budgets = _budgets_for({"Twin": {BUNDLE: 80_000, TRACE: 5_000}})
    problems = cb.check(figures, budgets)
    assert _kinds(problems) == [("Twin", "not-measured", BUNDLE), ("Twin", "not-measured", TRACE)]
    text = cb.report(measured, budgets, problems)
    assert "No dist/ (1), bundle not measured: Twin" in text
    assert "Twin: trace not read: worker failed" in text


def test_a_row_without_a_ceiling_and_a_row_for_a_gone_component_are_reported():
    budgets = {"components": {"Twin": {BUNDLE: {"current": 1, "ceiling": 80_000}}, "Gone": {}}}
    figures = {"Twin": {BUNDLE: 70_000, TRACE: 5_000}}
    assert _kinds(cb.check(figures, budgets)) == [("Twin", "no-ceiling", TRACE), ("Gone", "stale-row", None)]
    # A run narrowed to some components cannot call the other rows stale.
    assert _kinds(cb.check(figures, budgets, expect_all_rows=False)) == [("Twin", "no-ceiling", TRACE)]


def test_only_js_and_css_are_weighed_and_gzip_is_what_is_counted(tmp_path):
    sizes = cb.bundle_gzip_bytes(_dist(tmp_path, 60_000))
    assert sizes["total"] == sizes["js"] + sizes["css"]
    assert 30_000 < sizes["js"] < 60_000       # hex noise gzips to a little over half
    assert sizes["css"] < 200                  # 700 repeated bytes gzip to almost nothing
    assert sizes["total"] < 100_000            # the 500 kB photo is not in it


def test_an_update_keeps_a_budget_it_could_not_remeasure_and_the_trace_requests():
    before = _budgets_for({"Twin": {BUNDLE: 80_000, TRACE: 5_000}})
    before["traceRequests"] = {"Twin": {"body": {"scenario": 1}}}
    after = cb.updated_budgets({"Twin": {BUNDLE: None, TRACE: 9_000}}, before, replace_all=True)
    assert after["components"]["Twin"][BUNDLE] == {"current": 80_000, "ceiling": 96_000}
    assert after["components"]["Twin"][TRACE]["current"] == 9_000
    assert after["traceRequests"] == {"Twin": {"body": {"scenario": 1}}}


def test_the_report_is_sorted_by_size_and_marks_what_is_over():
    measured = {
        "Small": {"bundle": {"js": 1_000, "css": 100, "total": 1_100},
                  "trace": {"bytes": 900_000, "gzip": 9_000, "method": "GET", "body": ""}},
        "Large": {"bundle": {"js": 90_000, "css": 9_000, "total": 99_000},
                  "trace": {"bytes": 2_000, "gzip": 600, "method": "POST", "body": "empty body"}},
    }
    budgets = _budgets_for({"Small": {BUNDLE: 1_100, TRACE: 100_000}, "Large": {BUNDLE: 99_000, TRACE: 2_000}})
    problems = cb.check(cb.figures_of(measured), budgets)
    assert _kinds(problems) == [("Small", "over", TRACE)]
    text = cb.report(measured, budgets, problems)
    bundles, traces = text.split("Trace responses")
    assert bundles.index("Large") < bundles.index("Small")
    assert traces.index("Small") < traces.index("Large")
    over_lines = [line for line in text.splitlines() if "OVER" in line]
    assert len(over_lines) == 1 and over_lines[0].startswith("Small")
    assert "POST (empty body)" in text


# ---- the committed budgets and the CI job ---------------------------------------------

def test_budgets_json_has_a_complete_row_for_every_live_component():
    budgets = json.loads((ROOT / "budgets.json").read_text())
    rows = budgets["components"]
    live = [c["name"] for c in cb.live_components()]
    assert sorted(rows) == live, "run python3 scripts/check_budgets.py --update after a build"
    for name, row in rows.items():
        for key in cb.FIGURES:
            figure = row.get(key)
            assert figure, f"{name} has no {key}: build its frontend and run --update {name}"
            assert figure["ceiling"] == cb.ceiling_for(figure["current"]), (name, key)
    # A body kept for a component must be for one that exists.
    assert set(budgets.get("traceRequests", {})) <= set(live)


def test_ci_runs_the_check_after_the_build_and_publishes_the_table():
    ci = (ROOT / gen_ci.TARGET).read_text()
    block = ci[ci.index(gen_ci.FRONTENDS_BEGIN): ci.index(gen_ci.FRONTENDS_END)]
    build, job = block[block.index("\nbuild-frontends:"):].split("\nbudgets:")
    # The build hands over the bundles the check weighs...
    assert '      - "*/frontend/dist/**/*.js"' in build and '      - "*/frontend/dist/**/*.css"' in build
    # ...and the check runs after it, fails the job, and keeps its table either way.
    assert "  needs: [build-frontends]\n" in job
    assert "scripts/check_budgets.py --check" in job and "--report budgets-report.txt" in job
    assert "    when: always\n" in job and "      - budgets-report.txt" in job
