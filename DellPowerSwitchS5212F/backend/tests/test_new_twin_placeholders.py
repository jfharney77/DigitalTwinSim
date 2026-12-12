"""Placeholders left by scripts/new_twin.py. Every test here fails on purpose.

DellPowerSwitchS5212F was generated on 2026-12-10 as a renamed copy of DellPowerSwitchS5448F. Until the work
below is done it makes DellPowerSwitchS5448F's claims under a new name, and these tests
keep it from being shipped that way. Each one says what to do. Delete this file
when none of them fails; do not weaken them one at a time.
"""

from __future__ import annotations

import hashlib
import json
import pathlib

import pytest

NAME = 'DellPowerSwitchS5212F'
TEMPLATE = 'DellPowerSwitchS5448F'
SIGNATURE_PLACEHOLDER = 'placeholder-dell-power-switch-s5212-f-signature-step'
README_MARKER = '<!-- new_twin.py: generated stub. Delete this line when the README is written. -->'

BACKEND = pathlib.Path(__file__).resolve().parent.parent
TWIN = BACKEND.parent
REPO = TWIN.parent

#: sha256 of each content module as it was copied from the template.
COPIED = {
    "engine.py": "051fdca2aa0c551f73ebce8fdbc190c30424e2b4093f2971279298388a1f8bb1",
    "anatomy.py": "09463b720e7496eb2db0c871e38a18c489be9b5175a473d34393687c135cd4a9",
    "catalog.py": "0e1ff294d8349e8e50453e14b3f1ec4ce2448b277301b5b1e7dcdec024b402bc",
    "usecases.py": "f0cbc72870481e0cb4bbea58ecab357a6b25ef69703b4b95d10a37c1eabfc454",
    "tour.py": "873b0cf464e7c49f051c50f20a940074f9fe2d14defd8f50098be5d22ce194ed"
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
