"""One battery, two ratings: the day planner (TI-019).

Dell gives "up to 8 h playback, 5 h talk" for the earbuds alone, both with
ANC on. That is one battery drained at two rates, not two allowances. This
module adds the two drains. It is pure (no FastAPI, IO, clock or randomness)
and separate from the engine: nothing here reaches the trace.

Dell's figures (``sources.json``): the two ratings and the quick charge
(5 minutes in the case for up to 1 hour of playback). The twin's assumptions,
said wherever a result is shown: the drain is linear; idle earbuds use
nothing; one spell in the case gives back no more than one quick charge,
however long it lasts.

Both ratings are also in Dell's datasheet, read from a copy a reseller hosts:
https://media.bechtle.com/asrc/180712/1c4b3d4ee288fc9434f5175bf56070570/c3/-/0b2662deb911402cac01da6c052ad766/dell-pro-plus-eb525-earbuds-ficha-tecnica-1
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, Sequence

from .leveling import L
from .models import (
    BatteryBlockResult,
    BatteryPreset,
    BatteryResponse,
    BatteryStop,
    EarbudState,
)

#: Dell: up to 8 h playback, earbuds alone, ANC on.
MEDIA_RATED_H = 8.0
#: Dell: up to 5 h talk, earbuds alone, ANC on.
CALL_RATED_H = 5.0
#: Dell: 5 minutes of charging in the case gives up to 1 h of playback.
QUICK_CHARGE_MIN = 5.0
QUICK_CHARGE_MEDIA_H = 1.0

#: The share of a full charge one quick charge gives back.
QUICK_CHARGE_SHARE = QUICK_CHARGE_MEDIA_H / MEDIA_RATED_H

#: Block kinds a day is made of.
KINDS = ("media", "call", "idle", "case")

#: The day the panel and the endpoint open on: the even split.
DEFAULT_MEDIA_H = 3.0
DEFAULT_CALL_H = 3.0

_EPS = 1e-9


def _r(x: float) -> float:
    return round(x, 9)


def _check(hours: float) -> None:
    if not math.isfinite(hours) or hours < 0:
        raise ValueError(f"hours must be a finite number of at least 0, got {hours!r}")


def charge_used(media_h: float, call_h: float) -> float:
    """Share of one full earbud charge a day uses; above 1 it does not fit."""
    _check(media_h)
    _check(call_h)
    return media_h / MEDIA_RATED_H + call_h / CALL_RATED_H


@dataclass(frozen=True)
class Block:
    kind: str  # one of KINDS
    hours: float


@dataclass(frozen=True)
class Stop:
    """The first block in which the earbuds stop, and how far into it."""

    index: int
    kind: str
    hours_into_block: float


@dataclass(frozen=True)
class DayPlan:
    charge_after: tuple[float, ...]  # one per block
    stop: Stop | None


def day_plan(blocks: Sequence[Block]) -> DayPlan:
    """Walk the blocks from a full charge.

    After a stop the charge stays at 0 until a case block gives some back;
    only the first stop is reported.
    """
    charge = 1.0
    after: list[float] = []
    stop: Stop | None = None
    for index, block in enumerate(blocks):
        _check(block.hours)
        if block.kind in ("media", "call"):
            rated = MEDIA_RATED_H if block.kind == "media" else CALL_RATED_H
            need = block.hours / rated
            if need > charge + _EPS and stop is None:
                stop = Stop(index, block.kind, _r(charge * rated))
            charge = max(0.0, charge - need)
        elif block.kind == "case":
            quick = min(block.hours * 60.0, QUICK_CHARGE_MIN) / QUICK_CHARGE_MIN
            charge = min(1.0, charge + quick * QUICK_CHARGE_SHARE)
        elif block.kind != "idle":
            raise ValueError(f"unknown block kind {block.kind!r}")
        charge = _r(charge)
        after.append(charge)
    return DayPlan(tuple(after), stop)


def trace_day_hours(states: Iterable[EarbudState]) -> tuple[float, float]:
    """(media hours, call hours) of the trace's own day.

    A state's stream covers the time from the state before it to that state.
    """
    ms = {"media": 0, "call": 0}
    previous = 0
    for state in states:
        if state.stream in ms:
            ms[state.stream] += state.elapsed_ms - previous
        previous = state.elapsed_ms
    return ms["media"] / 3_600_000, ms["call"] / 3_600_000


TITLE = "One battery, two ratings"

INTRO = L(
    novice=(
        "Dell says up to 8 hours of music and up to 5 hours of talk. These "
        "are not two separate allowances. The earbuds have one battery, and "
        "a call empties it faster than music does. A day with both spends "
        "both from the same battery. Move the sliders to add up your own "
        "day. The day played above leaves the battery out; this is a "
        "separate sum."
    ),
    plain=(
        "\"Up to 8 h playback, 5 h talk\" is one battery drained at two "
        "speeds. Set your hours of music and calls and see how much of one "
        "charge they take. The day above leaves the battery out."
    ),
    standard=(
        "Dell's 8 hours of playback and 5 hours of talk are one battery "
        "drained at two rates. A day uses music hours / 8 plus call hours / "
        "5 of one earbud charge. The day played above leaves the "
        "battery out; this is a separate sum."
    ),
    technical=(
        "Charge used = media h / 8 + call h / 5 of one earbud charge; above "
        "1 the day needs the case."
    ),
    expert="used = h_media/8 + h_call/5.",
)

ASSUMPTION = L(
    novice=(
        "A guess made by this twin, not by Dell: the battery empties at a "
        "steady speed. A real battery does not quite do that, especially "
        "when nearly empty, and it holds less as it gets older. Dell's "
        "figures say \"up to\", so treat every result here as the best you "
        "could hope for."
    ),
    standard=(
        "Linear drain at Dell's two rated rates is this twin's assumption. "
        "Real drain is not linear near empty and the cell ages. Dell's "
        "figures are \"up to\", so each result is an upper bound."
    ),
    expert="Linear drain: twin's assumption. \"Up to\" ratings: upper bound.",
)

ANC_NOTE = L(
    novice=(
        "Dell measured both figures with noise cancelling switched on, so "
        "they can be compared. Dell gives no figure for noise cancelling "
        "switched off."
    ),
    standard=(
        "Dell gives both ratings with ANC on, for the earbuds alone, so the "
        "two rates compare. No ANC-off figure was found."
    ),
    expert="Both ratings: ANC on, earbuds alone.",
)

CASE_NOTE = L(
    novice=(
        "Dell says 5 minutes in the case gives back up to 1 hour of music, "
        "which is one eighth of a full charge. This twin gives a longer stay "
        "in the case no more than that. That is its own cautious estimate: "
        "a longer stay probably gives more, but the twin does not guess how "
        "much. It also assumes the case has charge left and that earbuds "
        "sitting idle use nothing."
    ),
    standard=(
        "Dell's quick charge, 5 minutes for up to 1 hour of playback, is the "
        "only recharge rate used. A longer stay in the case is credited no "
        "more than that (an estimate by the twin), the case is assumed to "
        "have charge, and idle time is assumed to cost nothing."
    ),
    expert=(
        "Case credit: min(t, 5 min) at 1/8 charge per 5 min, capped (twin's "
        "estimate). Idle drain: assumed 0."
    ),
)

FITS = L(
    novice="This day fits in one charge of the earbuds, if the battery behaves as assumed.",
    standard="The day fits in one earbud charge.",
    expert="Fits.",
)

DOES_NOT_FIT = L(
    novice=(
        "This day needs more than one charge, so the earbuds would stop "
        "before it ends unless they spend some time in the case."
    ),
    standard="The day does not fit in one earbud charge without time in the case.",
    expert="Over one charge; case time needed.",
)


def presets(trace_media_h: float, trace_call_h: float) -> list[BatteryPreset]:
    rows = (
        ("trace-day", "The trace's day", trace_media_h, trace_call_h),
        ("even", "Even split", 3.0, 3.0),
        ("meetings", "Meeting-heavy", 2.0, 5.0),
    )
    return [
        BatteryPreset(
            id=i, label=label, media_h=m, call_h=c, charge_used=_r(charge_used(m, c))
        )
        for i, label, m, c in rows
    ]


def battery_response(
    media_h: float, call_h: float, trace: Sequence[EarbudState]
) -> BatteryResponse:
    """The music first, then the calls: the order decides which one is cut off,
    never how much charge the day uses."""
    blocks = [Block("media", media_h), Block("call", call_h)]
    plan = day_plan(blocks)
    used = charge_used(media_h, call_h)
    overflow = max(0.0, used - 1.0)
    return BatteryResponse(
        media_h=media_h,
        call_h=call_h,
        media_rated_h=MEDIA_RATED_H,
        call_rated_h=CALL_RATED_H,
        music_hours_per_call_hour=_r(MEDIA_RATED_H / CALL_RATED_H),
        quick_charge_minutes=QUICK_CHARGE_MIN,
        quick_charge_media_h=QUICK_CHARGE_MEDIA_H,
        media_share=_r(media_h / MEDIA_RATED_H),
        call_share=_r(call_h / CALL_RATED_H),
        charge_used=_r(used),
        charge_left=_r(max(0.0, 1.0 - used)),
        overflow=_r(overflow),
        fits=plan.stop is None,
        blocks=[
            BatteryBlockResult(kind=b.kind, hours=b.hours, charge_after=a)
            for b, a in zip(blocks, plan.charge_after)
        ],
        stop=None
        if plan.stop is None
        else BatteryStop(
            index=plan.stop.index,
            kind=plan.stop.kind,
            hours_into_block=plan.stop.hours_into_block,
        ),
        quick_charges_needed=math.ceil(overflow / QUICK_CHARGE_SHARE - _EPS)
        if overflow > _EPS
        else 0,
        presets=presets(*trace_day_hours(trace)),
        title=TITLE,
        intro=INTRO,
        assumption=ASSUMPTION,
        anc_note=ANC_NOTE,
        case_note=CASE_NOTE,
        fits_text=FITS,
        does_not_fit_text=DOES_NOT_FIT,
    )
