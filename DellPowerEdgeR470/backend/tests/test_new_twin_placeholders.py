"""Placeholders left by scripts/new_twin.py. Every test here fails on purpose.

DellPowerEdgeR470 was generated on 2026-12-10 as a renamed copy of DellPowerEdgeR670. Until the work
below is done it makes DellPowerEdgeR670's claims under a new name, and these tests
keep it from being shipped that way. Each one says what to do. Delete this file
when none of them fails; do not weaken them one at a time.
"""

from __future__ import annotations

import hashlib
import json
import pathlib

import pytest

NAME = 'DellPowerEdgeR470'
TEMPLATE = 'DellPowerEdgeR670'
SIGNATURE_PLACEHOLDER = 'placeholder-dell-power-edge-r470-signature-step'
README_MARKER = '<!-- new_twin.py: generated stub. Delete this line when the README is written. -->'

BACKEND = pathlib.Path(__file__).resolve().parent.parent
TWIN = BACKEND.parent
REPO = TWIN.parent

#: sha256 of each content module as it was copied from the template.
COPIED = {
    "engine.py": "7e00ac2b2f92945b8ff05c23cb7c84197ef9fda665553a065adbf551c620bfa6",
    "anatomy.py": "1bddfb623860c1edfcf8b1cbe7b749a72ce493e88126e8a5e3fe514199595ab5",
    "catalog.py": "bd2f9fc87e41ce9dae8d77780e79003cfcce560ff00c6873297575d183695782",
    "usecases.py": "f4bdff57c1f72e2d57413d2239b9126c74b4c3985a72378b4d8f8750c6c4b506",
    "tour.py": "9a4507067d9c4dc3a7a4f52598fe1fb30bcc08bd139bdf8cb526e40a1185d728"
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
