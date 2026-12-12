"""The map's words, checked on the trace (DCI-100).

``app/anatomy.py`` says, at four reading levels and on every fan, that the
shared controller follows the hottest sled, so one busy sled sets the fan
speed for all eight bays. Each sentence carries a ``Claim`` naming the
``noisy-neighbor`` scenario; ``assert_claims`` runs it and checks, on every
tick of the window, that the controller's chosen slot is the busy sled and
that no sled is hotter than it.
"""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY, CLAIMS, KNOWN_FALSE_CLAIMS
from app.engine import simulate
from app.leveling import registry
from app.presets import GUIDED_SCENARIOS
from twinkit.testing import assert_claims


def fan_setter(state) -> str | None:
    """The sled the fan controller followed on this tick: the engine reports
    its own choice as ``hottest_slot`` (1-based, 0 when nothing is powered)."""
    return f"sled-{state.hottest_slot}" if state.hottest_slot else None


def throttled(state) -> set[str]:
    return {f"sled-{i + 1}" for i, held in enumerate(state.sled_throttling) if held}


def check(claims) -> None:
    assert_claims(
        ANATOMY, GUIDED_SCENARIOS, simulate,
        claims=claims, registry=registry(), throttled=throttled, fan_setter=fan_setter,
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


def test_the_claim_is_about_the_controller_not_about_who_is_busy():
    """Before sled 1 is loaded all eight are equally warm, and after it the
    idle seven cool a little: an idle sled is never the one that sets the
    fans, and the test says so with the readings."""
    idle = CLAIMS[0].__class__(
        kind="sets_fans", subject="sled-2", among=CLAIMS[0].among,
        scenario="noisy-neighbor", window=(150, 600),
        text_ref="fan-0", quote=CLAIMS[0].quote,
    )
    with pytest.raises(AssertionError, match=r"the fan controller follows Sled 1 \(sled-1\), not Sled 2"):
        check([idle])


def test_claims_ride_on_no_response():
    assert "claim" not in ANATOMY.model_dump_json().lower()


# --- The page's other words (DCI-100, step 5) --------------------------------
#
# The noisy-neighbor narration and the fan-tax Explain panel say the same
# thing as the map. The narration is a ``scenario/<id>`` text of its own; the
# Explain panel has no scenario, so it is checked on noisy-neighbor through a
# stand-in that carries that scenario and the panel's words.

from types import SimpleNamespace

from app.anatomy import _SLEDS, _busy_sled_sets_the_fans
from twinkit.testing import Claim
from app.presets import EXPLAINS

_GUIDED = {p.id: p for p in GUIDED_SCENARIOS}
_FAN_TAX = next(e for e in EXPLAINS if e.id == "fan-tax")

STAND_INS = [
    SimpleNamespace(id="explain-fan-tax", scenario=_GUIDED["noisy-neighbor"].scenario,
                    narration=[_FAN_TAX.equation, _FAN_TAX.explanation]),
]

PRESET_CLAIMS = (
    _busy_sled_sets_the_fans(
        "scenario/noisy-neighbor",
        quote="they spin to keep the hottest one happy",
    ),
    _busy_sled_sets_the_fans(
        "scenario/noisy-neighbor",
        quote="The shared controller targets the hottest sled",
    ),
)
# The stand-in runs noisy-neighbor under its own id, same sled and window.
PRESET_CLAIMS += (
    Claim(
        kind="sets_fans", subject="sled-1", among=_SLEDS,
        scenario="explain-fan-tax", window=(150, 600),
        text_ref="scenario/explain-fan-tax",
        quote="they spin fast enough to keep the single hottest sled at a safe temperature",
    ),
)


def test_the_pages_other_claims_hold_on_the_trace():
    assert_claims(
        ANATOMY, [*GUIDED_SCENARIOS, *STAND_INS], simulate,
        claims=PRESET_CLAIMS, registry=registry(), throttled=throttled, fan_setter=fan_setter,
    )
