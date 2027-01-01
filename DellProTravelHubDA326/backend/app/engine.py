"""One charger's watts, and how many of them the laptop is offered.

The ledger splits the rating of the charger on the desk: offered to the laptop,
kept back by the hub, and more than the hub can pass on. A different charger is a
different total, which is the point of the comparison.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import FULL_SPEED, KEEPS, LEAST, MOST_ON
from .leveling import L

ACT_PHASE = "charger"
ACT_TITLE = "Plug in three chargers, and see what is left for the laptop"
MOVING_TOTAL = "the total is the rating of the charger, and the steps compare chargers of 65, 100 and 130 W"
INTRO = L(
    novice="A travel hub is a small round box that turns one socket of a laptop into seven. Plug the laptop's charger into it, and one cable does everything. But the hub runs on that charger too. "
           "Every small square on this map is one watt. Watch how many blue ones there are, and which charger can spare them.",
    standard="The DA326 has no power supply of its own. It sits between the charger and the laptop and keeps some of the watts. Of 100 W the laptop is offered 85. With a big charger nobody notices, "
             "and with a small one the same share is what is missing.",
    expert="Bus-powered hub with USB PD pass-through: 100 W in, 85 W out. At 65 W in, the reserve matters.")

SQUARES = 130
#: Chargers whose figure through the hub is Dell's own.
DELL_FIGURES = {130, 100}


def offered(charger: int, through_hub: bool = True) -> int:
    """Watts offered to the laptop."""
    return max(0, min(MOST_ON, charger - KEEPS)) if through_hub else charger


def split(charger: int, through_hub: bool = True) -> tuple[int, int, int]:
    """The rating as offered, kept back, and beyond what the hub passes on."""
    on = offered(charger, through_hub)
    kept = min(KEEPS, charger) if through_hub else 0
    return on, kept, charger - on - kept


def known(charger: int, through_hub: bool = True) -> str:
    """How the offer is known."""
    if not through_hub:
        return "the charger's rating"
    return "Dell's figure" if charger in DELL_FIGURES else "inferred, not Dell's"


def book(parts: tuple[int, int, int], basis: str = "arithmetic"):
    return ledger("The charger's watts", "W", [("Offered to the laptop", parts[0]), ("Kept back by the hub", parts[1]), ("More than the hub passes on", parts[2])],
                  "The charger's rating", basis)


#: The sockets, and what is in them when they are in use.
PLUGGED = {"hdmi": "a screen", "network": "a cable", "usb-a-slow": "a mouse", "usb-a-fast": "a disk"}
SOCKETS = ["hdmi", "displayport", "network", "usb-a-slow", "usb-a-fast", "usb-c-data"]


def _step(label: str, when: str, charger: int, prose: dict[str, str], lit: list[str], *, hub: bool = True, busy: bool = False, hold: int = 3) -> dict:
    parts = split(charger, hub)
    on, kept, over = parts
    enough = on >= FULL_SPEED
    looks = [
        look("charger", f"{charger} W", tone="on", cells=[("on", on), ("second", kept), ("off", over)]),
        look("laptop", f"{on} W", tone="good" if enough else "warn", cells=[("on", on), ("warn", max(0, FULL_SPEED - on))]),
        look("charging", "full speed" if enough else "slower", tone="good" if enough else "warn"),
        look("direct", "in use" if not hub else "not used", tone="on" if not hub else "off"),
        look("charger-port", f"{charger} W" if hub else "empty", tone="on" if hub else "off"),
        look("controller", f"keeps {kept} W" if hub else "asleep", tone="second" if hub else "off"),
        look("tail", f"{on} W" if hub else "wound in", tone="on" if hub else "off"),
        look("chips", "awake" if hub else "asleep", tone="second" if hub else "off"),
    ]
    lines = []
    if hub:
        for s in SOCKETS:
            looks.append(look(s, PLUGGED.get(s, "empty") if busy else "empty", tone="second" if busy and s in PLUGGED else "off"))
        lines += [line("charger", "charger-port", weight=charger / SQUARES), line("charger-port", "controller", weight=charger / SQUARES), line("controller", "tail", weight=on / SQUARES),
                  line("tail", "laptop", weight=on / SQUARES), line("controller", "chips", tone="second", weight=0.15)]
        lines += [line("controller", s, tone="second" if busy and s in PLUGGED else "off", weight=0.1, moving=busy and s in PLUGGED) for s in ("usb-a-slow", "usb-a-fast", "usb-c-data")]
    else:
        lines += [line("charger", "direct", weight=0.5), line("direct", "laptop", weight=0.5)]
        looks += [look(s, tone="off") for s in SOCKETS]
    how = known(charger, hub)
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(parts, "illustrative" if how.startswith("inferred") else "arithmetic"),
                readouts=[readout("the laptop is offered", f"{on} of {charger} W"), readout("how that is known", how)])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Seven sockets on one cable", dict(
            novice="Thin laptops have few sockets. This little hub plugs into one of them and has seven: for a screen, a network cable, a mouse, a disk and so on. It fits in a pocket and has no plug for the wall.",
            standard="The hub is a round case of 2.80 inches with a short cable that winds into it. One cable goes to the laptop, and seven sockets come out. It has no power supply.",
            expert="Bus-powered 7-in-1: HDMI, DP, 2.5GbE, 2 × USB-A, 2 × USB-C, one of them for PD in."),
             when="packing for a trip", lit=["hub", *SOCKETS, "charger-port", "tail"]),
        step(L, SETUP, "One square is one watt", dict(
            novice="On the left are the watts a charger can give, one small square for each. On the right are the watts the laptop is offered. This laptop charges at full speed from 60 watts up. Below that it "
                   "still charges, and takes longer.",
            standard=f"Left the charger, right the laptop, one square to a watt. The laptop is a Dell Pro 7 14 2-in-1: it wants a 65 W charger, slows down under {FULL_SPEED} W and needs at least {LEAST}.",
            expert="1 W per cell. Load: a laptop specified for 65 W, slow charge below 60 W, minimum 27 W."),
             when="packing for a trip", lit=["charger", "laptop", "charging"],
             looks=[look("charger", "up to 130 W", cells=[("on", SQUARES)]), look("laptop", "60 W is enough", tone="good", cells=[("good", FULL_SPEED)]), look("charging", "from 60 W")]),
        _step("The laptop's own charger, no hub", "at home", 65, dict(
            novice="At home the 65 watt charger goes straight into the laptop. All 65 squares arrive. The laptop charges as fast as it can.",
            standard="The laptop's own 65 W charger, plugged straight in: 65 W offered, and charging at full speed.",
            expert="65 W direct: 65 W contract, full-speed charge."), ["charger", "direct", "laptop", "charging"], hub=False),
        _step("A big charger through the hub", "at the office", 130, dict(
            novice="At the office there is a 130 watt charger from Dell. It goes into the hub, with a screen, a network cable, a mouse and a disk. The laptop is offered 100 watts, the most this hub passes on. "
                   "The rest feeds the hub or isn't used, and nobody misses it.",
            standard="Dell's 130 W charger through the hub, with four things plugged in. Dell states up to 100 W for the laptop, which is as much as the hub passes on. 30 W stay behind, and the laptop has far more than it "
                     "needs.",
            expert="130 W Dell in, up to 100 W out, the pass-through ceiling. Reserve invisible."), ["charger", "charger-port", "controller", "tail", "laptop"], busy=True),
        _step("A 100 watt charger through the hub", "at a customer's", 100, dict(
            novice="Next day it is a 100 watt charger of another make, and nothing else is plugged into the hub. The laptop is still not offered 100. It is offered 85. The hub has put 15 watts aside, in blue, "
                   "for its own chips and for whatever you may plug in next.",
            standard="A 100 W charger of another make, and every other socket empty. Dell states up to 85 W for the laptop. The hub sets 15 W aside for its chips and its sockets before the laptop is asked. \"Up to\" "
                     "means that this is the best case.",
            expert="100 W third-party in, up to 85 W out with nothing attached. 15 W reserved up front."), ["charger", "charger-port", "controller", "tail", "laptop"], hold=5),
        _step("The small charger through the hub", "in the hotel", 65, dict(
            novice="In the hotel you have only the small 65 watt charger. If the hub takes its 15 watts from this one too, the laptop is offered 50. The orange squares are the ten that are missing. It still charges, and it "
                   "takes longer. A message about a weak charger may appear, and it won't mention the hub. The 50 is our own arithmetic. Dell gives no number for this charger.",
            standard="The laptop's own charger again, now through the hub. If the hub keeps the same 15 W, which is inferred and not stated by Dell, 50 W are left, 10 under this laptop's mark. It charges more slowly, and a "
                     "message may blame the charger.",
            expert="65 W in: 50 W out if the 15 W reserve holds (inferred; Dell documents it only for the older DA310). Slow charge."), ["charger", "controller", "tail", "laptop", "charging"], busy=True),
        _step("Unplug everything else", "in the hotel, 23:00", 65, dict(
            novice="So you pull out the screen, the network cable, the mouse and the disk. The offer doesn't go above 50. The 15 watts are the least the hub holds back, even for empty sockets. What helps is to take the "
                   "charger out of the hub for the night and plug it straight into the laptop.",
            standard="With empty sockets the offer still doesn't rise, as the 100 W case showed: 15 W is the least that is held back. Dell says that the hub rebalances power by use, so with hungry devices it may keep more. "
                     "The cure costs nothing: charge the laptop directly overnight.",
            expert="Empty ports don't lift the ceiling; load may lower it, since the hub rebalances. Fix: charge direct."), ["controller", "tail", "laptop", *SOCKETS], hold=4),
    ])


def _answer(charger: int, through_hub: bool, full: int):
    on = offered(charger, through_hub)
    if on < LEAST:
        said, tone = f"The laptop is offered {on} W, and under {LEAST} it doesn't charge.", "off"
    elif on < full:
        said, tone = f"The laptop is offered {on} W and charges more slowly, {full - on} W short.", "warn"
    else:
        said, tone = f"The laptop is offered {on} W and charges at full speed.", "good"
    note = known(charger, through_hub)
    basis = "illustrative" if note.startswith("inferred") else "arithmetic"
    return book(split(charger, through_hub), basis), f"{said} That offer is {note}.", tone


WHAT_IF = what_if(
    "Pack your own charger",
    L(novice="Choose a charger, a way to plug it in and a laptop. Look for a charger that is good enough when it goes straight into the laptop, and too weak through the hub.",
      standard="Choose the charger, the path and the laptop. The rule is 15 W kept back and 100 W at most. Only the 100 and 130 W answers are Dell's figures. The rest is inferred.",
      expert="Charger, path, load. Reserve 15 W, ceiling 100 W; documented at 100 and 130 W only."),
    [("charger", "The charger", [("30 W", 30), ("45 W", 45), ("65 W", 65), ("90 W", 90), ("100 W", 100), ("130 W, Dell's", 130)], 2),
     ("path", "Plugged in", [("through the hub", True), ("straight into the laptop", False)], 0),
     ("laptop", "A laptop that is full speed from", [("45 W", 45), ("60 W", FULL_SPEED), ("90 W", 90)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="On its way to the laptop",
    second="Kept back by the hub",
    good="Enough for full speed",
    warn="Too little for full speed",
    ledger={"Offered to the laptop": "on", "Kept back by the hub": "second", "More than the hub passes on": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert offered(100) == 85 and offered(130) == 100
