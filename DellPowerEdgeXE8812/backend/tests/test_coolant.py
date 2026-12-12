"""The coolant's properties come from the shared table (DCI-125)."""

from __future__ import annotations

import ast
import inspect

import pytest

from twinkit import fluids

from app import engine

#: What the engine typed until December 2026: kg/L and J/(kg·K).
FORMER_DENSITY_KG_PER_L, FORMER_CP_J_PER_KG_K = 1.02, 3800.0


def test_the_properties_are_the_tables_printed_row():
    assert engine.COOLANT_FLUID is fluids.DOWFROST_30V
    row = next(r for r in fluids.DOWFROST_30V.rows
               if r.t_c == engine.COOLANT_DESIGN_TEMP_C)
    assert engine.COOLANT_DENSITY_KG_PER_L == pytest.approx(row.rho_kg_m3 / 1000, rel=1e-12)
    assert engine.COOLANT_CP_J_PER_KG_K == pytest.approx(row.cp_kj_kg_k * 1000, rel=1e-12)
    assert (engine.COOLANT_DENSITY_KG_PER_L, round(engine.COOLANT_CP_J_PER_KG_K)) == (1.01956, 3903)


def test_the_engine_types_no_coolant_property():
    """Neither constant is bound to a written number."""
    tree = ast.parse(inspect.getsource(engine))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id in
                ("COOLANT_DENSITY_KG_PER_L", "COOLANT_CP_J_PER_KG_K")
                for t in node.targets):
            assert any(isinstance(n, ast.Attribute) and n.attr in ("rho", "cp")
                       for n in ast.walk(node.value)), ast.unparse(node)


def test_the_rise_is_within_three_percent_of_the_typed_figures():
    """The same heat in the same flow, with the former figures and with the
    table's: the rise moves by the ratio of the two heat capacities per
    litre, and by less than 3 %."""
    former = FORMER_DENSITY_KG_PER_L * FORMER_CP_J_PER_KG_K
    now = engine.COOLANT_DENSITY_KG_PER_L * engine.COOLANT_CP_J_PER_KG_K
    assert abs(former / now - 1.0) < 0.03
    assert now / 1000 == pytest.approx(3.979, abs=5e-4)
