"""Four years of a laptop's battery, and one replacement that ends the cover.

The ledger splits 48 months into the covered ones, the ones that were paid for and
are over, and the ones nobody paid for. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import AFTER_CARE, BATTERY_PRICE, EARLY, LAST_DAY_TO_BUY, LATE, MOST_YEARS, SERVICE_PRICE, SPAN, WARRANTY, YEAR
from .leveling import L

ACT_PHASE = "one-ticket"
ACT_TITLE = "Pay for four years, and see when the cover ends"
INTRO = L(
    novice="A laptop's battery wears out, as a pair of shoes does, and Dell's warranty for it usually lasts one year. For the years after that Dell sells a cover of its own. It pays for a worn battery, which a warranty "
           "rarely does. Watch the squares, one for each month, and find out on which day this cover is over.",
    standard="The Extended Battery Service covers a laptop's battery for up to three more years after its one-year warranty, ordinary wear included. It replaces one battery. With that replacement it ends, however "
             "many paid months are left.",
    expert="EBS: years 2 to 4, wear included, one replacement, then the contract is complete. An early claim forfeits the rest.")


def can_buy(month: int) -> bool:
    """Whether the service is still sold for a laptop of this age."""
    return month <= LAST_DAY_TO_BUY


def replaced(years: int, worn: int | None) -> bool:
    """Whether Dell replaces a battery found worn in month ``worn`` when ``years`` of service were bought."""
    return worn is not None and WARRANTY < worn <= WARRANTY + years * YEAR


def months(years: int, worn: int | None) -> tuple[int, int, int]:
    """Covered, paid for and over, and not paid for, out of 48."""
    paid = WARRANTY + years * YEAR
    if not replaced(years, worn):
        return paid, 0, SPAN - paid
    covered = min(SPAN, worn + AFTER_CARE)
    over = max(0, paid - covered)
    return covered, over, SPAN - covered - over


def age_at_the_end(years: int, worn: int | None) -> int:
    return SPAN - worn if replaced(years, worn) else SPAN


def book(covered: int, over: int, unpaid: int):
    return ledger("Whose risk the battery is, month by month", "months", [("Covered", covered), ("Paid for and over", over), ("Never paid for", unpaid)], "Four years with the laptop", "arithmetic")


def cells(years: int, worn: int | None):
    """The strip of 48: warranty blue, service yellow, the new battery's 90 days green, paid and over orange, the rest dark."""
    covered, over, unpaid = months(years, worn)
    if not replaced(years, worn):
        return [("second", WARRANTY), ("on", covered - WARRANTY), ("off", unpaid)]
    return [("second", WARRANTY), ("on", worn - WARRANTY), ("good", covered - worn), ("warn", over), ("off", unpaid)]


def _step(label: str, when: str, years: int, worn: int | None, prose: dict[str, str], *, shop: str, held: float, verdict: str, care: tuple[str, str], pays: tuple[str, str], ticket: str = "", hold: int = 3, extra=()) -> dict:
    covered, over, unpaid = months(years, worn)
    used = replaced(years, worn)
    looks = [
        look("strip", f"{covered} covered" + (f", {over} paid for and over" if over else f", {unpaid} not paid for" if unpaid else ""), tone="warn" if over else "on" if years else "second", cells=cells(years, worn)),
        look("shop", shop, tone="on" if shop.startswith("sold") else "off"),
        look("battery", "worn" if used else "in use" if held > 0.8 else "tired", tone="on" if held > 0.8 else "warn", fill=held),
        look("check", verdict, tone="warn" if used else "on"),
        look("ticket", ticket or ("torn off" if used else "none"), tone="warn" if used else "on" if ticket == "1 left" else "off"),
        look("new-battery", "arrives" if used else "none", tone="good" if used else "off"),
        look("care", care[0], tone=care[1]),
        look("payer", pays[0], tone=pays[1]),
    ]
    lines = [line("battery", "check", tone="warn" if used else "on")]
    if used:
        lines += [line("check", "ticket", tone="warn"), line("ticket", "new-battery", tone="good")]
    lit = ["strip", "battery", "check", *(["ticket"] if years else []), *(["new-battery", "care"] if used else []), "payer"]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(covered, over, unpaid),
                readouts=[readout("the cover ended in", f"month {covered}"), readout("age of the battery after four years", f"{age_at_the_end(years, worn)} months"), *extra])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A part that is sure to wear out", dict(
            novice="A laptop has been bought. Its battery holds a little less after every charge, and one day it is too little for a morning's work. That isn't a fault. It happens to every battery. Dell's warranty "
                   "looks after the battery for the first year, drawn in blue.",
            standard="The battery loses a little with every charge, and it is the one part of a laptop that is certain to wear. Most have a warranty of one year, the blue row, even where the laptop's own runs longer.",
            expert="Consumable part, 12-month battery warranty as standard."),
             when="the day of purchase", lit=["battery", "strip"],
             looks=[look("battery", "new", tone="good", fill=1.0), look("strip", "12 months of warranty", tone="second", cells=[("second", WARRANTY)])]),
        step(L, SETUP, "Who says that it is worn", dict(
            novice="You may feel that the battery is weak. That doesn't count. The laptop keeps measuring it, and Dell can run a test. Only when one of them says that it is poor will Dell call it worn.",
            standard="Dell decides, by a test or by a sign from the laptop's own firmware or from the data it sends. The terms name no percentage, and the owner's impression isn't enough.",
            expert="Trigger: diagnostic test and/or BIOS or telemetry health indicator. No published threshold."),
             when="every day", lit=["battery", "check"],
             looks=[look("battery", "in use", tone="on", fill=0.9), look("check", "fine", tone="good")], lines=[line("battery", "check")]),
        _step("Nobody buys the service", "four years, first story", 0, None, dict(
            novice="First, how it goes without the cover. The blue year ends. The other 36 months are dark, because nobody has paid for them. If the battery gets weak in that time, you buy a new one yourself.",
            standard="Without the service 12 months are covered and 36 aren't. A worn battery after the first year is the owner's to replace.",
            expert="No EBS: 12 of 48 covered; wear is self-insured from month 13."),
              shop="not used", held=0.52, verdict="no say", care=("none", "off"), pays=("you", "warn")),
        _step("Three years are bought", "month 11", MOST_YEARS, None, dict(
            novice="Now the owner buys the cover, in the first year, while it is still sold. All 48 squares have a colour. There is something else to notice: beside the squares there is one ticket, and only one. It is good "
                   "for one battery.",
            standard="Bought before the first year is over, three years of service cover all 48 months. For all of them together there is one replacement, drawn as a ticket.",
            expert="3-year EBS inside the 12-month purchase window: 48 of 48, one claim."),
              shop="sold until month 12", ticket="1 left", held=0.9, verdict="fine", care=("none", "off"), pays=("Dell, once", "good")),
        _step("Worn in month 18, and replaced", "month 18", MOST_YEARS, EARLY, dict(
            novice="This battery had a hard life, and in month 18 the laptop calls it poor. Dell sends a new one. The ticket is gone. The new battery is looked after for 90 days, in green, and then the cover is over. The 27 "
                   "orange squares were paid for, and nothing in them is covered any more.",
            standard="In month 18 the battery is found worn and Dell replaces it. That completes the service. After 90 days of care for the new battery nothing is covered from month 21 on, and 27 paid months are left over.",
            expert="Claim at month 18: contract complete, 90-day tail, 27 of 36 paid months forfeited."),
              shop="closed", held=0.4, verdict="poor", care=("until month 21", "good"), pays=("you", "warn"), hold=5),
        _step("The same, but in month 40", "month 40", MOST_YEARS, LATE, dict(
            novice="Suppose the battery lasts longer, and the same thing happens in month 40. The owner gets the same new battery. This time only 5 squares turn orange, and hardly anyone would notice.",
            standard="Found worn in month 40, the battery is replaced on the same terms and only 5 paid months are lost. The replacement is worth the same. The later one also leaves a fresher battery at the end: 8 months old and "
                     "not 30.",
            expert="Claim at month 40: same part, 5 months forfeited, battery 8 months old at the end."),
              shop="closed", held=0.4, verdict="poor", care=("until month 43", "good"), pays=("you", "warn")),
        _step("It is never found worn", "month 48", MOST_YEARS, None, dict(
            novice="And if the battery stays good enough for four years? Then the ticket is never used. The owner has a tired battery and has paid for certainty. One dealer lists the cover at 179 dollars, and a battery alone at "
                   "about 112. For that price a worn battery could have been bought outright.",
            standard="With no poor reading there is no replacement, however tired the battery feels. The time runs out with the ticket unused. One dealer lists three years of the service at $179.00 and a 51 Wh battery alone at "
                     "$112.49, so what is bought beyond the battery is the certainty and the sending.",
            expert="No claim: full premium, no benefit. Dealer list $179.00 against $112.49 for a loose 51 Wh pack."),
              shop="closed", ticket="never used", held=0.52, verdict="still fine", care=("none", "off"), pays=("you, from now", "warn"), hold=4,
              extra=[readout("the service, a dealer's list price", f"${SERVICE_PRICE:.2f}"), readout("a battery alone, same dealer", f"${BATTERY_PRICE:.2f}")]),
    ])


def _answer(years: int, worn: int | None):
    covered, over, unpaid = months(years, worn)
    bought = {0: "Without the service", 1: "With one year of service", 2: "With two years of service", 3: "With three years of service"}[years]
    if worn is None:
        said = f"{bought} and a battery that is never found worn, " + ("nothing is spent and nothing is missed." if not years else "the ticket is never used.")
        tone = "on"
    elif not replaced(years, worn):
        said, tone = f"{bought}, the cover is over before month {worn}, and you buy the battery yourself.", "warn"
    elif over:
        said, tone = f"Dell replaces the battery in month {worn}, and {over} paid months are over with it.", "warn" if over > YEAR else "good"
    else:
        said, tone = f"Dell replaces the battery in month {worn}, and no paid month is lost.", "good"
    return book(covered, over, unpaid), said, tone


WHAT_IF = what_if(
    "Choose the cover and the month",
    L(novice="Choose how many years you buy, and the month in which the laptop calls its battery poor. Look for the month that costs the most paid squares, and for the one where no cover helps any more.",
      standard="Choose the years of service and the month in which the battery is found worn. The best case is a battery that fails just before the time you paid for is up.",
      expert="Term against claim month. Value peaks when the claim lands in the last quarter of the term."),
    [("years", "Service bought", [("none", 0), ("1 year", 1), ("2 years", 2), ("3 years", 3)], 3),
     ("worn", "Found worn in", [("never", None), *[(f"month {m}", m) for m in (14, 18, 22, 26, 30, 36, 40, 46)]], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Covered by the service, or still in use",
    second="Covered by the warranty",
    good="The new battery and its 90 days",
    warn="Paid for and over, or yours to pay",
    off="Never paid for, or not there",
    ledger={"Covered": "second", "Paid for and over": "warn", "Never paid for": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
