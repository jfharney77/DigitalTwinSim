"""Two packs of 55.8 Wh, one loss for every charge, and a working day that needs 40.

The ledger splits what a pack held when it was new into what the day uses, what is
left in the evening, and what is gone for good.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CHARGES_A_YEAR, DAY_WH, EXTRA_DOLLARS, LOAD_W, LONG_LIFE, ORDINARY, PACK_WH, WARRANTY
from .leveling import L

ACT_PHASE = "wear"
ACT_TITLE = "Charge both packs every working day for three years"
INTRO = L(
    novice="When you order a business laptop, there is sometimes a second battery on the form, for 20 dollars more. It holds exactly as much as the ordinary one, so on the first day you notice nothing. The "
           "difference is in how much of it is still there years later. Watch both packs through three years of working days.",
    standard="Dell's long-life battery costs $20 more and holds as much as the ordinary one. Every charge takes a little away from a battery for good, and from this one it takes less. The numbers of charges "
             "aren't all from Dell, and the straight decline is assumed; the list of facts says which is which.",
    expert="Same Wh, different cycle rating: 1,000 (Dell) against 300 (not a Dell page). Linear fade assumed.")

PACKS = {"ordinary": ORDINARY, "long": LONG_LIFE}
#: One square of a drawn pack is one watt hour.
SQUARES = 56


def gone(kind: str, charges: float) -> float:
    """Watt hours that ``charges`` full charges have taken from a pack for good, on a straight line."""
    rated, lost = PACKS[kind]
    return min(PACK_WH, PACK_WH * lost * charges / rated)


def day(kind: str, charges: float, need: float = DAY_WH) -> tuple[float, float, float]:
    """Used in the working day, left over in the evening, gone for good."""
    away = round(gone(kind, charges), 1)
    holds = round(PACK_WH - away, 1)
    used = min(need, holds)
    return used, round(holds - used, 1), away


def hours(kind: str, charges: float) -> float:
    """How long the laptop runs on a full pack."""
    return round((PACK_WH - gone(kind, charges)) / LOAD_W, 1)


def book(used: float, left: float, away: float):
    return ledger("Where the 55.8 Wh of the new pack are", "Wh", [("Used in the working day", used), ("Left over in the evening", left), ("Gone for good", away)], "What it held when new", "arithmetic")


def _squares(kind: str, charges: float) -> list:
    """The pack from the top: gone, gone though the day needs it, left over, used."""
    used, left, _ = day(kind, charges)
    u = round(used)
    spare = SQUARES - round(DAY_WH)
    if left > 0:
        return [("off", spare - round(left)), ("good", round(left)), ("on", u)]
    return [("off", spare), ("warn", SQUARES - spare - u), ("on", u)]


def _word(kind: str, year: int) -> str:
    ends = WARRANTY[kind]
    return "over" if year > ends else "ends today" if year == ends else f"{ends} year" + ("" if ends == 1 else "s")


def _step(label: str, when: str, year: int, kind: str, prose: dict[str, str], *, lit, right: bool = True, hold: int = 3) -> dict:
    charges = year * CHARGES_A_YEAR
    looks, lines = [], []
    for side, pack in (("ordinary", "ordinary"), ("long", "long"))[:2 if right else 1]:
        used, left, _ = day(pack, charges)
        short = used < DAY_WH
        looks += [
            look(f"{side}-pack", f"holds {used + left:.1f} Wh", tone="warn" if short else "good", cells=_squares(pack, charges)),
            look(f"{side}-hours", f"{hours(pack, charges):g}", tone="warn" if short else "good"),
            look(f"{side}-charges", f"{charges}", tone="on"),
            look(f"{side}-warranty", _word(pack, year), tone="off" if year > WARRANTY[pack] else "good"),
        ]
        lines.append(line(f"{side}-pack", "working-day", tone="warn" if short else "on", weight=used / PACK_WH))
    looks += [look("years", str(year) if year else "first day", tone="on"), look("working-day", f"{DAY_WH:g} Wh", tone="on")]
    used, left, away = day(kind, charges)
    return step(L, ACT_PHASE, label, prose, when=when, lit=["working-day", "years", *lit], looks=looks, lines=lines, hold=hold, book=book(used, left, away),
                readouts=[readout("the ledger shows", "either pack" if not year else "the ordinary pack" if kind == "ordinary" else "the long-life pack"),
                          readout("hours without a socket", f"{hours(kind, charges):g}")])


def simulate() -> list[IdeaState]:
    o = {y: day("ordinary", y * CHARGES_A_YEAR) for y in range(4)}
    n = {y: day("long", y * CHARGES_A_YEAR) for y in range(4)}
    oh = {y: hours("ordinary", y * CHARGES_A_YEAR) for y in range(4)}
    nh = {y: hours("long", y * CHARGES_A_YEAR) for y in range(4)}
    return number([
        step(L, SETUP, "Two laptops, two packs of the same size", dict(
            novice="Here are two new laptops, drawn as if you could look inside. In each is a battery pack. A pack holds energy, and that is counted in watt hours. Each square is one watt hour. Both packs have "
                   "the same number of squares.",
            standard="Two new laptops, seen from inside. Each square of a pack is one watt hour, and both packs have 55.8. The block between them is one working day. It needs 40, which is five of the seven rows.",
            expert="Two 55.8 Wh packs, 1 Wh a cell. The working day takes five rows."),
             when="the day they arrive", lit=["ordinary", "long", "ordinary-pack", "long-pack", "working-day"],
             looks=[look("ordinary-pack", f"{PACK_WH} Wh", tone="good", cells=[("good", SQUARES)]), look("long-pack", f"{PACK_WH} Wh", tone="good", cells=[("good", SQUARES)]),
                    look("working-day", f"{DAY_WH:g} Wh", tone="on")]),
        step(L, SETUP, "One line on the order form", dict(
            novice=f"The pack on the right cost {EXTRA_DOLLARS} dollars more. The form says that it has three years of warranty, and the ordinary one has one. On another page Dell says that the dearer pack is "
                   "made to be charged a thousand times. It doesn't hold more.",
            standard=f"The long-life pack on the right costs ${EXTRA_DOLLARS} more and has three years of warranty where most of Dell's packs have one. Dell says that it is made for 1,000 charges. For the ordinary "
                     "pack a customer and a news site name 300.",
            expert=f"+${EXTRA_DOLLARS}, 3-year against 1-year warranty, 1,000 cycles (Dell) against 300 (secondary sources)."),
             when="some weeks earlier", lit=["order-form", "ordinary-warranty", "long-warranty"],
             looks=[look("order-form", f"+${EXTRA_DOLLARS}", tone="on"), look("ordinary-warranty", "1 year", tone="good"), look("long-warranty", "3 years", tone="good")]),
        _step("The first day", "day 1", 0, "ordinary", dict(
            novice="Both laptops are used for a whole working day without a charger. The yellow squares are what the day used, and the green ones are left over in the evening. The two pictures are the same. Whoever "
                   "paid 20 dollars more can't see what for.",
            standard=f"The day uses {o[0][0]:g} Wh, and {o[0][1]:g} are left in the evening, in green. Either laptop would run {oh[0]:g} hours. There is nothing to see of the $20, which is why the line on the form "
                     "is easily skipped.",
            expert=f"Identical: {o[0][0]:g} used, {o[0][1]:g} left, {oh[0]:g} h."), lit=["ordinary-pack", "long-pack"]),
        _step("After a year", f"after {CHARGES_A_YEAR} charges", 1, "ordinary", dict(
            novice=f"Every charge takes a little away from a battery that never comes back. Those are the dark squares at the top. After a year the ordinary pack has lost about eight of them, and the other about "
                   "three. Both still last through the day, so nobody has noticed anything.",
            standard=f"After {CHARGES_A_YEAR} full charges the ordinary pack has lost {o[1][2]:g} Wh for good, the dark squares, and the long-life pack {n[1][2]:g}. Both still carry the working day. The ordinary "
                     "pack's warranty ends.",
            expert=f"{CHARGES_A_YEAR} cycles: {o[1][2]:g} against {n[1][2]:g} Wh lost. Both cover the day."), lit=["ordinary-pack", "long-pack", "ordinary-warranty"]),
        _step("After two years", f"after {2 * CHARGES_A_YEAR} charges", 2, "ordinary", dict(
            novice="Now the ordinary pack is just too small for the working day. The orange square is what the day needs and the pack no longer has. In the late afternoon the laptop asks for a socket, and people "
                   "begin to carry the charger from room to room.",
            standard=f"The ordinary pack holds {o[2][0]:g} Wh, and the day needs {DAY_WH:g}. The orange square is missing. The evening has nothing left over any more. This fits what Dell writes, that most people "
                     "notice a shorter running time after 18 to 24 months.",
            expert=f"{o[2][0]:g} Wh against a {DAY_WH:g} Wh day. In line with Dell's 18 to 24 months."), lit=["ordinary-pack"]),
        _step("After three years, the ordinary pack", f"after {3 * CHARGES_A_YEAR} charges", 3, "ordinary", dict(
            novice="After three years the ordinary laptop runs for about six hours. The day is longer than that. Its warranty has been over for two years, so a new battery has to be paid for. For two "
                   "older laptops Dell lists one at 156 dollars.",
            standard=f"The ordinary pack holds {o[3][0]:g} Wh and runs {oh[3]:g} hours. The day would need 8. Its warranty ended two years ago. A new pack costs much more than the $20 did: Dell lists one for two older "
                     "Latitudes at $156.24.",
            expert=f"{o[3][0]:g} Wh, {oh[3]:g} h, two years out of warranty."), lit=["ordinary-pack", "ordinary-hours", "ordinary-warranty"], right=False),
        _step("After three years, the long-life pack", "the same day", 3, "long", dict(
            novice="And here is the other one, on the same day, after just as many charges. It has lost about nine squares out of 56. It still lasts through the whole working day, with a little left in the "
                   "evening. It never held more than the other. It has kept more.",
            standard=f"The other pack has had the same {3 * CHARGES_A_YEAR} charges and still holds {n[3][0] + n[3][1]:g} Wh. The day uses {n[3][0]:g}, and {n[3][1]:g} are left. It runs {nh[3]:g} hours, three more "
                     "than the ordinary one. It started with the same size and has kept more of it.",
            expert=f"{n[3][0] + n[3][1]:g} Wh after {3 * CHARGES_A_YEAR} cycles, {nh[3]:g} h against {oh[3]:g}. Day still covered."), lit=["long-pack", "long-hours", "long-warranty"], hold=5),
        _step("The laptop that goes back after a year", "another firm, after one year", 1, "long", dict(
            novice="Another firm rents its laptops and gives them back after a year. By then the ordinary pack still lasts through the day too. This firm has paid 20 dollars for years that somebody else will "
                   "have. The same goes for a laptop that stands at a socket nearly all the time.",
            standard=f"A firm that gives its laptops back after a year has paid for nothing. The ordinary pack still holds {o[1][0] + o[1][1]:g} Wh then, and the day needs {DAY_WH:g}. For a laptop that is hardly ever "
                     "unplugged there are few charges to save, and no page that was read says how the two kinds age when they lie still.",
            expert="One-year lease or permanently docked: few cycles, no benefit shown. Calendar ageing isn't published for either."), lit=["long-pack", "ordinary-pack", "order-form"], hold=4),
    ])


def _answer(kind: str, a_year: int, years: int):
    charges = a_year * years
    used, left, away = day(kind, charges)
    name = "ordinary" if kind == "ordinary" else "long-life"
    said = "A new pack" if not years else f"After {charges} charges the {name} pack"
    holds = round(used + left, 1)
    if used < DAY_WH:
        return book(used, left, away), f"{said} holds {holds:g} Wh and runs {hours(kind, charges):g} hours. The working day needs 8, so the charger has to come along.", "warn"
    return book(used, left, away), f"{said} holds {holds:g} Wh and runs {hours(kind, charges):g} hours. It lasts through the working day.", "good"


WHAT_IF = what_if(
    "Wear out a pack",
    L(novice="Choose a pack, how often it is charged and how old it is. Look for the year in which the ordinary pack no longer lasts through the day, and how often you must charge for that to matter.",
      standard="Choose a pack, its full charges a year and its age. The working day needs 40 Wh. The decline is a straight line, which is an assumption.",
      expert="Pack × cycles a year × age, linear fade."),
    [("pack", "Pack", [("ordinary", "ordinary"), ("long-life, $20 more", "long")], 0),
     ("charges", "Full charges a year", [("50, mostly at a socket", 50), ("100", 100), ("150", 150), ("220, every working day", 220), ("250", 250)], 3),
     ("years", "Age", [("new", 0), ("1 year", 1), ("2 years", 2), ("3 years", 3), ("4 years", 4)], 3)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Used in the working day, and time gone by",
    good="Left over, or enough for the day",
    warn="Gone, though the day needs it",
    off="Gone for good, or a warranty that is over",
    ledger={"Used in the working day": "on", "Left over in the evening": "good", "Gone for good": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
