"""Dell's tables as data: sourced, transcribed as read, and read by pure
functions."""

from __future__ import annotations

import pytest

import app.rules
from app.rules import (
    CLASSES,
    CONFIGS,
    CROSSINGS,
    MATRIX,
    TDPS,
    classes_allowed,
    extended_rating_worth_c,
    meeting_altitude_m,
    table_max_c,
)
from twinkit.testing import assert_engine_is_pure, assert_matrix_sourced


def test_the_rules_module_is_pure():
    assert_engine_is_pure(app.rules)


def test_every_cell_and_class_names_its_source():
    assert_matrix_sourced(MATRIX)


def test_the_classes_and_slopes_are_the_manuals():
    assert [(c.id, c.max_c, c.derate_above_m, c.derate_m_per_c) for c in CLASSES] == [
        ("A2", 35, 900, 300), ("A3", 40, 900, 175), ("A4", 45, 900, 125)]


def test_the_lines_meet_where_the_arithmetic_says():
    assert meeting_altitude_m("A2", "A3") == pytest.approx(3000.0)
    assert meeting_altitude_m("A2", "A4") == pytest.approx(3042.857, abs=1e-3)
    assert meeting_altitude_m("A3", "A4") == pytest.approx(3087.5)
    assert [c[:2] for c in CROSSINGS] == [("A2", "A3"), ("A2", "A4"), ("A3", "A4")]


def test_a4_needs_no_backplane_and_135_w_or_less():
    for c in CONFIGS:
        for t in TDPS:
            if "A4" in classes_allowed(c.id, t):
                assert c.id == "none" and t <= 135


def test_a3_limits():
    assert max(t for t in TDPS if "A3" in classes_allowed("none", t)) == 185
    for c in CONFIGS:
        if c.backplane and not c.rear:
            assert max(t for t in TDPS if "A3" in classes_allowed(c.id, t)) == 150, c.id
        if c.rear:
            assert all(classes_allowed(c.id, t) in ([], ["A2"]) for t in TDPS), c.id


def test_the_150_to_165_trade_in_the_8x25_cage():
    for h, want in ((0, 5.0), (1600, 3.33), (3000, 0.0)):
        assert round(extended_rating_worth_c("8x25-sas3", 150, h), 2) == want
        assert extended_rating_worth_c("8x25-sas3", 165, h) == 0.0


def test_the_table_rows_as_read():
    assert [table_max_c("none", t) for t in TDPS] == [45, 45, 40, 40, 40, 35, 35, 35]
    assert table_max_c("4x35", 225) is None
    assert [table_max_c("10x25-nvme-rear", t) for t in TDPS] == [35, 35, 35, 35, 35, 30, 30, 30]


def test_every_thermal_cell_is_marked_summarised():
    for row in MATRIX.parts.values():
        for cell in row.values():
            assert "summarised" in cell.table, cell
    for cell in MATRIX.ceilings.values():
        assert "summarised" in cell.table
