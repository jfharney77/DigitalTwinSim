"""Placeholders left by scripts/new_twin.py. Every test here fails on purpose.

DellPowerEdgeR660xs was generated on 2026-12-10 as a renamed copy of DellPowerEdgeR360. Until the work
below is done it makes DellPowerEdgeR360's claims under a new name, and these tests
keep it from being shipped that way. Each one says what to do. Delete this file
when none of them fails; do not weaken them one at a time.
"""

from __future__ import annotations

import hashlib
import json
import pathlib

import pytest

NAME = 'DellPowerEdgeR660xs'
TEMPLATE = 'DellPowerEdgeR360'
SIGNATURE_PLACEHOLDER = 'placeholder-dell-power-edge-r660xs-signature-step'
README_MARKER = '<!-- new_twin.py: generated stub. Delete this line when the README is written. -->'

BACKEND = pathlib.Path(__file__).resolve().parent.parent
TWIN = BACKEND.parent
REPO = TWIN.parent

#: sha256 of each content module as it was copied from the template.
COPIED = {
    "engine.py": "dd02d654e83e8513f0567fbcbac16964e940f117ed31e830f7cb9f6c7eff7992",
    "anatomy.py": "55033c052015bd58cd6501bfb64664291c1967d645ae52a7fe9125ed3258bb58",
    "catalog.py": "8e14a4433a9cf2136c87b6c45503b55556dfaa1ba7f5deaf0d27beddb9f88228",
    "usecases.py": "739630ccd1a4c5b03b4b4cd21a51b6963840df53829dad5d8932a90de6c4a698",
    "tour.py": "fe44955e732faca21010c2029b2a7d68fcbd0ca837f1a1b122d490ac32cdc86f"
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
