"""frontend/test/authorityGlyphs.test.ts draws from these files (DCI-171)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.anatomy import ANATOMY
from app.doublefault import simulate_double_fault
from app.engine import simulate

FIXTURES = Path(__file__).parents[2] / "frontend" / "test" / "fixtures"


def _read(name: str):
    return json.loads((FIXTURES / f"{name}.json").read_text())


def test_anatomy_fixture_is_the_map():
    anatomy = ANATOMY.model_dump(by_alias=True)
    fixture = _read("anatomy")
    assert {k: anatomy[k] for k in ("name", "width", "height")} == {
        k: fixture[k] for k in ("name", "width", "height")
    }
    assert [{k: r[k] for k in ("id", "kind", "label", "x", "y", "w", "h")}
            for r in anatomy["regions"]] == fixture["regions"]


@pytest.mark.parametrize("name,sim", [("trace", simulate), ("double-fault", simulate_double_fault)])
def test_trace_fixtures_are_the_engines(name, sim):
    fixture = _read(name)
    states = [s.model_dump(by_alias=True) for s in sim()]
    assert [{k: s[k] for k in row} for s, row in zip(states, fixture)] == fixture
    assert len(states) == len(fixture)
