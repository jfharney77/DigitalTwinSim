"""Same product, same number (duet_claw_improvements/DCI-015).

``scripts/facts.json`` registers product facts that more than one twin states,
each with the file and the exact text that states it. The registry must hold:
every text still in its file and stating the registered number, and no two
registrations of one (product, quantity) disagreeing unless one supersedes the
other or both record that the vendor's own documents disagree.

The heuristic scan (``scripts/scan_facts.py``) only reports. Its tests here
use a small invented tree, so they check the scan's rules rather than today's
prose: clusters need two distinct normalized values, estimates are kept apart
from sourced values, and the report is the same on every run.
"""

from __future__ import annotations

import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import scan_facts as sf
finally:
    sys.path.pop(0)


# --- the registry on the branch ----------------------------------------------


def test_the_registered_facts_hold():
    data = sf.load_data()
    problems = sf.check_registry(data)
    assert not problems, "\n".join(problems)


def test_the_registry_is_not_empty_and_every_fact_cites_a_source():
    facts = sf.load_data()["facts"]
    assert facts, "nothing is registered, so the check guards nothing"
    for f in facts:
        assert f["source"].startswith("https://"), f["id"]


def test_every_registered_group_is_stated_in_two_components():
    """A fact is registered because two twins state it; one twin alone is not a cross-twin fact."""
    groups: dict[tuple[str, str], set[str]] = {}
    for f in sf.load_data()["facts"]:
        groups.setdefault((f["product"], f["quantity"]), set()).add(f["file"].split("/")[0])
    lonely = {k: v for k, v in groups.items() if len(v) < 2}
    assert not lonely, f"registered in one component only: {lonely}"


# --- the registry check, on an invented twin ---------------------------------


def _scratch(tmp_path: pathlib.Path, facts: list[dict]) -> dict:
    (tmp_path / "TwinA").mkdir(exist_ok=True)
    (tmp_path / "TwinB").mkdir(exist_ok=True)
    (tmp_path / "TwinA" / "catalog.py").write_text('X = "The R760 takes up to two double-wide GPUs."\n')
    (tmp_path / "TwinB" / "anatomy.py").write_text('Y = "an R760 holds up to 3 double-wide cards"\n')
    data = sf.load_data()
    return {**data, "facts": facts}


def _fact(id_: str, file: str, text: str, value: float, **extra) -> dict:
    return {"id": id_, "product": "PowerEdge R760", "quantity": "double_wide_gpu_max",
            "value": value, "unit": "count", "file": file, "text": text,
            "source": "https://example.invalid/spec", **extra}


def test_a_conflicting_registration_fails_and_names_both_files(tmp_path):
    data = _scratch(tmp_path, [
        _fact("a", "TwinA/catalog.py", "up to two double-wide", 2, stated=None),
        _fact("b", "TwinB/anatomy.py", "up to 3 double-wide", 3),
    ])
    problems = sf.check_registry(data, root=tmp_path)
    assert len(problems) == 1, problems
    assert "TwinA/catalog.py" in problems[0] and "TwinB/anatomy.py" in problems[0]
    assert "disagrees" in problems[0]


def test_supersedes_and_vendor_conflict_allow_a_disagreement(tmp_path):
    superseded = _scratch(tmp_path, [
        _fact("a", "TwinA/catalog.py", "up to two double-wide", 2, stated=None),
        _fact("b", "TwinB/anatomy.py", "up to 3 double-wide", 3, supersedes="a"),
    ])
    assert sf.check_registry(superseded, root=tmp_path) == []
    vendor = {**superseded, "facts": [
        _fact("a", "TwinA/catalog.py", "up to two double-wide", 2, stated=None,
              vendorConflict="spec sheet says 2"),
        _fact("b", "TwinB/anatomy.py", "up to 3 double-wide", 3,
              vendorConflict="technical guide says 3"),
    ]}
    assert sf.check_registry(vendor, root=tmp_path) == []
    one_sided = {**vendor, "facts": [vendor["facts"][0], _fact("b", "TwinB/anatomy.py", "up to 3 double-wide", 3)]}
    assert len(sf.check_registry(one_sided, root=tmp_path)) == 1


def test_text_that_left_its_file_or_states_another_number_fails(tmp_path):
    gone = _scratch(tmp_path, [_fact("a", "TwinA/catalog.py", "up to four double-wide", 4, stated=None)])
    assert any("no longer in the file" in p for p in sf.check_registry(gone, root=tmp_path))
    wrong = _scratch(tmp_path, [_fact("b", "TwinB/anatomy.py", "up to 3 double-wide", 2)])
    assert any("does not state 2" in p for p in sf.check_registry(wrong, root=tmp_path))


def test_units_normalize_before_comparison(tmp_path):
    (tmp_path / "A").mkdir()
    (tmp_path / "A" / "a.py").write_text('"a 1,600 W supply" "a 1.6 kW supply"\n')
    data = {**sf.load_data(), "facts": [
        {"id": "w", "product": "PowerEdge R760", "quantity": "psu_max", "value": 1600, "unit": "W",
         "file": "A/a.py", "text": "a 1,600 W supply", "source": "https://example.invalid/"},
        {"id": "kw", "product": "PowerEdge R760", "quantity": "psu_max", "value": 1.6, "unit": "kW",
         "file": "A/a.py", "text": "a 1.6 kW supply", "source": "https://example.invalid/"},
    ]}
    assert sf.check_registry(data, root=tmp_path) == []


# --- the scan, on an invented tree -------------------------------------------


def _tree(tmp_path: pathlib.Path) -> pathlib.Path:
    comps = [{"name": n, "directory": n} for n in ("TwinA", "TwinB", "PhysicsX")]
    (tmp_path / "components.json").write_text(json.dumps({"components": comps}))
    for name, body in {
        "TwinA": 'S = "The XE9680 is a 6U server with eight GPUs."\n',
        "TwinB": 'S = "The air-cooled XE9680 needs 8U for the same board."\n',
        "PhysicsX": ('from .models import Constant\n'
                     'C = Constant(value=7, unit="U", source="estimate", estimated=True,\n'
                     '             blurb="Height of the XE9680 chassis.")\n'),
    }.items():
        app = tmp_path / name / "backend" / "app"
        app.mkdir(parents=True)
        (app / "anatomy.py").write_text(body)
    return tmp_path


def test_the_scan_clusters_disagreements_and_keeps_estimates_apart(tmp_path):
    root = _tree(tmp_path)
    ms = sf.mentions(sf.load_data(), root=root)
    cs = [c for c in sf.clusters(ms) if c.product == "PowerEdge XE9680" and c.dim == "U"]
    assert len(cs) == 1
    c = cs[0]
    assert c.sourced_values == [6.0, 8.0]
    assert c.estimated_values == [7.0]
    assert c.components == ["PhysicsX", "TwinA", "TwinB"]
    report = sf.render_report(sf.clusters(ms), len(ms), 0)
    assert "Estimated values: 7 U." in report
    assert "TwinA/backend/app/anatomy.py:1" in report and "TwinB/backend/app/anatomy.py:1" in report


def test_one_value_is_not_a_cluster(tmp_path):
    root = _tree(tmp_path)
    (root / "TwinB" / "backend" / "app" / "anatomy.py").write_text('S = "The XE9680 is 6U tall."\n')
    (root / "PhysicsX" / "backend" / "app" / "anatomy.py").write_text('S = "nothing here"\n')
    ms = sf.mentions(sf.load_data(), root=root)
    assert [c for c in sf.clusters(ms) if c.dim == "U"] == []


def test_the_scan_report_is_identical_on_a_second_run(tmp_path):
    root = _tree(tmp_path)
    runs = []
    for _ in range(2):
        ms = sf.mentions(sf.load_data(), root=root)
        runs.append(sf.render_report(sf.clusters(ms), len(ms), 0))
    assert runs[0] == runs[1]


@pytest.mark.parametrize("raw,unit,dim,base", [
    ("2,400", "W", "W", 2400.0), ("1.6", "kW", "W", 1600.0), ("96", "GB", "B", 96e9),
    ("800", "Gb/s", "b/s", 800e9), ("6", "U", "U", 6.0), ("8", "GPUs", "count:GPU", 8.0),
])
def test_units_normalize(raw, unit, dim, base):
    assert sf.normalize(sf.parse_number(raw), unit) == (dim, base)
