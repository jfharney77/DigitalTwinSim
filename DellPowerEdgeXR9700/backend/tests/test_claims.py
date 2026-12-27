"""The trace intro's ordering sentence, checked on the trace (DCI-100).

The intro says that "with ambient air as the only heat sink, the silicon is
closest to its limit when the weather is hottest". That compares one region
with itself across time, which is what ``tightest_when_hottest`` checks: the
SoC's ``headroomC`` is smaller on the ticks where the outside air
(``ambientC``) peaks than on every other tick of the power-on trace.

The trace is one story, not a set of guided scenarios, so the intro is checked
on it through a stand-in carrying the text under ``scenario/poweron-intro``
(the pattern ``DellPowerEdgeC6600/backend/tests/test_claims.py`` set). The
clock is ``elapsedSeconds``.

The tour's pump-stop step says "on this hottest afternoon". That orders the
trace's steps by weather, so it is checked through a second stand-in whose one
state lays the steps side by side, ``step-0`` onward, each with its
``ambientC``: the step the tour stands on must be the hottest. The other
ordering words in this twin's prose name Dell's rated minimum and maximum and
sit on ``tools/claim_lint_allow.json``.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.anatomy import ANATOMY, POWERON_INTRO
from app.engine import simulate
from app.leveling import registry
from app.tour import TOUR_RESPONSE
from twinkit.testing import Claim, assert_claims

STAND_INS = [SimpleNamespace(id="poweron-intro", scenario=None, narration=[POWERON_INTRO])]

_TRACE = simulate()
_WHOLE_RUN = (0, _TRACE[-1].elapsed_seconds)

CLAIMS = [
    Claim(
        kind="tightest_when_hottest", subject="soc", among=("outside-air",),
        scenario="poweron-intro", window=_WHOLE_RUN,
        text_ref="scenario/poweron-intro",
        quote="the silicon is closest to its limit when the weather is hottest",
    ),
]


def weather(state) -> dict[str, float]:
    return {"outside-air": state.ambient_c, "soc": state.silicon_c}


def headroom(state) -> dict[str, float]:
    return {"soc": state.headroom_c}


def test_the_intro_ordering_sentence_holds_on_the_trace():
    assert_claims(
        ANATOMY, STAND_INS, lambda _scenario: _TRACE, claims=CLAIMS,
        registry=registry(), temps=weather, headroom=headroom,
    )


def test_the_hot_step_is_the_tightest_by_a_wide_margin():
    """The order the claim checks, read off the trace: 46 °C is the hottest
    air and 7.1 K the least headroom, against 26.3 K at the next-tightest tick
    (the 30 °C evening)."""
    hot = max(_TRACE, key=lambda s: s.ambient_c)
    rest = [s for s in _TRACE if s.ambient_c < hot.ambient_c]
    assert (hot.phase, hot.ambient_c, hot.headroom_c) == ("hotday", 46.0, 7.1)
    assert min(s.headroom_c for s in rest) == 26.3


_PUMP_STEP = next(s for s in TOUR_RESPONSE.tour.steps if s.id == "if-the-pump-stopped")


def _check_pump_step(cursor: int) -> None:
    by_step = SimpleNamespace(t=0, air={f"step-{s.step}": s.ambient_c for s in _TRACE})
    assert_claims(
        ANATOMY,
        [SimpleNamespace(id="tour-pump", scenario=None, narration=[_PUMP_STEP.script])],
        lambda _scenario: [by_step],
        claims=[Claim(
            kind="hottest", subject=f"step-{cursor}", among=tuple(by_step.air),
            scenario="tour-pump", window=(0, 0), text_ref="scenario/tour-pump",
            quote="Suppose the pump stopped right now, on this hottest afternoon",
        )],
        registry=registry(), temps=lambda s: s.air, clock=lambda s: s.t,
    )


def test_the_pump_stop_step_stands_on_the_hottest_afternoon():
    _check_pump_step(_PUMP_STEP.trace_cursor)


def test_the_same_words_on_the_mild_day_fail():
    with pytest.raises(AssertionError, match="claim fails"):
        _check_pump_step(5)
