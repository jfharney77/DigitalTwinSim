"""34 screws to a worn USB-C port: what comes off, and what is thrown away at the end.

The ledger splits the 34 screws between the bottom cover and the USB-C module into
those undone so far and those still in. The total never moves.
"""

from __future__ import annotations

from typing import Iterable

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ALL_SCREWS, SCREWS
from .leveling import L

ACT_PHASE = "repair"
ACT_TITLE = "Change a worn USB-C port, and count the screws"
INTRO = L(
    novice="A laptop is charged and connected through small oval sockets called USB-C ports. They wear out. On most laptops they are melted onto the main circuit board, so "
           "a worn socket means a new board. On this one they sit on a small part held by screws. Watch how far a technician has to go to reach that part, and what ends "
           "up in the bin.",
    standard="The Dell Pro 14's two USB-C ports are on a small module that is screwed to the system board. A worn port costs the module and the board is kept. The way to "
             "the module still leads through 31 other screws.",
    expert="Modular USB-C: replace the module, keep the system board. Labour is unchanged, 31 screws to pull the board plus 3.")

#: Everything that has to be off before each part can be changed, itself included.
JOBS = {
    "usb-module": tuple(SCREWS),
    "battery": ("base-cover", "battery"),
    "memory": ("base-cover", "memory"),
    "ssd": ("base-cover", "ssd"),
    "fan": ("base-cover", "fan"),
    "heat-sink": ("base-cover", "heat-sink"),
    "hinges": ("base-cover", "wifi", "hinges"),
}


def undone(parts: Iterable[str]) -> int:
    return sum(SCREWS[p] for p in parts)


def job(part: str, soldered: bool = False, sink_stays: bool = False) -> tuple[str, ...]:
    """The parts whose screws come out to change ``part``. With soldered ports there is no module to unscrew."""
    parts = JOBS[part]
    if part == "usb-module":
        parts = tuple(p for p in parts if not (soldered and p == "usb-module") and not (sink_stays and p == "heat-sink"))
    return parts


def book(out: int):
    return ledger("The screws between the cover and the module", "screws", [("Undone", out), ("Still in", ALL_SCREWS - out)], "All 34", "arithmetic")


def _off(parts: Iterable[str]) -> list:
    return [look(p, "off", tone="off") for p in parts]


def _now(*parts: str) -> list:
    return [look(p, f"{SCREWS[p]} screw{'' if SCREWS[p] == 1 else 's'}" if SCREWS[p] else "clips") for p in parts]


def _screws(out: int, left: str = ""):
    return look("screws", left or f"{out} of {ALL_SCREWS} undone", tone="on" if out else "second", cells=[("on", out), ("second", ALL_SCREWS - out)])


def _step(label: str, when: str, out: int, prose: dict[str, str], lit: list[str], looks: list, *, lines=(), bin_: str = "nothing", hold: int = 3) -> dict:
    return step(L, ACT_PHASE, label, prose, when=when, lit=["screws", *lit], hold=hold, book=book(out),
                looks=[*looks, _screws(out), look("bin", bin_, tone="off" if bin_ == "nothing" else "warn")], lines=lines,
                readouts=[readout("screws undone", f"{out} of {ALL_SCREWS}"), readout("thrown away", bin_)])


_COVER = ("base-cover", "battery")
_SMALL = ("memory", "ssd", "wifi", "fan", "heat-sink", "hinges")
_BOARD_OUT = (*_COVER, *_SMALL, "system-board")


def simulate() -> list[IdeaState]:
    a = undone(_COVER)
    b = a + undone(_SMALL)
    c = b + SCREWS["system-board"]
    d = undone(job("usb-module"))
    e = undone(job("usb-module", sink_stays=True))
    return number([
        step(L, SETUP, "Two ports that do everything", dict(
            novice="The laptop has two USB-C ports on its left side. Through them it is charged, joined to a desk's screens and keyboard, and connected to nearly everything else. "
                   "A plug goes in and out several times a day, for years.",
            standard="Both USB-C ports, on the left side, take charging, docking and screens. They are the most used sockets on the machine, so they are the ones that wear.",
            expert="TB4 plus USB-C 10 Gb/s, both with PD. Highest-cycle connectors on the unit."),
             when="every working day", lit=["usb-module", "port-tb4", "port-usb"],
             looks=[look("port-tb4", "in use", tone="second"), look("port-usb", "in use", tone="second")]),
        step(L, SETUP, "What lies in front of them", dict(
            novice="The laptop is lying on its face, and it is drawn here as a row of parts. The technician starts at the left with the bottom cover. The part with the ports is at the far "
                   "right, behind everything else. Each blue cell below is one screw that holds something in the way.",
            standard="The parts are drawn in the order a repair meets them, from the bottom cover on the left to the USB-C module on the right. There are 34 screws in between, one "
                     "cell for each.",
            expert="Teardown order, left to right. 34 screws from base cover to module, one per cell."),
             when="before the repair", lit=["screws", *SCREWS],
             looks=[*[look(p, str(n) if n else "clips", tone="second") for p, n in SCREWS.items() if p not in ("system-board", "usb-module")], _screws(0, "34 screws")]),
        _step("One port no longer grips", "Monday", 0, dict(
            novice="The plug falls out of one port. The other still works, so the laptop charges through that one until the technician comes. Nothing has been opened yet.",
            standard="One port no longer holds its plug. The second one charges the laptop until the visit, and the round power socket could do so too.",
            expert="One USB-C port worn. Unit runs on the second port or the barrel jack."),
              ["usb-module", "port-tb4", "port-usb", "power-socket"],
              [look("port-tb4", "loose", tone="warn"), look("port-usb", "charging", tone="good")]),
        _step("Cover and battery off", "Thursday, 10:00", a, dict(
            novice="Nine screws hold the bottom cover and five hold the battery. The battery is only out for safety and goes back later, but the laptop forgets its start-up settings when it "
                   "is taken out, so they have to be written down first.",
            standard="The cover has nine screws and the battery five. Taking the battery out resets the BIOS settings, so somebody has to note them first.",
            expert="Base cover 9, battery 5. Battery removal resets BIOS to defaults."), list(_COVER), _now(*_COVER)),
        _step("Five small parts and the screen", "ten minutes later", b, dict(
            novice="Now everything that sits on the main board comes off: memory, storage, the wireless card, the fan and the metal piece that cools the processor. Then the screen, which is "
                   "held by its hinges. None of them is broken. They are in the way.",
            standard="Memory, SSD, wireless card, fan, heat sink and display, 12 screws in all. Nothing here is faulty; it is only in the way.",
            expert="DIMMs, SSD, WLAN, fan, heat sink, display: 12 screws, all for access."), list(_SMALL), [*_off(_COVER), *_now(*_SMALL)]),
        _step("The board comes out", "half an hour in", c, dict(
            novice="Five more screws and the main board can be lifted out. It carries the processor and is one of the dearest parts of a laptop. If the ports were melted onto it, the job would "
                   "stop here: this board would be thrown away, as the orange box under it says, and a new one would go in.",
            standard="Five more screws free the system board. With soldered ports the repair would end here, with a new board going in and this one thrown away.",
            expert="System board out at 31 screws. Soldered ports would mean a board swap at this point."),
              ["system-board", "board-chips", "module-seat", "soldered-bin"],
              [*_off((*_COVER, *_SMALL)), look("system-board"), look("soldered-bin", "the whole board", tone="warn")]),
        _step("Three more screws, and the board stays", "a minute later", d, dict(
            novice="The technician turns the board over and undoes three small screws. The part with the two ports comes off, a new one goes on, and the board is used again. Three screws more "
                   "than changing the board, and what is thrown away fits between two fingers.",
            standard="The board is turned over, three screws are undone and the module comes off. That is three screws more than a new board would have taken, and the board goes back in.",
            expert="Flip, 3 × M2x5, module off. Three screws beyond a board swap; the board is retained."),
              ["usb-module", "module-seat", "system-board", "board-chips", "bin", "soldered-bin"],
              [*_off((*_COVER, *_SMALL)), look("system-board", tone="good"), look("board-chips", "kept", tone="good"), look("usb-module"),
               look("soldered-bin", "the whole board", tone="warn")],
              lines=[line("module-seat", "usb-module"), line("usb-module", "bin", tone="warn", weight=0.2)], bin_="one module", hold=5),
        _step("A shorter way, and what it still costs", "the next laptop", e, dict(
            novice="Dell allows a short cut: leave the cooling metal on the board and save four screws. The other thirty still come out and go back in, and the start-up settings must be entered "
                   "again. The part got smaller. The work did not, and Dell wants a trained technician to do it.",
            standard="With the heat sink left on the board, as Dell suggests, four screws are never touched. Thirty still come out and go back, the BIOS has to be set again, and Dell reserves the "
                     "job for authorized technicians. The module saves the board and not the visit.",
            expert="Heat sink left on: 30 screws, thermal bond intact. Still an FRU job, plus BIOS reconfiguration. Saves the part, not the labour."),
              ["heat-sink", "usb-module", "module-seat", "system-board", "board-chips", "bin", "soldered-bin"],
              [*_off(p for p in _BOARD_OUT if p not in ("heat-sink", "system-board")), look("heat-sink", "stays on", tone="good"), look("system-board", tone="good"),
               look("board-chips", "kept", tone="good"), look("usb-module"), look("soldered-bin", "the whole board", tone="warn")],
              lines=[line("module-seat", "usb-module"), line("usb-module", "bin", tone="warn", weight=0.2)], bin_="one module", hold=4),
    ])


_NAMES = {"usb-module": "a USB-C port", "battery": "the battery", "memory": "the memory", "ssd": "the SSD", "fan": "the fan", "heat-sink": "the heat sink", "hinges": "the display"}
_WHO = {"usb-module", "heat-sink", "hinges"}


def _answer(part: str, soldered: bool, sink_stays: bool):
    n = undone(job(part, soldered, sink_stays))
    left = ALL_SCREWS - n
    waste = "the whole system board" if part == "usb-module" and soldered else "the USB-C module" if part == "usb-module" else _NAMES[part]
    who = "a technician's job" if part in _WHO else "a job Dell leaves to the owner"
    tone = "warn" if waste == "the whole system board" else "on" if part in _WHO else "good"
    if part == "usb-module" and soldered:
        left -= SCREWS["usb-module"]
    made = ledger("The screws of this repair", "screws", [("Undone", n), ("Still in", left)], "Screws in the way of the ports", "arithmetic")
    return made, f"To change {_NAMES[part]}, {n} screws are undone and {waste} is replaced; it is {who}.", tone


WHAT_IF = what_if(
    "Break something else",
    L(novice="Choose what is broken, and how the ports are made. Look for the one repair where the way the ports are made changes what is thrown away.",
      standard="Choose the broken part and how the ports are fixed. Most repairs stop just under the cover; the ports are the deepest, and the only ones where the module matters.",
      expert="Screw count and replaced part by fault. Only the port row depends on module versus solder."),
    [("part", "What is broken", [("USB-C port", "usb-module"), ("Battery", "battery"), ("Memory", "memory"), ("SSD", "ssd"), ("Fan", "fan"),
                                 ("Heat sink", "heat-sink"), ("Display", "hinges")], 0),
     ("ports", "How the ports are fixed", [("On a screwed module", False), ("Soldered to the board", True)], 0),
     ("sink", "Heat sink, when the board comes out", [("Taken off first", False), ("Left on the board", True)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Undone, or being undone",
    second="Still in place",
    good="Works, and is kept",
    warn="Worn, or thrown away",
    ledger={"Undone": "on", "Still in": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
