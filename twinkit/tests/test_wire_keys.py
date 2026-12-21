"""``tools/check_wire_keys.py``: every served key follows the camelCase contract (DCI-380).

The rule under test: a key pydantic will write that the frontend's types
declare in a different letter case is an error, and so is a snake_case key.
The fixture twin carries the failure the check was written for, ``p_loss_9y``
with no alias beside a ``types.ts`` that reads ``pLoss9y``, and the fix beside
it, a field with an explicit ``camel(...)`` alias. The last test runs the real
repo: every live component in ``components.json`` passes or is on the
allowlist with a reason.
"""

from __future__ import annotations

import importlib.util
import json
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[2]

_spec = importlib.util.spec_from_file_location("check_wire_keys", REPO / "tools" / "check_wire_keys.py")
assert _spec is not None and _spec.loader is not None
lint = importlib.util.module_from_spec(_spec)
sys.modules["check_wire_keys"] = lint      # dataclasses looks its module up here
_spec.loader.exec_module(lint)

MODELS = '''
from pydantic import BaseModel
from twinkit.models import CamelModel, camel


class Durability(CamelModel):
    p_loss_9y: float = 0.0                              # served as pLoss9Y
    accesses_per_10k: int = camel("accessesPer10k", default=0)   # aliased: fine
    drive_count: int = 0                                # served as driveCount
    by_phase: dict[str, float] = {}                     # the dict's keys are data


class Raw(BaseModel):
    stream_gbps: float = 0.0                            # no camelizer at all
'''

TYPES = '''
// pLoss1y: number;   a commented-out key is not declared
export interface Durability {
  pLoss9y: number;
  accessesPer10k: number;
  driveCount?: number;
  byPhase: Record<string, number>;
  nested: { innerKey: string; "quoted-key": number };
}
export type Raw = { readonly streamGbps: number };
const notAType = { looseKey: 1 };
'''


def _twin(root: pathlib.Path, name: str = "Toy", models: str = MODELS, types: str = TYPES,
          main: str = "from . import models\n") -> None:
    app = root / name / "backend" / "app"
    app.mkdir(parents=True)
    (app / "__init__.py").write_text("")
    (app / "models.py").write_text(models)
    (app / "main.py").write_text(main)
    src = root / name / "frontend" / "src"
    src.mkdir(parents=True)
    (src / "types.ts").write_text(types)
    listed = [{"directory": name, "status": "built"}]
    existing = root / "components.json"
    if existing.exists():
        listed = json.loads(existing.read_text())["components"] + listed
    existing.write_text(json.dumps({"components": listed}))


@pytest.fixture
def toy(tmp_path, monkeypatch):
    _twin(tmp_path)
    monkeypatch.setattr(lint, "REPO", tmp_path)
    return tmp_path


def _keys(findings):
    return {(f.rule, f.key) for f in findings}


def test_the_tokenizer_reads_interfaces_and_type_literals_only():
    keys = lint.ts_keys(TYPES)
    assert {"pLoss9y", "accessesPer10k", "driveCount", "byPhase", "nested",
            "innerKey", "quoted-key", "streamGbps"} <= keys
    assert "pLoss1y" not in keys and "looseKey" not in keys


def test_a_field_whose_camel_case_differs_from_the_frontend_fails(toy):
    """The negative case: ``p_loss_9y`` with no alias beside ``pLoss9y``."""
    findings, stats = lint.check_component("Toy", set(), answers=False)
    assert ("case", "pLoss9Y") in _keys(findings)
    bad = next(f for f in findings if f.key == "pLoss9Y")
    assert bad.where == "Durability.p_loss_9y" and bad.expected == "pLoss9y"
    assert stats["fields"] == 5


def test_a_snake_case_key_fails(toy):
    findings, _ = lint.check_component("Toy", set(), answers=False)
    assert ("snake", "stream_gbps") in _keys(findings)


def test_an_aliased_field_and_plain_camel_case_pass(toy):
    findings, _ = lint.check_component("Toy", set(), answers=False)
    assert _keys(findings) == {("case", "pLoss9Y"), ("snake", "stream_gbps")}


def test_the_command_fails_on_the_fixture_and_passes_once_aliased(toy, monkeypatch, capsys):
    monkeypatch.setattr(lint, "ALLOWLIST", toy / "none.json")
    monkeypatch.setattr(lint, "load_allowlist", lambda path=None: [])
    assert lint.main([]) == 1
    out = capsys.readouterr().out
    assert "Durability.p_loss_9y is served as 'pLoss9Y'" in out and "'pLoss9y'" in out

    models = toy / "Toy" / "backend" / "app" / "models.py"
    models.write_text(MODELS.replace("p_loss_9y: float = 0.0", 'p_loss_9y: float = camel("pLoss9y", default=0.0)')
                      .replace("stream_gbps", "streamgbps"))
    types = toy / "Toy" / "frontend" / "src" / "types.ts"
    types.write_text(TYPES.replace("streamGbps", "streamgbps"))
    assert lint.main([]) == 0, capsys.readouterr().out


def test_a_key_served_from_a_dict_is_read_from_the_golden_store(toy):
    tests = toy / "Toy" / "backend" / "tests"
    tests.mkdir()
    (tests / "golden.json").write_text(json.dumps({"component": "Toy", "format": 1, "routes": [
        {"route": "GET /api/x", "sha256": "0", "keys": {"peak_power_w": "0", "ipsblack-40": "0"},
         "fields": {"DriveCount": "0"}}]}))
    findings, stats = lint.check_component("Toy", set(), answers=False)
    assert stats["goldenKeys"] == 3
    assert ("snake", "peak_power_w") in _keys(findings)       # a hand-built snake key
    assert ("case", "DriveCount") in _keys(findings)          # wrong case in a trace row
    assert not any(f.key == "ipsblack-40" for f in findings)  # an id used as a key is data


def test_every_object_key_of_an_answer_is_walked():
    seen: dict[str, list[str]] = {}
    lint.walk_keys({"a": [{"b_c": 1}, {"d": {"eF": 2}}]}, "GET /api/x", seen)
    lint.walk_keys({"b_c": 3}, "GET /api/y", seen)
    assert seen == {"a": ["GET /api/x"], "b_c": ["GET /api/x", "GET /api/y"],
                    "d": ["GET /api/x"], "eF": ["GET /api/x"]}
    served = [(k, r) for k, routes in seen.items() for r in routes]
    found = {f.key: f for f in lint.judge("Toy", served, {"ef"})}
    assert _keys(found.values()) == {("snake", "b_c"), ("case", "eF")}
    assert found["b_c"].where == "GET /api/x, GET /api/y"
    assert lint.route_path("GET /api/run?chain=closed-loop") == "GET /api/run"
    assert lint.route_path("POST /api/simulate body=c5eebfc4") == "POST /api/simulate"


def test_a_route_entry_allows_a_name_keyed_dictionary_and_never_a_model_field():
    F = lint.Finding
    findings = [
        F("Toy", "snake", "air_cp", "GET /api/constants"),
        F("Toy", "snake", "two_places", "GET /api/constants, GET /api/other"),
        F("Toy", "snake", "in_a_model", "Raw.in_a_model, GET /api/constants"),
    ]
    allow = [
        {"component": "*", "rule": "snake", "route": "GET /api/constants", "reason": "keyed by name"},
        {"component": "Toy", "rule": "snake", "route": "GET /api/unused", "reason": "nothing there"},
    ]
    marked, stale = lint.apply_allowlist(findings, allow, {"Toy"}, answers=True)
    assert {f.key: f.status for f in marked} == {
        "air_cp": "allowed", "two_places": "error", "in_a_model": "error"}
    assert [e["route"] for e in stale] == ["GET /api/unused"]
    # without --answers no answer was read, so a route entry cannot be stale
    assert lint.apply_allowlist([], allow, {"Toy"}, answers=False)[1] == []


def test_a_backend_that_cannot_be_imported_fails_the_check(tmp_path, monkeypatch):
    _twin(tmp_path, main="import no_such_module_anywhere\n")
    monkeypatch.setattr(lint, "REPO", tmp_path)
    findings, _ = lint.check_component("Toy", set(), answers=False)
    assert [f.rule for f in findings] == ["import"] and findings[0].status == "error"
    assert "no_such_module_anywhere" in findings[0].reason


def test_components_come_from_components_json_and_scaffolds_are_skipped(tmp_path, monkeypatch):
    _twin(tmp_path, "Toy")
    _twin(tmp_path, "Other")
    data = json.loads((tmp_path / "components.json").read_text())
    data["components"].append({"directory": "SpecOnly", "status": "scaffold"})
    data["components"].append({"directory": "NoBackend", "status": "built"})
    (tmp_path / "components.json").write_text(json.dumps(data))
    monkeypatch.setattr(lint, "REPO", tmp_path)
    assert lint.components() == ["Other", "Toy"]


def test_an_allowed_finding_passes_and_a_stale_entry_is_reported(toy):
    findings, _ = lint.check_component("Toy", set(), answers=False)
    allow = [
        {"component": "Toy", "rule": "case", "key": "pLoss9Y", "reason": "existing"},
        {"component": "Toy", "rule": "case", "key": "gone", "reason": "fixed long ago"},
        {"component": "NotRun", "rule": "snake", "key": "x_y", "reason": "not read this run"},
    ]
    marked, stale = lint.apply_allowlist(findings, allow, {"Toy"})
    assert {(f.key, f.status) for f in marked} == {("pLoss9Y", "allowed"), ("stream_gbps", "error")}
    assert [e["key"] for e in stale] == ["gone"]


def test_an_allowlist_entry_needs_a_reason(tmp_path):
    path = tmp_path / "allow.json"
    path.write_text(json.dumps({"allow": [{"component": "Toy", "rule": "case", "key": "k"}]}))
    with pytest.raises(SystemExit):
        lint.load_allowlist(path)


def test_every_allowlist_entry_in_the_repo_is_well_formed():
    for entry in lint.load_allowlist():
        assert entry["rule"] in ("case", "snake"), entry
        assert entry["component"] != "*" or "route" in entry, entry
        assert len(entry["reason"]) > 20, entry


def test_every_live_component_serves_the_keys_its_frontend_declares(capsys):
    """The gate. One interpreter per component, one at a time (about a minute)."""
    code = lint.main([])
    out = capsys.readouterr().out
    assert code == 0, "\n".join(l for l in out.splitlines() if not l.startswith("allowed"))
