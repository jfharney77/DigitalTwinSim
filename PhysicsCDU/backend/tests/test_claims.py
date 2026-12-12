"""The page's ordering words, checked (DCI-100, step 5).

``tools/claim_lint.py`` finds three ordering words in PhysicsCDU's prose,
all the same "warmest", and none of them orders anything in a run: each
repeats Dell's rating for the C7000, the warmest facility water the unit is
stated to accept. A rating has no trace to rank, so there is no ``Claim``
for ``assert_claims`` to run, and the three sentences sit in
``tools/claim_lint_allow.json`` as quotes of a vendor statement.

What can be checked is that the words and the engine agree on the number:
the sentences say 40 °C, the rating constant is 40 °C and sourced, the
scenarios that quote the rating step the water to exactly that value, the
engine's rated-limit countdown ends there, and validation says one degree
above it that the product is not rated for it. If Dell's figure moves,
these fail before the prose is stale.

The twin's other ordering-shaped facts (which bank trips first, which
limit ends a ride-through first) are pinned by number in
``test_model_data.py`` and ``test_ridethrough.py``, and which bank of the
manifold runs highest in ``test_manifold.py`` (DCI-068); their sentences use
no word the lint looks for.
"""

from __future__ import annotations

import pytest

from app.constants import CONSTANTS, value as C
from app.engine import simulate
from app.leveling import registry
from app.models import Scenario
from app.presets import GUIDED_SCENARIOS
from app.validation import validate

GUIDED = {g.id: g for g in GUIDED_SCENARIOS}

# The three sentences claim_lint reports, by scenario, as they stand.
RATING_SENTENCES = {
    "warm-water-day": (
        "That is the warmest water this cooling box is sold for.",
        "the warmest water Dell states the C7000 accepts",
    ),
    "chillers-stop": (
        "the warmest water Dell says this unit accepts: 8.6 minutes",
    ),
}


def _texts(scenario_id: str) -> list[str]:
    """Every reading level of a guided scenario's narration."""
    out = []
    for standard in GUIDED[scenario_id].narration:
        out.append(standard)
        out.extend(registry().get(standard, {}).values())
    return [" ".join(t.split()) for t in out]


@pytest.mark.parametrize(
    "scenario_id,words",
    [(sid, w) for sid, ws in RATING_SENTENCES.items() for w in ws],
)
def test_the_rating_sentences_still_say_what_this_file_checks(scenario_id, words):
    assert any(words in t for t in _texts(scenario_id)), (scenario_id, words)


def test_the_rating_is_dells_figure_not_an_estimate():
    rated = CONSTANTS["c7000_max_facility_c"]
    assert rated.value == 40 and rated.unit == "°C" and not rated.estimated
    assert "dell.com" in rated.source and "40 degrees Celsius" in rated.source


def test_the_warm_day_steps_the_water_to_exactly_the_rating():
    sc = GUIDED["warm-water-day"].scenario
    steps = [e for e in sc.events if e.action == "set-facility-supply"]
    assert [e.value for e in steps] == [C("c7000_max_facility_c")]
    trace, _, _ = simulate(sc)
    assert max(s.fac_supply_c for s in trace) == C("c7000_max_facility_c")


def test_the_rated_countdown_ends_where_the_water_passes_the_rating():
    trace, _, summary = simulate(GUIDED["chillers-stop"].scenario)
    at = summary.facility_limit_at_s
    trip = GUIDED["chillers-stop"].scenario.events[0].at_s
    assert at is not None and round(at / 60.0, 1) == 8.6
    assert trace[trip + at - 1].fac_supply_c <= C("c7000_max_facility_c") < trace[trip + at].fac_supply_c


def test_water_above_the_rating_is_warned_and_water_at_it_is_not():
    """At 40 °C the facility-class rule reads it as W40 warm water; one
    degree above, it says the product is not rated for it."""
    def not_rated(t_c: float) -> bool:
        sc = Scenario()
        sc.environment.facility_supply_c = t_c
        return any(v.rule_id == "facility-class" and "not rated" in v.message
                   for v in validate(sc))

    assert not not_rated(C("c7000_max_facility_c"))
    assert not_rated(C("c7000_max_facility_c") + 1.0)
