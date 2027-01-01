"""One charger, one screen, one laptop: where the watts go when the charger is plugged into the screen.

The ledger splits the charger's rating into the screen's share, the laptop's share and
what Dell's list does not pass on.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import LAPTOP_W, LAPTOP_WH, PASS_ON, SCREEN_MAX_W, SCREEN_TYPICAL_W, SMALL_CHARGER_W, SMALL_PASS_ON_W
from .leveling import L

ACT_PHASE = "share"
ACT_TITLE = "Plug in a charger, and follow the watts"
MOVING_TOTAL = "The total is the rating of the charger, and the steps change the charger."
INTRO = L(
    novice="This is a second screen for a laptop, thin and light enough for a bag. It is light because there is no battery and no power supply in it. So somebody else has to "
           "feed it: the laptop, or a charger. Watch what happens when one charger has to feed both, and how much of it reaches the laptop.",
    standard="The P1425 has no battery and no power supply. It lives on the laptop, or on a charger that feeds the laptop through it. From a 65 W charger the laptop then gets "
             "45 W, although the screen uses 7 at most.",
    expert="Bus-powered 14-inch monitor with PD pass-through: 90→65, 65→45, 45→30, <30→7.5 W.")


def pass_on(charger: float) -> float:
    """What Dell's list lets through to the laptop. Sizes that the list leaves out are refused."""
    if charger <= 0:
        return 0.0
    if charger < SMALL_CHARGER_W:
        return SMALL_PASS_ON_W
    for size, on in PASS_ON:
        if charger == size or (size == PASS_ON[0][0] and charger > size):
            return on
    raise ValueError(f"Dell's list has no {charger} W charger")


def split(charger: float, through_screen: bool) -> tuple[float, float, float]:
    """Watts of the charger to the screen, to the laptop, and not passed on."""
    if charger <= 0:
        return 0.0, 0.0, 0.0
    laptop = pass_on(charger) if through_screen else charger - SCREEN_MAX_W
    return SCREEN_MAX_W, laptop, charger - SCREEN_MAX_W - laptop


def battery(charger: float, through_screen: bool, laptop_w: float = LAPTOP_W) -> float:
    """What flows into the laptop's battery; negative when it is being emptied."""
    if charger <= 0:
        return -(laptop_w + SCREEN_MAX_W)
    return split(charger, through_screen)[1] - laptop_w


def hours(watts: float) -> float:
    return LAPTOP_WH / watts


def w(value: float) -> str:
    return f"{value:g} W"


def book(charger: float, through_screen: bool):
    screen, laptop, left = split(charger, through_screen)
    return ledger("Where the charger's watts go", "W", [("To the screen", screen), ("To the laptop", laptop), ("Not passed on", left)], "What the charger can give", "arithmetic")


def _step(label: str, when: str, charger: float, through: bool, prose: dict[str, str], *, extra=(), hold: int = 3) -> dict:
    screen, laptop, left = split(charger, through)
    flow = battery(charger, through)
    fed_by_laptop = charger <= 0 or not through
    lit = ["screen", "laptop", "panel", "power-path", "port-out", "laptop-port", "laptop-work", "laptop-battery"]
    looks = [
        look("panel", w(SCREEN_MAX_W)), look("laptop-work", w(LAPTOP_W), tone="second"),
        look("laptop-battery", f"{'+' if flow > 0 else '−'}{w(abs(flow))}", tone="good" if flow > 0 else "warn"),
        look("charger", w(charger) if charger else "none", tone="on" if charger else "off"),
        look("left-behind", w(left) if charger else "nothing", tone="warn" if left else "off", fill=left / charger if charger else 0),
        look("laptop-share", f"{w(laptop)} of {w(charger)}" if charger else "nothing", tone="second" if charger else "off", fill=laptop / charger if charger else 0),
    ]
    lines = [line("power-path", "panel", weight=0.15)]
    if charger:
        lit += ["charger", "laptop-share", "left-behind"]
    if fed_by_laptop:
        lines += [line("laptop-port", "port-out", weight=0.15), line("port-out", "power-path", weight=0.15), line("laptop-work", "laptop-port", weight=0.15)]
    else:
        lit.append("port-in")
        lines += [line("charger", "port-in", weight=charger / 100), line("port-in", "power-path", weight=charger / 100),
                  line("power-path", "port-out", tone="second", weight=laptop / 100), line("port-out", "laptop-port", tone="second", weight=laptop / 100),
                  line("laptop-port", "laptop-work", tone="second", weight=laptop / 100)]
    if charger and not through:
        lit.append("laptop-port-2")
        lines += [line("charger", "laptop-port-2", tone="second", weight=charger / 100), line("laptop-port-2", "laptop-work", tone="second", weight=charger / 100)]
    lines.append(line("laptop-work", "laptop-battery", tone="good", weight=flow / 100) if flow > 0 else line("laptop-battery", "laptop-work", tone="warn", weight=-flow / 100))
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(charger, through),
                readouts=[readout("the laptop can get", w(laptop)), readout("laptop battery", f"{'gains' if flow > 0 else 'loses'} {w(abs(flow))}"), *extra])


def simulate() -> list[IdeaState]:
    alone, both = hours(LAPTOP_W), hours(LAPTOP_W + SCREEN_TYPICAL_W)
    return number([
        step(L, SETUP, "A screen with nothing inside to feed it", dict(
            novice="The box on the left is the travel screen. With its stand and cable it weighs 0.62 kg, less than a bottle of water. There is no battery in it and no power supply comes with it. It has two "
                   "sockets, one on each side, and that is all.",
            standard="The screen weighs 0.62 kg with its stand and cable, because it has no battery and brings no power supply. It has two USB-C sockets and lights up only when one of them gives it power.",
            expert="0.62 kg, no battery, no adapter in the box. Two USB-C ports, PD on both."),
             when="packing the bag", lit=["screen", "panel", "power-path", "port-in", "port-out"],
             looks=[look("panel", "dark", tone="off")]),
        step(L, SETUP, "One cable for picture and power", dict(
            novice="One cable joins the screen and the laptop. The picture goes one way through it. Power can go either way: from the laptop to the screen, or from the screen to the laptop when a charger is plugged into the "
                   "screen's other socket. The screen itself takes 7 watts at most, about as much as a small lamp.",
            standard="A single USB-C cable carries the picture to the screen and power in either direction. The screen takes 5.4 W in normal use and 7 W at most. This twin always counts the 7.",
            expert="DP Alt Mode plus PD over one cable, power role either way. 5.4 W typical, 7 W max; 7 used throughout."),
             when="at any table", lit=["panel", "port-out", "laptop-port", "laptop"],
             looks=[look("panel", "7 W at most")], lines=[line("laptop-port", "port-out", tone="second", weight=0.1)]),
        _step("On the train, the laptop pays", "07:40, on the train", 0, True, dict(
            novice=f"There is no socket at the seat. The laptop feeds itself and the screen from its own battery. On its own the laptop in this example would last {alone:.1f} hours. With the screen beside it at normal brightness, "
                   f"it lasts {both:.1f}.",
            standard=f"With no charger the laptop's battery pays for both: 8 W for itself and up to 7 for the screen. The example battery of 55 Wh lasts {alone:.1f} hours alone and {both:.1f} hours with the screen in normal use.",
            expert=f"No adapter: screen bus-powered from the laptop, 7 W max. 55 Wh: {alone:.1f} h alone, {both:.1f} h with the panel at 5.4 W."),
              extra=[readout("hours alone, and with the screen", f"{alone:.1f} and {both:.1f}")]),
        _step("A phone charger helps a little", "09:15, in a café", 20, True, dict(
            novice="A small charger for a phone is plugged into the screen. The screen takes its 7 watts, and 7.5 more go on to the laptop. The laptop uses 8, so its battery still goes down, but only very slowly.",
            standard="A 20 W phone charger in the screen's other port feeds the screen and passes 7.5 W on. That almost covers the 8 W the laptop uses.",
            expert="20 W adapter: 7 W panel, 7.5 W through (the under-30 W row). Laptop roughly break-even.")),
        _step("The laptop's charger, through the screen", "11:00, at a desk", 65, True, dict(
            novice="Now the laptop's own 65 watt charger is plugged into the screen, and the screen into the laptop. It looks tidy: one cable goes into the laptop. But only 45 watts arrive. The screen uses 7 at most. The other "
                   "13 are never asked for, because the screen offers the laptop a fixed smaller step and nothing in between.",
            standard="The laptop's 65 W charger goes into the screen and one cable goes on to the laptop, which can now get 45 W. The screen accounts for 7 of the missing 20. The other 13 are not heat: Dell's list steps from 65 down to "
                     "45, and the charger is never asked for the rest.",
            expert="65 W in, 45 W out per Dell's list. 7 W panel, 13 W unallocated: a fixed PD step, not a loss."), hold=5),
        _step("The same charger, into the laptop", "a minute later", 65, False, dict(
            novice="The same charger is moved to the laptop. Now the laptop gets it all and hands 7 watts to the screen, so 58 are left for itself. That is 13 more than before. It needs a second socket on the laptop, and "
                   "two cables hang from it.",
            standard="Plugged into the laptop, the same charger gives it 58 W after the screen has had its 7. Nothing is held back. The price is a second USB-C port on the laptop and a second cable.",
            expert="Adapter on the laptop: 58 W net, no step-down. Costs a second PD-capable port.")),
        _step("A bigger charger, through the screen", "the next day", 90, True, dict(
            novice="With a 90 watt charger in the screen, 65 watts reach the laptop, as much as its own charger would have given it. So the single tidy cable works, if you carry a bigger charger. It never gets better than this: 65 is the "
                   "most the screen passes on. And when somebody pulls the charger out of the screen, the picture goes blank.",
            standard="A 90 W charger gives the laptop 65 W through the screen, and one cable is enough again. That is also the ceiling, whatever the charger. A computer that needs more has to be charged directly, and pulling the "
                     "charger out of the screen blanks it.",
            expert="90 W or more: 65 W through, the hard cap. Bigger loads charge directly. Disconnecting the adapter blanks the panel."), hold=4),
    ])


def _answer(charger: float, through: bool, laptop_w: float):
    flow = battery(charger, through, laptop_w)
    laptop = split(charger, through)[1]
    if not charger:
        said, tone = f"The laptop's battery gives {w(-flow)}, so 55 Wh last {hours(-flow):.1f} hours.", "off"
    elif flow > 0:
        said, tone = f"The laptop can get {w(laptop)}, uses {w(laptop_w)} and has {w(flow)} left to charge its battery.", "good"
    elif flow == 0:
        said, tone = f"The laptop can get {w(laptop)} and uses all of it, so its battery stays where it is.", "on"
    else:
        said, tone = f"The laptop can get {w(laptop)} and uses {w(laptop_w)}, so its battery loses {w(-flow)} although a charger is plugged in.", "warn"
    return book(charger, through), said, tone


WHAT_IF = what_if(
    "Your charger, your laptop",
    L(novice="Choose a charger, where to plug it in and how hard the laptop is working. Look for the cases in which the battery still goes down with a charger plugged in.",
      standard="Choose the charger, where it goes and what the laptop uses. At 50 W a 65 W charger is enough in the laptop and too small in the screen.",
      expert="Adapter, topology, load. Check the net battery flow; at 50 W the 65 W adapter works only direct."),
    [("charger", "Charger", [("None", 0), ("20 W, for a phone", 20), ("45 W", 45), ("65 W", 65), ("90 W", 90), ("100 W", 100)], 3),
     ("where", "Plugged into", [("The screen", True), ("The laptop", False)], 0),
     ("load", "The laptop is using", [("5 W, reading", 5), ("8 W, office work", 8), ("20 W, a video call", 20), ("50 W, heavy work", 50), ("70 W, a workstation", 70)], 3)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The charger and the screen",
    second="What reaches the laptop",
    good="The laptop's battery fills",
    warn="Drains the battery, or is not passed on",
    ledger={"To the screen": "on", "To the laptop": "second", "Not passed on": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
