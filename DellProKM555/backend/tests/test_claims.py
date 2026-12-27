"""The claims page (app/claims.py): Dell's sentence, the currents it implies
and the two tables, each held to app/load.py."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import cells, load
from app.claims import CLAIMS
from app.leveling import LEVELS
from app.main import app as api


def test_dells_sentence_and_footnote_are_quoted():
    assert CLAIMS.dell_text == "Up to 36 months of battery life"
    assert CLAIMS.dell_footnote.startswith("Based on Dell analysis of battery life usage model")
    assert CLAIMS.source_url == cells.PRODUCT_PAGE and CLAIMS.read_on == cells.READ_ON


def test_one_claim_is_two_currents():
    kb, mouse = CLAIMS.implied
    assert (kb.id, mouse.id) == ("keyboard", "mouse")
    assert kb.implied_ua == pytest.approx(41.8, abs=0.05)
    assert mouse.implied_ua == pytest.approx(95.1, abs=0.05)
    assert mouse.implied_ua / kb.implied_ua == pytest.approx(2500 / 1100)
    # The default desk: the keyboard inside its allowance, the mouse just over.
    assert kb.default_ua < kb.implied_ua and kb.default_months > load.CLAIM_MONTHS
    assert mouse.default_ua > mouse.implied_ua and mouse.default_months < load.CLAIM_MONTHS
    for row in (kb, mouse):
        assert "(Dell)" in row.cells and "(estimate)" in row.cells


def test_the_keyboard_table_is_the_specs_and_two_more():
    rows = {r.id: r for r in CLAIMS.keyboard}
    assert list(rows) == ["default", "double-keystrokes", "awake-weekends", "seven-days",
                          "twelve-hours", "double-awake-current"]
    assert [round(rows[k].months, 1) for k in
            ("default", "double-keystrokes", "seven-days", "double-awake-current")] == [37.2, 36.3, 27.5, 19.8]
    assert rows["default"].change == 0.0 and rows["default"].meets_claim
    assert -0.03 < rows["double-keystrokes"].change < 0 and rows["double-keystrokes"].meets_claim
    assert rows["awake-weekends"].typing_days == 5 and rows["awake-weekends"].active_days == 7
    assert rows["awake-weekends"].months == pytest.approx(27.7, abs=0.05)
    assert not rows["seven-days"].meets_claim
    for r in CLAIMS.keyboard:
        assert r.months == pytest.approx(load.keyboard_months(
            r.awake_h, r.keystrokes, r.active_days, r.awake_ua, typing_days=r.typing_days))


def test_the_mouse_table_is_the_specs():
    assert [(r.move_h, round(r.months, 1)) for r in CLAIMS.mouse] == [
        (0.25, 50.6), (0.5, 34.8), (1.0, 21.5), (2.0, 12.1)]
    assert [r.meets_claim for r in CLAIMS.mouse] == [True, False, False, False]
    assert [r.label for r in CLAIMS.mouse] == [
        "15 minutes a day", "30 minutes a day", "1 hour a day", "2 hours a day"]
    assert CLAIMS.mouse[-1].cells_per_year == pytest.approx(0.989, abs=0.001)


def test_the_break_even_figures():
    assert CLAIMS.kb_awake_h_for_claim == pytest.approx(8.3, abs=0.05)
    assert CLAIMS.mouse_move_h_for_claim == pytest.approx(0.47, abs=0.005)
    assert CLAIMS.keystroke_share == pytest.approx(0.0245, abs=0.0005)
    assert CLAIMS.keystrokes_per_awake_hour == 45_000


def test_every_constant_is_served_with_whose_it_is():
    rows = {c.id: c for c in CLAIMS.constants}
    assert set(rows) == {c.id for c in load.CONSTANTS}
    assert {k for k, v in rows.items() if v.origin == "dell"} == {
        "claim-months", "keyboard-cells", "mouse-cells"}
    assert rows["days-per-month"].origin == "definition"
    assert rows["kb-awake"].value == "150 µA" and rows["kb-awake"].origin == "estimate"
    assert rows["boost-eta"].value == "85%" and rows["keystrokes"].value == "10,000"
    assert rows["aaa-mah"].value == "1,100 mAh" and rows["move-h"].value == "0.5 h"
    for c in CLAIMS.constants:
        assert c.estimated == (c.origin == "estimate"), c.id


def test_what_is_left_out_is_said():
    text = CLAIMS.not_modelled
    assert "self-discharge" in text and "cut-off" in text and "1.5 V" in text


def test_the_endpoint_serves_every_level_with_the_same_numbers():
    client = TestClient(api)
    seen = {}
    for level in LEVELS:
        r = client.get(f"/api/claims?level={level}")
        assert r.status_code == 200
        seen[level] = r.json()
    numbers = lambda body: (
        [(r["id"], r["months"]) for r in body["keyboard"]],
        [(r["id"], r["months"]) for r in body["mouse"]],
        [(r["id"], r["impliedUa"]) for r in body["implied"]],
        body["kbAwakeHForClaim"], body["mouseMoveHForClaim"],
    )
    assert all(numbers(seen[level]) == numbers(seen[3]) for level in LEVELS)
    assert seen[1]["intro"] != seen[3]["intro"] != seen[5]["intro"]
    assert set(seen[3]) >= {"dellText", "dellFootnote", "impliedNote", "keyboardNote",
                            "mouseNote", "notModelled", "sourceUrl", "readOn"}
