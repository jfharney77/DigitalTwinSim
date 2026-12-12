"""The map's and the tour's words about the fans, checked on the trace (DCI-100).

The C6600's map, tour and trace intro say that the shared fans follow the
hottest sled, and name which sled that is at the running and fault steps. The
engine has no temperatures: a sled's heat is its draw, and the fan speed is
``fan_percent_for`` of the largest draw. So here a sled's "temperature" is its
``sled_watts`` entry (a failure message prints it with a °C sign; read it as
watts), and the sled the fans follow is the one whose own draw alone gives the
state's ``fan_percent``.

The trace is one power-on story, not a set of guided scenarios, so each text
is checked on that trace through a stand-in carrying the text under
``scenario/<id>``, with the step number as the clock. Tour claims are windowed
on the step's ``trace_cursor``. The sentences that state Dell's sizing advice
("liquid-cooled sleds for the hottest processors") order nothing in the trace
and sit on ``tools/claim_lint_allow.json``.
"""

from __future__ import annotations

from types import SimpleNamespace

from app.anatomy import ANATOMY, POWERON_INTRO
from app.engine import fan_percent_for, simulate
from app.leveling import registry
from app.tour import TOUR_RESPONSE
from twinkit.testing import Claim, assert_claims

_SLEDS = tuple(f"sled-{i}" for i in range(1, 5))
_STEPS = {step.id: step for step in TOUR_RESPONSE.tour.steps}


def sled_heat(state) -> dict[str, float]:
    return {f"sled-{i + 1}": float(w) for i, w in enumerate(state.sled_watts)}


def fan_setter(state) -> str | None:
    """The one sled whose own draw reproduces the fan speed, or ``None``."""
    matches = [
        f"sled-{i + 1}" for i, w in enumerate(state.sled_watts)
        if w and fan_percent_for([w]) == state.fan_percent
    ]
    return matches[0] if len(matches) == 1 else None


def _tour_text(step_id: str) -> list[str]:
    step = _STEPS[step_id]
    texts = [step.script]
    if step.question is not None:
        texts += [step.question.prompt, step.question.explanation]
    return texts


#: The texts, each run on the one power-on trace.
STAND_INS = [
    SimpleNamespace(id="map", scenario=None, narration=[ANATOMY.overview]),
    SimpleNamespace(id="poweron-intro", scenario=None, narration=[POWERON_INTRO]),
    *[
        SimpleNamespace(id=f"tour-{sid}", scenario=None, narration=_tour_text(sid))
        for sid in ("one-set-of-fans", "neighbours-never-notice")
    ],
]

#: Who is hottest, step by step: sled 1 alone at first (steps 2 and 3), sled 3
#: once it reaches its OS (4, 5), sled 1 while sled 3 is faulted, out or
#: rebooting (6 to 8), sled 3 again (9). Step 1 is a four-way tie at standby.
_HOTTEST_BY_WINDOW = (
    ("sled-1", (2, 3)),
    ("sled-3", (4, 5)),
    ("sled-1", (6, 8)),
    ("sled-3", (9, 9)),
)


def follows_the_hottest(scenario: str, text_ref: str, quote: str) -> tuple[Claim, ...]:
    """"The fans follow the hottest sled", over the whole powered run: one
    ``sets_fans`` claim per stretch in which one sled is the hottest."""
    return tuple(
        Claim(kind="sets_fans", subject=sled, among=_SLEDS, scenario=scenario,
              window=window, text_ref=text_ref, quote=quote)
        for sled, window in _HOTTEST_BY_WINDOW
    )


CLAIMS: tuple[Claim, ...] = (
    # The fan regions' description, at three reading levels.
    *follows_the_hottest("map", "fan-1", quote="Fan speed follows the hottest sled"),
    *follows_the_hottest("map", "fan-1", quote="The fans speed up to suit whichever sled is hottest"),
    # The map overview, at three reading levels.
    *follows_the_hottest("map", "scenario/map",
                         quote="The one honest coupling is the fans, which run for the hottest sled"),
    *follows_the_hottest("map", "scenario/map", quote="Fans serve the hottest sled"),
    *follows_the_hottest("map", "scenario/map", quote="fans track the hottest sled"),
    # The trace intro's technical reading.
    *follows_the_hottest("poweron-intro", "scenario/poweron-intro",
                         quote="four distinct loads with fans tracking the hottest sled"),
    # Tour, one-set-of-fans (trace step 5): sled 3 is hottest and the fans run for it.
    Claim(kind="hottest", subject="sled-3", among=_SLEDS, scenario="tour-one-set-of-fans",
          window=(5, 5), text_ref="scenario/tour-one-set-of-fans",
          quote="Sled 3 is the busiest, so it is the hottest"),
    Claim(kind="sets_fans", subject="sled-3", among=_SLEDS, scenario="tour-one-set-of-fans",
          window=(5, 5), text_ref="scenario/tour-one-set-of-fans",
          quote="they spin as fast as the hottest sled needs"),
    Claim(kind="hottest", subject="sled-3", among=_SLEDS, scenario="tour-one-set-of-fans",
          window=(5, 5), text_ref="scenario/tour-one-set-of-fans",
          quote="Sled 3 is the hottest, and the shared fans run for it"),
    Claim(kind="sets_fans", subject="sled-3", among=_SLEDS, scenario="tour-one-set-of-fans",
          window=(5, 5), text_ref="scenario/tour-one-set-of-fans",
          quote="Sled 3 is the hottest, and the shared fans run for it"),
    Claim(kind="sets_fans", subject="sled-3", among=_SLEDS, scenario="tour-one-set-of-fans",
          window=(5, 5), text_ref="scenario/tour-one-set-of-fans",
          quote="taking the hottest sled's request is the twin's reading"),
    Claim(kind="sets_fans", subject="sled-3", among=_SLEDS, scenario="tour-one-set-of-fans",
          window=(5, 5), text_ref="scenario/tour-one-set-of-fans",
          quote="Fans track the hottest (sled 3)"),
    # Its question, asked at step 5 about the fault at step 6.
    Claim(kind="hottest", subject="sled-3", among=_SLEDS, scenario="tour-one-set-of-fans",
          window=(5, 5), text_ref="scenario/tour-one-set-of-fans",
          quote="Sled 3, the hottest of the four, is about to halt"),
    # "The fans slow, because the hottest sled left": from step 6 the fans
    # follow sled 1, the hottest of the three left. (That they slow, 75 to
    # 63 %, is pinned in test_engine.py's fan checks, not a claim kind.)
    Claim(kind="sets_fans", subject="sled-1", among=_SLEDS, scenario="tour-one-set-of-fans",
          window=(6, 8), text_ref="scenario/tour-one-set-of-fans",
          quote="because the hottest sled has left"),
    Claim(kind="sets_fans", subject="sled-1", among=_SLEDS, scenario="tour-one-set-of-fans",
          window=(6, 8), text_ref="scenario/tour-one-set-of-fans",
          quote="because the hottest sled left"),
    # Signature step (trace step 6), novice and standard scripts.
    Claim(kind="hottest", subject="sled-3", among=_SLEDS, scenario="tour-neighbours-never-notice",
          window=(5, 5), text_ref="scenario/tour-neighbours-never-notice",
          quote="Because sled 3 was the hottest"),
    Claim(kind="sets_fans", subject="sled-1", among=_SLEDS, scenario="tour-neighbours-never-notice",
          window=(6, 8), text_ref="scenario/tour-neighbours-never-notice",
          quote="Because sled 3 was the hottest, the shared fans even slow down a little"),
    Claim(kind="sets_fans", subject="sled-1", among=_SLEDS, scenario="tour-neighbours-never-notice",
          window=(6, 8), text_ref="scenario/tour-neighbours-never-notice",
          quote="The fans slow, because the hottest sled left."),
)


def check(claims) -> None:
    assert_claims(
        ANATOMY, STAND_INS, lambda _scenario: simulate(),
        claims=claims, registry=registry(), temps=sled_heat,
        fan_setter=fan_setter, clock=lambda state: state.step,
    )


def test_the_fan_sentences_hold_on_the_trace():
    check(CLAIMS)


def test_the_fans_do_slow_when_the_hottest_sled_leaves():
    trace = simulate()
    assert trace[6].fan_percent < trace[5].fan_percent


def test_a_wrong_sled_is_caught():
    """The fan sentences would fail if the fans followed sled 3 after it
    faulted, so the claims are about the trace, not decoration."""
    wrong = Claim(kind="sets_fans", subject="sled-3", among=_SLEDS,
                  scenario="tour-neighbours-never-notice", window=(6, 8),
                  text_ref="scenario/tour-neighbours-never-notice",
                  quote="The fans slow, because the hottest sled left.")
    try:
        check([wrong])
    except AssertionError as failure:
        assert "the fan controller follows sled-1, not sled-3" in str(failure)
    else:
        raise AssertionError("a claim naming the faulted sled passed")


def test_claims_ride_on_no_response():
    assert "claim" not in ANATOMY.model_dump_json().lower()
    assert "claim" not in TOUR_RESPONSE.model_dump_json().lower()
