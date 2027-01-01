"""Five years of cover as five vouchers, each good for one year and one mishap.

The ledger counts the vouchers. The repairs that the owner pays are counted beside
it, because they can go up while vouchers are still hanging there.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CAR_DOOR_YEAR, COFFEE_YEAR, STAIRS_YEAR, YEARS, YEARS_ON_SALE
from .leveling import L

ACT_PHASE = "mishap"
ACT_TITLE = "One laptop, five years, three mishaps"
INTRO = L(
    novice="A warranty pays when something was built badly. It doesn't pay for coffee on the keyboard. For that there is a separate cover, bought together with the laptop. Think of it as a voucher "
           "for each year. Watch what happens when two bad things fall into the same year.",
    standard="Dell's Accidental Damage Service pays for drops, spills and surges, once in each twelve months. The twin draws that as one voucher a year. A voucher can't be used early and can't be "
             "saved up.",
    expert="ADH cover: one qualified incident per device per 12 months, no carry-over.")

USED, TODAY, LATER, LAPSED = "used", "today", "later", "lapsed"
MISHAPS = ("coffee", "stairs", "car-door")
#: What Dell never pays for; these can't touch a voucher.
NEVER = ("theft", "loss", "scratches", "intent", "fire", "flood")


def covered(kind: str) -> bool:
    return kind in MISHAPS


def vouchers(years: int, mishaps: tuple[int, ...], now: int) -> list[str]:
    """The state of each year's voucher in year ``now``, after mishaps in the given years. ``now`` = years + 1: all is over."""
    return [USED if y in mishaps else LAPSED if y < now else TODAY if y == now else LATER for y in range(1, years + 1)]


def paid_by_owner(years: int, mishaps: tuple[int, ...]) -> int:
    """Repairs with no voucher behind them: the second in a year, and any after the cover has ended."""
    return len(mishaps) - len({y for y in mishaps if y <= years})


def book(state: list[str]):
    return ledger("The vouchers of one laptop", "vouchers",
                  [("Good now or later", state.count(TODAY) + state.count(LATER)), ("Used for a repair", state.count(USED)), ("Lapsed unused", state.count(LAPSED))],
                  "Vouchers bought, one a year", "arithmetic")


_TONE = {USED: "good", TODAY: "on", LATER: "second", LAPSED: "off"}
_WORD = {USED: "used", TODAY: "valid", LATER: "not yet", LAPSED: "lapsed"}


def _step(label: str, when: str, mishaps: tuple[int, ...], now: int, prose: dict[str, str], *, event: str = "", covered_now: int = 0, newly_lapsed: tuple[int, ...] = (), hold: int = 3) -> dict:
    state = vouchers(YEARS, mishaps, now)
    paid = paid_by_owner(YEARS, mishaps)
    lapsed = state.count(LAPSED)
    looks = [look(f"year-{i + 1}", _WORD[s], tone=_TONE[s]) for i, s in enumerate(state)]
    lit = ["laptop", *[f"year-{i + 1}" for i in range(YEARS)]]
    lines = []
    if event:
        lit.append(event)
        looks.append(look(event, tone="warn"))
        lines.append(line(event, "laptop", tone="warn", weight=0.5))
        if covered_now:
            lit.append("workshop")
            looks.append(look("workshop", "Dell pays", tone="good"))
            lines += [line("laptop", "workshop", tone="good", weight=0.5), line(f"year-{covered_now}", "workshop", tone="good", weight=0.2)]
        else:
            lit.append("till")
            looks.append(look("till", "a bill", tone="warn"))
            lines.append(line("laptop", "till", tone="warn", weight=0.5))
    looks.append(look("laptop", "damaged" if event else "fine", tone="warn" if event else "on"))
    if lapsed:
        lit.append("basket")
        looks.append(look("basket", f"{lapsed} of {YEARS}", tone="off", fill=lapsed / YEARS))
        lines += [line(f"year-{y}", "basket", tone="off", weight=0.2) for y in newly_lapsed]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(state),
                readouts=[readout("repairs the owner has paid", str(paid)), readout("repairs Dell has paid", str(len(mishaps) - paid))])


def simulate() -> list[IdeaState]:
    first, second, third = (COFFEE_YEAR,), (COFFEE_YEAR, STAIRS_YEAR), (COFFEE_YEAR, STAIRS_YEAR, CAR_DOOR_YEAR)
    return number([
        step(L, SETUP, "What a warranty leaves out", dict(
            novice="Every laptop comes with a warranty. If the screen fails by itself, the maker repairs it. If coffee runs into the keyboard, or the laptop falls down the stairs, or a car door closes "
                   "on it, the maker did nothing wrong, and the owner pays.",
            standard="The warranty covers faults in the machine. Coffee, stairs and car doors are the owner's business, unless a cover for accidents was bought with the laptop.",
            expert="Limited warranty excludes ADH. Cover is sold separately."),
             when="in the shop", lit=["laptop", "coffee", "stairs", "car-door"], looks=[look("laptop", "new")]),
        step(L, SETUP, "What no cover pays for", dict(
            novice="The contract for the cover has a list of things it never pays for. A stolen or lost laptop is on it, and so are scratches that only look bad, damage done on purpose, fire and flood.",
            standard="The contract leaves out theft, loss, intent, damage to the looks only, fire from outside and flood.",
            expert="Exclusions: theft, loss, intent, cosmetic, external fire, acts of God."),
             when="the small print", lit=["contract", "never"], looks=[look("never", "never paid", tone="off"), look("contract", "5 years")]),
        _step("The cover is bought for five years", "year 1, January", (), 1, dict(
            novice="The owner buys five years. Picture it as five vouchers, one hanging on each year. The yellow one is valid now. The four blue ones are paid for as well, but each has to wait for its year.",
            standard="Five years of cover are five vouchers. The yellow one is valid this year. The blue ones become valid one after the other.",
            expert="5-year term: five 12-month periods, one incident each.")),
        _step("Coffee on the keyboard", "year 1, March", first, 1, dict(
            novice="In March a cup of coffee tips over. The owner calls Dell, and Dell repairs the laptop. The first voucher is used, drawn green, and the owner pays nothing.",
            standard="The first mishap uses this year's voucher, in green. Dell pays for the repair.", expert="Incident 1, period 1: covered."), event="coffee", covered_now=1),
        _step("Down the stairs in the same year", "year 1, October", second, 1, dict(
            novice="In October the same laptop falls down the stairs. The owner looks at the calendar. Four vouchers are hanging there, all paid for. None of them is valid today, because this year's was "
                   "used up by the coffee. So the owner pays for this repair.",
            standard="The second mishap falls into the same twelve months. Four paid vouchers are left, and none of them is valid yet. The repair costs extra, and Dell sets the price.",
            expert="Incident 2, period 1: billable, with four periods prepaid."), event="stairs", hold=5),
        _step("Two careful years", "year 4, January", second, 4, dict(
            novice="In the second and third year nothing happens at all. Each time a year ends, its voucher drops into the basket below. It can't be kept for a worse year, and nobody gives money back "
                   "for it.",
            standard="Years two and three pass without a scratch, and both vouchers lapse at the end of their year. They don't add up for later.",
            expert="Periods 2 and 3 lapse unused. No accumulation."), newly_lapsed=(2, 3)),
        _step("The car door", "year 4, June", third, 4, dict(
            novice="In the fourth year a car door closes on the laptop. This year's voucher is still there, so Dell repairs it. One mishap in a year is what the cover was made for.",
            standard="One mishap in year four, and that year's voucher pays. The two that lapsed made no difference to it.", expert="Incident 3, period 4: covered."), event="car-door", covered_now=4),
        _step("Five years are over", "the end of year 5", third, 6, dict(
            novice="The fifth year is quiet, and its voucher drops into the basket too. In the end two vouchers were used, three were not, and the owner has still paid for one repair. Had the three mishaps "
                   "come in three different years, all of them would have been free.",
            standard="Two used, three lapsed, one repair paid by the owner. The same three mishaps in three different years would have cost nothing.",
            expert="Total: 2 covered, 3 periods lapsed, 1 billable."), newly_lapsed=(5,), hold=4),
    ])


def fall(count: int, per_year: int) -> tuple[int, ...]:
    """The years of ``count`` mishaps that come ``per_year`` at a time, from year one on."""
    return tuple(i // per_year + 1 for i in range(count))


def _answer(years: int, count: int, per_year: int):
    mishaps = fall(count, per_year)
    state = vouchers(years, mishaps, years + 1)
    paid, lapsed = paid_by_owner(years, mishaps), state.count(LAPSED)
    waste = f"{lapsed} of the {years} vouchers {'lapses' if lapsed == 1 else 'lapse'}" if lapsed else "no voucher lapses"
    repairs = f"{paid} repair{'' if paid == 1 else 's'}"
    if not count:
        said, tone = f"Nothing happens in {years} years, and all {years} vouchers lapse.", "second"
    elif paid:
        said, tone = f"The owner pays for {repairs} of {count}, and {waste}.", "warn"
    else:
        said, tone = f"Dell pays for {'the only repair' if count == 1 else f'all {count} repairs'}, and {waste}.", "good"
    return book(state), said, tone


WHAT_IF = what_if(
    "Spread the bad luck",
    L(novice="Choose how many years are bought, how many mishaps happen, and how close together they come. Keep the number of mishaps and change only the spacing. The spacing decides who pays.",
      standard="Choose the years, the number of mishaps and how close together they come. With the same number of mishaps, the spacing alone decides who pays.",
      expert="Term, incident count, clustering. Clustering drives billable incidents."),
    [("years", "Years bought", [(str(y), y) for y in YEARS_ON_SALE], 2),
     ("count", "Mishaps, from the first year on", [(str(n), n) for n in range(0, 7)], 3),
     ("pace", "How close together", [("one a year", 1), ("two a year", 2), ("all in one year", 6)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Valid today, or a laptop that works",
    second="Still good, for a year to come",
    good="Used, and Dell has paid",
    warn="A mishap, or a bill for the owner",
    off="Lapsed, or never covered",
    ledger={"Good now or later": "second", "Used for a repair": "good", "Lapsed unused": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
