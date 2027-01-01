"""48 rack units of the usual width, and what goes into them.

The ledger splits the rack into units under graphics servers, units under
everything else, and empty ones. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import AIR_UNITS, CARDS, SWITCHES_AND_COOLING, UNITS, WATER_UNITS, WIDE_UNITS
from .leveling import L

ACT_PHASE = "fill"
ACT_TITLE = "Fill 48 units, and see what else gets in"
MOST_CARDS = UNITS // WATER_UNITS * CARDS
INTRO = L(
    novice="A rack is a tall steel frame that servers are pushed into, one above the other. Almost every rack in the world is 19 inches wide. For the big AI machines there is now a wider one, in which the same "
           "machine is flatter. This rack stays with the usual width. Watch what that costs, and what it is good for.",
    standard="The IR5000 is a 19-inch rack for graphics servers. The same eight cards stand taller in it than in Dell's 21-inch rack. The twin fills its 48 units four ways and shows what the usual width gives in return.",
    expert="IR5000, EIA 19-inch, 48U: GPU density against the IR7000, and what mixed use is worth.")


def fill(kind_units: int, servers: int, rest: int) -> tuple[int, int, int, int]:
    """Graphics servers that fit, their units, units of everything else, and empty units."""
    fit = min(servers, UNITS // kind_units)
    ai = fit * kind_units
    other = min(rest, UNITS - ai)
    return fit, ai, other, UNITS - ai - other


def cards(servers: int) -> int:
    return servers * CARDS


def book(ai: int, other: int, empty: int):
    return ledger("The 48 units of the rack", "units",
                  [("Graphics servers", ai), ("Everything else", other), ("Empty", empty)], "Rack units", "arithmetic")


def _rack(ai: int, other: int, empty: int):
    return look("rack", f"{UNITS - empty} of {UNITS} units", tone="on" if ai else "second", cells=[("on", ai), ("second", other), ("off", empty)])


def _fill(label: str, when: str, kind_units: int, servers: int, rest: int, prose: dict[str, str], *, lit: list[str], looks: list, lines: list, hold: int = 3) -> dict:
    fit, ai, other, empty = fill(kind_units, servers, rest)
    n = cards(fit)
    return step(L, ACT_PHASE, label, prose, when=when, lit=["rack", "cards", *lit],
                looks=[_rack(ai, other, empty), look("cards", f"{n} cards", tone="on" if n else "off", fill=n / MOST_CARDS), *looks], lines=lines, hold=hold,
                book=book(ai, other, empty), readouts=[readout("graphics cards", str(n)), readout("units left", str(empty))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A frame with 48 places", dict(
            novice="This is a rack from the front. It has 48 places, one above the other, and each is as high as three fingers are wide. They are called units. A server takes one or more of them. The rack is 19 "
                   "inches wide, and so is nearly every rack that has been built.",
            standard="The IR5000 from the front, with 48 rack units of 44.45 mm. There is a version with 52. Its width is the usual 19 inches.",
            expert="IR5000, EIA 19-inch, 48U or 52U."),
             when="delivery day", lit=["rack"], looks=[look("rack", "48 units free", cells=[("off", UNITS)])]),
        step(L, SETUP, "The same eight cards, tall or flat", dict(
            novice="A graphics server is a computer with eight very large graphics cards. In the usual width it has to be 174 mm tall to hold them. On the right is Dell's wider rack, 21 inches. There the eight "
                   "cards lie further apart, and the server is only 140 mm tall.",
            standard="Eight cards in a 19-inch server, the XE9680L, take 174.3 mm of height. In the 21-inch rack the XE9780L holds eight in 140.5 mm. That is 21.8 mm for a card against 17.6 mm, or 19% less.",
            expert="8 GPUs: XE9680L, 4U, 174.3 mm. XE9780L, 3 OU, 140.5 mm. 19% less height per GPU."),
             when="the same day", lit=["water-server", "rack", "flat-server", "wide-rack"],
             looks=[look("water-server", "174 mm"), look("rack", "4 units for 8 cards", cells=[("on", WATER_UNITS), ("off", UNITS - WATER_UNITS)]), look("flat-server", "140 mm", tone="second"),
                    look("wide-rack", "3 units for 8 cards", tone="second", cells=[("on", WIDE_UNITS)])],
             lines=[line("water-server", "rack", tone="on"), line("flat-server", "wide-rack", tone="second")]),
        _fill("Nine graphics servers go in", "first firm, morning", WATER_UNITS, 9, 0, dict(
            novice="A firm that trains AI models buys nine of the tall servers. Each takes four places, so 36 are used and 12 are free. There are 72 graphics cards in the rack now. They get so hot that water has to "
                   "carry the heat away.",
            standard="Nine XE9680L with eight cards each: 36 units, 72 cards, 12 units free. This is how Dell lays the rack out.",
            expert="9 x XE9680L: 36U, 72 GPUs, 12U left."),
              lit=["water-server"], looks=[look("water-server", "9 servers")], lines=[line("water-server", "rack", tone="on", weight=0.8)]),
        _fill("Switches and the cooling unit follow", "first firm, afternoon", WATER_UNITS, 9, SWITCHES_AND_COOLING, dict(
            novice="The servers have to talk to each other, so network switches go in below them, and a unit that pumps the water. Together they take nine places, drawn in blue. All of them have the usual width. "
                   "Three places stay empty.",
            standard="Switches and the cooling unit take nine units in this example, in blue. 45 of 48 units are used, and the 72 cards have their network and their water.",
            expert="Plus 9U of switches and CDU: 45 of 48U."),
              lit=["network"], looks=[look("network", "9 units", tone="second")], lines=[line("network", "rack", tone="second", weight=0.4)]),
        _fill("AI and everyday machines in one rack", "a university", WATER_UNITS, 4, 30, dict(
            novice="A university needs only four of the tall servers. Below them there is room, and it carries over what it already owns: a storage shelf, its switches and a row of ordinary servers. "
                   "They all slide in without any extra part, because they are 19 inches wide like the rack. In the wider rack each of them would need an adapter.",
            standard="Four graphics servers take 16 units. Switches, storage and older servers take 30 more, and all of them fit as they are, because everything here is 19 inches wide. In the 21-inch rack they would "
                     "need adapters.",
            expert="4 x XE9680L plus 30U of existing EIA gear in one rack, no adapters."), hold=5,
              lit=["ordinary", "network", "adapter"], looks=[look("ordinary", "all fit", tone="second"), look("network", "all fit", tone="second"), look("adapter", "adapter", tone="warn")],
              lines=[line("ordinary", "rack", tone="second", weight=0.7), line("adapter", "wide-rack", tone="warn", weight=0.2, moving=False)]),
        _fill("The newer cards come in tall boxes", "a year later", AIR_UNITS, 4, 6, dict(
            novice="Then the university wants four servers with the newer cards. With water cooling Dell sells those for the wide rack only. For the usual width there is a server cooled by air, and it is 440 mm tall. "
                   "Four of them take 40 places for the same 32 cards. In the wide rack those cards would take 12. This is what the usual width costs.",
            standard="The newer B300 cards with water cooling come in the XE9780L, for the 21-inch rack only. In this width there is the air-cooled XE9780 of 10 units. Four take 40 units for 32 cards, where the older "
                     "ones took 16 and the wide rack would need 12 of its own. Heat may stop it earlier still: Dell's own comparison puts two air-cooled servers in a rack.",
            expert="B300 in liquid is IR7000 only. In 19 inches: 4 x XE9780, 40U air-cooled, against 16U or 12 OU. Dell's comparison has 2 per rack."), hold=4,
              lit=["air-server", "flat-server", "wide-rack"],
              looks=[look("air-server", "4 servers"), look("flat-server", "4 servers", tone="second"), look("wide-rack", "12 units", tone="second", cells=[("on", 4 * WIDE_UNITS)])],
              lines=[line("air-server", "rack", tone="on", weight=0.8), line("flat-server", "wide-rack", tone="second")]),
        _fill("Years later the rack stays", "years later", WATER_UNITS, 0, 46, dict(
            novice="After some years the graphics servers are old and are taken away. The rack isn't old. It takes whatever is bought next, because the next ordinary server will be 19 inches wide too. Forty-six places "
                   "are in use again, and not one of them by a graphics card.",
            standard="The graphics servers have gone, and ordinary ones take their place: 46 units used, no cards. A rack outlives what is in it, and this width takes whatever comes next.",
            expert="GPUs retired, 46U of general EIA gear. The rack is reused."),
              lit=["ordinary"], looks=[look("ordinary", "46 units", tone="second")], lines=[line("ordinary", "rack", tone="second", weight=0.8)]),
    ])


_NAMES = {WATER_UNITS: "water-cooled", AIR_UNITS: "air-cooled"}


def _answer(kind_units: int, servers: int, rest: int):
    fit, ai, other, empty = fill(kind_units, servers, rest)
    left_out = rest - other
    n = cards(fit)
    if fit < servers:
        said, tone = f"Only {fit} of the {servers} {_NAMES[kind_units]} servers fit. That is {n} cards.", "warn"
        if left_out:
            said += f" There is no place for {left_out} of the {rest} units of other equipment."
    elif left_out:
        said, tone = f"All {servers} servers fit with {n} cards, but there is no place for {left_out} of the {rest} units of other equipment.", "warn"
    else:
        spare = "nothing is left over" if not empty else "one unit is left over" if empty == 1 else f"{empty} units are left over"
        said, tone = f"Everything fits: {n} cards in {servers} {_NAMES[kind_units]} servers, {other} units of other equipment, and {spare}.", "good"
    return book(ai, other, empty), said, tone


WHAT_IF = what_if(
    "Fill the rack yourself",
    L(novice="Choose the kind of graphics server, how many of them, and how many places your other machines need. The servers go in first. Find out how many of the water-cooled ones leave room for 12 units of other "
             "machines, and how many of the air-cooled ones do.",
      standard="Choose the kind of server, their number and the units everything else needs. With 12 units for the rest, nine water-cooled servers fit, or three air-cooled ones. Only height is counted here, not heat.",
      expert="48U planner: 4U liquid or 10U air, plus other gear. Height only; no power or cooling limit."),
    [("kind", "Kind of graphics server", [("water, 4 units", WATER_UNITS), ("air, 10 units", AIR_UNITS)], 0),
     ("servers", "How many", [(str(n), n) for n in (2, 3, 4, 6, 9, 10, 12)], 4),
     ("rest", "Units for other machines", [(str(n), n) for n in (0, 6, 9, 12, 18, 30)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Graphics servers, and their cards",
    second="Everything else, or the wide rack beside it",
    warn="Needs an adapter",
    off="Empty, or not there",
    ledger={"Graphics servers": "on", "Everything else": "second", "Empty": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert fill(WATER_UNITS, 9, SWITCHES_AND_COOLING) == (9, 36, 9, 3)
