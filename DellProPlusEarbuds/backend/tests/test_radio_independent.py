"""The radio page's fade counts against a second implementation (DCI-233).

``tools/earbud_fade_tables.py`` (a sum of waves, crossings on the complex
signal) made ``radio_tables.py``. ``tools/earbud_fade_check.py`` shares no
code with it: shaped noise through an inverse transform, crossings on the
sampled power, and the closed forms."""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import pytest

from app import radio_tables as t
from app.radio import lcr_afd

TOOLS = Path(__file__).resolve().parents[3] / "tools"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, TOOLS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tables = _load("earbud_fade_tables")
check = _load("earbud_fade_check")


def test_the_committed_tables_come_from_the_tool():
    got = tables.block(0)
    for looks in tables.LOOKS:
        assert tuple(map(tuple, got[looks])) == t.FIRST_BLOCK[looks]
    assert tables.strip() == (list(t.STRIP_ONE_LOOK), list(t.STRIP_BEST_OF_FOUR))
    assert (tables.MARGINS_DB, tables.U_GRID, tables.cycles(tables.BLOCKS)) == (
        t.MARGINS_DB, t.U_GRID, t.CYCLES)


def test_two_simulations_agree():
    """Every cell with enough fades in both, within 4.5 standard errors."""
    margins = (2, 6, 8, 10, 15, 18)
    us = (0.0488, 0.0977, 0.3907, 0.4883)
    counts, watched = check.run(12, margins, us)
    compared = 0
    for looks in (1, 4):
        for u in us:
            for d in margins:
                a = t.COUNTS[looks][t.U_GRID.index(u)][t.MARGINS_DB.index(d)]
                b = counts[looks][u, d]
                if min(a, b) < 40:
                    continue
                ratio = (b / watched[looks]) / (a / t.CYCLES[looks])
                # Fades inside one block are not independent; allow 2% more.
                assert abs(ratio - 1) < 4.5 * math.sqrt(1 / a + 1 / b) + 0.02, (looks, u, d, ratio)
                compared += 1
    assert compared >= 20


@pytest.mark.parametrize("u, margin", [
    (0.0407, 18), (0.0814, 21), (0.0977, 21), (0.0977, 24), (0.1221, 24), (0.1953, 27)])
def test_deep_fades_follow_the_deep_fade_law(u, margin):
    """The exact limit for a strong signal, to within 30% where it applies."""
    n = t.COUNTS[1][t.U_GRID.index(u)][t.MARGINS_DB.index(margin)]
    law = check.crossing_rate(margin) * check.deep_fade_tail(u, margin)
    assert n / t.CYCLES[1] == pytest.approx(law, rel=0.30)


@pytest.mark.parametrize("margin", [0, 3, 10, 20, 30])
@pytest.mark.parametrize("looks", [1, 2, 4])
def test_both_closed_forms_are_the_same(margin, looks):
    lcr, afd = lcr_afd(margin, 1.0, looks)
    assert lcr == pytest.approx(check.crossing_rate(margin, looks))
    assert afd == pytest.approx(check.mean_fade(margin, looks))
