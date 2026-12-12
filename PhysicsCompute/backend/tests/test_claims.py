"""The map's words, checked on the trace (DCI-100).

Where a sentence in ``app/anatomy.py`` says how a run will order things
("coolest air", "throttles first"), a ``Claim`` beside it names the guided
scenario and window that show it. ``assert_claims`` runs the scenario and
fails with the sentence and the readings that contradict it.

Two sentences are contradicted by the trace today. They are held in
``KNOWN_FALSE_CLAIMS`` as strict expected failures, and their messages are
pinned, so correcting the sentence or the model (the owner's choice, not this
test's) shows up here as a failure that asks for the claim to be moved.
"""

from __future__ import annotations

import pytest

from app.anatomy import CLAIMS, KNOWN_FALSE_CLAIMS, MAPS
from app.engine import simulate
from app.leveling import registry
from app.presets import GUIDED_SCENARIOS
from twinkit.testing import assert_claims


def throttled(state) -> set[str]:
    """Region ids whose clock is held below 1 on this tick. The XE7745 has a
    position per GPU; the rack has a position per tray, and its four drawn
    blocks read positions 0, n/4, 2n/4 and 3n/4, as ``region_temps`` does."""
    clamped = {p for p, clock in enumerate(state.clock_by_position) if clock < 1.0}
    if "gpu-0" in state.region_temps:
        return {f"gpu-{p}" for p in clamped}
    stride = max(len(state.clock_by_position) // 4, 1)
    return {f"tray-{i}" for i in range(4) if i * stride in clamped}


def check(claims) -> None:
    assert_claims(
        MAPS, GUIDED_SCENARIOS, simulate,
        claims=claims, registry=registry(), throttled=throttled,
    )


def test_the_maps_claims_hold_on_the_trace():
    check(CLAIMS)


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


def test_the_gpu_5_sentence_fails_with_the_sentence_the_scenario_and_the_readings():
    gpu5 = next(c for c, _ in KNOWN_FALSE_CLAIMS if c.subject == "gpu-4")
    with pytest.raises(AssertionError) as failure:
        check([gpu5])
    message = str(failure.value)
    assert "coolest air, last to throttle" in message
    assert "scenario 'positional'" in message
    assert "at t=300 GPU 5 (gpu-4) 88.4 °C against GPU 1 (gpu-0) 84.0 °C" in message


def test_the_return_side_sentence_fails_on_a_tie():
    tray = next(c for c, _ in KNOWN_FALSE_CLAIMS if c.subject == "tray-3")
    with pytest.raises(AssertionError) as failure:
        check([tray])
    message = str(failure.value)
    assert "they throttle first when the loop is stressed" in message
    assert "scenario 'pump-down'" in message
    assert "throttles at t=387" in message and "at t=387: not first" in message


def test_claims_ride_on_no_response():
    for system_map in MAPS.values():
        assert "claim" not in system_map.model_dump_json().lower()


# --- The page's other words (DCI-100, step 5) --------------------------------
#
# The intro, the guided scenarios' narration and the Explain panels order the
# GPUs too. A guided scenario's words are a ``scenario/<id>`` text of their
# own; the intro and an Explain panel have no scenario, so each is checked on
# the guided scenario that shows what it says, through a stand-in that carries
# that scenario and the panel's words under ``scenario/<stand-in id>``.

from types import SimpleNamespace

from app.presets import EXPLAINS, INTRO
from twinkit.testing import Claim

_GPUS = tuple(f"gpu-{i}" for i in range(8))
_GUIDED = {p.id: p for p in GUIDED_SCENARIOS}
_EXPLAIN = {e.id: e for e in EXPLAINS}

#: Texts without a scenario of their own, each paired with the guided
#: scenario that shows it.
STAND_INS = [
    SimpleNamespace(id="intro", scenario=_GUIDED["positional"].scenario,
                    narration=[INTRO.text]),
    SimpleNamespace(id="explain-positional", scenario=_GUIDED["positional"].scenario,
                    narration=[_EXPLAIN["positional"].equation,
                               _EXPLAIN["positional"].explanation]),
]

PRESET_CLAIMS: tuple[Claim, ...] = (
    # Intro: "the one breathing the warmest air throttles first". Position 8
    # is the hottest die until its clamp bites at t = 19 s, and throttles
    # alone first.
    Claim(
        kind="hottest", subject="gpu-7", among=_GPUS,
        scenario="intro", window=(1, 18), text_ref="scenario/intro",
        quote="the one breathing the warmest air throttles first",
    ),
    Claim(
        kind="first_to_throttle", subject="gpu-7", among=_GPUS,
        scenario="intro", window=(0, 900), text_ref="scenario/intro",
        quote="the one breathing the warmest air throttles first",
    ),
    # The positional scenario's question has one answer: position 8.
    Claim(
        kind="first_to_throttle", subject="gpu-7", among=_GPUS,
        scenario="positional", window=(0, 900), text_ref="scenario/positional",
        quote="Which slot throttles first",
    ),
    # Sync training: position 8 clamps at t = 19 s, position 7 at t = 43 s,
    # and every GPU only when steering turns on at t = 450 s.
    Claim(
        kind="first_to_throttle", subject="gpu-7", among=_GPUS,
        scenario="slowest-sets-the-step", window=(0, 449),
        text_ref="scenario/slowest-sets-the-step",
        quote="The card in the warmest seat has been slowed",
    ),
    # The Explain panel's equation and its novice text.
    Claim(
        kind="first_to_throttle", subject="gpu-7", among=_GPUS,
        scenario="explain-positional", window=(0, 900),
        text_ref="scenario/explain-positional",
        quote="worst slot throttles first",
    ),
    Claim(
        kind="first_to_throttle", subject="gpu-7", among=_GPUS,
        scenario="explain-positional", window=(0, 900),
        text_ref="scenario/explain-positional",
        quote="The one in the hottest seat slows down first",
    ),
)


def test_the_pages_other_claims_hold_on_the_trace():
    assert_claims(
        MAPS, [*GUIDED_SCENARIOS, *STAND_INS], simulate,
        claims=PRESET_CLAIMS, registry=registry(), throttled=throttled,
    )
