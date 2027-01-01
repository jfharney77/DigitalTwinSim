"""One sound meant for the left ear, and how much of it the right ear hears as well.

The ledger splits that sound's energy between two ears. The shares come from one
figure in decibels, which depends on how far the head is from the screen and from
the spot the loudspeakers are aimed at.
"""

from __future__ import annotations

from itertools import groupby

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import AIMED_DB, BEST_TO_CM, FADES_TO_CM, LOST_OFF_CM, NEAREST_CM, PLAIN_DB, SAFE_OFF_CM, SPEAKER_WATTS, SPEAKERS, TEST_MOVE_CM
from .leveling import L

ACT_PHASE = "follow"
ACT_TITLE = "Move your head, and see whether the sound comes along"
INTRO = L(
    novice="A sound seems to come from beside you when one ear hears it and the other hardly does. Headphones do that easily. Loudspeakers reach both ears at once, so a "
           "monitor has to aim. Watch the yellow spot, the one place where the aim is right, and watch what happens when the head moves.",
    standard="This monitor aims five loudspeakers so that a sound meant for one ear hardly reaches the other. That works in one small spot. A sensor finds the head, and "
             "the spot is moved to it.",
    expert="Five-driver array, crosstalk cancellation, head-tracked. One sweet spot, steered.")

#: The air is drawn as squares of 10 cm: 20 across, 8 deep, the nearest row 0.70 m from the screen.
COLS, ROWS, CELL_CM = 20, 8, 10
SEAT_CM = 100
BACK_CM = 140
FRIEND_SIDE_CM = 70


def aim(off_cm: float) -> float:
    """1 while the head is in the spot, 0 when it has left it."""
    return min(1.0, max(0.0, (LOST_OFF_CM - abs(off_cm)) / (LOST_OFF_CM - SAFE_OFF_CM)))


def reach(distance_cm: float) -> float:
    """1 in Dell's best range, falling to 0 where Dell's range ends."""
    return min(1.0, max(0.0, (FADES_TO_CM - distance_cm) / (FADES_TO_CM - BEST_TO_CM)))


def separation(on: bool, off_cm: float, distance_cm: float) -> float:
    """How much louder, in decibels, the left ear hears a sound meant for it."""
    return PLAIN_DB + (AIMED_DB - PLAIN_DB) * aim(off_cm) * reach(distance_cm) if on else PLAIN_DB


def ears(db: float) -> tuple[int, int]:
    """Percent of the energy in the left ear and in the right one."""
    ratio = 10 ** (db / 10)
    left = round(100 * ratio / (1 + ratio))
    return left, 100 - left


def effect(left: int) -> tuple[str, str]:
    """The effect in a word, and its colour."""
    if left >= ears(AIMED_DB)[0] - 3:
        return "strong", "good"
    return ("weaker", "warn") if left > ears(PLAIN_DB)[0] + 5 else ("none", "second")


def book(left: int, right: int):
    return ledger("Where a sound meant for the left ear lands", "%",
                  [("In the left ear", left), ("In the right ear", right)], "All of it that reaches this head",
                  "illustrative")


def squares(side_cm: int, distance_cm: int) -> list[int]:
    """The four squares a head takes up, seen from above."""
    col, row = COLS // 2 + side_cm // CELL_CM - 1, (distance_cm - NEAREST_CM) // CELL_CM - 1
    return [r * COLS + c for r in (row, row + 1) for c in (col, col + 1)]


def air(spot: tuple[int, int] | None, heads: list[tuple[tuple[int, int], str]]) -> list[tuple[str, int]]:
    """The room from above as runs of coloured squares: the spot, then the heads over it."""
    tones = ["off"] * (COLS * ROWS)
    if spot:
        for i in squares(*spot):
            tones[i] = "on"
    for place, tone in heads:
        for i in squares(*place):
            tones[i] = tone
    return [(t, len(list(run))) for t, run in groupby(tones)]


def _step(label: str, when: str, prose: dict[str, str], *, on: bool = True, seeing: bool = True, you: tuple[int, int] = (0, SEAT_CM),
          spot: tuple[int, int] | None = None, friend: bool = False, room: str = "", hold: int = 3) -> dict:
    aimed = you if on and seeing else spot
    off = you[0] - aimed[0] if aimed else 0
    left, right = ears(separation(on, off, you[1]))
    word, tone = effect(left)
    his = ears(PLAIN_DB)
    heads = [(you, tone)] + ([((FRIEND_SIDE_CM, SEAT_CM), "second")] if friend else [])
    steered = "on" if on else "off"
    looks = [
        look("switch", "on" if on else "off", tone=steered), look("source", "playing"),
        *[look(f"speaker-{i}", tone="on" if on or i <= 2 else "off") for i in range(1, SPEAKERS + 1)],
        look("sensor", "" if not on else "sees" if seeing else "blind", tone="off" if not on else "on" if seeing else "warn"),
        look("air", room, tone=tone, cells=air(aimed, heads)),
        look("your-left", f"{left}%", tone=tone, fill=left / 100), look("your-right", f"{right}%", tone=tone, fill=right / 100),
        look("friend-left", f"{his[0]}%" if friend else "", tone="second" if friend else "off", fill=his[0] / 100 if friend else 0),
        look("friend-right", f"{his[1]}%" if friend else "", tone="second" if friend else "off", fill=his[1] / 100 if friend else 0),
    ]
    if tone == "good":
        looks.append(look("best", tone="good"))
    elif tone == "warn":
        looks.append(look("fading", tone="warn"))
    lines = [line("source", "monitor", tone="on", weight=0.3)]
    lines += [line(f"speaker-{i}", "air", tone="on" if on or i <= 2 else "off", weight=0.25, moving=on or i <= 2) for i in range(1, SPEAKERS + 1)]
    lines.append(line("air", "sensor", tone="on" if on and seeing else "off", weight=0.1, moving=on and seeing))
    lit = ["air", "your-left", "your-right", "speaker-1", "speaker-2", *(["speaker-3", "speaker-4", "speaker-5", "sensor"] if on else []),
           *(["friend-left", "friend-right"] if friend else [])]
    whose = his if friend else (left, right)
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(*whose),
                readouts=[readout("whose ears the ledger counts", "your friend's" if friend else "yours"),
                          readout("the effect there", effect(whose[0])[0]), readout("your distance from the screen", f"{you[1] / 100:.2f} m")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A desk seen from above", dict(
            novice="You are looking down on a desk. The monitor is at the top. Behind the grey cloth under its screen are five small loudspeakers in a row. The big field "
                   "below is the air in front of the screen, cut into squares of ten centimetres. The blue squares are a head.",
            standard=f"The monitor from above, with its {SPEAKERS} loudspeakers of {SPEAKER_WATTS} W along the lower edge of the screen. The field is the air in front of it in "
                     "squares of 10 cm, starting 0.70 m away. The blue squares are a head at 1 m.",
            expert="Plan view, 10 cm grid from 0.70 m. 5 × 5 W under the panel. Listener at 1 m."),
             when="20:00, sitting down", lit=["monitor", "air", "speaker-1", "speaker-2", "speaker-3", "speaker-4", "speaker-5"],
             looks=[look("air", "a head at 1 m", tone="second", cells=air(None, [((0, SEAT_CM), "second")]))]),
        step(L, SETUP, "One sound, two ears", dict(
            novice="In the game somebody whispers at your left ear. To believe it, your left ear has to hear the whisper and your right ear hardly at all. The two bars on "
                   "the right will show how much of the whisper reaches each ear.",
            standard="The game plays a whisper that should sit at the left ear. The brain places it there only if the right ear hears much less of it. The two bars on the "
                     "right show each ear's share.",
            expert="Test signal: hard-left binaural cue. The bars are the share of energy at each ear."),
             when="20:05, in the game", lit=["source", "your-left", "your-right"],
             looks=[look("source", "a whisper"), look("air", "a head at 1 m", tone="second", cells=air(None, [((0, SEAT_CM), "second")]))],
             lines=[line("source", "monitor", weight=0.3)]),
        _step("Spatial Audio is off", "20:06", dict(
            novice="The feature is switched off first, to compare. The left two loudspeakers play the whisper, as on any monitor. It spreads, and both ears hear almost the "
                   "same. You hear a voice from the left of the screen, and nobody at your ear.",
            standard="With the feature off, the left two loudspeakers play the whisper and both ears hear nearly the same. It comes from the left of the screen. The shares "
                     "here and on the next steps are worked out by this twin and were not measured on the monitor.",
            expert="Off: plain stereo from drivers 1 and 2, about 1.4 dB between the ears. Modelled, not measured."), on=False, room="no spot"),
        _step("Switched on, and you sit still", "20:07", dict(
            novice="Now all five loudspeakers work together. Each plays its own version of the whisper, timed so that the versions add up at your left ear and cancel out at "
                   "your right one. That works in one spot the size of a head. You are in it, so the squares are green. The whisper is at your ear.",
            standard="All five loudspeakers play the whisper in slightly different versions that add up at the left ear and cancel at the right. It holds in a spot the size of a "
                     "head. Green means a head inside that spot: 91 to 9.",
            expert="Beamforming plus crosstalk cancellation, 10 dB between the ears. Head on target."), room="in the spot"),
        _step("Lean over with a hand on the sensor", "20:08", dict(
            novice="This is a test from Dell's own support page. A hand covers the sensor, so the monitor can't see you, and you lean 20 centimetres to the left. The yellow spot "
                   "stays where you were. You are in blue beside it, and the whisper has gone back to the screen. A hand's width was enough to lose it.",
            standard="Dell's own test: cover the sensor and move 20 cm. The spot, in yellow, stays in the old place. The head is out of it and the two ears are nearly even "
                     "again. A laboratory array of this kind held for about 5 cm either way.",
            expert="Tracking blinded, 20 cm offset: cancellation collapses to plain stereo. Tolerance in the lab is about ±5 cm."), seeing=False, you=(-TEST_MOVE_CM, SEAT_CM), spot=(0, SEAT_CM),
              room="beside the spot"),
        _step("The hand is gone, and the spot comes to you", "20:09", dict(
            novice="The hand is taken away and nobody moves. The sensor finds your head again, and within a second the five loudspeakers aim at the new place. The whisper is back "
                   "at your ear. You didn't look for the best seat. The best seat came to you, and it left the old place to do so.",
            standard="Uncover the sensor and, by Dell's test, the sound is back within one second. The loudspeakers have not turned; only the versions they play are worked out again "
                     "for the new place. The spot has moved to the head and left the middle empty.",
            expert="Tracking restored: filters updated in under 1 s, 10 dB back at −20 cm. Still a single sweet spot."), you=(-TEST_MOVE_CM, SEAT_CM), room="in the spot again", hold=5),
        _step("Push the chair back", "20:30", dict(
            novice="You lean back, 1.40 metres from the screen. The spot has followed, but out here it is weaker, so the squares are orange. Dell says to sit between 0.70 and 1.20 "
                   "metres. At 1.50 the range ends. On a sofa across the room this is a good ordinary monitor.",
            standard="At 1.40 m the spot has followed and fades, shown in orange. Dell's best range is 0.70 to 1.20 m, the effect \"can diminish\" up to 1.50, and Dell gives no range "
                     "beyond that.",
            expert="1.40 m: outside the 1.20 m optimum, partial effect. Nothing specified past 1.50 m."), you=(0, BACK_CM), room="in the spot, fading"),
        _step("A friend pulls up a chair", "21:00", dict(
            novice="You are back in the right place, and a friend sits beside you. The monitor follows one head, and it is yours. Your ears still get 91 and 9. Your friend's get "
                   "about what they would with the feature off. If you want to share the whisper, you have to share the chair.",
            standard="The spot stays with one head. The friend, 70 cm away in blue, hears what a plain monitor gives: 58 to 42. The maker of the method had it working for "
                     "one person at a time. Dell's own pages give no number of listeners.",
            expert="Single-listener system: the second seat gets plain stereo. Dell states no listener count."), friend=True, room="one spot, two heads", hold=4),
    ])


def _answer(off: int, distance: int, seeing: bool):
    left, right = ears(separation(True, 0 if seeing else off, distance))
    word, tone = effect(left)
    said = {"strong": "The sound sits at your left ear.", "weaker": "You still notice it, and less of it.", "none": "The sound comes from the screen, as on any monitor."}[word]
    why = ("" if word == "strong" else " You sit too far back." if reach(distance) < 1 and (seeing or aim(off) == 1) else
           f" Your head is {'partly ' if word == 'weaker' else ''}out of the spot, and the monitor can't see that." if reach(distance) == 1 else " You are too far back and off the spot.")
    return book(left, right), f"{left} to {right}. {said}{why}", tone


WHAT_IF = what_if(
    "Move the head yourself",
    L(novice="Choose where the head is and whether the monitor can see it. First cover the sensor and find out how little it takes to lose the effect. Then uncover it, and "
             "only the distance matters.",
      standard="Choose the head's place and whether the sensor sees it. Covered, the effect is gone after a hand's width. Uncovered, only the distance decides. The shares are the "
               "twin's arithmetic and not a measurement of this monitor.",
      expert="Offset, distance, tracking on or off. Modelled at 10 dB aimed and 1.4 dB plain."),
    [("off", "Head to the side", [("0 cm", 0), ("5 cm", 5), ("8 cm", 8), ("10 cm", 10), ("15 cm", 15), ("20 cm", 20)], 5),
     ("distance", "From the screen", [("0.70 m", 70), ("1.00 m", 100), ("1.20 m", 120), ("1.30 m", 130), ("1.40 m", 140), ("1.50 m", 150), ("3 m, a sofa", 300)], 1),
     ("sensor", "The sensor", [("covered by a hand", False), ("sees you", True)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Playing, and watching for your head",
    second="No spot: both ears hear nearly the same",
    good="In the spot: one ear hears most of it",
    warn="Fading, or the sensor is blind",
    ledger={"In the left ear": "good", "In the right ear": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert ears(AIMED_DB) == (91, 9) and ears(PLAIN_DB) == (58, 42)
