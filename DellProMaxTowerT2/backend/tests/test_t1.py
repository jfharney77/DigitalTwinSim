"""The Pro Precision 7 T1 (DCI-297): the spec's allowance table, the opt-in
turbo clamp, the Bronze-against-Platinum arithmetic, and that the route is
additive."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.t1 as t1
from app.engine import fit
from app.leveling import LEVELS
from app.main import app
from twinkit.testing import assert_deterministic, assert_engine_is_pure

client = TestClient(app)


def _cell(enforce: bool, supply: str, card: str, rest: int):
    row = next(r for r in t1.rows(enforce) if (r.supply_id, r.card_id) == (supply, card))
    return next(c for c in row.cells if c.rest_watts == rest)


def test_pure_and_deterministic():
    assert_engine_is_pure(t1)
    assert_deterministic(lambda: t1.t1_response(True))


@pytest.mark.parametrize("supply, card, allowance, held, refused", [
    # The spec's four rows at rest = 90 W.
    ("t1-psu-360", "none", 270, 0, False),
    ("t1-psu-360", "rtx-pro-4000", 125, 57, False),
    ("t1-psu-260", "none", 170, 12, False),
    ("t1-psu-260", "rtx-pro-4000", 25, 157, True),
])
def test_the_spec_table_at_rest_90(supply, card, allowance, held, refused):
    c = _cell(False, supply, card, 90)
    assert (c.allowance_watts, c.turbo_held_watts, c.refused) == (allowance, held, refused)


def test_the_50_watt_band():
    assert _cell(False, "t1-psu-360", "rtx-pro-4000", 50).allowance_watts == 165
    assert _cell(False, "t1-psu-260", "none", 50).turbo_held_watts == 0
    # Exactly base power: not refused at 50 W.
    c = _cell(False, "t1-psu-260", "rtx-pro-4000", 50)
    assert c.allowance_watts == 65 and not c.refused


def test_reported_mode_counts_the_full_turbo_and_over_equals_held():
    for row in t1.rows(False):
        for c in row.cells:
            assert c.cpu_peak_watts == 182
            assert c.over_budget_watts == c.turbo_held_watts
            assert c.dc_watts == c.cpu_peak_watts + row.card_watts + c.rest_watts


def test_enforced_mode_clamps_to_the_allowance_never_below_base():
    for row in t1.rows(True):
        for c in row.cells:
            assert 65 <= c.cpu_peak_watts <= 182
            if c.refused:
                assert c.cpu_peak_watts == 65
                assert c.over_budget_watts == 65 - c.allowance_watts > 0
            else:
                assert c.over_budget_watts == 0
                assert c.cpu_peak_watts == min(182, c.allowance_watts)
    refused = _cell(True, "t1-psu-260", "rtx-pro-4000", 90)
    assert refused.over_budget_watts == 40


def test_enforcement_changes_nothing_but_the_processor_and_what_follows():
    for off, on in zip(t1.rows(False), t1.rows(True)):
        for a, b in zip(off.cells, on.cells):
            assert (a.allowance_watts, a.turbo_held_watts, a.refused) == (
                b.allowance_watts, b.turbo_held_watts, b.refused)
            assert b.cpu_peak_watts <= a.cpu_peak_watts


def test_presets_and_the_t2_comparison():
    by_id = {p.id: p for p in t1.presets(False)}
    assert by_id["t1-ai-max"].cell.turbo_held_watts == 57
    assert by_id["t1-office"].cell.turbo_held_watts == 0  # 121 W turbo in 170 W
    assert by_id["t1-office"].cpu_turbo_watts == 121
    # Dell lists this build; Intel's turbo for the 265 was not read.
    cad = by_id["t1-cad"]
    assert (cad.cpu_name, cad.allowance_watts) == ("Core Ultra 7 265", 220)
    assert cad.cpu_turbo_watts is None and cad.cell is None
    for p in by_id.values():
        if p.cell is not None:
            assert p.allowance_watts == p.cell.allowance_watts
    cmp = t1.comparison(False).cell
    assert (cmp.allowance_watts, cmp.turbo_held_watts, cmp.dc_watts, cmp.headroom_watts) == (265, 0, 417, 83)


def test_the_reported_ledger_is_the_t2s_own_fit_test():
    """Same chip and card on the T2's 360 W and 500 W supplies, by fit()."""
    small = _cell(False, "t1-psu-360", "rtx-pro-4000", 90)
    t2_small = fit("psu-360", "ultra9-285", "rtx-pro-4000")
    assert (small.dc_watts, small.over_budget_watts) == (t2_small.peak_dc_watts, t2_small.over_budget_watts) == (417, 57)
    t2_large = fit("psu-500", "ultra9-285", "rtx-pro-4000")
    assert t1.comparison(False).cell.headroom_watts == t2_large.headroom_watts == 83


def test_card_watts_are_nvidias_figures():
    assert {c.id: c.watts for c in t1.CARDS} == {
        "none": 0, "rtx-a400": 50, "rtx-a1000": 50, "rtx-2000-ada": 70,
        "rtx-pro-2000": 70, "rtx-pro-4000": 145}


def test_only_the_145_watt_card_on_260_watts_is_refused():
    assert [(r.supply_id, r.card_id, c.rest_watts) for r in t1.rows(False) for c in r.cells if c.refused] == [
        ("t1-psu-260", "rtx-pro-4000", 90)]


def test_bronze_against_platinum_at_150_watts():
    e = t1.efficiency_comparison()
    assert abs(e.platinum_wall_watts - 164) <= 1 and abs(e.bronze_wall_watts - 177) <= 1
    assert (e.platinum_wall_watts, e.bronze_wall_watts) == (164.0, 177.4)
    assert (e.platinum_load_percent, e.bronze_load_percent) == (41.7, 57.7)
    assert (e.difference_watts, e.kwh_per_year) == (13.4, 26.8)
    # The 80 PLUS minimums, not a typed copy.
    assert t1.supply_efficiency("bronze", 0.5) == 0.85
    assert t1.supply_efficiency("platinum", 0.5) == 0.92
    assert t1.supply_efficiency("bronze", 0.1) is None


def test_the_notes_quote_the_computed_figures():
    e = t1.efficiency_comparison()
    from app.leveling import registry
    variants = registry()[t1.NOTES]
    assert "164.0" in variants[4] and "177.4" in variants[4] and "26.8" in variants[4]
    assert f"{round(e.platinum_wall_watts)} W" in t1.NOTES


def test_estimates_and_quotes_are_labelled():
    facts = {f.label: f for f in t1.FACTS}
    assert facts["Rest of the machine"].estimated
    assert "not re-read" in facts["Supplies"].source
    assert "not re-read" in facts["Core Ultra 9 285"].source
    for f in t1.FACTS:
        if not f.estimated and "not re-read" not in f.source:
            assert "2026-12-26" in f.source and f.url, f.label


def test_route_default_is_reported_and_enforce_is_opt_in():
    base = client.get("/api/t1").json()
    assert base["enforce"] is False
    assert client.get("/api/t1?enforce=false").json() == base
    on = client.get("/api/t1?enforce=true").json()
    assert on["enforce"] is True and on["rule"] != base["rule"]
    for level in LEVELS:
        body = client.get(f"/api/t1?level={level}&enforce=true").json()
        assert body["intro"] and body["rule"] and body["notes"]


def test_the_budget_answer_is_untouched_by_the_t1():
    body = client.get("/api/budget").json()
    assert not any(r["psuId"].startswith("t1-") for r in body["matrix"])
