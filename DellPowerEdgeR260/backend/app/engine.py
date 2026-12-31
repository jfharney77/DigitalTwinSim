"""A shallow cabinet, two servers, and the room that is left for the cables.

The ledger splits the 600 mm behind the front rail into server, cables and what
is left over. The total never moves: a longer server takes its length from the cables.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, look, number, readout, step, what_if

from .facts import CABINET_MM, CABLE_MM, R250_MM, R260_CABLED_MM, R260_MM
from .leveling import L

ACT_PHASE = "depth"
ACT_TITLE = "Put a server in, and see what the cables get"
INTRO = L(
    novice="A small office keeps its server in a shallow cabinet on the wall. The cables come out of the back of the server and need room to turn a corner. Watch an "
           "older server leave them too little, and a newer, shorter one leave enough. Then see what the newer one does worse.",
    standard="A cabinet has 600 mm behind its front rail. The R250 fills 563 of them and the R260 461. The difference decides whether the door closes. The price is "
             "paid by whoever wants large disks.",
    expert="600 mm cabinet: R250 at 563 mm against R260 at 461 mm. Cost: LFF bays go from four hot-swap to two cabled.")


def fit_in(depth: int, server: float, cables: int) -> tuple[int, int, int, int]:
    """Millimetres for the server, for the cables and left over, and how far the server stands out in front for want of room."""
    taken = min(depth, round(server))
    given = min(cables, depth - taken)
    return taken, given, depth - taken - given, max(0, round(server) + cables - depth)


def book(taken: int, given: int, left: int):
    return ledger("The room behind the front rail", "mm", [("Server", taken), ("Cables", given), ("Left over", left)], "Rail to back wall", "arithmetic")


_CAB = ["door", "rail"]
_OLD = ["r250", "old-disks", "old-inside", "old-gap"]
_IN = ["join", "fan-1", "fan-2", "fan-3", "supply", "riser", "boot", "processor", "memory"]
_NEW = ["r260", "drives", *_IN, "last-34", "cables", "spare"]


def _gone(ids: list[str]) -> list:
    return [look(i, tone="off") for i in ids]


def _r260(cabled: bool, disks: str, left: int, running: bool = True) -> list:
    """The R260 and the room behind it."""
    return [
        look("r260"), look("drives", disks, tone="on" if running else "warn"), look("join", "a cable" if disks != "6 small" else "a plug", tone="on"),
        *([look("supply", "on a cable" if cabled else "slides out")] if running else [look("supply", "switched off", tone="off")]),
        look("last-34", "free" if cabled else "used", tone="good" if cabled else "on"),
        look("cables", f"{CABLE_MM} mm", tone="second"), look("spare", str(left), tone="good"),
    ]


def _step(label: str, when: str, server: float, prose: dict[str, str], lit: list[str], looks: list, door: str, running: str, hold: int = 3) -> dict:
    taken, given, left, _ = fit_in(CABINET_MM, server, CABLE_MM if server else 0)
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, hold=hold, book=book(taken, given, left),
                readouts=[readout("the door", door), readout("the server", running)])


def simulate() -> list[IdeaState]:
    _, old_cables, _, _ = fit_in(CABINET_MM, R250_MM, CABLE_MM)
    return number([
        step(L, SETUP, "A cabinet on the wall", dict(
            novice="An office has no server room, so its server lives in a metal cabinet on the wall, the kind made for network boxes. This is that cabinet seen from "
                   "above. The door is on the left and the wall on the right. Between the front rail, where the server is lined up, and the back wall there are 600 millimetres.",
            standard="A wall cabinet for network gear, seen from above, with the door on the left. From the front rail to the back wall it has 600 mm. A server stands in it on a "
                     "shelf, because the rails Dell sells for these servers are 622 mm deep and do not go in.",
            expert="Shallow wall cabinet, 600 mm rail to back wall. Shelf-mounted: the A4 static rails are 622 mm deep."),
             when="Monday, 09:00", lit=_CAB, looks=[look("door", "open"), *_gone(_OLD), *_gone(_NEW)]),
        step(L, SETUP, "Two servers, drawn to the same scale", dict(
            novice="The office can put one of two servers in. The upper one is older, the lower one newer, and both are as flat as a pizza box. They are drawn one above the "
                   "other to compare their lengths. Only one of them is ever in the cabinet.",
            standard="The R250 above and its successor, the R260, below, both lined up at the front rail. Lengths are to scale. In the story only one of the two is in the "
                     "cabinet at a time.",
            expert="R250 over R260, same scale, aligned at the EIA flange. One at a time."),
             when="Monday, 09:10", lit=["rail", *_OLD, *_NEW], looks=[look("old-inside", f"{R250_MM:.0f} mm long"), *_gone(["old-gap", "last-34", "cables", "spare"])]),
        step(L, SETUP, "Two ways to hold a disk", dict(
            novice="Disks wear out, so how they come out matters. Some sit in a drawer that slides out of the front, and the server never stops. Others are screwed down inside and "
                   "joined by cables. To reach those, someone has to switch the server off and open the lid.",
            standard="The R250 could be bought with four large disks that slide out of the front while it runs. The R260 takes up to six small drives, which mostly slide out the same way, or "
                     "two large disks on cables inside the case.",
            expert="R250: 4 × 3.5-inch hot-swap option. R260: 6 × 2.5-inch (4 hot-swap plus 2 more), or 2 × 3.5-inch cabled."),
             when="Monday, 09:15", lit=["old-disks", "drives", "join"],
             looks=[look("old-disks", "4 large", tone="second", cells=[("second", 4)]), look("drives", "6 small or 2 large", tone="on"),
                    look("join", "a plug or a cable", tone="on")]),
        _step("The empty cabinet", "Monday, 09:30", 0, dict(
            novice="Nothing is in the cabinet yet. All 600 millimetres are free, and the door closes.",
            standard="Nothing in it, 600 mm free, and the door closes. The cables will need about 75 mm behind the server to bend without strain.",
            expert="Empty: 600 mm free. Cable bend allowance, 75 mm."),
              [*_CAB], [look("door", "shut", tone="good"), look("rail"), *_gone(_OLD), *_gone(_NEW)], "closes", "not here yet"),
        _step("The older server goes in", "Monday, 10:00", R250_MM, dict(
            novice="The older server takes 563 millimetres. Only 37 are left behind it, and the plugs and cables need about twice that. They push the server forward, it sticks out at the front, and "
                   "the door does not close.",
            standard="The R250 is 563 mm long. That leaves 37 mm for cables that need 75. The server stands 38 mm too far forward, and the door does not close.",
            expert="R250: 563 mm, 37 mm left against 75 needed. 38 mm proud; door open."),
              [*_CAB, *_OLD], [look("door", "won't shut", tone="warn"), look("r250"), look("old-disks", "4 large", cells=[("on", 4)]),
                               look("old-inside", f"{R250_MM:.0f} mm long"), look("old-gap", f"{old_cables} mm", tone="warn"), *_gone(_NEW)],
              "does not close", "in the way"),
        _step("The shorter one goes in", "Monday, 11:00", R260_MM, dict(
            novice="The newer server is 102 millimetres shorter. That is about the width of a hand. The cables, in blue, get the room they need, 64 millimetres are left over, in green, and the door "
                   "closes. This one has six small drives, and most of them slide out of the front while it works.",
            standard="The R260 takes 461 mm. The cables get their 75, and 64 mm are left. The door closes. With small drives it keeps the easy repair, too: they are changed "
                     "from the front while it runs.",
            expert="R260: 461 + 75, 64 mm spare. Door shut. SFF bays stay hot-swap."),
              [*_CAB, *_NEW], [look("door", "shut", tone="good"), *_r260(False, "6 small", 64), *_gone(_OLD)], "closes", "running", hold=5),
        _step("The build with large disks", "or, instead", R260_CABLED_MM, dict(
            novice="The same server can be bought with two large, cheaper disks and a power supply that is fixed inside. Then nothing sticks out at the back, and it is shorter still. The door "
                   "closes with 98 millimetres left. There is one thing to notice: these disks are held by cables.",
            standard="Another build: two 3.5-inch disks on cables and the supply that is fixed inside on a cable too. Nothing stands out behind the rear wall, so it takes "
                     "427 mm and leaves 98.",
            expert="2 × LFF cabled, cabled 450 W PSU: 427 mm, 98 mm spare."),
              [*_CAB, *_NEW], [look("door", "shut", tone="good"), *_r260(True, "2 large", 98), *_gone(_OLD)], "closes", "running"),
        _step("A large disk dies", "a year later", R260_CABLED_MM, dict(
            novice="One of the two large disks stops working. It cannot slide out. Someone opens the cabinet, switches the server off, pulls out the cables, lifts the server off its shelf and takes the lid "
                   "off. Until the new disk is in, the office works without its server. With the small drives, nobody would have noticed.",
            standard="One of the two large disks fails. It sits behind the front panel on cables, so the server is switched off, taken out and opened. This is the price of the "
                     "short case, and only the build with large disks pays it.",
            expert="LFF failure: power down, pull from the shelf, open. The SFF build swaps from the front."),
              [*_CAB, *_NEW], [look("door", "open", tone="warn"), *_r260(True, "1 dead", 98, running=False), *_gone(_OLD), *_gone([i for i in _IN if i not in ("join", "supply")])],
              "stands open", "switched off", hold=4),
    ])


SERVERS = [("R250", R250_MM), ("R260, sliding supply", R260_MM), ("R260, fixed supply", R260_CABLED_MM)]


def _answer(depth: int, server: float, cables: int):
    taken, given, left, out = fit_in(depth, server, cables)
    if out == 0:
        said = f"The door closes, with {left} mm to spare." if left else "The door closes, with nothing to spare."
        return book(taken, given, left), said, "good"
    if round(server) > depth:
        return book(taken, given, left), f"The door stays open: the server alone is {round(server) - depth} mm longer than the cabinet is deep.", "warn"
    return book(taken, given, left), f"The door stays open: the cables have {given} mm and need {cables}, so the server stands {out} mm too far forward.", "warn"


WHAT_IF = what_if(
    "Measure your own cabinet",
    L(novice="Choose how deep the cabinet is behind its front rail, which server goes in and how much room your cables need. Look for the depths at which the older server keeps the door "
             "open and the newer one does not.",
      standard="Choose the cabinet's depth behind the front rail, the server and the room for cables. With 75 mm for cables the R260 closes the door from 536 mm on and the R250 from 638. "
               "Dell's own rails need 622 mm, so anything less means a shelf.",
      expert="Depth check: server plus bend allowance against rail-to-wall. Below 622 mm the A4 rails are out."),
    [("depth", "Rail to back wall", [(f"{d} mm", d) for d in (450, 500, 550, 600, 650, 700, 800)], 3),
     ("server", "Server", SERVERS, 1),
     ("cables", "Room the cables need", [(f"{c} mm", c) for c in (50, 75, 100, 150)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The servers and their parts",
    second="Room the cables need",
    good="Fits, with room to spare",
    warn="Does not fit, or has failed",
    ledger={"Server": "on", "Cables": "second", "Left over": "good"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
