"""The drive failure tolerance planner (TI-139)."""

from __future__ import annotations

from fractions import Fraction

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import resiliency as r
from app.main import app

client = TestClient(app)
ROWS = r.resiliency(r.DEFAULT_DRIVES, r.DEFAULT_TOLERANCE).rows


def test_the_width_table_is_pinned():
    widths = {
        row.drives: (row.single.width, row.double.width if row.double else None)
        for row in ROWS
    }
    expected = {6: ("4+1", None)}
    expected.update({n: ("4+1", "4+2") for n in range(7, 10)})
    expected.update({10: ("8+1", "4+2")})
    expected.update({n: ("8+1", "8+2") for n in range(11, 19)})
    expected.update({n: ("8+1", "16+2") for n in range(19, 22)})
    assert widths == expected


def test_every_row_satisfies_the_usable_formula_exactly():
    for row in ROWS:
        for c in (row.single, row.double):
            if c is None:
                continue
            n = row.drives
            exact = Fraction(n - c.spare_drives, n) * Fraction(c.data, c.data + c.parity)
            assert r.usable_share(n, c.tolerance) == exact
            assert c.usable_share == float(exact)
            assert c.usable_drives == float(exact * n)
            assert c.spare_drives == 1
            assert c.data + c.parity + c.spare_drives <= n


def test_double_never_yields_more_than_single():
    for row in ROWS:
        if row.double:
            assert r.usable_share(row.drives, 2) <= r.usable_share(row.drives, 1)
            assert row.second_failure_cost_drives >= 0


def test_where_16_plus_2_is_legal_the_second_failure_is_free():
    wide = [row for row in ROWS if row.double and row.double.width == "16+2"]
    assert [row.drives for row in wide] == [19, 20, 21]
    for row in wide:
        assert row.single.parity_efficiency == row.double.parity_efficiency
        assert row.second_failure_cost_drives == 0
    assert all(
        row.second_failure_cost_drives > 0
        for row in ROWS
        if row.double and row.drives < 19
    )


def test_ten_drives():
    assert r.usable_share(10, 1) == Fraction(4, 5)
    assert r.usable_share(10, 2) == Fraction(3, 5)
    assert r.usable_share(11, 2) == Fraction(8, 11)


@pytest.mark.parametrize(
    "drives,tolerance,rule",
    [
        (5, 1, "Minimum drive rule"),
        (6, 2, "Minimum drive rule"),
        (22, 1, "Slot rule"),
        (10, 3, "Tolerance rule"),
        (10, 0, "Tolerance rule"),
    ],
)
def test_illegal_combinations_are_refused_with_the_rule_named(drives, tolerance, rule):
    response = client.get(f"/api/resiliency?drives={drives}&tolerance={tolerance}")
    assert response.status_code == 422
    assert rule in response.json()["detail"]


def test_the_endpoint_answers_the_selected_combination():
    body = client.get("/api/resiliency?drives=10&tolerance=2").json()
    assert body["selected"]["width"] == "4+2"
    assert len(body["rows"]) == 16
    novice = client.get("/api/resiliency?level=1").json()
    expert = client.get("/api/resiliency?level=5").json()
    assert novice["note"] != expert["note"]
    assert novice["rows"] == expert["rows"]


def test_step_nine_names_the_choice_and_carries_no_numbers():
    step = client.get("/api/poweron").json()["trace"][9]
    assert step["label"] == "Storage pool assembles"
    assert "tolerance" in step["description"]
    assert not any(ch.isdigit() for ch in step["description"])


def test_the_module_is_pure():
    assert_engine_is_pure(r)
