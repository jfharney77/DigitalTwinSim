"""A speakerphone on 75 cm of cable: who at the table is within its reach, for each seat of the laptop.

The ledger counts the seats that are near, further away and out of reach. The
wireless model may lie anywhere and has a battery. The wired one has neither.
"""

from __future__ import annotations

from math import hypot, sqrt

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CABLE_M, FIRST_SEAT_M, HEAD_BEHIND_M, LAPTOP_FROM_EDGE_M, NEAR_M, REACH_M, SEAT_STEP_M, SEATS_A_SIDE, TABLE_DEPTH_M
from .leveling import L

ACT_PHASE = "leash"
ACT_TITLE = "Move the laptop, and see who is heard"
INTRO = L(
    novice="A speakerphone is a flat round box with a loudspeaker and microphones. It lies on a meeting table so that people who aren't in the room can hear everybody who is. This one gets its power from a laptop through a short cable. "
           "It is never empty, and it can't go where the laptop isn't. Watch what that means at a long table.",
    standard="The SP325 is a wired speakerphone on 75 cm of cable. It never runs out of power, but it lies wherever the laptop's owner sits. At a table for ten that decides who is heard.",
    expert="USB speakerphone, 0.75 m tether, 2.5 m pickup. Laptop position decides coverage.")

#: How far from the laptop the speakerphone can lie along the table, on the table's middle line.
LEASH_M = sqrt(CABLE_M ** 2 - (TABLE_DEPTH_M / 2 - LAPTOP_FROM_EDGE_M) ** 2)
#: How far a head is from the table's middle line.
ACROSS_M = TABLE_DEPTH_M / 2 + HEAD_BEHIND_M


def seat_at(i: int) -> float:
    """Meters along the table to seat ``i``, counted from 0 at the near end."""
    return FIRST_SEAT_M + SEAT_STEP_M * i


def middle(per_side: int) -> float:
    return (seat_at(0) + seat_at(per_side - 1)) / 2


def disc_at(laptop: float, per_side: int) -> float:
    """Where the wired speakerphone lies: as near to the table's middle as the cable lets it."""
    return laptop + max(-LEASH_M, min(LEASH_M, middle(per_side) - laptop))


def far(disc: float, i: int) -> float:
    return hypot(seat_at(i) - disc, ACROSS_M)


def count(disc: float | None, per_side: int = SEATS_A_SIDE) -> tuple[int, int, int]:
    """Seats near, further away and out of reach. ``None`` is a speakerphone that is off."""
    if disc is None:
        return 0, 0, 2 * per_side
    d = [far(disc, i) for i in range(per_side)]
    near, reached = sum(x <= NEAR_M for x in d), sum(x <= REACH_M for x in d)
    return 2 * near, 2 * (reached - near), 2 * (per_side - reached)


def book(near: int, further: int, out: int):
    return ledger("Who the far side can hear", "seats", [("Within 1.5 m", near), ("Up to 2.5 m", further), ("Out of reach", out)], "Seats at the table", "arithmetic")


SEATS = [f"{side}-{i + 1}" for side in ("top", "bottom") for i in range(SEATS_A_SIDE)]
END, MID = seat_at(0), middle(SEATS_A_SIDE)


def _seats(disc: float | None):
    out = []
    for side in ("top", "bottom"):
        for i in range(SEATS_A_SIDE):
            if disc is None:
                out.append(look(f"{side}-{i + 1}", "unheard", tone="warn"))
            else:
                m = far(disc, i)
                out.append(look(f"{side}-{i + 1}", f"{m:.1f} m", tone="good" if m <= NEAR_M else "second" if m <= REACH_M else "warn"))
    return out


def _step(label: str, when: str, laptop: str, model: str, prose: dict[str, str], hold: int = 3) -> dict:
    """``laptop`` is ``end`` or ``mid``; ``model`` is ``wired``, ``wireless`` or ``empty``."""
    at = {"end": END, "mid": MID}[laptop]
    disc = {"wired": disc_at(at, SEATS_A_SIDE), "wireless": MID, "empty": None}[model]
    place = "disc-end" if model == "wired" and laptop == "end" else "disc-mid"
    other = "disc-mid" if place == "disc-end" else "disc-end"
    near, further, out = count(disc)
    looks = [
        *_seats(disc),
        look(f"laptop-{laptop}", "laptop"), look("laptop-mid" if laptop == "end" else "laptop-end", "no laptop", tone="off"),
        look(place, {"wired": "on the cable", "wireless": "no cable", "empty": "silent"}[model], tone="warn" if model == "empty" else "on"), look(other, "nothing here", tone="off"),
        look("power", {"wired": "the laptop", "wireless": "battery, full", "empty": "battery, empty"}[model], tone="warn" if model == "empty" else "on", fill=0.03 if model == "empty" else 1),
    ]
    return step(L, ACT_PHASE, label, prose, when=when, lit=[*SEATS, f"laptop-{laptop}", place, "power"], looks=looks,
                lines=[line(f"laptop-{laptop}", place, weight=0.35)] if model == "wired" else [], hold=hold, book=book(near, further, out),
                readouts=[readout("furthest head", "nobody is heard" if disc is None else f"{max(far(disc, i) for i in range(SEATS_A_SIDE)):.1f} m"), readout("people who have to move", "1" if laptop == "mid" else "0")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A table for ten, seen from above", dict(
            novice="You are looking down on a long meeting table, with five chairs on each side. The table is 4.6 meters long, about as long as a family car. Ten people here want to talk to somebody in another town.",
            standard="A table of 4.6 by 1.2 m from above, five seats on each long side.", expert="Boardroom table, 4.6 × 1.2 m, 10 seats."),
             when="ten to nine", lit=[*SEATS, "table"], looks=[look("disc-end", "nothing here", tone="off"), look("disc-mid", "nothing here", tone="off")]),
        step(L, SETUP, "One plug, and it is on", dict(
            novice="Somebody opens a laptop and plugs the speakerphone in. That is all it needs. It takes its power from the laptop through 75 centimeters of cable. There is no battery in it, so nobody can forget to charge it.",
            standard="The speakerphone is plugged into the laptop with its own cable of 75 cm. Power and sound both come through it. There is no battery and no Bluetooth.",
            expert="USB-C, bus powered, 0.75 m captive cable. No battery, no Bluetooth."),
             when="five to nine", lit=["laptop-end", "disc-end", "power"],
             looks=[look("laptop-end", "laptop"), look("disc-end", "on the cable"), look("power", "the laptop", fill=1)], lines=[line("laptop-end", "disc-end", weight=0.35)]),
        _step("The laptop sits at the end", "nine o'clock", "end", "wired", dict(
            novice="The person with the laptop came in last and took the first chair by the door. The speakerphone goes as far towards the middle as the cable lets it. That isn't far. Green chairs are near it, blue ones a bit further away. "
                   "The two orange ones at the other end are 3 meters away, and it hears up to 2.5. Nobody in the room notices. The people on the line only hear that two of them mumble.",
            standard="The laptop is at the first seat, so the speakerphone lies 1.2 m from that end. Six seats are within 1.5 m (green) and two within 2.5 (blue). The last two are 3.0 m away and out of reach (orange). Only the far side notices.",
            expert="Laptop at seat 1, disc at 1.19 m. 6 near, 2 at up to 2.5 m, 2 at 3.0 m and lost."), hold=4),
        _step("Two people change seats", "five past nine", "mid", "wired", dict(
            novice="The person with the laptop changes places with somebody in the middle. The speakerphone comes along like a dog on a leash. Now the furthest chair is 2 meters away and everybody can be heard. It cost nothing and took half a minute.",
            standard="With the laptop at the middle seat, the speakerphone lies in the middle of the table. The furthest heads are 1.97 m away, and nobody is out of reach. Nothing was bought and nothing was turned up.",
            expert="Laptop at seat 3: worst case 1.97 m, 0 lost. Cost: one swap."), hold=5),
        _step("The wireless one doesn't care", "Tuesday, nine o'clock", "end", "wireless", dict(
            novice="The dearer model without a cable can lie in the middle of the table while the laptop stays by the door. Nobody has to get up. The chairs have the same colors as after the change of seats.",
            standard="A wireless speakerphone in the middle does the same with the laptop at the end. Its circles are taken to be the same size.",
            expert="Wireless unit, centered: same coverage, laptop anywhere.")),
        _step("Nobody charged it", "Thursday, nine o'clock", "end", "empty", dict(
            novice="Two days later it lies in the same place and stays silent. The battery is empty, because everybody thought that somebody else had charged it. Now nobody is heard at all, wherever they sit.",
            standard="On Thursday its battery is empty. The best place on the table is worth nothing, and all ten seats are out.",
            expert="Battery flat: 0 of 10.")),
        _step("The cable again, any day of the week", "Thursday, five past nine", "mid", "wired", dict(
            novice="The one with the cable comes out of the drawer and works, as it would have on any other day. What it asks for is small and comes back every time: whoever has the laptop must sit in the middle, even if they came late or want to be near "
                   "the door. At a table for fourteen even the middle chair isn't enough.",
            standard="Plugged in, it works at once and does as well as the wireless one on its best day. The price comes back every morning: the laptop has to be in the middle. With seven seats on a side even that leaves the four corners out of reach.",
            expert="Same coverage on any day, no charging. Constraint: laptop at the center; at 7 a side it still loses 4."), hold=4),
    ])


#: Seats the laptop can take in the panel, for any table.
PLACES = {"end": lambda n: seat_at(0), "next": lambda n: seat_at(1) if n > 2 else seat_at(0), "mid": middle}


def answer(per_side: int, place: str, model: str) -> tuple[int, int, int]:
    disc = {"wired": disc_at(PLACES[place](per_side), per_side), "wireless": middle(per_side), "empty": None}[model]
    return count(disc, per_side)


def _answer(per_side: int, place: str, model: str):
    near, further, out = answer(per_side, place, model)
    if model == "empty":
        said, tone = "The battery is empty, and nobody is heard, wherever they sit.", "warn"
    elif out:
        whose = "even from the middle of the table" if model == "wireless" or place == "mid" else "with the laptop there"
        said, tone = f"{out} of {2 * per_side} seats are out of reach {whose}.", "warn"
    else:
        said, tone = f"All {2 * per_side} seats are within 2.5 m, {"all" if near == 2 * per_side else near} of them within 1.5.", "good"
    return book(near, further, out), said, tone


WHAT_IF = what_if(
    "Your table",
    L(novice="Choose how long the table is and where the laptop is. Find the shortest table at which the end seat is a mistake, and the length at which no seat is right any more.",
      standard="Choose the table, the laptop's seat and the model. With four on a side any seat will do, with five the end seat won't, and with seven nothing will.",
      expert="Seats per side, laptop seat, model. Tether matters at 5 and 6 a side; at 7 reach is the limit."),
    [("table", "Seats on each side", [(str(n), n) for n in range(2, 8)], 3),
     ("laptop", "The laptop is", [("at the end", "end"), ("one seat further in", "next"), ("in the middle", "mid")], 0),
     ("model", "The speakerphone", [("with the cable", "wired"), ("wireless, charged", "wireless"), ("wireless, empty", "empty")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The laptop, the speakerphone and its power",
    second="Heard, from up to 2.5 m",
    good="Heard well, within 1.5 m",
    warn="Not heard, or no power",
    ledger={"Within 1.5 m": "good", "Up to 2.5 m": "second", "Out of reach": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)

