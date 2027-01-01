"""Twelve colleagues in one open office, and who hears what of your call.

The sum is the same for you and for the bar: a loudness at half a meter, less a
few decibels for each doubling of the distance. Where 45 dB are left, a
colleague can no longer follow. The program in the bar never enters that sum.
"""

from __future__ import annotations

from math import log2

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DECAY_RANGE, DOOR_DB, EAR_M, FOLLOW_DB, OFFICE_DECAY, SEATS, TALK_DB
from .leveling import L

ACT_PHASE = "call"
ACT_TITLE = "One call, and who else hears it"
INTRO = L(
    novice="This is a narrow loudspeaker with a microphone in it. It clings to the lower edge of a monitor, so nobody needs to wear a headset for a call. A program inside keeps the noise of the office away "
           "from the person you talk to. Follow one call in a room with twelve colleagues, and count what each of them hears.",
    standard="The SB725 is a speaker bar for calls. Its program keeps the radio and the keys out of the call. Nothing keeps the call out of the room. Count which of twelve colleagues can follow both sides.",
    expert="AINC guards the uplink. The room gets the unfiltered loudspeaker. Count listeners by distance.")

#: The four parts of the room, by the last seat in each.
ZONES = (("near", 0, 2), ("neighbors", 2, 4), ("middle", 4, 8), ("far", 8, 12))
LOUDER = 6


def level(at_ear: float, meters: float, decay: float = OFFICE_DECAY, door: bool = False) -> float:
    """What is left of a sound at ``meters`` when it is ``at_ear`` at half a meter."""
    return at_ear - decay * log2(meters / EAR_M) - (DOOR_DB if door else 0)


def sides(bar_db: float | None, meters: float, decay: float = OFFICE_DECAY, door: bool = False) -> int:
    """How many sides of the call a colleague can follow: you, and the caller if a loudspeaker is on."""
    you = level(TALK_DB, meters, decay, door) >= FOLLOW_DB
    caller = bar_db is not None and level(bar_db, meters, decay, door) >= FOLLOW_DB
    return you + caller


def audience(bar_db: float | None, decay: float = OFFICE_DECAY, door: bool = False) -> tuple[int, int, int]:
    heard = [sides(bar_db, m, decay, door) for m in SEATS]
    return heard.count(2), heard.count(1), heard.count(0)


def book(both: int, one: int, none: int):
    return ledger("What the twelve colleagues can follow", "people", [("Both sides of the call", both), ("One side only", one), ("Nothing", none)], "Colleagues in the room", "illustrative")


_TONE = {2: "warn", 1: "second", 0: "off"}


def _room(bar_db: float | None, door: bool) -> tuple[list, list]:
    looks, lines = [], []
    before = "desk" if not door else None
    for name, a, b in ZONES:
        heard = sorted((sides(bar_db, m, door=door) for m in SEATS[a:b]), reverse=True)
        top = heard[0]
        text = {2: "both sides", 1: "one side", 0: "nothing"}[top]
        looks.append(look(name, text, tone=_TONE[top], cells=[(_TONE[k], heard.count(k)) for k in (2, 1, 0)]))
        if top and before:
            if before == "desk":
                lines += [line("desk", "door", tone=_TONE[top], weight=0.9), line("door", name, tone=_TONE[top], weight=0.75)]
            else:
                lines.append(line(before, name, tone=_TONE[top], weight=0.5 if name == "neighbors" else 0.25))
            before = name
        else:
            before = None
    if door:
        lines.append(line("desk", "door", tone="warn", weight=0.9))
    return looks, lines


def _step(label: str, when: str, prose: dict[str, str], *, bar_db: float | None, door: bool = False, hold: int = 3) -> dict:
    both, one, none = audience(bar_db, door=door)
    bar = bar_db is not None
    looks, lines = _room(bar_db, door)
    looks += [
        look("you", "talking"), look("radio", "playing", tone="warn"),
        look("microphone", "in the bar" if bar else "headset"),
        look("program", "voice only" if bar else "not there", tone="good" if bar else "off"),
        look("caller", "hears only you" if bar else "hears the radio too", tone="good" if bar else "warn"),
        look("speaker", f"{bar_db} dB" if bar else "on your ears", tone="on" if bar else "off"),
        look("desk", "both voices" if bar else "your voice", tone="warn" if bar else "second"),
        look("door", "shut" if door else "open", tone="good" if door else "off"),
    ]
    lines += [line("you", "microphone", tone="on"), line("radio", "microphone", tone="warn"), line("microphone", "program", tone="on"), line("microphone", "program", tone="warn"),
              line("program", "caller", tone="on"), line("caller", "speaker", tone="second"), line("speaker", "desk", tone="on" if bar else "off", moving=bar)]
    if not bar:
        lines.append(line("program", "caller", tone="warn"))
    return step(L, ACT_PHASE, label, prose, when=when, looks=looks, lines=lines, hold=hold, book=book(both, one, none),
                lit=["you", "radio", "microphone", "caller", "desk", "near", "neighbors", "middle", "far", *(["program", "speaker"] if bar else []), *(["door"] if door else [])],
                readouts=[readout("colleagues who follow both sides", f"{both} of {len(SEATS)}")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A desk in an open office", dict(
            novice="You sit at a desk in a large room, and twelve colleagues sit in it too. Two are close by, four are at the far end. A radio is playing and keys are clicking. In a moment a call will come in.",
            standard="An open office with twelve colleagues, seen as four strips by their distance from your desk. The nearest sits 2 m away, the last 28 m. A radio plays on your desk.",
            expert="Open plan, 12 listeners at 2 to 28 m (illustrative)."),
             when="9:00", lit=["you", "radio", "desk", "near", "neighbors", "middle", "far"], looks=[look("you", "at your desk"), look("radio", "playing", tone="warn")]),
        step(L, SETUP, "One way into the call, two ways out of it", dict(
            novice="Your voice goes into a microphone and on to the caller. The caller's voice comes back and turns into sound at your desk. From there it goes into the room as well as into your ear. Along the "
                   "top there can be a guard who decides what passes, and that is the program in the bar. In the room there is only air.",
            standard="The upper row is the way to the caller. A program can sit on it and sort voices from noise. The lower row is the way through the air. Sound gets weaker there with distance, by about 5 dB each "
                     "time it doubles, and nothing sorts it.",
            expert="Uplink: filterable. Room path: distance loss only, about 5.1 dB per doubling in measured offices."),
             when="9:05", lit=["microphone", "program", "caller", "speaker", "desk", "door"],
             lines=[line("you", "microphone"), line("microphone", "program"), line("program", "caller"), line("caller", "speaker", tone="second"), line("speaker", "desk", tone="second"),
                    line("desk", "door", tone="second"), line("door", "near", tone="second", weight=0.6), line("near", "neighbors", tone="second", weight=0.35),
                    line("neighbors", "middle", tone="second", weight=0.15)]),
        _step("A plain headset", "Monday's call", dict(
            novice="On Monday you wear a simple headset. The caller's voice stays in your ears. Four colleagues hear you talking and have to guess the other half. The caller, though, hears your radio and asks "
                   "you to turn it off.",
            standard="A headset with an ordinary microphone. The caller hears the radio. In the room four colleagues can follow your half of the call, and nobody hears the caller.",
            expert="Plain headset: noisy uplink, half a conversation in the room."), bar_db=None),
        _step("The soundbar on the monitor", "Tuesday's call", dict(
            novice="On Tuesday the bar hangs under the monitor. Its program lets voices through and keeps the radio back, and the caller says how quiet it is at your place. The caller's voice now comes out of a "
                   "loudspeaker, as loud as if they sat across from you. The same four colleagues who heard you yesterday hear both of you today.",
            standard="The program holds back the radio, and the caller hears only you. The bar speaks as loudly as a person across the table, so it carries as far as you do, about 7.6 m. Four colleagues can now "
                     "follow both sides. The program guards the way to the caller and has no say in the room.",
            expert="AINC cleans the uplink. The bar at 65 dB / 0.5 m reaches 45 dB at 7.6 m: 4 of 12 get both sides."), bar_db=TALK_DB, hold=5),
        _step("The caller speaks softly", "Wednesday's call", dict(
            novice="On Wednesday the caller has a quiet voice, so you turn the bar up. Now eight colleagues hear the caller. Four of them sit too far away to hear you, so they get the other half of the talk. The "
                   "caller notices nothing of this.",
            standard="The bar goes up by 6 dB, and the caller's voice now carries about 17 m. Your own voice gets no louder. Four colleagues hear both sides, and four more hear the caller alone.",
            expert="+6 dB: caller audible to 17 m. 4 both, 4 far-end only."), bar_db=TALK_DB + LOUDER),
        _step("Turned down, and the chair moved closer", "Thursday's call", dict(
            novice="On Thursday you pull the chair close to the monitor. At half the distance you hear the bar just as well when it is turned down. Two colleagues still hear everything. Two others hear only you.",
            standard="At half the distance your ear gets the same loudness with the bar 6 dB lower. The caller now carries only about 3.4 m. Two colleagues hear both sides and two hear only you. That costs nothing, and "
                     "it is the most the bar can do in an open room.",
            expert="Half the listening distance buys 6 dB: far end to 3.4 m, 2 both, 2 near-end only."), bar_db=TALK_DB - LOUDER),
        _step("A room with a door", "Friday's call", dict(
            novice="On Friday you take the call in a small room and shut the door. The bar can be as loud as it likes. All twelve colleagues work in peace. This is where the bar belongs, and it costs a room.",
            standard="The same bar in a small room with the door shut. About 35 dB stay behind the door, and nobody outside can follow a word. A reviewer recommends the bar for just that. The price of it is a room.",
            expert="Closed room: about 35 dB of isolation, 0 of 12. The bar's proper habitat."), bar_db=TALK_DB, door=True, hold=4),
    ])


def _people(n: int) -> str:
    return f"{n} colleague{'' if n == 1 else 's'}"


def _answer(place: tuple[bool, bool], bar_db: int, decay: float):
    bar, door = place
    both, one, none = audience(bar_db if bar else None, decay, door)
    page = book(both, one, none)
    if not bar:
        return page, f"With a headset nobody in the room hears the caller, and {_people(one)} can follow your half of the call.", "second"
    if door:
        return page, "Behind the shut door none of the 12 colleagues can follow a word.", "good"
    if not both + one:
        return page, "None of the 12 colleagues can follow a word, although no door is shut.", "good"
    said = f"{_people(both)} can follow both sides of the call" if both else "Nobody can follow both sides of the call"
    if one:
        said += f", and {one} more {'hears' if one == 1 else 'hear'} one side"
    return page, said + ". The caller hears none of the office in any case.", "warn" if both > 2 else "on"


WHAT_IF = what_if(
    "Place your call",
    L(novice="Choose where you take the call, how loud the bar is at your ear, and what kind of room it is. Look for a loudness at which the bar bothers nobody without a door. It is hard to find.",
      standard="Choose the device and the place, the loudness of the bar at half a meter, and how fast the room swallows sound. The three rooms are the worst, the average and the best of 28 measured offices. "
               "Your own voice stays at 65 dB.",
      expert="Listener count over device, SPL at 0.5 m and D2,S. Near-end talker fixed at 65 dB."),
    [("place", "How you take the call", [("headset", (False, False)), ("soundbar, open office", (True, False)), ("soundbar, door shut", (True, True))], 1),
     ("loud", "Loudness of the bar", [("53 dB, very soft", 53), ("59 dB", 59), ("65 dB, a conversation", 65), ("71 dB", 71), ("77 dB, loud", 77)], 2),
     ("room", "The room", [("hard walls", DECAY_RANGE[0]), ("average office", OFFICE_DECAY), ("best damped", DECAY_RANGE[1])], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="You, the microphone and the bar",
    second="One side of the call",
    good="Kept apart: a clean voice, or a shut door",
    warn="Both sides in the room, or noise in the call",
    off="Nothing to follow, or not in use",
    ledger={"Both sides of the call": "warn", "One side only": "second", "Nothing": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
