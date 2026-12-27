"""The fixture the per-pin panel's unit tests read (frontend/test/
pinGlyphs.test.ts) is the engine's sharing table, as the API serves it. The
panel draws these amps and recomputes none of them (DCI-364), so the heat
ratios its tests pin are derived here once more from the engine's figures."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.engine import PIN_RATING_A, RAIL_VOLTS, sharing_table, simulate
from app.main import app as api

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "sharing.json"


def test_the_fixture_is_the_engines_sharing_table():
    rows = [r.model_dump(by_alias=True) for r in sharing_table()]
    assert json.loads(FIXTURE.read_text()) == rows
    assert TestClient(api).get("/api/power").json()["sharing"] == rows


def test_the_figures_the_panel_draws():
    even, uneven = sharing_table()
    assert even.pin_amps == [7.82] * 6
    assert uneven.pin_amps == [19.85, 19.85, 1.8, 1.8, 1.8, 1.8]
    assert even.connector_amps == uneven.connector_amps == 46.92
    assert even.connector_watts == uneven.connector_watts == 563
    assert round(even.connector_watts / RAIL_VOLTS, 2) == 46.92
    assert PIN_RATING_A == 9.2
    assert (even.pins_over_rating, uneven.pins_over_rating) == (0, 2)
    assert not even.visible_to_the_card and not uneven.visible_to_the_card
    assert round(uneven.max_pin_amps / PIN_RATING_A, 2) == 2.16
    assert round(even.max_pin_amps / PIN_RATING_A, 2) == 0.85


def test_the_heat_ratios_the_panel_quotes():
    """I squared, equal wire resistance: each wire against the even share."""
    even, uneven = sharing_table()
    share = even.pin_amps[0]
    heat = [(a / share) ** 2 for a in uneven.pin_amps]
    assert round(heat[0], 2) == 6.44 and round(heat[2], 3) == 0.053
    assert round(sum(heat) / 6, 2) == 2.18
    # The contacts themselves heat less when uneven: the two that carry the
    # current are the good ones. Watts, from the illustrative milliohms.
    def contact_watts(row):
        return sum(a * a * r / 1000 for a, r in zip(row.pin_amps, row.contact_milliohms))
    assert round(contact_watts(even), 2) == 2.20
    assert round(contact_watts(uneven), 2) == 0.93


def test_the_panel_is_live_on_exactly_the_full_load_steps():
    """The panel fills its bars when a step's connector watts are the sharing
    rows'; on the default trace that is the full and sustained steps."""
    full = sharing_table()[0].connector_watts
    trace = simulate()
    assert [s.phase for s in trace if s.connector_watts == full] == ["full", "sustained"]
    assert [s.phase for s in trace if s.connector_watts == 0] == ["seated", "cabled", "power", "sense"]
