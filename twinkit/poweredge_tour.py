"""The tour every PowerEdge chassis twin shares, round one beat of its own.

Seven beats: the whole server, the drive bay, the fan row, processors and
memory, a set-up beat that asks a question, the **signature** beat that answers
it, and the machine closed again. A twin writes the set-up, the question and the
signature; the rest is worded from its :class:`~twinkit.poweredge.Chassis`.
Pure data, like every tour.
"""

from __future__ import annotations

from typing import Any, Callable

from .poweredge import Chassis, ChassisAnatomy, PowerOnState, word
from .tour import Tour, TourChoice, TourQuestion, TourResponse, TourSource, TourStep, camera_around, whole_map

OUTSIDE, LID, SHROUD = 0, 1, 2


def layer_map(anatomy: ChassisAnatomy, outside: tuple[str, ...]) -> dict[str, int]:
    """0 what can be reached with the lid on, 1 under the lid, 2 under the shroud."""
    out = {}
    for r in anatomy.regions:
        if r.kind in ("cpu", "memory"):
            out[r.id] = SHROUD
        elif r.id in outside or r.kind == "power":
            out[r.id] = OUTSIDE
        else:
            out[r.id] = LID
    return out


def question(L: Callable[..., str], prompt: dict[str, str], choices: list[tuple[dict[str, str], bool]],
             explanation: dict[str, str]) -> TourQuestion:
    return TourQuestion(prompt=L(**prompt), explanation=L(**explanation),
                        choices=[TourChoice(text=L(**text), correct=ok) for text, ok in choices])


def step_at(trace: list[PowerOnState], label: str) -> int:
    """The trace step with this label: a beat pins a step by what it is, not by number."""
    return next(s.step for s in trace if s.label == label)


def build(L: Callable[..., str], c: Chassis, anatomy: ChassisAnatomy, trace: list[PowerOnState], *,
          outside: tuple[str, ...], intro: str, sources: list[Any], setup: dict[str, Any],
          signature: dict[str, Any], closing: dict[str, str], total_ms: int = 0) -> TourResponse:
    """The seven beats. ``setup`` and ``signature`` carry ``id``, ``title``,
    ``script`` (levels 1, 3 and 5), ``regions`` and ``at`` (a trace label);
    ``setup`` also carries the ``question``."""
    memory = step_at(trace, f"{c.memory} memory training")

    def frame(ids: list[str]):
        return camera_around(anatomy, ids, pad=3.0)

    height = f"{c.units}U"
    steps = [
        TourStep(
            id="the-whole-server", title=f"The {c.short}, cords in, still dark",
            script=L(
                novice=f"This is a Dell PowerEdge {c.short}, a computer built to live in a rack. It is {height} tall, where "
                       "one U is a standard shelf height of about four and a half centimetres. We are looking down on it "
                       "with the front on the left. The cords have just gone in, and nothing seems to be happening yet.",
                standard=f"This is the PowerEdge {c.short}, a {height} server seen from above with its front on the left. "
                         "The cords have just gone in. The fans are still and the lights are off, but the power supplies "
                         "at the rear have already seen line voltage.",
                expert=f"{c.short}, {height}, top view, front left. AC present, nothing up."),
            camera=whole_map(anatomy), region_ids=c.r("psu"), layer_reveal=OUTSIDE, trace_cursor=0, duration_ms=22_000),
        TourStep(
            id="drive-bay", title="The drives, counted before the server is on",
            script=L(
                novice=f"Along the front edge are the drives: {c.bay}. They slide out from the front while the server runs. "
                       f"The main computer is still off, but a small helper called {c.idrac} is already awake on standby "
                       "power, and it is making a list of everything it can find.",
                standard=f"The front edge is the drive bay, {c.bay}. The host is still off. {c.idrac} is already up on "
                         "standby power and is reading the backplane, the fans and the supplies to see what it has to cool "
                         "and feed.",
                expert=f"{c.bay}. Host off; {c.idrac} inventories over sideband."),
            camera=frame(c.r("bay", "backplane")), region_ids=c.r("bay", "backplane"), layer_reveal=OUTSIDE,
            trace_cursor=step_at(trace, "Hardware inventory"), duration_ms=22_000),
        TourStep(
            id="fan-row", title="Lid off, fans at full speed",
            script=L(
                novice=f"With the lid off we can see the fans: {c.fan_note}. The main power has just come on and every one "
                       "of them is roaring. Nobody has measured the temperature yet, so the server plays safe and moves as "
                       "much air as it can.",
                standard=f"Under the lid sits the fan row, {c.fan_note}. The main rail has just come up and they all run at "
                         "100% until the temperature sensors have been read.",
                expert=f"{c.fan_note.capitalize()}, 100% pending sensor reads."),
            camera=frame(c.r("fans")), region_ids=c.r("fans"), layer_reveal=LID,
            trace_cursor=step_at(trace, "Fans to full speed"), duration_ms=20_000),
        TourStep(
            id="processors-and-memory", title="Processors and memory",
            script=L(
                novice=f"Under the plastic air tunnel are the processors and the memory. This is the slowest part of starting "
                       f"up: the server tests and tunes each of its {c.dimms} memory slots, because the timing that works is "
                       "slightly different in every machine.",
                standard=f"Under the shroud: {word(c.sockets)} {'socket' if c.sockets == 1 else 'sockets'} for {c.cpu}, and "
                         f"{c.dimms} {c.memory} slots on {c.channels} channels per processor. Memory training is running, "
                         "the longest step of the start.",
                expert=f"{c.sockets}S {c.cpu}, {c.dimms} {c.memory} slots, {c.channels} channels a socket. Training."),
            camera=frame(c.r("cpus", "dimms")), region_ids=c.r("cpus", "dimms"), layer_reveal=SHROUD,
            trace_cursor=memory, duration_ms=22_000),
        TourStep(
            id=setup["id"], title=setup["title"], script=L(**setup["script"]), camera=frame(setup["regions"]),
            region_ids=setup["regions"], layer_reveal=SHROUD, trace_cursor=step_at(trace, setup["at"]),
            duration_ms=26_000, question=setup["question"]),
        TourStep(
            id=signature["id"], title=signature["title"], script=L(**signature["script"]),
            camera=frame(signature["regions"]), region_ids=signature["regions"], layer_reveal=SHROUD,
            trace_cursor=step_at(trace, signature["at"]), duration_ms=36_000),
        TourStep(
            id="closed-again", title="Lid on, working", script=L(**closing), camera=whole_map(anatomy), region_ids=[],
            layer_reveal=OUTSIDE, trace_cursor=len(trace) - 1, duration_ms=20_000),
    ]
    return TourResponse(
        tour=Tour(id=anatomy.id, title=f"Inside the PowerEdge {c.short}", intro=intro, steps=steps,
                  sources=[TourSource(label=s.label, url=s.url) for s in sources]),
        layers=layer_map(anatomy, outside), map_width=anatomy.width, map_height=anatomy.height)
