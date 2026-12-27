"""The map's words, checked on the trace (DCI-100, step 5).

The R760 thermal map has one sentence that orders two of its regions: CPU 2's
description says that this CPU "inhales air the drive bay and DIMM bank have
already warmed", which a reader of the map takes to mean that CPU 2 runs
warmer than CPU 1. The engine models both sockets with one die temperature
(``region_temps["cpu1"]`` and ``["cpu2"]`` are both ``t_cpu``), so in every
guided scenario the two are equal and the claim fails on a tie.

That claim is held in ``KNOWN_FALSE_CLAIMS`` as a strict expected failure with
its message pinned. Rewording the sentence or giving the second socket its own
inlet in the engine is the owner's choice, not this test's; either shows up
here as a failure that asks for the claim to be moved or dropped.

The claims live in this file rather than beside the sentence in ``app/``,
because this step adds tests only; ``tools/claim_lint.py`` reads quotes from
``tests/test_claims.py`` as well as from ``app/``.
"""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import simulate
from app.leveling import registry
from app.presets import GUIDED_SCENARIOS
from twinkit.testing import Claim, assert_claims

#: Sentences on the map the trace bears out. None yet: the map's only
#: ordering sentence is the known-false one below.
CLAIMS: tuple[Claim, ...] = ()

#: Sentences the trace contradicts today, each with what the trace shows.
KNOWN_FALSE_CLAIMS: tuple[tuple[Claim, str], ...] = (
    (
        Claim(
            kind="warmer_than", subject="cpu2", among=("cpu1",),
            scenario="fan-feedback", window=(0, 720), text_ref="cpu2",
            quote="this CPU inhales air the drive bay and DIMM bank have already warmed",
        ),
        "The engine gives both sockets one die temperature (t_cpu), fed by one "
        "lane-A air temperature, so CPU 2 equals CPU 1 on every tick of every "
        "guided scenario (all eight are 2-socket builds). The sentence's "
        "contrast with 'the badge on the front of the rack' holds, but no "
        "region on the map is the badge; the contrast with CPU 1 that the "
        "sentence implies does not.",
    ),
)


def check(claims) -> None:
    assert_claims(
        ANATOMY, GUIDED_SCENARIOS, simulate,
        claims=claims, registry=registry(), clock=lambda state: state.t,
    )


@pytest.mark.parametrize(
    "claim",
    [
        pytest.param(
            claim,
            id=f"{claim.text_ref}:{claim.kind}",
            marks=pytest.mark.xfail(strict=True, raises=AssertionError, reason=reason),
        )
        for claim, reason in KNOWN_FALSE_CLAIMS
    ],
)
def test_a_known_false_claim_still_fails(claim):
    check([claim])


def test_every_known_false_claim_says_what_the_trace_shows():
    for claim, reason in KNOWN_FALSE_CLAIMS:
        assert reason.strip(), claim


def test_the_cpu2_sentence_fails_on_a_tie_with_cpu1():
    cpu2 = next(c for c, _ in KNOWN_FALSE_CLAIMS if c.subject == "cpu2")
    with pytest.raises(AssertionError) as failure:
        check([cpu2])
    message = str(failure.value)
    assert "this CPU inhales air the drive bay and DIMM bank have already warmed" in message
    assert "scenario 'fan-feedback'" in message
    assert "at t=0 CPU 2 (cpu2) 31.4 °C against CPU 1 (cpu1) 31.4 °C" in message


def test_the_two_sockets_are_equal_in_every_guided_scenario():
    """What makes the claim false, stated directly: if the engine ever gives
    CPU 2 its own temperature, this fails and the claim above should be
    re-read rather than left as an expected failure."""
    for guided in GUIDED_SCENARIOS:
        trace = simulate(guided.scenario)[0]
        assert all(s.region_temps["cpu2"] == s.region_temps["cpu1"] for s in trace), guided.id


def test_claims_ride_on_no_response():
    assert "claim" not in ANATOMY.model_dump_json().lower()
