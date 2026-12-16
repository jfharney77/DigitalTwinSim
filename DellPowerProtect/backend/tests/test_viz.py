"""The drawing declarations (app/viz.py) hold against the traces they name.

``assert_viz`` checks that every field the shared chart components are told
to draw exists and is a number on every step, that a ledger node's own total
equals the sum of its bands, and that a stacked chart sums to its total."""

from fastapi.testclient import TestClient

from twinkit.viz import assert_viz

from app.cleaning import SCENARIO_ID
from app.main import app as api


def _response(query: str = "") -> dict:
    return TestClient(api).get("/api/lifecycle" + query).json()


def test_viz_declarations_hold_on_every_step_of_the_happy_path():
    response = _response()
    assert_viz(response)
    assert response["viz"]["ledgers"] == []


def test_the_cleaning_scenario_draws_its_capacity_ledger():
    """Stored space equals live + reclaimable + the three kinds of held
    space on every step: the identity CleaningState documents, held here
    before it is drawn."""
    response = _response(f"?scenario={SCENARIO_ID}")
    assert_viz(response)
    ledger = response["viz"]["ledgers"][0]
    assert ledger["totals"][0]["field"] == "storedTb"
    assert len(ledger["rows"]) == 5


def test_the_encrypted_scenario_draws_its_stored_ledger():
    response = _response("?scenario=encrypted-nightly")
    assert_viz(response)
    assert len(response["viz"]["ledgers"][0]["rows"]) == 3


def test_the_declaration_carries_no_numbers_of_its_own():
    for query in ("", f"?scenario={SCENARIO_ID}", "?scenario=encrypted-nightly"):
        viz = _response(query)["viz"]
        for ledger in viz["ledgers"]:
            for group in ("rows", "totals"):
                for item in ledger[group]:
                    assert item["field"] and item.get("values") is None, item
