"""Ten places at the front of a flat server: each holds a drive, lets air in, or is covered.

The ledger always adds to ten. What a processor may draw follows from which front is
fitted and how warm the room is, by Dell's own table.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import GRILLE, GRILLE_FRONT, ORDINARY_FRONT, PLACES, WANTED_W
from .leveling import L

ACT_PHASE = "front"
ACT_TITLE = "Two places at the front, used three ways"
INTRO = L(
    novice="A flat server breathes through its front, and its drives sit in the front too. Both want the same place. Watch what happens when two very hot processors go in, and why the "
           "part that helps them is one that seems to be missing.",
    standard="An R660 has ten places for drives across its front, and cold air has to come in between them. Smart Flow gives the two middle places to the air. That lets processors of 350 W "
             "run on air, and it costs two drives.",
    expert="R660 front: 10 × 2.5-inch, or 8 plus a central inlet. The inlet moves the air-cooled ceiling from 300 to 350 W at 30 °C.")


def allowed(open_places: int, room_c: int) -> int:
    """The most watts a processor may draw on air. Zero in a room warmer than Dell's table goes."""
    rows = GRILLE_FRONT if open_places >= GRILLE else ORDINARY_FRONT
    return next((watts for warmest, watts in rows if room_c <= warmest), 0)


def places(drives: int, grille: bool) -> tuple[int, int, int]:
    """Places holding a drive, open for air, and covered."""
    air = GRILLE if grille else 0
    held = min(drives, PLACES - air)
    return held, air, PLACES - held - air


def book(held: int, air: int, shut: int):
    return ledger("Ten places at the front", "places", [("Holding a drive", held), ("Open for air", air), ("Covered", shut)], "Across the front", "arithmetic")


_INSIDE = ["fans", "cpu-1", "cpu-2"]


def _step(label: str, when: str, drives: int, grille: bool, room_c: int, prose: dict[str, str], *, watts: int = WANTED_W, table: str = "", picked: bool = False, hold: int = 3) -> dict:
    held, air, shut = places(drives, grille)
    limit = allowed(air, room_c)
    ok = watts <= limit
    cpu = "good" if ok else "warn"
    middle = (look("middle", "open", tone="second", cells=[("second", 2)]) if air else look("middle", "covered", tone="off", cells=[("off", 2)]) if shut
              else look("middle", "2 drives", cells=[("on", 2)]))
    looks = [
        look("drives-left", "4 drives", cells=[("on", 4)]), middle, look("drives-right", "4 drives", cells=[("on", 4)]),
        look("room", f"{room_c} °C", tone="warn" if room_c > 30 else "second", fill=room_c / 50),
        look("limit", f"{limit} W", tone=cpu, fill=limit / WANTED_W),
        look("cpu-1", f"{watts} W", tone=cpu), look("cpu-2", f"{watts} W", tone=cpu),
        look("liquid", "not needed" if ok else "needed", tone="off" if ok else "warn"),
        look("table", table or "empty", tone="warn" if table else "off", cells=[("on", 2)] if table else []),
        *([look("order", "chose the grille", tone="on")] if picked else []),
    ]
    lines = [line("drives-left", "fans", tone="second", weight=0.12), line("drives-right", "fans", tone="second", weight=0.12)]
    if not shut:
        lines.append(line("middle", "fans", tone="second", weight=1.0 if air else 0.12))
    lines += [line("fans", c, tone="second", weight=0.7 if air else 0.2) for c in ("cpu-1", "cpu-2")]
    return step(L, ACT_PHASE, label, prose, when=when, hold=hold, looks=looks, lines=lines, book=book(held, air, shut),
                lit=["drives-left", "middle", "drives-right", "room", "limit", *_INSIDE, *([] if ok else ["liquid"]), *(["table"] if table else []), *(["order"] if picked else [])],
                readouts=[readout("air can cool", f"{limit} W per processor"), readout("the room", f"{room_c} °C")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A flat server, seen from above", dict(
            novice="This is a server with its lid off, seen from above. It is as flat as a pizza box and full of parts. Its front is at the bottom of the drawing. Cold air comes in there, "
                   "four sets of fans pull it through, and it leaves warm at the back.",
            standard="A PowerEdge R660 from above, one rack unit tall, with its front at the bottom. Fans pull cold air in through the front, over two processors and out at the back.",
            expert="R660, 1U, 2S, front at the bottom. Front-to-back air."),
             when="on the drawing board", lit=["fans", "cpu-1", "cpu-2", "memory-1", "memory-2", "memory-3"]),
        step(L, SETUP, "Drives and air share the front", dict(
            novice="The drives sit in the front as well, ten of them side by side, so that they can be pulled out without opening the server. The air has to squeeze through the narrow gaps around "
                   "them. The blue lines are air, and here they are thin.",
            standard="Ten places for 2.5-inch drives fill the front. All the cold air has to come in through the gaps around them, drawn here as thin blue lines.",
            expert="10 × 2.5-inch across the inlet; high impedance."),
             when="on the drawing board", lit=["drives-left", "middle", "drives-right", "fans"],
             looks=[look("drives-left", "4 drives", cells=[("on", 4)]), look("middle", "2 drives", cells=[("on", 2)]), look("drives-right", "4 drives", cells=[("on", 4)])],
             lines=[line(s, "fans", tone="second", weight=0.12) for s in ("drives-left", "middle", "drives-right")]),
        _step("Ten drives and two hot processors", "the order", 10, False, 30, dict(
            novice="A buyer wants all ten drives and two processors of 350 watts each. That is a lot of heat in a box this flat. In a room of 30 degrees, air can cool 300 watts for each processor behind this front. "
                   "The rest would need pipes with liquid.",
            standard="Ten drives, and two processors of 350 W. Dell allows 300 W on air behind this front, in a room of up to 30 °C. This order needs liquid cooling.",
            expert="10 × 2.5-inch: 300 W air ceiling at 30 °C. 350 W means DLC.")),
        _step("Two drives left out, the holes covered", "first try", 8, False, 30, dict(
            novice="The buyer can do without two drives and orders eight. Plastic covers close the two holes. It looks lighter, but nothing has changed for the air: a closed hole lets none in. "
                   "The limit is still 300 watts.",
            standard="Two drives are left out, and covers close their places. Hardly any air comes through a cover, and it is still the front with ten places. The limit stays at 300 W.",
            expert="Blanks in the 10-bay front: still the 10-bay limit, 300 W.")),
        _step("A grille where the covers were", "second try", 8, True, 30, dict(
            novice="Now the order is made with another front, which Dell's order system chooses for processors like these. In the middle there is a grille, with nothing behind it but the way to the processors. Cold air streams in. Each processor may now use 350 watts, "
                   "and no liquid is needed. Those two places do more for this server empty than full.",
            standard="The Smart Flow front has a grille in the middle and an open path behind it. Dell now allows 350 W on air in a room of up to 30 °C. The two places work by holding nothing.",
            expert="Smart Flow front, 8 plus inlet: 350 W on air at 30 °C."), picked=True, hold=5),
        _step("The room gets warmer", "July", 8, True, 35, dict(
            novice="It is summer, and the room warms up to 35 degrees. Warmer air carries less heat away. The limit falls to 300 watts, and these processors ask for 350. The grille helps, but the "
                   "room still has a say.",
            standard="The room warms to 35 °C, and Dell's limit for this front falls to 300 W. Processors of 350 W need the room to stay at 30 °C or below. The ordinary front would now be at 270 W.",
            expert="35 °C: 300 W with the inlet, 270 W without. 350 W parts are out of range.")),
        _step("Two more drives, and no place for them", "a year later", 8, True, 30, dict(
            novice="The room is cool again, and all is well. Then the owner needs two more drives. There is no place at the front: the holes that let the air in cannot hold them. This was decided on the day "
                   "the server was ordered, and the order system decided it.",
            standard="The owner wants the two drives back. The front has no place for them. A cage at the back can take two, if card slots there are given up. Dell's order system picks this "
                     "front by itself from the processors, so many buyers will not notice the choice.",
            expert="No front bays to add. 2 × rear bays cost riser space. The configurator picks the front."), table="no place", picked=True, hold=4),
    ])


FRONTS = [("Ten places, all with drives", (10, False)), ("Ten places, two covered", (8, False)), ("Eight places and a grille", (8, True))]


def _answer(front: tuple[int, bool], room_c: int, watts: int):
    held, air, shut = places(*front)
    limit = allowed(air, room_c)
    if watts <= limit:
        return book(held, air, shut), f"Air is enough: {watts} W is within the {limit} W Dell allows here, and the server holds {held} drives at the front.", "good"
    cooler = allowed(air, 30)
    way = "a room of 30 °C or less would do" if watts <= cooler else "it takes the grille and a room of 30 °C or less" if not air and watts <= allowed(GRILLE, 30) else "it takes liquid"
    return book(held, air, shut), f"Air is not enough: Dell allows {limit} W here and each processor wants {watts}. Without liquid, {way}.", "warn"


WHAT_IF = what_if(
    "Choose a front, a room and a processor",
    L(novice="Choose the front, how warm the room gets and how hot the processors are. Look for the cases in which only the grille makes the difference.",
      standard="Choose the front, the room and the processor. The grille decides the matter for 350 W at 30 °C, for 300 W at 35 °C and for 205 W at 40 °C. Covering two places never does.",
      expert="Air ceiling by front and inlet temperature: 300/270/185 W against 350/300/205 W at 30/35/40 °C."),
    [("front", "Front of the server", FRONTS, 0),
     ("room", "Warmest the room gets", [(f"{c} °C", c) for c in (30, 35, 40)], 0),
     ("watts", "Each processor", [(f"{w} W", w) for w in (185, 205, 270, 300, 350)], 4)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="A place that holds a drive",
    second="Air, and the places it enters by",
    good="Air alone is enough",
    warn="Too warm for air, or no place left",
    ledger={"Holding a drive": "on", "Open for air": "second", "Covered": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
