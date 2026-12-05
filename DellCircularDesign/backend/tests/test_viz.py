"""The drawing declarations (app/viz.py) hold against the trace they name.

``assert_viz`` checks that every field the shared chart components are told
to draw exists and is a number on every step, that a ledger node's own total
equals the sum of its bands, and that a stacked chart sums to its total."""

from fastapi.testclient import TestClient

from twinkit.viz import assert_viz

from app.main import app as api


def _response() -> dict:
    return TestClient(api).get("/api/lifecycle").json()


def test_viz_declarations_hold_on_every_step():
    assert_viz(_response())


def test_each_hero_counter_holds_its_expected_value_on_every_step():
    """A hero counter is declared with the value it exists to hold, and the
    happy path never moves it."""
    response = _response()
    for hero in response["viz"]["heroCounters"]:
        for step in response["trace"]:
            assert step[hero["field"]] == hero["expected"], hero["field"]


def test_the_one_computed_band_is_the_mass_not_yet_recovered():
    """Three bands are trace fields. The fourth, mass still in the product, is
    the cohort less those three. It must be the whole cohort before recovery
    and exactly zero from recovery on: the engine's conservation identity,
    ``reused + reclaimed + lost == mass``, with no tolerance."""
    response = _response()
    trace = response["trace"]
    rows = response["viz"]["ledgers"][0]["rows"]
    computed = [r for r in rows if r.get("values") is not None]
    assert len(computed) == 1 and all(r["field"] for r in rows if r not in computed)
    values = computed[0]["values"]
    recover = next(i for i, s in enumerate(trace) if s["phase"] == "recover")
    for i, step in enumerate(trace):
        assert values[i] == (step["massKg"] if i < recover else 0), i
    assert trace[-1]["lostKg"] > 0


def test_the_trace_is_unchanged_by_the_declaration():
    """viz is additive: every level serves the same declaration and the trace
    keeps its steps."""
    client = TestClient(api)
    base = client.get("/api/lifecycle").json()
    for level in (1, 5):
        other = client.get("/api/lifecycle", params={"level": level}).json()
        assert other["viz"] == base["viz"]
        assert len(other["trace"]) == len(base["trace"])
