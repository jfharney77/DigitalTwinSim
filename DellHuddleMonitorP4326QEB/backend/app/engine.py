"""Eight people at a table, one camera, four microphones, and who gets through to the far end.

A chair is in the picture when its angle fits the width that the zoom leaves,
and within the microphones' range when it is at most three metres away. Both
come from the chair's place in the room.
"""

from __future__ import annotations

from math import hypot

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ASIDE_M, BEST_M, FRAMED, HALF_WIDTH, HEAD_M, MIC_M, MOST_ZOOM, PEOPLE, ROWS_M
from .leveling import L

ACT_PHASE = "meet"
ACT_TITLE = "Eight people come to a meeting, and the picture is enlarged"
INTRO = L(
    novice="This is a large screen for a small meeting room. It has a camera, four microphones and two loudspeakers built in, so that people elsewhere can see and hear the room. The camera sees almost the whole room, and its "
           "picture can be made larger. A voice can't be brought closer in the same way. Watch who is seen, and who is heard.",
    standard="The P4326QEB is a 43-inch monitor for small meeting rooms with camera, microphones and loudspeakers built in. The camera sees 120 degrees and can enlarge. The microphones were tested to 3 metres, and enlarging "
             "the picture doesn't change that.",
    expert="All-in-one huddle display: 120° DFOV with 4x digital zoom, against a 3 m tested mic range.")

#: Every chair in the room: id, metres along the table, metres to the side.
CHAIRS = [*[(f"left-{i + 1}", d, ASIDE_M) for i, d in enumerate(ROWS_M)], *[(f"right-{i + 1}", d, ASIDE_M) for i, d in enumerate(ROWS_M)], ("head", HEAD_M, 0.0)]
_PLACE = {i: (along, aside) for i, along, aside in CHAIRS}

EARLY = ("left-2", "right-2")
MIDDLE = (*EARLY, "left-3", "right-3", "left-4")
LATE = (*MIDDLE, "left-5", "right-5", "head")
CLOSER = ("left-1", "right-1", "left-2", "right-2", "left-3", "right-3", "left-4", "right-4")


def distance(chair: str) -> float:
    """Metres in a straight line from the screen to a chair."""
    return hypot(*_PLACE[chair])


def in_picture(chair: str, zoom: float = 1) -> bool:
    along, aside = _PLACE[chair]
    return aside / along <= HALF_WIDTH / zoom


def heard(chair: str, mic: str = "monitor") -> bool:
    """Within the tested range of the monitor's own microphones, or beside one that lies on the table."""
    return mic == "table" or distance(chair) <= MIC_M


def tally(seats: tuple[str, ...], zoom: float = 1, mic: str = "monitor") -> tuple[int, int, int]:
    """People seen and heard well, only seen, and not in the picture. Whoever hasn't come yet is in the last figure."""
    seen = [c for c in seats if in_picture(c, zoom)]
    both = sum(heard(c, mic) for c in seen)
    return both, len(seen) - both, PEOPLE - len(seen)


def book(both: int, seen: int, out: int):
    return ledger("What the far end gets of the eight", "people", [("In the picture, within 3 m of a microphone", both), ("In the picture, farther from any microphone", seen), ("Not in the picture, or not here yet", out)],
                  "People invited", "illustrative")


def _step(label: str, when: str, seats: tuple[str, ...], zoom: int, prose: dict[str, str], *, hold: int = 3) -> dict:
    both, only, _ = tally(seats, zoom)
    near = sum(heard(c) for c in seats)
    out = len(seats) - both - only
    looks = []
    for chair, *_ in CHAIRS:
        if chair not in seats:
            looks.append(look(chair, "", tone="off"))
        elif not in_picture(chair, zoom):
            looks.append(look(chair, "not seen", tone="off"))
        else:
            looks.append(look(chair, "clear" if heard(chair) else "too far", tone="good" if heard(chair) else "warn"))
    looks += [
        look("camera", tone="second"),
        look("picture", f"{both + only} seen", tone="second", cells=[("second", both + only), ("off", PEOPLE - both - only)]),
        look("sound", f"{near} clear", tone="warn" if len(seats) > near else "good", cells=[("good", near), ("warn", len(seats) - near), ("off", PEOPLE - len(seats))]),
        look("zoom", f"{zoom} times" if zoom > 1 else "not at all", tone="second" if zoom > 1 else "off"),
        look("camera-reach", "the whole room" if zoom == 1 else "the whole length, but narrower", tone="second", fill=1.0),
        look("mic-reach", f"{MIC_M:.0f} m", tone="on", fill=MIC_FILL),
    ]
    lit = ["camera", "mics", "picture", "sound", "camera-reach", "mic-reach", *(["zoom"] if zoom > 1 else []), *seats]
    if out:
        lit = [i for i in lit if i not in seats or in_picture(i, zoom)]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, hold=hold, book=book(*tally(seats, zoom)),
                lines=[line("camera", "picture", tone="second", weight=0.8 * (both + only) / PEOPLE), line("mics", "sound", tone="on", weight=0.8 * near / PEOPLE)],
                readouts=[readout("in the room", f"{len(seats)} people"), readout("the picture is enlarged", f"{zoom} times" if zoom > 1 else "not at all")])


#: The reach bars start at the screen and end behind the head of the table, 4.48 m away.
ROOM_M = 4.48
MIC_FILL = MIC_M / ROOM_M


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A screen with eyes and ears", dict(
            novice="The tall block is the screen, seen from above, hanging at the end of a long table. Built into it are a camera, four microphones and two loudspeakers. One cable to a laptop is enough for all of them.",
            standard="The monitor at the short end of the table, seen from above. Camera, four microphones and two loudspeakers are built in, and one USB-C cable joins them to the laptop.",
            expert="P4326QEB at the table end. Single USB-C to the host."),
             when="09:50", lit=["camera", "mics", "speakers", "usb"], looks=[look("camera", tone="second")]),
        step(L, SETUP, "How far each of them reaches", dict(
            novice=f"The camera sees the whole room, even the people right in front of the screen. The microphones were tested to {MIC_M:.0f} metres, and that is a little short of the end of this table. The two bars below the room show it, on the same scale as the chairs.",
            standard=f"The camera takes in about 113 degrees from side to side, and every chair in this room. The microphones were tested to {MIC_M:.0f} m, and Dell's guide calls {BEST_M} m the best distance. The bars are to the scale of the room.",
            expert=f"HFOV about 113°. Mics tested to {MIC_M:.0f} m, optimum {BEST_M} m."),
             when="09:52", lit=["camera", "mics", "camera-reach", "mic-reach"],
             looks=[look("camera", tone="second"), look("camera-reach", "the whole room", tone="second", fill=1.0), look("mic-reach", f"{MIC_M:.0f} m", tone="on", fill=MIC_FILL)]),
        _step("Two are early", "09:55", EARLY, 1, dict(
            novice="Two people come in and sit down near the front. The people at the other end of the line see them and hear them well.",
            standard=f"Two people sit {distance('left-2'):.1f} m from the screen. They are in the picture and within the microphones' range.", expert=f"Two at {distance('left-2'):.1f} m, seen and in range.")),
        _step("Three more, all within three metres", "09:58", MIDDLE, 1, dict(
            novice="Three more take the chairs behind them. All five sit within three metres of the screen, and all five are seen and heard.",
            standard="Five people, the farthest just under 3 m away. Everyone who is seen is also within the microphones' range.", expert="Five, max 2.99 m. All in range.")),
        _step("The last three take the far end", "10:00", LATE, 1, dict(
            novice="The last three come in and sit at the far end, as people do. The camera sees them, small and in the middle of the picture. But they are farther from the microphones than Dell has tested. A voice gets weaker with every "
                   "metre, and nobody promises how theirs will arrive.",
            standard=f"Three people sit {distance('left-5'):.1f} to {HEAD_M} m away. They are in the picture and beyond the 3 m. The far end sees eight and can count on hearing five.",
            expert=f"Three at {distance('left-5'):.1f} to {HEAD_M} m: in frame, out of mic range. 8 seen, 5 in range."), hold=4),
        _step("The picture gets larger", "10:05", LATE, FRAMED, dict(
            novice=f"The camera's program frames the group and makes the picture larger. Now the three at the back are {FRAMED} times as large, and one can read their faces. Their voices come exactly as before. The picture was brought closer, and "
                   "the microphones still hang where they hung.",
            standard=f"The framing program enlarges the picture {FRAMED} times, and everybody is still in it. The three at the back now look as if they sat about {HEAD_M / FRAMED:.0f} m away. For the microphones they sit where they sat. The two first figures have not moved.",
            expert=f"{FRAMED}x digital framing: apparent distance halved, acoustic distance unchanged. Ledger identical."), hold=5),
        _step("The chairs move forward", "10:15", CLOSER, 1, dict(
            novice="Somebody asks the three to come forward. They take the two chairs right in front of the screen and one that held the coats. Now all eight are within three metres. The camera has to show the whole width of the room again, or the two in front would be cut off.",
            standard="The three move to the empty chairs in front. All eight are within 3 m, and all eight are in the picture, because the camera shows its full width. The two in front sit about 50 degrees to the side, close to its edge.",
            expert="All eight inside 3 m at 1x. The front pair at 50° off axis, HFOV edge at 56°."), hold=4),
        _step("Now nobody may zoom", "10:20", CLOSER, FRAMED, dict(
            novice="Someone wants to see a face better and makes the picture larger by hand. The two right in front disappear from it. At this table one can have everybody heard, or a large picture of the far end, and not both.",
            standard=f"Enlarged {FRAMED} times by hand, the picture is about 74 degrees wide, and the two in front fall out of it. They are still heard. With eight people at this table the seats that suit the microphones don't suit the zoom.",
            expert=f"{FRAMED}x cuts HFOV to about 74°: front pair lost. Mic range and zoom want opposite seating."), hold=4),
    ])


_SEATS = {"loose": LATE, "closer": CLOSER, "five": MIDDLE}


def _answer(seating: str, zoom: int, mic: str):
    seats = _SEATS[seating]
    both, only, _ = tally(seats, zoom, mic)
    out = len(seats) - both - only
    here = len(seats)
    page = book(*tally(seats, zoom, mic))
    if both == here:
        return page, f"All {here} people are in the picture and close enough to a microphone.", "good"
    parts = []
    if only:
        parts.append(f"{only} {'is' if only == 1 else 'are'} seen but {'sits' if only == 1 else 'sit'} beyond the microphones' 3 m")
    if out:
        parts.append(f"{out} {'is' if out == 1 else 'are'} cut off by the zoom")
    return page, f"Of the {here} people, {' and '.join(parts)}.", "warn"


WHAT_IF = what_if(
    "Your meeting",
    L(novice="Choose where people sit, how much the picture is enlarged, and which microphone is used. See whether any zoom ever brings a voice closer. Then find the one change that lets everybody sit where they like.",
      standard="Choose the seats, the zoom and the microphone. No zoom ever moves anybody into the microphones' range. A second microphone on the table does.",
      expert="Seating, digital zoom and mic choice. Zoom only ever removes people."),
    [("seating", "Seats", [("eight, three at the far end", "loose"), ("eight, all moved forward", "closer"), ("five, before the others come", "five")], 0),
     ("zoom", "Picture enlarged", [("as it is", 1), ("2 times", 2), ("3 times", 3), (f"{MOST_ZOOM} times", MOST_ZOOM)], 0),
     ("mic", "Microphone", [("in the monitor", "monitor"), ("one on the table", "table")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="How far the microphones reach",
    second="What the camera sees",
    good="Within 3 m, heard well",
    warn="Seen, but beyond the 3 m",
    off="An empty chair, or not in the picture",
    ledger={"In the picture, within 3 m of a microphone": "good", "In the picture, farther from any microphone": "warn", "Not in the picture, or not here yet": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
