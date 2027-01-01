"""One bay, three kinds of work, two kinds of weather.

The ledger sorts a week of 100 tasks into those done with the module in the bay,
those done with an adapter at the side, and those that can't be done.
"""

from __future__ import annotations

from typing import Iterable

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ADAPTABLE, PRICE_10, TASKS, WEEK
from .leveling import L

ACT_PHASE = "bay"
ACT_TITLE = "One bay, one week of work, and then it rains"
INTRO = L(
    novice="A tablet that has to survive rain should have few openings. This one has a single bay in its top edge, and whoever orders it chooses one thing to go in there. There are other sockets at the "
           "side, but they sit under covers. Watch a week of work in dry weather, and the same week in the rain.",
    standard="The Pro Rugged 10 has one bay in its top edge for a scanner, a network socket, a USB socket, a headset socket or a blank. Everything else plugs in at the side, under covers that have to "
             "be shut in the rain. The same week of 100 tasks is worked in both kinds of weather.",
    expert="One top bay, five modules. Side I/O is behind gasketed covers, so IP66 and adapters exclude each other.")


def share(modules: Iterable[str], wet: bool) -> tuple[int, int, int]:
    """Tasks done from the bay, with an adapter, and not at all."""
    fitted = set(modules)
    bay = sum(n for kind, n in TASKS.items() if kind in fitted)
    adapter = 0 if wet else sum(n for kind, n in TASKS.items() if kind in ADAPTABLE and kind not in fitted)
    return bay, adapter, WEEK - bay - adapter


def cost(tablets: int) -> float:
    return round(tablets * PRICE_10, 2)


def book(bay: int, adapter: int, none: int):
    return ledger("The week's work", "tasks", [("With the module in the bay", bay), ("With an adapter at the side", adapter), ("Not possible", none)], "Tasks in the week", "arithmetic")


def _step(label: str, when: str, modules: list[str], wet: bool, prose: dict[str, str], hold: int = 3) -> dict:
    bay, adapter, none = share(modules, wet)
    second = len(modules) > 1
    doors = look("sockets", "shut", tone="off") if wet else look("sockets", "open", tone="second")
    looks = [
        look("weather", "rain all week" if wet else "dry", tone="warn" if wet else "good"),
        look("week", f"{bay + adapter} done, {none} not" if none else f"all {WEEK} done", tone="warn" if none else "good", cells=[("on", bay), ("second", adapter), ("off", none)]),
        look("bay", {"blank": "blank", "scanner": "scanner"}[modules[0]], tone="off" if modules[0] == "blank" else "on"),
        *[look(f"module-{m}", "", tone="on" if m in modules else "off") for m in ("scanner", "blank", "headset", "usb", "network")],
        doors,
        look("bay-2", "network" if second else "not bought", tone="on" if second else "off"),
        look("sockets-2", ("shut" if wet else "open") if second else "", tone="second" if second and not wet else "off"),
        look("tablet-2", "", tone="on" if second else "off"),
        *([] if second else [look("screen-2", tone="off")]),
    ]
    lines = [line(f"module-{modules[0]}", "bay", tone="off" if modules[0] == "blank" else "on")]
    if second:
        lines.append(line("module-network", "bay-2", tone="on"))
    lit = ["weather", "week", "bay", f"module-{modules[0]}", "tablet", *([] if wet else ["sockets"]), *(["bay-2", "module-network", "tablet-2"] if second else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(bay, adapter, none),
                readouts=[readout("weather", "rain" if wet else "dry"), readout("tablets, before modules", f"${cost(len(modules)):,.2f}")])


#: The second tablet isn't there yet while the story is being set up.
_LATER = [look(r, "not bought" if r == "bay-2" else "", tone="off") for r in ("bay-2", "tablet-2", "screen-2", "sockets-2")]


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A tablet for bad weather", dict(
            novice="This is a small computer without a keyboard, built for people who work outside. It may fall from the height of a table, and strong jets of water don't get in. To manage that it has as "
                   "few openings as possible. The sockets at the side sit under covers that click shut.",
            standard="The Pro Rugged 10 is a 10-inch Windows tablet rated IP66, tight against dust and jets of water, and drop-tested from 4 feet. Its two USB-C sockets and one USB-A socket are at the side, under "
                     "covers with seals.",
            expert="10.1-inch, IP66, 4 ft drop, 1,000 nits. 2 × USB-C and 1 × USB-A behind gasketed covers."),
             when="out of the box", lit=["tablet", "screen", "battery-1", "battery-2", "sockets"],
             looks=[look("sockets", "3 sockets", tone="second"), look("battery-1", "18 Wh"), look("battery-2", "18 Wh"), look("weather", "dry", tone="good"), *_LATER]),
        step(L, SETUP, "One bay, five things to put in it", dict(
            novice="In the top edge is one opening, the bay. Five things have the right shape for it, drawn above: a barcode scanner, a blank plate, a headset socket, a USB socket and a network socket. Only one can "
                   "go in, and it is chosen when the tablet is ordered.",
            standard="The bay in the top edge takes one of five modules. The choice is made on the order form. On the tablet before this one, changing it was a job for a service technician.",
            expert="Top bay: 1D/2D scanner, blank, headset, USB or RJ45. Exchange was an FRU job on the 7030; unconfirmed here."),
             when="on the order form", lit=["bay", "module-scanner", "module-blank", "module-headset", "module-usb", "module-network"],
             looks=[look("bay", "takes one", tone="on"), *_LATER]),
        step(L, SETUP, "One week of work", dict(
            novice="The squares on the left are a week's work, one square for each task. Sixty times a barcode has to be read. Twenty-five times the tablet is plugged into a network cable. Fifteen times somebody talks "
                   "through a headset with a wire. These numbers are made up.",
            standard="The grid on the left is an invented week of 100 tasks: 60 barcodes to read, 25 jobs at a network socket and 15 calls with a wired headset. The last two can also be done with an adapter "
                     "at the side sockets.",
            expert="Illustrative week: 60 scans, 25 RJ45 jobs, 15 wired-headset calls. The latter two are adaptable over USB-C."),
             when="Monday morning", lit=["week"], looks=[look("week", "60 + 25 + 15", tone="on"), *_LATER]),
        _step("Ordered with the blank", "the cheap order", ["blank"], False, dict(
            novice="To save money the bay is left empty. The covers at the side are open, because it is dry, and adapters do the forty tasks with a cable, in blue. Nothing in the tablet reads the sixty barcodes, so "
                   "those squares stay dark.",
            standard="With the blank in the bay, adapters at the side do the 25 network jobs and the 15 calls. The 60 scans are not done: there is no scanner.",
            expert="Blank: 40 via adapters, 60 scans unserved.")),
        _step("Ordered with the scanner", "the good order", ["scanner"], False, dict(
            novice="Now the scanner is in the bay. It reads the sixty barcodes, in yellow. The adapters at the side do the other forty, in blue. Everything gets done, and one bay seems to be enough.",
            standard="The scanner does 60 tasks from the bay and adapters do 40 at the side. All 100 are done, and it looks as if one bay were enough.",
            expert="Scanner: 60 in bay, 40 via adapters. Complete, in the dry.")),
        _step("The same tablet, and it rains", "a wet week", ["scanner"], True, dict(
            novice="It rains all week. The covers at the side have to stay shut, or water gets into the sockets, and with the covers shut no adapter can be plugged in. The scanner in the top edge works as before. "
                   "Sixty tasks are done and forty are not. The good weather had been part of the solution.",
            standard="In the rain the covers stay shut and the adapters are out of use. The scanner goes on working. 60 tasks are done and 40 are not: what is in the bay is all the tablet can do.",
            expert="Covers shut for IP66, so side I/O is gone. 60 done, 40 lost: capability equals the bay."), hold=5),
        _step("A second tablet is bought", "still raining", ["scanner", "network"], True, dict(
            novice="The bay can't take a second module. So the firm buys a second tablet, with the network socket in its bay. Now eighty-five tasks are done. It costs another three thousand dollars, and somebody carries "
                   "another kilogram. The fifteen calls with a wired headset still wait for dry weather.",
            standard="A second tablet with the network socket brings the wet week to 85. Two tablets cost $6,268.18 before their modules, and the second weighs another kilogram. The 15 headset calls are still "
                     "missing.",
            expert="Second unit with RJ45: 85 of 100. $6,268.18 for the pair before modules, 1.04 kg more."), hold=4),
        _step("The sun is back", "a dry week", ["scanner", "network"], False, dict(
            novice="The covers can be opened again and all hundred tasks are done. The second tablet is hardly needed now. Whether it was worth buying depends on how many weeks are wet.",
            standard="In the dry all 100 are done, 15 of them with an adapter. One tablet would have managed that too, so the second one is paid for by the wet weeks alone.",
            expert="Dry: 85 in bays, 15 via adapter. The second unit only earns its price in the wet.")),
    ])


def _answer(first: str, second: str, wet: bool):
    fitted = [first] if second == "none" else [first, second]
    bay, adapter, none = share(fitted, wet)
    tablets = "One tablet" if len(fitted) == 1 else "Two tablets"
    verb = "does" if len(fitted) == 1 else "do"
    price = f"${cost(len(fitted)):,.2f}"
    if none:
        why = "the covers have to stay shut" if wet else "no scanner is fitted"
        said, tone = f"{tablets} for {price} {verb} {bay + adapter} of {WEEK} tasks. The other {none} are not possible, because {why}.", "warn"
        if wet and not {"scanner"} & set(fitted):
            said = f"{tablets} for {price} {verb} {bay} of {WEEK} tasks. No scanner is fitted, and the covers have to stay shut."
    else:
        said, tone = f"{tablets} for {price} {verb} all {WEEK} tasks" + (f", {adapter} of them with an adapter." if adapter else "."), "good"
    return book(bay, adapter, none), said, tone


_CHOICES = [("Barcode scanner", "scanner"), ("Network socket", "network"), ("Headset socket", "headset")]
WHAT_IF = what_if(
    "Order your own",
    L(novice="Choose what goes into the bay, whether there is a second tablet, and the weather. Try to find an order that does the whole week in the rain.",
      standard="Choose the module, a second tablet and the weather. In the dry one tablet with the scanner does the whole week. In the rain not even two do.",
      expert="Module, second unit, weather. Dry optimum: one scanner unit. Wet: two units top out at 85."),
    [("first", "In the bay", [("Blank", "blank"), *_CHOICES], 1),
     ("second", "In a second tablet's bay", [("No second tablet", "none"), *_CHOICES], 0),
     ("weather", "Weather", [("Dry", False), ("Rain", True)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="In the bay, and what it gets done",
    second="A side socket, and what it gets done",
    good="Dry weather, or all the work done",
    warn="Rain, or work that can't be done",
    off="Not possible, shut, or not there",
    ledger={"With the module in the bay": "on", "With an adapter at the side": "second", "Not possible": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
