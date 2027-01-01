"""One button, nine functions, and a list that decides which of them it reaches.

The ledger splits the nine functions into those that are silent, those that are
on although nobody wants them, and those that are on because they are wanted.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import FORGOTTEN, FUNCTIONS, HEARD, RADIOS, SEEN, SENDS
from .leveling import L

ACT_PHASE = "vanish"
ACT_TITLE = "Press one button in the dark, and count what is still on"
INTRO = L(
    novice="Some people work where a lit laptop would give them away: police on watch, soldiers, rangers at night. Dell's rugged laptops have a button for that. "
           "It makes the laptop dark and quiet while it goes on working. Follow one laptop through two nights, and find out why the first night went wrong "
           "although the laptop looked perfectly dark.",
    standard="Stealth Mode turns off a laptop's screen, lamps, sound, fan and radios with one button. It turns off what is ticked in a list. A radio that nobody ticked "
             "stays on, and nothing on a dark laptop shows it.",
    expert="Stealth Mode disables a preset selection of nine functions. A missed radio is invisible on a dark laptop.")

ALL = frozenset(FUNCTIONS)
FIRST_LIST = ALL - set(FORGOTTEN)
NAMES = {"screen": "the screen", "lamps": "the lamps", "speaker": "the speaker", "fans": "the fans", "mobile": "the mobile network", "wifi": "Wi-Fi",
         "bluetooth": "Bluetooth", "gps": "GPS", "wigig": "WiGig"}


def silent(ticked: frozenset[str], pressed: bool, restarted: bool = False, keep: bool = False) -> frozenset[str]:
    """What is off now: only what was ticked, only after the button, and after a restart only if the switch says so."""
    return ticked if pressed and (keep or not restarted) else frozenset()


def noticed(off: frozenset[str]) -> tuple[list[str], list[str], list[str]]:
    """What an eye, an ear and a radio receiver each find: the functions that are not off."""
    return [f for f in SEEN if f not in off], [f for f in HEARD if f not in off], [f for f in SENDS if f not in off]


def book(off: frozenset[str], wanted: frozenset[str]):
    on = ALL - off
    return ledger("The laptop's nine functions", "functions",
                  [("Silent", len(off)), ("On, and nobody wants it", len(on - wanted)), ("On, because it is wanted", len(on & wanted))],
                  "Functions on Dell's list", "arithmetic")


def radios(n: int) -> str:
    return "nothing" if n == 0 else f"{n} radio" + ("" if n == 1 else "s")


def _step(label: str, when: str, prose: dict[str, str], *, ticked: frozenset[str] | None, off: frozenset[str], wanted: frozenset[str], switch: str,
          pressed: bool = False, wires: bool = False, person: str = "", hold: int = 3) -> dict:
    eye, ear, air = noticed(off)
    looks = []
    for f in FUNCTIONS:
        on = f not in off
        looks.append(look(f, "on" if on else "off", tone=("second" if f in wanted else "warn") if on else "off"))
    night = not wanted
    calm = "good" if night else "second"
    looks += [look("eye", "a lit screen" if "screen" in eye else "lamps" if eye else "nothing", tone="warn" if eye and night else calm),
              look("ear", "fan and speaker" if len(ear) == 2 else "something" if ear else "nothing", tone="warn" if ear and night else calm),
              look("receiver", radios(len(air)), tone="warn" if air and night else calm),
              look("restart-switch", switch, tone="on" if switch == "on" else "off")]
    lit = [*FUNCTIONS, "eye", "ear", "receiver"]
    lines = []
    if ticked is not None:
        cells = [("on" if f in ticked else "off", 1) for f in FUNCTIONS]
        looks.append(look("list", f"{len(ticked)} of 9 ticked", tone="good" if ticked == ALL else "warn", cells=cells))
        lit.append("list")
    if pressed:
        looks.append(look("button", "pressed", tone="on"))
        lit.append("button")
        lines.append(line("button", "list", tone="on", weight=0.5))
    if wires and ticked:
        lines += [line("list", f, tone="on" if f in ticked else "off", weight=0.15, moving=f in ticked) for f in FUNCTIONS]
    for who, found in (("eye", eye), ("ear", ear), ("receiver", air)):
        lines += [line(f, who, tone="warn" if night else "second", weight=0.3) for f in found]
    if person:
        looks.append(look("finder", person, tone="warn"))
        lit.append("finder")
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(off, wanted),
                readouts=[readout("the eye sees", "nothing" if not eye else "a lit laptop"), readout("a receiver finds", radios(len(air)))])


NOTHING: frozenset[str] = frozenset()


def simulate() -> list[IdeaState]:
    first_night = silent(FIRST_LIST, True)
    after_restart = silent(FIRST_LIST, True, restarted=True)
    second_night = silent(ALL, True, keep=True)
    return number([
        step(L, SETUP, "Nine things that give a laptop away", dict(
            novice="This is a laptop built for rough places, drawn as blocks. Nine things on it can give away where it is. The screen and the small lamps can be seen. "
                   "The speaker and the fan can be heard. Five kinds of radio can be picked up or traced.",
            standard="Nine functions of the laptop, in three groups: two can be seen, two can be heard, and five are radios. Below each group is whoever would notice it.",
            expert="Nine functions: two visible, two audible, five radios."),
             when="in the workshop", lit=[*FUNCTIONS, "eye", "ear", "receiver"]),
        step(L, SETUP, "One button, and a list behind it", dict(
            novice="The laptop comes with a program from Dell. In it is a list of the same nine things, each with a box to tick. One button on the laptop is given the job "
                   "of using that list. Someone sits down in daylight and fills it in.",
            standard="Dell's program keeps a list with a box for each of the nine functions. A programmable button is given the job of using it. The list is filled in "
                     "at a desk, and perhaps by someone other than the user.",
            expert="Stealth Mode settings: nine checkboxes, bound to a programmable button."),
             when="the same morning", lit=["button", "list"], lines=[line("button", "list", moving=False)]),
        _step("At the desk, everything on", "the same afternoon", dict(
            novice="A normal afternoon. All nine things are on, and that is how it should be. Blue means on and wanted. Anyone in the room can see and hear the laptop.",
            standard="All nine functions are on and wanted. The eye sees a lit laptop, the ear hears it, and a receiver finds four radios. GPS is the fifth, and it only listens.",
            expert="Baseline: nine on, four radios transmitting; GPS is receive-only."),
              ticked=None, off=NOTHING, wanted=ALL, switch="off"),
        _step("Night, and the button is pressed", "the first night", dict(
            novice="Now it must vanish. One press, and the screen, the lamps, the speaker and the fan are off. Eyes and ears find nothing. But look at the list: two boxes were never "
                   "ticked. The mobile network and Bluetooth are still on, shown in orange, and a radio makes no light. The laptop can't tell its owner.",
            standard="Seven of the nine boxes were ticked, so seven functions go silent. The eye and the ear find nothing. The mobile network and Bluetooth were not ticked and "
                     "go on sending, and nothing on the dark laptop shows it.",
            expert="Seven of nine selected. Dark and quiet, with WWAN and Bluetooth still transmitting."),
              ticked=FIRST_LIST, off=first_night, wanted=NOTHING, switch="off", pressed=True, wires=True, hold=5),
        _step("A restart, and it all comes back", "later that night", dict(
            novice="The laptop restarts to finish an update. There is a small switch that says whether it should stay dark after a restart, and it was off. So the screen lights "
                   "up, the fan starts, and every radio comes back.",
            standard="An update restarts the laptop. The switch that keeps the mode through a restart is off, so all nine functions come back in the middle of the night.",
            expert="Reboot with Persist Stealth Mode off: all nine return."),
              ticked=FIRST_LIST, off=after_restart, wanted=NOTHING, switch="off"),
        _step("The list finished, and pressed again", "the second night", dict(
            novice="Back at the desk all nine boxes are ticked and the restart switch is turned on. The next night the same button is pressed. The eye sees exactly what it saw "
                   "the night before: nothing. This time the receiver finds nothing either.",
            standard="All nine boxes are ticked and the restart switch is on. To the eye the second night looks the same as the first. Only the receiver can tell them "
                     "apart, and it now finds nothing.",
            expert="Nine of nine, persist on. Visually identical to the first night; nothing on the air."),
              ticked=ALL, off=second_night, wanted=NOTHING, switch="on", pressed=True, wires=True, hold=4),
        _step("Someone finds a dead laptop", "the next morning", dict(
            novice="In the morning a colleague opens the laptop. No light, no sound, nothing. They think it is broken and want to send it for repair. It has been working all "
                   "night. Dell wrote an article about this, and its advice is to press the button once more.",
            standard="A colleague takes the laptop for broken, since one that gives no sign of life looks like one that has none. Dell has a support article for this case: "
                     "press the key again before calling it a fault.",
            expert="False no-POST, no-power report. Dell's fix: toggle Stealth Mode."),
              ticked=ALL, off=second_night, wanted=NOTHING, switch="on", person="dead?"),
    ])


def _names(found) -> str:
    said = [NAMES[f] for f in FUNCTIONS if f in found]
    return said[0] if len(said) == 1 else ", ".join(said[:-1]) + " and " + said[-1]


def _answer(ticked: frozenset[str], after: str, need: str):
    off = silent(ticked, True, restarted=after != "none", keep=after == "keep")
    wanted = frozenset({need} if need else ())
    eye, ear, air = noticed(off)
    bad = [f for f in FUNCTIONS if f in ALL - off - wanted]
    if after == "back":
        said, tone = "The restart brought all nine functions back. The laptop is lit in the dark, whatever was ticked.", "warn"
    elif need and need in off:
        extra = f" Still on without being wanted: {_names(bad)}." if bad else ""
        said, tone = f"The mobile network you need tonight was ticked, so it is off as well.{extra}", "warn"
    elif not bad:
        said, tone = ("Everything is silent but the mobile network, which you want." if need else "All nine are silent. No eye, ear or receiver finds the laptop."), "good"
    elif eye or ear:
        said, tone = f"Still on without being wanted: {_names(bad)}. Someone standing near could notice.", "warn"
    else:
        said, tone = f"The laptop looks and sounds switched off. Still on without being wanted: {_names(bad)}. Nothing on it shows this.", "warn"
    return book(off, wanted), said, tone


WHAT_IF = what_if(
    "Fill in the list yourself",
    L(novice="Choose which boxes are ticked, what happens after the button is pressed, and whether you need the mobile network tonight. Look for the choices that leave the "
             "laptop dark and still on the air.",
      standard="Choose what is ticked, whether the laptop restarts, and whether the mobile network is needed tonight. Look for lists that leave it dark and still on the air.",
      expert="Selection, reboot behaviour and a required WWAN link against the nine functions."),
    [("ticked", "Boxes ticked", [("All nine", ALL), ("All but Bluetooth and mobile network", FIRST_LIST), ("All but the mobile network", ALL - {"mobile"}),
                                 ("All but GPS", ALL - {"gps"}), ("Only what is seen or heard", frozenset(SEEN + HEARD)), ("Only the five radios", frozenset(RADIOS)),
                                 ("All but the lamps", ALL - {"lamps"})], 1),
     ("after", "After the button", [("The laptop stays on", "none"), ("It restarts, switch off", "back"), ("It restarts, switch on", "keep")], 0),
     ("need", "Needed tonight", [("Nothing", ""), ("The mobile network", "mobile")], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Ticked, pressed or switched on beforehand",
    second="On, because it is wanted",
    good="Nothing to notice, or every box ticked",
    warn="On and not wanted, or a mistake",
    off="Silent, or switched off",
    ledger={"Silent": "off", "On, and nobody wants it": "warn", "On, because it is wanted": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
