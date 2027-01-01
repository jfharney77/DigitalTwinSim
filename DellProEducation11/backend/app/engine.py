"""Forty-three screws: which are turned, which leave their holes, and which stay put for each repair.

The ledger never loses a screw. A captive one is loosened and stays in its hole;
the others come out and can roll under a desk.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ALL_SCREWS, SCREWS
from .leveling import L

ACT_PHASE = "open"
ACT_TITLE = "Two broken laptops, and the screws each repair takes"
INTRO = L(
    novice="Pupils pick keys off laptops and spill juice into them. On many thin laptops the keyboard is the last part you can get at, underneath everything else. On this one it comes out "
           "through the top. We follow two repairs and count the screws, because every screw is time, and every loose one can be lost.",
    standard="Two laptops come back from a classroom, one without a third of its keys and one that will not start. Follow both repairs through Dell's service manual, and count the 43 screws.",
    expert="PE11260 teardown by screw count: top-mount keyboard against system board.")

#: Which parts have to come off, in order, to get at each one.
ROUTES = {
    "keyboard": ("base-cover",),
    "battery": ("base-cover", "battery"),
    "board": ("base-cover", "battery", "board"),
    #: The invented comparison: a keyboard that sits under the system board.
    "buried-keyboard": ("base-cover", "battery", "board"),
}


def screws(route: tuple[str, ...]) -> tuple[int, int, int]:
    """Screws loosened and still in their holes, taken out, and not touched."""
    captive = sum(SCREWS[p][1] for p in route)
    out = sum(SCREWS[p][0] - SCREWS[p][1] for p in route)
    return captive, out, ALL_SCREWS - captive - out


def book(route: tuple[str, ...], laptops: int = 1):
    a, b, c = (n * laptops for n in screws(route))
    return ledger("What happens to the screws", "screws", [("Loosened, still in their holes", a), ("Taken out", b), ("Not touched", c)],
                  "Screws in the laptop" if laptops == 1 else "Screws in the laptops", "arithmetic")


def _marks(route: tuple[str, ...]) -> list:
    """Every part's own screws: blue where nobody has touched them, yellow where loose in their holes, orange where out."""
    out = []
    for part, (n, captive) in SCREWS.items():
        if part in route:
            text = {"base-cover": "9 turned, all still in the cover"}.get(part, f"{n} turned" if n > captive > 0 else f"{n} out")
            out.append(look(part, text, tone="on" if captive else "warn", cells=[("on", captive), ("warn", n - captive)]))
        else:
            out.append(look(part, "", tone="second", cells=[("second", n)]))
    return out


def _step(label: str, when: str, route: tuple[str, ...], prose: dict[str, str], extra: list, lines: list, lit: list[str], hold: int = 3) -> dict:
    a, b, _ = screws(route)
    looks = [*_marks(route), look("turned", f"{a + b} of {ALL_SCREWS}", tone="on", fill=(a + b) / ALL_SCREWS),
             look("tray", f"{b} loose" if b else "empty", tone="warn" if b else "good", cells=[("warn", b)]), *extra]
    return step(L, ACT_PHASE, label, prose, when=when, lit=[*SCREWS, "turned", "tray", *lit], looks=looks, lines=lines, hold=hold, book=book(route),
                readouts=[readout("screws turned", f"{a + b} of {ALL_SCREWS}"), readout("screws that can be lost", str(b))])


def simulate() -> list[IdeaState]:
    cover, battery, board = ROUTES["keyboard"], ROUTES["battery"], ROUTES["board"]
    return number([
        step(L, SETUP, "A small laptop, layer by layer", dict(
            novice="This is a small school laptop, cut through from the side and pulled apart. The lid with the screen is at the top, the keyboard under it, and the bottom cover at the foot. "
                   "The keyboard sits in clips, called latches.",
            standard="The laptop in layers, lid at the top and base cover at the bottom. Between them are the keyboard with its latches, the palm rest, and the battery and system board side by side.",
            expert="PE11260 stack: display, keyboard in latches, palm rest, battery and board, base cover."),
             when="on the workbench", lit=["display", "keyboard", "latches", "palm-rest", "battery", "board", "base-cover"],
             looks=[look("latches", "clips"), look("keyboard", "from the top"), look("palm-rest", "frame", tone="second")]),
        step(L, SETUP, "Forty-three screws", dict(
            novice="Here is every screw in the laptop, 43 of them, drawn on the part it holds. The nine in the bottom cover are of a kind that never falls out: you turn them loose and they stay in "
                   "the cover. The keyboard has none.",
            standard="Dell's list has 43 screws, drawn here on the parts they hold. All nine in the base cover are captive, which means that they stay in their holes when loosened. No line of the list "
                     "is for the keyboard.",
            expert="43 screws: 13 captive (9 cover, 4 battery), 30 loose. Keyboard: 0."),
             when="Dell's screw list", lit=[*SCREWS, "keyboard", "turned"],
             looks=[*_marks(()), look("keyboard", "no screws", tone="good"), look("turned", f"0 of {ALL_SCREWS}", fill=0)]),
        _step("A third of the keys are gone", "Monday, 08:10", (), dict(
            novice="A laptop comes back from class with a third of its keys missing. It is still closed. All 43 screws are where they belong, and nothing has been touched.",
            standard="The first laptop has lost a third of its keys. It is closed, and no screw has been turned.", expert="Unit 1: keycaps missing. 0 of 43."),
              [look("keyboard", "keys missing", tone="warn")], [], ["keyboard"]),
        _step("The bottom cover comes off", "08:15", cover, dict(
            novice="Turn the laptop over and loosen the nine screws in the bottom cover. They stay in the cover, so there is nothing to lose. The cover lifts off, and the battery and the main board are in view.",
            standard="The nine captive screws are loosened and the base cover lifts off with the screws still in it. The battery, the system board and the end of the keyboard's cable are in view.",
            expert="Base cover off, 9 captive. Board side exposed."),
              [look("keyboard", "keys missing", tone="warn")], [line("keyboard", "board", tone="off", weight=0.2, moving=False)], ["keyboard"]),
        _step("The keyboard lifts out through the top", "08:20", cover, dict(
            novice="Unplug the keyboard's one cable. Turn the laptop back over, open the lid flat, and pry the keyboard out of its clips with a thin tool. It lifts out. Look at the count: it is still nine. "
                   "Not one more screw was turned.",
            standard="One cable is unplugged, the laptop is turned over, the lid is opened flat, and the keyboard is pried from its latches and lifted out. The count has not moved: nine turned, none loose. The "
                     "battery and the board were never touched.",
            expert="Disconnect KB, open to 180°, pry from the palm-rest latches. Still 9 of 43, 0 loose."),
              [look("keyboard", "lifted out", tone="good"), look("latches", "opened"), look("desk-keyboard", "on the desk", tone="good")],
              [line("keyboard", "desk-keyboard", tone="good", weight=0.8)], ["keyboard", "latches", "desk-keyboard"], hold=5),
        _step("Another laptop, and its battery", "09:00", battery, dict(
            novice="The second laptop will not start. The fault is on the main board, and the battery is in the way. It has five screws. Four stay in their holes, and one comes out and goes in the tray.",
            standard="The second laptop will not start and needs a new system board. After the cover the battery has to come out: four captive screws and one that leaves its hole.",
            expert="Unit 2: board swap. Battery first: 4 captive, 1 loose. 14 of 43."),
              [], [], []),
        _step("The main board is at the other end", "09:20", board, dict(
            novice="Now the main board: nine more screws, and none of them is held. Twenty-three have been turned, and ten lie in the tray, in a room full of children. That is what the keyboard would "
                   "have cost too if it sat underneath.",
            standard="The board takes nine more, none of them captive: 23 turned and ten loose in the tray. On a laptop whose keyboard sits below the board, a missing key would cost all of that.",
            expert="Board: +9 loose. 23 of 43, 10 in the tray. A buried keyboard would cost the same."),
              [look("filed-under", "for a technician", tone="second")], [], ["filed-under"]),
        _step("One key costs a whole keyboard", "the bill", cover, dict(
            novice="Back to the first laptop. The repair is easy, and it has a price. A single key can't be ordered as a part, so one missing key means a whole new keyboard. Dell's manual also lists "
                   "the keyboard among the parts for a technician, though its brochure says customers can get at it. Ask before a school does it itself.",
            standard="The easy repair swaps the whole keyboard, for one missing key as for thirty. And Dell's manual files the keyboard with the technician's parts, while the sales sheet calls it easy for customers "
                     "to get at. A school that wants to do it should ask Dell what that means for the warranty.",
            expert="Swap unit is the keyboard, not the keycap. Manual: FRU. Sales sheet: customer-accessible. Clarify warranty."),
              [look("keyboard", "a new one", tone="good"), look("filed-under", "for a technician", tone="warn"), look("desk-keyboard", "thrown away", tone="warn")],
              [line("keyboard", "desk-keyboard", tone="warn", weight=0.4, moving=False)], ["keyboard", "filed-under", "desk-keyboard"], hold=4),
    ])


_SAID = {"keyboard": "The keyboard", "battery": "The battery", "board": "The system board", "buried-keyboard": "A keyboard under the system board"}


def _answer(part: str, laptops: int):
    route = ROUTES[part]
    a, b, _ = (n * laptops for n in screws(route))
    many = "in one laptop" if laptops == 1 else f"in {laptops} laptops"
    loose = "none of them can be lost" if b == 0 else "1 of them comes out of its hole" if b == 1 else f"{b} of them come out of their holes"
    return book(route, laptops), f"{_SAID[part]} {many}: {a + b} screws to turn, and {loose}.", "good" if b == 0 else "warn"


WHAT_IF = what_if(
    "Pick a part and a pile of laptops",
    L(novice="Choose what has to be changed, and in how many laptops. The last choice is an invented laptop whose keyboard sits under the main board, as it does in many thin ones.",
      standard="Choose the part and the number of laptops. The last part is the comparison: the same keyboard, if it sat under the system board.",
      expert="Screw count by swap unit and batch. The last option is a counterfactual."),
    [("part", "Part to change", [("Keyboard", "keyboard"), ("Battery", "battery"), ("System board", "board"), ("Keyboard, if it sat under the board", "buried-keyboard")], 0),
     ("laptops", "Laptops", [(str(n), n) for n in (1, 5, 10, 30, 100)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Screws turned",
    second="Screws not touched",
    good="The keyboard, and an empty tray",
    warn="Loose, broken or thrown away",
    ledger={"Loosened, still in their holes": "on", "Taken out": "warn", "Not touched": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert ALL_SCREWS == 43
