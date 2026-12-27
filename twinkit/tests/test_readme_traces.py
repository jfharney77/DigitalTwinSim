"""The READMEs' trace tables against the engines (DCI-325).

``tools/check_readme_traces.py`` reads the table under ``## The trace`` in a
twin's README and compares it with what the twin's pure ``simulate()``
returns. These tests pin the reader on two real tables kept here as fixtures
(R6715's, with its ranges and thousands separators, and H710's), show that the
check fails when a README or an engine moves, and then run it over the repo.

A table that disagrees with its engine fails ``test_every_keyed_table_matches_its_engine``
with the twin, row and column. The fix is in the README (the engine is the
fact); a disagreement that has to wait for the README's owner goes in the
key's ``allow`` list with a reason.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]


def _tool():
    spec = importlib.util.spec_from_file_location("check_readme_traces", ROOT / "tools" / "check_readme_traces.py")
    mod = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[spec.name] = mod   # dataclasses look the module up by name
    spec.loader.exec_module(mod)
    return mod


T = _tool()

R6715 = """# R6715

## The trace

Thirteen steps.

| Step | Build | Capacity | Bus | Ceiling |
|---|---|---|---|---|
| 0 | empty | 0 | none | 0 |
| 1 to 6 | 1, 2, 4, 6, 8, 10 x 64 GB, one per channel | 64 to 640 GB | 5,200 MT/s | 41.6 to 416.0 GB/s |
| 7 | 12 x 64 GB, one on every channel | 768 GB | 5,200 MT/s | 499.2 GB/s |
| 8 | 13 x 64 GB: not allowed by Dell, unbalanced | 832 GB | 4,000 MT/s (modelled) | 384.0 GB/s |

Not this one:

| a | b |
|---|---|
| 1 | 2 |

## Invariants
"""

H710 = """## The trace

| Phase | Day | Pool | Read ceiling | Bound by |
|---|---|---|---|---|
| `ingest` | 0 | flash | 36,000 MB/s | cpu |
| `policy-h` | 31 | H710 | 12,000 | disk |
"""

H710_KEY = {
    "row_key": {"column": "Phase", "by": "phase"},
    "columns": {"Day": {"field": "elapsed_days"}, "Pool": {"field": "file_pool"},
                "Read ceiling": {"field": "read_mbps"}, "Bound by": {"field": "read_limiter"}},
}
H710_TRACE = [
    {"step": 0, "phase": "ingest", "elapsed_days": 0, "file_pool": "flash", "read_mbps": 36000, "read_limiter": "cpu"},
    {"step": 1, "phase": "policy-h", "elapsed_days": 31, "file_pool": "h710", "read_mbps": 12000, "read_limiter": "disk"},
]
R6715_KEY = {
    "row_key": {"column": "Step", "by": "step"},
    "columns": {"Build": {"skip": "prose"}, "Capacity": {"field": "capacity_gb"},
                "Bus": {"field": "bus_mts", "map": {"none": 0}}, "Ceiling": {"field": "bandwidth_gbps"}},
}
R6715_TRACE = [
    {"step": i, "phase": "p", "capacity_gb": c, "bus_mts": b, "bandwidth_gbps": g}
    for i, (c, b, g) in enumerate([(0, 0, 0.0), (64, 5200, 41.6), (128, 5200, 83.2), (256, 5200, 166.4),
                                   (384, 5200, 249.6), (512, 5200, 332.8), (640, 5200, 416.0), (768, 5200, 499.2),
                                   (832, 4000, 384.0)])
]


def run(monkeypatch, readme, key, trace, twin="Fixture"):
    monkeypatch.setattr(T, "run_engine", lambda _twin, _call: copy.deepcopy(trace))
    return T.check_twin(twin, key, readme)


# ---- the reader ----------------------------------------------------------------

def test_it_takes_the_first_table_under_the_heading():
    table = T.trace_table(R6715)
    assert table.header == ["Step", "Build", "Capacity", "Bus", "Ceiling"]
    assert len(table.rows) == 4 and table.rows[1][0] == "1 to 6"
    assert T.trace_table("# x\n\n| a |\n|---|\n| 1 |\n") is None            # no heading
    assert T.trace_table("## The trace\n\nprose only\n\n## Next\n\n| a |\n|---|\n| 1 |\n") is None
    assert T.has_trace_heading(R6715) and not T.has_trace_heading("## The tracer\n")


def test_numbers_are_read_without_separators_or_units():
    assert T.read_number("36,000 MB/s") == (36000.0, 0)
    assert T.read_number("41.6 GB/s") == (41.6, 1)
    assert T.read_number("491.52") == (491.52, 2)
    assert T.read_number("30%") == (30.0, 0)
    assert T.read_number("none") is None
    assert T.clean("`ingest`") == "ingest" and T.clean("4,000 MT/s (modelled)") == "4,000 MT/s"
    assert T.clean("**10 x 2.5-inch**") == "10 x 2.5-inch"


def test_a_range_row_expands_and_a_range_cell_names_its_ends():
    assert T.expand_steps("7") == [7] and T.expand_steps("1 to 6") == [1, 2, 3, 4, 5, 6]
    assert T.expand_steps("6 to 2") is None and T.expand_steps("ingest") is None
    assert T.spread("64 to 640 GB", 6) == ["64", None, None, None, None, "640 GB"]
    assert T.spread("204.8, 409.6, 614.4 GB/s", 3) == ["204.8", "409.6", "614.4 GB/s"]
    assert T.spread("5,200 MT/s", 6) == ["5,200 MT/s"] * 6      # a thousands separator is not a list
    assert T.spread("1, 2, 4 x 64 GB", 6) == ["1, 2, 4 x 64 GB"] * 6


def test_integers_compare_exactly_and_decimals_to_the_places_shown():
    assert T.agrees("36,000 MB/s", 36000, {}) and not T.agrees("36,000", 36001, {})
    assert T.agrees("346.6 GB/s", 346.58, {}) and not T.agrees("346.6", 346.66, {})
    assert T.agrees("96.0", 96.0, {}) and T.agrees("0", 0.0, {}) and T.agrees("12", 12.4, {}) and not T.agrees("12", 12.6, {})
    assert T.agrees("H710", "h710", {}) and not T.agrees("A310", "h710", {})
    assert T.agrees("none", 0, {"map": {"none": 0}}) and not T.agrees("none", 5200, {"map": {"none": 0}})
    assert T.agrees("25 W over", -25, {"negative_suffix": "over"}) and not T.agrees("25 W over", 25, {"negative_suffix": "over"})


# ---- the two fixtures ------------------------------------------------------------

def test_the_r6715_and_h710_tables_match_their_traces(monkeypatch):
    r = run(monkeypatch, R6715, R6715_KEY, R6715_TRACE)
    assert r.status == "checked" and not r.mismatches
    # 4 rows: step 0 (3 cells), 1 to 6 (ends of two ranges + six bus speeds), 7 and 8 (3 each)
    assert r.cells == 3 + (2 + 6 + 2) + 3 + 3 and r.skipped == 4
    h = run(monkeypatch, H710, H710_KEY, H710_TRACE)
    assert h.status == "checked" and not h.mismatches and h.cells == 8


def test_an_engine_that_moves_fails_with_the_twin_row_and_column(monkeypatch):
    """What DCI-325 is for: an engine constant changes, the golden is
    re-accepted, and the README still says 12,000."""
    moved = copy.deepcopy(H710_TRACE)
    moved[1]["read_mbps"] = 13200          # as if the H710's drive rate rose a tenth
    r = run(monkeypatch, H710, H710_KEY, moved, twin="DellPowerScaleH710")
    assert [(f.twin, f.row, f.column, f.step) for f in r.mismatches] == [
        ("DellPowerScaleH710", "policy-h", "Read ceiling", 1)]
    assert r.mismatches[0].readme == "12,000" and r.mismatches[0].engine == "13200"
    assert T.failed([r])
    inside = copy.deepcopy(R6715_TRACE)
    inside[6]["bandwidth_gbps"] = 420.0    # the end of a range cell
    inside[3]["bus_mts"] = 4800            # the middle of a row that states one value for all
    r = run(monkeypatch, R6715, R6715_KEY, inside)
    assert {(f.row, f.column, f.step) for f in r.mismatches} == {("1 to 6", "Ceiling", 6), ("1 to 6", "Bus", 3)}


def test_a_readme_that_moves_fails_too(monkeypatch):
    r = run(monkeypatch, H710.replace("36,000 MB/s", "36,500 MB/s").replace("| disk |", "| cpu |"), H710_KEY, H710_TRACE)
    assert {(f.row, f.column) for f in r.mismatches} == {("ingest", "Read ceiling"), ("policy-h", "Bound by")}
    r = run(monkeypatch, H710.replace("`policy-h`", "`policy-x`"), H710_KEY, H710_TRACE)
    assert [(f.row, f.column) for f in r.mismatches] == [("policy-x", "Phase")]
    r = run(monkeypatch, R6715.replace("| 8 | 13 x", "| 9 | 13 x"), R6715_KEY, R6715_TRACE)
    assert [(f.row, f.column) for f in r.mismatches] == [("9", "Step")], "a row past the end of the trace"


def test_complete_means_every_step_or_phase_has_a_row(monkeypatch):
    longer = H710_TRACE + [dict(H710_TRACE[1], step=2, phase="recall")]
    assert not run(monkeypatch, H710, H710_KEY, longer).mismatches
    r = run(monkeypatch, H710, dict(H710_KEY, complete=True), longer)
    assert [(f.row, f.readme) for f in r.mismatches] == [("recall", "no row")]
    assert not run(monkeypatch, H710, dict(H710_KEY, complete=True, **{"except": ["recall"]}), longer).mismatches


def test_split_cells_lists_and_same_as(monkeypatch):
    readme = ("## The trace\n\n| Step | Demand | Delivers | Disturbed (MIG / TS) | Limit, spare |\n|---|---|---|---|---|\n"
              "| run | 122 / – / 140 | all | 0 / 2 | 225 W, 25 W over |\n| end | 1 / 2 / 3 | 1 / 0 / 3 | 0 / 0 | 250 W |\n")
    key = {"row_key": {"column": "Step", "by": "phase"}, "columns": {
        "Demand": {"field": "demand", "split": " / ", "ignore": ["–"]},
        "Delivers": {"field": "got", "split": " / ", "same_as": {"all": "demand"}},
        "Disturbed (MIG / TS)": {"fields": ["a", "b"], "split": " / "},
        "Limit, spare": {"fields": ["v.limit", "v.spare"], "split": ", ", "prefix": True, "negative_suffix": "over"}}}
    trace = [{"phase": "run", "demand": [122, 0, 140], "got": [122, 0, 140], "a": 0, "b": 2, "v": {"limit": 225, "spare": -25}},
             {"phase": "end", "demand": [1, 2, 3], "got": [1, 0, 3], "a": 0, "b": 0, "v": {"limit": 250, "spare": 0}}]
    assert not run(monkeypatch, readme, key, trace).mismatches
    trace[0]["got"] = [122, 0, 139]
    trace[1]["b"] = 1
    trace[1]["v"]["limit"] = 225
    r = run(monkeypatch, readme, key, trace)
    assert {(f.row, f.column) for f in r.mismatches} == {("run", "Delivers"), ("end", "Disturbed (MIG / TS)"), ("end", "Limit, spare")}
    assert T.lookup({"loads": [{"demand": 76}, {"demand": 60}]}, "loads.*.demand") == [76, 60]


def test_an_allowed_disagreement_is_reported_and_a_stale_one_fails(monkeypatch):
    moved = copy.deepcopy(H710_TRACE)
    moved[1]["read_mbps"] = 13200
    allow = [{"row": "policy-h", "column": "Read ceiling", "reason": "waiting for the README's owner"}]
    r = run(monkeypatch, H710, dict(H710_KEY, allow=allow), moved)
    assert not r.mismatches and len(r.allowed) == 1 and not T.failed([r])
    stale = run(monkeypatch, H710, dict(H710_KEY, allow=allow), H710_TRACE)
    assert stale.stale_allow and T.failed([stale]), "an allow entry that no longer disagrees must be removed"


def test_a_table_with_no_key_is_a_warning_and_a_key_must_fit_its_table(monkeypatch):
    r = run(monkeypatch, H710, None, H710_TRACE)
    assert r.status == "unchecked" and not T.failed([r]) and T.failed([r], strict=True)
    assert run(monkeypatch, "# no heading\n", None, []).status == "no-table"
    assert run(monkeypatch, H710, {"unchecked": "rows are scenarios"}, []).status == "declared"
    with pytest.raises(T.KeyError_):                       # a column the key does not name
        run(monkeypatch, H710, dict(H710_KEY, columns={"Day": {"field": "elapsed_days"}}), H710_TRACE)
    with pytest.raises(T.KeyError_):                       # a field the engine does not have
        run(monkeypatch, H710, dict(H710_KEY, columns=dict(H710_KEY["columns"], Day={"field": "days"})), H710_TRACE)


def test_only_simulate_may_be_called_and_nothing_is_evaluated():
    for call in ({"function": "__import__"}, {"function": "simulate_scenario"},
                 {"function": "simulate", "kwargs": {"b": {"nested": 1}}}, {"function": "simulate", "kwargs": [1]}):
        with pytest.raises(T.KeyError_):
            T.run_engine("DellPowerScaleH710", call)
    source = (ROOT / "tools" / "check_readme_traces.py").read_text()
    assert "eval(" not in source and "exec(" not in source


# ---- the repo ----------------------------------------------------------------------

def test_the_registry_names_real_twins_and_reads_every_column():
    registry = T.load_registry()
    with_heading = set(T.twins_with_a_trace_section())
    for twin, key in registry.items():
        assert twin in with_heading, f"{twin} has a key and no '## The trace' section"
        if "unchecked" in key:
            assert len(str(key["unchecked"])) > 20, f"{twin}: say why the table is not read"
            continue
        assert key["row_key"]["by"] in ("step", "phase")
        for column, spec in key["columns"].items():
            assert ("skip" in spec) + ("field" in spec) + ("fields" in spec) == 1, f"{twin}: {column}"
        for a in key.get("allow", []):
            assert a["reason"].strip(), f"{twin}: an allow entry needs a reason"
    # The two tables the spec checked by hand are read in full: no skipped figure column.
    assert set(registry["DellPowerScaleH710"]["columns"]) == {"Day", "Pool", "Read ceiling", "Bound by"}
    assert [c for c, s in registry["DellPowerEdgeR6715"]["columns"].items() if "skip" in s] == ["Build"]


def test_every_keyed_table_matches_its_engine():
    """The live check. A failure names the twin, the row and the column; fix
    the README, or allow-list the row with a reason while its owner does."""
    pytest.importorskip("pydantic")
    results = T.check_all()
    problems = [f.line() for r in results for f in r.mismatches]
    problems += [f"{r.twin}: {r.note}" for r in results if r.status == "error"]
    problems += [line for r in results for line in r.stale_allow]
    assert not problems, "README trace tables disagree with their engines:\n" + "\n".join(problems)
    checked = [r for r in results if r.status == "checked"]
    assert len(checked) >= 18 and sum(r.cells for r in checked) >= 250, "the check compared too little to mean anything"
    for r in results:
        if r.status == "unchecked":
            print(f"README trace table not checked: {r.twin} ({r.note})")
