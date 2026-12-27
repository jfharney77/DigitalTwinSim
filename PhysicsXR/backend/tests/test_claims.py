"""The page's ordering words, checked on the trace (DCI-100, step 5).

Two scenarios order parts on the trace. "The filter nobody changed" says,
at every reading level, that in the heat wave the accelerators throttle and
the CPU keeps its full clocks: each level's words carry a
``first_to_throttle`` claim. "A cold box on a humid day" (added after
2026-12-10, claimed 2026-12-26) says the coldest tracked mass is the drive
group, whose lag sets the 290 condensing seconds, and asks the reader to
compare a dew point with the coldest part at t+60 s: ``coolest`` claims on
the drive group (the ``backplane`` region, painted with the drive mass)
against the processor and the card zone, the three masses
``siteair.with_humidity`` takes the minimum of.

Sentences that order things by Dell's tables rather than by the trace (the
XR7620's "the card is now the part that gives out first", "the drives can be
the part that sets the ceiling") are checked in ``test_xr7620_rules.py``
against ``ceiling_c``, not here: the engine does not read the tables. The
XR7620's "the cards breathe air the processors have already warmed" orders
air streams, not region temperatures, and no claim kind states it; the
margin test in ``test_xr7620_rules.py`` checks that air against the inlet.
No PhysicsXR sentence is known to be false.
"""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY, XR7620_ANATOMY
from app.engine import simulate
from app.leveling import registry
from app.presets import GUIDED_SCENARIOS
from twinkit.testing import Claim, assert_claims

SCENARIO = "filter-nobody-changed"
#: The heat wave arrives at t=300 s and the run ends at 900 s.
WINDOW = (300, 900)
AMONG = ("cpu1", "accel-riser")


def _claim(quote: str, subject: str = "accel-riser") -> Claim:
    return Claim(
        kind="first_to_throttle", subject=subject, among=AMONG,
        scenario=SCENARIO, window=WINDOW,
        text_ref=f"scenario/{SCENARIO}", quote=quote,
    )


#: The cold-box scenario: inlet steps to 25 °C at t=60 s, and the run flags
#: condensing from t=60 to t=349 s (290 ticks).
COLD_BOX = "cold-box-humid-day"
CONDENSING = (60, 349)
MASSES = ("cpu1", "accel-riser", "backplane")


def _coldest(window: tuple[float, float], *, quote: str, text_ref: str = f"scenario/{COLD_BOX}") -> Claim:
    return Claim(
        kind="coolest", subject="backplane", among=MASSES,
        scenario=COLD_BOX, window=window, text_ref=text_ref, quote=quote,
    )


COLD_CLAIMS = [
    # Keyword ``quote=`` so tools/claim_lint.py sees the words as claimed.
    _coldest(CONDENSING, quote="Condensing is flagged while the coldest tracked mass "
             "(CPU, card zone, drives) is below the dew point: 290 s, set by the drives' 300 s lag."),
    _coldest((60, 60), quote="how does it compare with the coldest part at t+60 s"),
]

CLAIMS = [
    _claim("the accelerators cross 92 °C and throttle"),
    _claim("accelerators clamp ~30% within ~10 s, CPU holds under 98 °C"),
    _claim("the accelerator cards (the add-in chips doing the heavy arithmetic) "
           "cut their own speed"),
]

#: Claims the trace contradicts, with the reason. None today.
KNOWN_FALSE_CLAIMS: list[tuple[Claim, str]] = []


def throttled(state) -> set[str]:
    """The regions held back on this tick: the engine's two clamps."""
    out = set()
    if state.cpu_throttling:
        out.add("cpu1")
    if state.accel_throttling:
        out.add("accel-riser")
    return out


def check(claims) -> None:
    assert_claims(
        [ANATOMY, XR7620_ANATOMY], GUIDED_SCENARIOS, simulate,
        claims=claims, registry=registry(), throttled=throttled,
    )


def test_the_scenarios_claims_hold_on_the_trace():
    check(CLAIMS)


def test_the_drives_are_the_coldest_mass_while_condensing():
    check(COLD_CLAIMS)


def test_the_cpu_is_not_the_coldest_mass():
    """The same words with the processor as subject must fail."""
    with pytest.raises(AssertionError):
        check([Claim(**{**COLD_CLAIMS[0].__dict__, "subject": "cpu1"})])


def test_the_cpu_is_not_the_part_that_throttles():
    """The same words against the CPU must fail: the claim would pass for
    any subject if the predicate were empty."""
    with pytest.raises(AssertionError):
        check([_claim(CLAIMS[0].quote, subject="cpu1")])


def test_no_known_false_claims():
    assert KNOWN_FALSE_CLAIMS == []
