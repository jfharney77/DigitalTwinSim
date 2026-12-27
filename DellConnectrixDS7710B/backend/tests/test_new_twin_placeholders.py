"""Placeholders left by scripts/new_twin.py. Every test here fails on purpose.

DellConnectrixDS7710B was generated on 2026-12-10 as a renamed copy of DellConnectrixDCX7. Until the work
below is done it makes DellConnectrixDCX7's claims under a new name, and these tests
keep it from being shipped that way. Each one says what to do. Delete this file
when none of them fails; do not weaken them one at a time.
"""

from __future__ import annotations

import hashlib
import json
import pathlib

import pytest

NAME = 'DellConnectrixDS7710B'
TEMPLATE = 'DellConnectrixDCX7'
SIGNATURE_PLACEHOLDER = 'placeholder-dell-connectrix-ds7710-b-signature-step'
README_MARKER = '<!-- new_twin.py: generated stub. Delete this line when the README is written. -->'

BACKEND = pathlib.Path(__file__).resolve().parent.parent
TWIN = BACKEND.parent
REPO = TWIN.parent

#: sha256 of each content module as it was copied from the template.
COPIED = {
    "engine.py": "4663b49ffa171d5df829837eed4ff1012fa4d3297aee261efba093e1d920d838",
    "anatomy.py": "aaf9a6684211fd3fe6818f4cb87bcbabe4a71d8d7b2bbc6a218eaa0daa17c5b4",
    "catalog.py": "425e8b3f7c9e4b5a22dfaddaaea45fef5a1ee52f1af05feed2ed7283c7a9dad5",
    "usecases.py": "9526c005ea4fd946fc33090e7564e731754ad4b8a1068f2bcd8bf7b28a4b1315",
    "tour.py": "811db58b82a1b7860be694bda874e35500ceade4c81453970c819b1629354167"
}


@pytest.mark.parametrize("module", sorted(COPIED))
def test_placeholder_module_still_makes_the_templates_claims(module):
    path = BACKEND / "app" / module
    if not path.exists():
        return  # the module was removed, which is a decision
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest != COPIED[module], (
        f"PLACEHOLDER: backend/app/{module} is byte-identical to the copy made from {TEMPLATE}. "
        f"Write {NAME}'s own, or delete the module if {NAME} has no use for it."
    )


def test_placeholder_signature_tour_step_has_no_name_yet():
    tour = BACKEND / "app" / "tour.py"
    smoke = TWIN / "frontend" / "smoke.json"
    found = [p.name for p in (tour, smoke) if p.exists() and SIGNATURE_PLACEHOLDER in p.read_text()]
    assert not found, (
        f"PLACEHOLDER: the signature tour step is still {SIGNATURE_PLACEHOLDER!r} in {found}. "
        f"Name the step that carries {NAME}'s one idea, pin it in tests/test_tour.py against the trace "
        f"step making the same claim, and add it to the signature-id list in the root CLAUDE.md."
    )


def test_placeholder_readme_is_the_generator_stub():
    readme = TWIN / "README.md"
    assert readme.exists() and README_MARKER not in readme.read_text(), (
        f"PLACEHOLDER: README.md is the stub scripts/new_twin.py wrote. Write {NAME}'s README: what it "
        f"is, its invariants, and which numbers are sourced, illustrative or unpublished."
    )


def test_placeholder_description_is_still_todo():
    index = REPO / "components.json"
    assert index.exists(), "PLACEHOLDER: no components.json at the repository root; register the twin"
    mine = [c for c in json.loads(index.read_text())["components"] if c["name"] == NAME]
    assert mine, (
        f"PLACEHOLDER: {NAME} is not in components.json. Add its EDITORIAL row in "
        f"scripts/gen_components.py and run the script."
    )
    assert not mine[0]["description"].startswith('TODO'), (
        f"PLACEHOLDER: {NAME}'s one-line description is still the stub. Write it in the EDITORIAL "
        f"table of scripts/gen_components.py, then run gen_components.py and gen_docs.py."
    )
