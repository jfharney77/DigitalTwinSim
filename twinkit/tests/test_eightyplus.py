"""``twinkit.eightyplus``: the shared 80 PLUS efficiency table (DCI-275)."""

from __future__ import annotations

import pytest

import twinkit.eightyplus as ep
from twinkit import psu
from twinkit.eightyplus import CERTIFIED, GRADES, INPUTS, SOURCE, SUGGESTED, SupplyCurve
from twinkit.testing import assert_engine_is_pure

LOADS = (0.20, 0.50, 1.00)


def test_the_table_says_where_it_came_from():
    for field in SOURCE._fields:
        assert getattr(SOURCE, field).strip(), field
    assert SOURCE.url == "https://www.clearesult.com/80plus/80plus-psu-ratings-explained"
    assert "2026-12-19" in SOURCE.read
    assert "suggested" in SOURCE.note


def test_the_rows_are_the_printed_ones():
    """Eight rows as the page prints them, in percent at 5 / 10 / 20 / 50 / 100 %."""
    printed = {
        ("bronze", "115v-internal"): (None, None, 82, 85, 82),
        ("gold", "115v-internal"): (None, None, 87, 90, 87),
        ("platinum", "115v-internal"): (None, None, 90, 92, 89),
        ("titanium", "115v-internal"): (None, 90, 92, 94, 90),
        ("gold", "230v-internal"): (None, None, 90, 92, 89),
        ("titanium", "230v-internal"): (None, 90, 93, 95, 91),
        ("platinum", "230v-redundant"): (None, None, 90, 94, 91),
        ("titanium", "230v-redundant"): (None, 90, 94, 96, 91),
        ("ruby", "230v-redundant"): (90, 91, 95, 96.5, 92),
    }
    for key, cells in printed.items():
        want = {x: pct / 100 for x, pct in zip((0.05, 0.10, 0.20, 0.50, 1.00), cells)
                if pct is not None}
        assert CERTIFIED[key] == want, key


def test_every_grade_has_a_row_at_every_input_but_one():
    missing = [(g, i) for g in GRADES for i in INPUTS if (g, i) not in CERTIFIED]
    assert missing == [("standard", "230v-redundant")]
    assert len(CERTIFIED) == 20
    with pytest.raises(KeyError, match="no Standard row"):
        ep.certified("standard", "230v-redundant")
    for row in CERTIFIED.values():
        assert set(LOADS) <= set(row)
        assert all(0.79 < y < 0.97 for y in row.values())


def test_the_rows_are_monotone_in_grade():
    """A higher grade never asks less at any load both grades certify."""
    for input in INPUTS:
        rows = [CERTIFIED[(g, input)] for g in GRADES if (g, input) in CERTIFIED]
        for low, high in zip(rows, rows[1:]):
            for x in set(low) & set(high):
                assert high[x] >= low[x], (input, x)
            assert any(high[x] > low[x] for x in LOADS)


def test_a_row_peaks_at_half_load():
    for key, row in CERTIFIED.items():
        assert row[0.50] >= row[0.20] and row[0.50] >= row[1.00], key


def test_the_suggested_figures_are_kept_apart():
    assert set(SUGGESTED) == {(g, "230v-redundant") for g in ("bronze", "silver", "gold", "platinum")}
    for key, row in SUGGESTED.items():
        assert set(row) == {0.10} and 0.10 not in CERTIFIED[key]
        assert row[0.10] < CERTIFIED[key][0.20]
    assert SUGGESTED[("platinum", "230v-redundant")] == {0.10: 0.88}


def test_twinkit_psu_s_115_volt_rows_are_this_table_s():
    """DCI-333's ``EIGHTY_PLUS_115V`` (percent) against the 115 V rows."""
    for tier, pts in psu.EIGHTY_PLUS_115V.items():
        assert {x: y / 100 for x, y in pts} == CERTIFIED[(tier, "115v-internal")]
        curve = SupplyCurve(tier, "115v-internal")
        for i in range(121):
            x = i / 100
            assert ep.efficiency(curve, x) * 100 == pytest.approx(
                psu.efficiency_percent(tier, x), rel=1e-12)


# --- curves -------------------------------------------------------------------

TITANIUM = SupplyCurve("titanium", "230v-redundant", light_load=((0.0, 0.85),),
                       light_load_source="estimate")


def test_points_are_light_load_then_the_row():
    assert ep.points(TITANIUM) == [(0.0, 0.85), (0.10, 0.90), (0.20, 0.94), (0.50, 0.96),
                                   (1.00, 0.91)]
    assert ep.points(SupplyCurve("platinum", "115v-internal")) == [
        (0.20, 0.90), (0.50, 0.92), (1.00, 0.89)]


def test_efficiency_is_the_chord_and_flat_beyond_the_ends():
    assert ep.efficiency(TITANIUM, 0.0) == 0.85
    assert ep.efficiency(TITANIUM, -1.0) == 0.85
    assert ep.efficiency(TITANIUM, 0.50) == 0.96
    assert ep.efficiency(TITANIUM, 0.35) == pytest.approx(0.95, rel=1e-12)
    assert ep.efficiency(TITANIUM, 0.75) == pytest.approx(0.935, rel=1e-12)
    assert ep.efficiency(TITANIUM, 1.2) == 0.91
    bare = SupplyCurve("gold", "115v-internal")
    assert ep.efficiency(bare, 0.05) == 0.87          # flat below 20 %: nothing certified


def _physics_app_interpolation(pts, load_fraction):
    """The function R760Thermal, MX7000, XR, Compute and Client each carry."""
    if load_fraction <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if load_fraction <= x1:
            f = (load_fraction - x0) / (x1 - x0)
            return y0 + f * (y1 - y0)
    return pts[-1][1]


#: The curves two twins typed, which the table reproduces exactly.
R760_THERMAL = [(0.0, 0.85), (0.10, 0.90), (0.20, 0.94), (0.50, 0.96), (1.00, 0.91)]
MX7000 = [(0.0, 0.85), (0.10, 0.88), (0.20, 0.90), (0.50, 0.94), (1.00, 0.91)]
MX7000_CURVE = SupplyCurve("platinum", "230v-redundant",
                           light_load=((0.0, 0.85), (0.10, 0.88)), light_load_source="estimate")


@pytest.mark.parametrize("typed,curve", [(R760_THERMAL, TITANIUM), (MX7000, MX7000_CURVE)])
def test_the_table_reproduces_a_typed_curve_bit_for_bit(typed, curve):
    assert ep.points(curve) == typed
    for i in range(0, 1201):          # the engines clamp at 1.2
        x = i / 1000
        assert ep.efficiency(curve, x) == _physics_app_interpolation(typed, x)


def test_mx7000_s_ten_percent_estimate_is_the_programme_s_suggested_figure():
    assert dict(MX7000)[0.10] == SUGGESTED[("platinum", "230v-redundant")][0.10]


def test_light_load_points_are_refused_when_they_are_not_light_load():
    with pytest.raises(ValueError, match="below the first certified load"):
        ep.points(SupplyCurve("titanium", "230v-redundant", light_load=((0.10, 0.88),),
                              light_load_source="estimate"))
    with pytest.raises(ValueError, match="below the first certified load"):
        ep.points(SupplyCurve("gold", "115v-internal", light_load=((0.10, 0.8), (0.05, 0.7)),
                              light_load_source="estimate"))
    with pytest.raises(ValueError, match="need a source"):
        ep.points(SupplyCurve("gold", "115v-internal", light_load=((0.0, 0.7),)))


def test_above_minimum_needs_a_reason_and_cannot_be_below():
    better = SupplyCurve("titanium", "230v-redundant", above_minimum=((1.00, 0.94),),
                         above_minimum_reason="estimate: a unit that beats its certificate")
    assert ep.points(better)[-1] == (1.00, 0.94)
    assert ep.efficiency(better, 1.0) == 0.94
    with pytest.raises(ValueError, match="needs a reason"):
        ep.points(better._replace(above_minimum_reason=""))
    with pytest.raises(ValueError, match="below the titanium minimum"):
        ep.points(better._replace(above_minimum=((1.00, 0.90),)))
    with pytest.raises(ValueError, match="not a certified load"):
        ep.points(better._replace(above_minimum=((0.75, 0.95),)))


# --- label against points -----------------------------------------------------

def test_one_curve_can_carry_two_honest_labels():
    """90 / 92 / 89 %: Platinum at 115 V and Gold at 230 V EU. PhysicsClient's
    'Gold-class' tower curve is this one."""
    client = [(0.0, 0.80), (0.10, 0.87), (0.20, 0.90), (0.50, 0.92), (1.00, 0.89)]
    assert ep.matching_rows(client) == [("platinum", "115v-internal"), ("gold", "230v-internal")]
    assert ep.check_points(client, "gold", "230v-internal") == []
    assert ep.check_points(client, "gold", "115v-internal") != []
    assert ep.matching_rows(R760_THERMAL) == [("titanium", "230v-redundant")]
    assert ("platinum", "230v-redundant") in ep.matching_rows(MX7000)


def test_the_titanium_class_curve_with_94_at_full_load_is_no_grade():
    """PhysicsCompute and PhysicsXR: 94 / 96 / 94 %. No row has it."""
    typed = [(0.0, 0.85), (0.10, 0.90), (0.20, 0.94), (0.50, 0.96), (1.00, 0.94)]
    assert ep.matching_rows(typed) == []
    wrong = ep.check_points(typed, "titanium", "230v-redundant")
    assert len(wrong) == 1 and "100% load" in wrong[0] and "above_minimum" in wrong[0]
    assert ep.check_points(typed, "titanium", "230v-redundant", above_minimum=(1.00,)) == []
    with pytest.raises(AssertionError, match="0.94 at 100% load"):
        ep.assert_supply_curve_certified(typed, "titanium", "230v-redundant")
    ep.assert_supply_curve_certified(R760_THERMAL, "titanium", "230v-redundant")


def test_check_points_names_each_fault():
    assert any("no point at 50%" in w for w in
               ep.check_points([(0.2, 0.90), (1.0, 0.89)], "platinum", "115v-internal"))
    assert any("(below it)" in w for w in
               ep.check_points([(0.2, 0.90), (0.5, 0.91), (1.0, 0.89)], "platinum", "115v-internal"))
    assert any("below the platinum minimum" in w for w in
               ep.check_points([(0.2, 0.90), (0.5, 0.91), (1.0, 0.89)], "platinum",
                               "115v-internal", above_minimum=(0.5,)))
    assert any("not a certified load" in w for w in
               ep.check_points([(0.2, 0.90), (0.5, 0.92), (1.0, 0.89)], "platinum",
                               "115v-internal", above_minimum=(0.75,)))


def test_the_module_is_pure():
    assert_engine_is_pure(ep)


# --- the audit: every typed curve is registered and equal to its row ---------

def _audit():
    import importlib.util
    import sys
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "tools" / "eighty_plus_audit.py"
    spec = importlib.util.spec_from_file_location("eighty_plus_audit", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["eighty_plus_audit"] = module
    spec.loader.exec_module(module)
    return module


def test_every_typed_curve_is_registered_and_equal_to_its_row():
    """``tools/eighty_plus_audit.py --check`` as a test."""
    audit = _audit()
    found = audit.audit()
    bad = audit.errors(found)
    assert not bad, "\n".join(
        f"{f.component}/{f.file}:{f.line} {f.name}: {'; '.join(f.wrong)}" for f in bad)
    # A registry row for a curve that is gone is a hole for a new one.
    assert {(f.component, f.file, f.name) for f in found} == set(audit.SITES)


def test_the_twins_that_moved_read_the_table():
    readers = set(_audit().readers())
    assert {("DellPowerEdgeR760Thermal", "constants.py"), ("PhysicsMX7000", "constants.py"),
            ("DellIDRAC", "prognostics.py"), ("DellProMaxTowerT2", "engine.py"),
            ("PhysicsClient", "constants.py"), ("PhysicsCompute", "constants.py"),
            ("PhysicsXR", "constants.py"), ("DellPowerEdgeT160", "engine.py"),
            ("DellProMaxSlim", "engine.py")} <= readers


def test_the_three_open_labels_are_listed_as_open():
    """They moved to the table with their served numbers unchanged (2026-12-26);
    the label is still the owner's to settle, so the audit keeps listing them."""
    audit = _audit()
    assert audit.open_items(audit.audit()) == []
    declared = audit.declarations()
    assert audit.declared_errors(declared) == []
    waiting = {(d.component, d.name) for d, _ in audit.open_declared(declared)}
    assert waiting == {("PhysicsClient", "PSU_SUPPLY"),
                       ("PhysicsCompute", "PSU_SUPPLY"),
                       ("PhysicsXR", "PSU_SUPPLY")}


def test_the_audit_reads_a_declaration_and_flags_a_stale_open_entry(monkeypatch):
    audit = _audit()
    found = audit.scan_declarations(
        "S = eightyplus.SupplyCurve(grade='titanium', input='230v-redundant',\n"
        "    above_minimum=((1.00, 0.94),), above_minimum_reason='x')", "Toy", "c.py")
    assert found == [audit.Declared("Toy", "c.py", 1, "S", "titanium", "230v-redundant", (1.0,))]
    monkeypatch.setattr(audit, "OPEN_DECLARED", {
        ("Toy", "c.py", "S"): audit.Site("platinum", "230v-redundant", (), "OPEN: x")})
    assert len(audit.declared_errors(found)) == 1
    monkeypatch.setattr(audit, "OPEN_DECLARED", {
        ("Toy", "c.py", "S"): audit.Site("titanium", "230v-redundant", (1.0,), "OPEN: x")})
    assert audit.declared_errors(found) == []
    assert "no such SupplyCurve" in audit.declared_errors([])[0]


@pytest.mark.parametrize("source", [
    "PSU_EFFICIENCY_CURVE = [(0.0, 0.85), (0.10, 0.90), (0.20, 0.94), (0.50, 0.96), (1.00, 0.94)]",
    "CURVE: tuple = ((0.20, 0.90), (0.50, 0.92), (1.00, 0.89))",
    "CURVES = {'gold': ((0.20, 87.0), (0.50, 90.0), (1.00, 87.0))}",
    "POINTS = [(20, 82), (50, 85), (100, 82)]",
    "SPECS = {'300W': PsuSpec('300 W', 'Bronze', 300, 1250, 4.6, 2.3, (82.0, 85.0, 82.0))}",
])
def test_the_audit_catches_an_unregistered_curve(source):
    found = _audit().scan_source(source, "Toy", "engine.py")
    assert len(found) == 1 and found[0].site is None
    assert "not registered" in found[0].wrong[0]


def test_the_audit_reads_percent_and_fractions_alike():
    audit = _audit()
    a = audit.scan_source("C = [(20, 82), (50, 85), (100, 82)]", "Toy", "e.py")[0]
    b = audit.scan_source("C = ((0.2, 0.82), (0.5, 0.85), (1.0, 0.82))", "Toy", "e.py")[0]
    c = audit.scan_source("S = Spec('x', (82.0, 85.0, 82.0))", "Toy", "e.py")[0]
    assert a.points == b.points == c.points == ((0.2, 0.82), (0.5, 0.85), (1.0, 0.82))


def test_the_audit_fails_a_registered_curve_that_leaves_its_row(monkeypatch):
    audit = _audit()
    monkeypatch.setitem(audit.SITES, ("Toy", "engine.py", "CURVE"),
                        audit.Site("platinum", "115v-internal", (), "agrees"))
    good = audit.scan_source("CURVE = [(0.20, 0.90), (0.50, 0.92), (1.00, 0.89)]", "Toy", "engine.py")
    assert good[0].wrong == ()
    bad = audit.scan_source("CURVE = [(0.20, 0.90), (0.50, 0.92), (1.00, 0.91)]", "Toy", "engine.py")
    assert len(bad[0].wrong) == 1 and "100% load" in bad[0].wrong[0]


@pytest.mark.parametrize("source", [
    "PSU_EFFICIENCY_CURVE = eightyplus.points(PSU_SUPPLY)",
    "efficiency_curve = ((0.10, 0.94), (0.50, 0.975), (1.00, 0.975))",      # no 20 % point
    "BATTERY_DISCHARGE_CURVE = [(0.0, 3.0), (0.2, 3.5), (0.5, 3.7), (1.0, 4.2)]",
    "CPU_LOAD = (0.2, 0.6, 1.0)",
    "FAN_CURVE = [(20, 20), (50, 45), (100, 100)]",
    "x = Psu('psu-360', '360 W Platinum', 360)",
    "LIMITS = Thermal('a', (35.0, 40.0, 45.0))",
])
def test_the_audit_leaves_everything_else_alone(source):
    assert _audit().scan_source(source, "Toy", "engine.py") == []
