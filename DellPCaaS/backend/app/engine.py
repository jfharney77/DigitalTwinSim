"""A hundred laptops, six years each: how many of those months somebody works on them.

The ledger counts months: with you, with the next owner, or unused in a cupboard,
a drawer or on the scrap heap. It adds to 7,200 on every step.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CONTRACT, FORGOTTEN, FORGOTTEN_MONTHS, KEPT_WHEN_BOUGHT, LAPTOPS, LEAVE_AT, LEAVERS, LIFE, RENT, USED_AGAIN
from .leveling import L

ACT_PHASE = "second-desk"
ACT_TITLE = "Who works on it, month by month"
INTRO = L(
    novice="A company needs a hundred laptops. It can buy them, or rent them for three years and send them back. Sending back a machine that still works sounds like a waste. Count the "
           "months in which somebody really works on it, and see which way wastes less.",
    standard="A bought laptop is kept until nobody wants it. A rented one goes back after three years, while somebody still does. Count the months of work in a hundred laptops, and the rent for "
             "those that nobody sends back.",
    expert="Use months over a six-year asset life: owned to 54 months against a 36-month PCaaS term with 96% reuse.")

ALL_MONTHS = LAPTOPS * LIFE
#: One square of a calendar stands for this many months of work.
SQUARE = 100

#: A fleet is groups of (laptops, months of work with you, months forgotten afterwards).
Fleet = list[tuple[int, int, int]]


def months(fleet: Fleet, used_again: int) -> tuple[int, int, int]:
    """Months with you, with the next owner and unused. ``used_again`` is a percentage; 0 for a laptop that stays in the cupboard."""
    you = sum(n * worked for n, worked, _ in fleet)
    left = sum(n * (LIFE - worked - lost) for n, worked, lost in fleet)
    following = round(left * used_again / 100)
    total = LIFE * sum(n for n, _, _ in fleet)
    return you, following, total - you - following


def rent(fleet: Fleet) -> int:
    """Dollars. The rent runs until a laptop has arrived, so forgotten months cost the same as worked ones."""
    return sum(n * (worked + lost) for n, worked, lost in fleet) * RENT


def forgotten(fleet: Fleet) -> int:
    return sum(n * lost for n, _, lost in fleet)


BOUGHT: Fleet = [(LAPTOPS, KEPT_WHEN_BOUGHT, 0)]
RENTED: Fleet = [(LAPTOPS, CONTRACT, 0)]
BOUGHT_LEAVERS: Fleet = [(LAPTOPS - LEAVERS, KEPT_WHEN_BOUGHT, 0), (LEAVERS, LEAVE_AT, 0)]
RENTED_LEAVERS: Fleet = [(LAPTOPS - LEAVERS, CONTRACT, 0), (LEAVERS, LEAVE_AT, 0)]
RENTED_FORGOTTEN: Fleet = [(LAPTOPS - FORGOTTEN, CONTRACT, 0), (FORGOTTEN, CONTRACT, FORGOTTEN_MONTHS)]


def book(you: int, following: int, unused: int, drawer: int = 0):
    return ledger("The months a hundred laptops can work", "months",
                  [("With you", you), ("With the next owner", following), ("Unused, forgotten in a drawer", drawer), ("Unused, wanted by nobody", unused - drawer)],
                  "100 laptops for six years", "arithmetic")


def _calendar(id: str, fleet: Fleet, used_again: int):
    you, following, unused = months(fleet, used_again)
    a, b, w = round(you / SQUARE), round(following / SQUARE), round(forgotten(fleet) / SQUARE)
    worked = you + following
    return look(id, f"{worked:,} months of work", tone="on" if unused * 4 < ALL_MONTHS else "warn", cells=[("on", a), ("second", b), ("warn", w), ("off", LIFE - a - b - w)])


_METER = 200_000


def _meter(fleet: Fleet, tone="on"):
    return look("rent", f"${rent(fleet):,}", tone=tone, fill=rent(fleet) / _METER)


def _bought(fleet: Fleet, label: str, when: str, prose: dict[str, str], cupboard: str, other, hold: int = 3) -> dict:
    you, following, unused = months(fleet, 0)
    return step(L, ACT_PHASE, label, prose, when=when, lit=["your-desk", "cupboard", "bought"], hold=hold, book=book(you, following, unused),
                looks=[look("your-desk", "100 bought"), look("cupboard", cupboard, tone="warn"), look("workshop", "gets none", tone="off"), look("next-desk", "gets none", tone="off"),
                       look("scrap", "some day", tone="off"), look("rent", "no rent", tone="off", fill=0), _calendar("bought", fleet, 0), *other],
                lines=[line("your-desk", "cupboard", tone="warn", weight=0.7)],
                readouts=[readout("months of work", f"{you:,}"), readout("months unused", f"{unused:,}")])


def _rented(fleet: Fleet, label: str, when: str, prose: dict[str, str], desk: str, workshop: str, bought: Fleet, hold: int = 3, lost: str = "") -> dict:
    you, following, unused = months(fleet, USED_AGAIN)
    reused = LAPTOPS * USED_AGAIN // 100
    lines = [line("your-desk", "workshop", tone="on", weight=0.7), line("workshop", "next-desk", tone="second", weight=0.7 * USED_AGAIN / 100),
             line("workshop", "scrap", tone="off", weight=0.05)]
    if lost:
        lines.append(line("your-desk", "cupboard", tone="warn", weight=0.1))
    return step(L, ACT_PHASE, label, prose, when=when, lit=["your-desk", "workshop", "next-desk", "rent", "rented", *(["cupboard"] if lost else [])], hold=hold,
                book=book(you, following, unused, forgotten(fleet)),
                looks=[look("your-desk", desk), look("cupboard", lost or "empty", tone="warn" if lost else "off"), look("workshop", workshop, tone="on"),
                       look("next-desk", f"{reused} laptops", tone="second"), look("scrap", f"{LAPTOPS - reused} laptops", tone="off"), _meter(fleet, "warn" if lost else "on"),
                       _calendar("bought", bought, 0), _calendar("rented", fleet, USED_AGAIN)],
                lines=lines, readouts=[readout("months of work", f"{you + following:,}"), readout("rent paid", f"${rent(fleet):,}")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A laptop can work for six years", dict(
            novice="Say that a good laptop can be worked on for six years, if somebody wants to. For a hundred laptops that is 7,200 months of work. Each calendar below has six rows, one for "
                   "each year, and each square stands for the hundred laptops during one month.",
            standard="Six years for each laptop is assumed here, so a hundred of them hold 7,200 months of work. A calendar has a row for each year. One square is 100 months of work.",
            expert="Assumed useful life 72 months; 100 units, 7,200 use months."),
             when="the day they arrive", lit=["your-desk", "bought", "rented"],
             looks=[look("your-desk", "100 laptops"), look("bought", "7,200 months"), look("rented", "7,200 months")]),
        step(L, SETUP, "Buy them, or rent them", dict(
            novice="Whoever buys keeps the laptop as long as it will do. Whoever rents pays each month and gives it back when the contract ends, here after three years. Then a workshop wipes "
                   "it, mends it and finds it a second desk. Dell's name for renting is APEX PC as a Service.",
            standard="A bought laptop belongs to you, and so does the work of getting rid of it. With Dell APEX PC as a Service you pay by the month, and at the end you renew the contract or send "
                     "the machines back. Dell's finance arm prepares them for somebody else.",
            expert="Capex against a 12 to 60 month PCaaS term with renew or return to DFS."),
             when="the same day", lit=["cupboard", "workshop", "next-desk", "rent"],
             looks=[look("rent", f"${RENT} each, a month", tone="on", fill=0), look("workshop", "wipes, mends"), look("next-desk", "second owner", tone="second")]),
        _bought(BOUGHT, "Bought, and kept to the end", "bought, after six years", dict(
            novice="The laptops are used for four and a half years. By then they are slow, and nobody outside wants them either. They go into a cupboard, because getting rid of them "
                   "properly is work. The last eighteen months are grey: the machines could still do something, and nobody asks them to.",
            standard="Bought laptops are kept for 54 months here. By then nobody wants them, inside or outside, and they lie in a cupboard. Of the 7,200 months 1,800 are never used, in grey.",
            expert="Owned, 54-month refresh, no resale: 5,400 of 7,200 use months."), "100 laptops", [look("rented", "not tried yet", tone="off")]),
        _rented(RENTED, "Rented, and given back after three years", "rented, after six years", dict(
            novice="The rented laptops go back after three years, when they are still good. The workshop gets 96 of 100 ready again, and they move to a second desk, in blue. So the company used "
                   "them for a shorter time, and the laptops worked for longer. Hardly any grey is left in the calendar.",
            standard="After 36 months all hundred go back. Dell says that 96% of returned systems are used again, so 96 find a second desk, in blue. You had them for less time, and in all they "
                     "work 7,056 months and not 5,400. That holds if the second owner keeps them to the end.",
            expert="36-month term, 96% reuse to month 72: 3,600 + 3,456 = 7,056 use months, 98%."), "100, then back", "100 come in", BOUGHT, hold=5),
        _bought(BOUGHT_LEAVERS, "Bought, and twenty people leave", "bought, a bad second year", dict(
            novice="After two years the company has to let twenty people go. Their laptops stay behind. They are good machines with nobody in front of them, and they wait in the cupboard until "
                   "they are as old as the rest.",
            standard="Twenty people leave after 24 months, and their laptops go into the cupboard at the best age. The unused months rise to 2,400, a third of all.",
            expert="20 leavers at month 24, units idle: 4,800 used, 2,400 stranded."), "20 early, 80 late", [_calendar("rented", RENTED, USED_AGAIN)]),
        _rented(RENTED_LEAVERS, "Rented, and twenty people leave", "rented, a bad second year", dict(
            novice="The company that rents also loses twenty people. But when it signed, it agreed that it may give back a fifth of the laptops once half of the time is over. So twenty go to the "
                   "workshop early, find a second desk while they are nearly new, and the rent for them stops.",
            standard="The contract allowed twenty to go back early. Dell permits that after the middle of the term, for a share that is fixed at signing, and not in every country. The twenty "
                     f"leave in month 24, their rent stops, and the bill is {rent(RENTED) - rent(RENTED_LEAVERS):,} dollars lower.",
            expert="Flex-Down: after mid-term, percentage set in the DFS agreement, not in all countries. 20 units off rent 12 months early."),
            "80 stay, 20 go", "20 early, 80 late", BOUGHT_LEAVERS),
        _rented(RENTED_FORGOTTEN, "Ten are forgotten in drawers", "rented, and a poor list", dict(
            novice="Three years are over, and ten laptops are missing. They lie in drawers, in a branch office, at the home of somebody who left. Nobody uses them, and the rent for each goes on "
                   "until it has arrived. A year later they are found. That year cost six thousand dollars, and the laptops are a year older for whoever comes next.",
            standard=f"Ten laptops are not sent back for a year, in orange. The contract goes on from month to month until they arrive, at the same rent: 10 laptops, 12 months, "
                     f"{rent(RENTED_FORGOTTEN) - rent(RENTED):,} dollars for machines nobody touches. Renting needs a list of who has what.",
            expert="10 units unreturned for 12 months: month-to-month renewal at full rent, $6,000, and 115 fewer reuse months."),
            "90 back, 10 not", "90, later 10", BOUGHT, hold=4, lost="10 in drawers"),
    ])


def _answer(term: int, used_again: int, lost: int):
    fleet = [(n, term, m) for n, m in ((LAPTOPS - lost, 0), (lost, FORGOTTEN_MONTHS)) if n]
    you, following, unused = months(fleet, used_again)
    bought = months(BOUGHT, 0)[2]
    cost = f"The rent comes to {rent(fleet):,} dollars."
    if unused < bought:
        said, tone = f"{unused:,} months go unused, fewer than the {bought:,} of laptops that are bought and kept.", "good"
    elif unused == bought:
        said, tone = f"{unused:,} months go unused, exactly as many as with laptops that are bought and kept.", "second"
    else:
        said, tone = f"{unused:,} months go unused, more than the {bought:,} of laptops that are bought and kept.", "warn"
    return book(you, following, unused, forgotten(fleet)), f"{said} {cost}", tone


WHAT_IF = what_if(
    "When does giving back pay?",
    L(novice="Choose how long the contract runs, how many laptops find a second desk, and how many are forgotten. If only half of them find a second owner, three years of renting is no "
             "better than buying.",
      standard="Choose the term, the share that is used again and the number forgotten for a year. With a three-year contract half of the laptops must find a second desk to draw level with "
               "buying.",
      expert="Term, reuse rate and unreturned units. Break-even against a 54-month refresh is 50% reuse at 36 months."),
    [("term", "The contract runs for", [(f"{n} months", n) for n in (12, 24, 36, 48, 60)], 2),
     ("again", "Laptops used again", [("None", 0), ("Half of them", 50), (f"{USED_AGAIN}%, Dell's figure", USED_AGAIN)], 2),
     ("lost", "Forgotten for a year", [("None", 0), ("10", 10), ("50", 50)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Your laptops, and the rent for them",
    second="With the next owner",
    warn="In a cupboard or drawer, or much wasted",
    off="Unused, or not part of this way",
    ledger={"With you": "on", "With the next owner": "second", "Unused, forgotten in a drawer": "warn", "Unused, wanted by nobody": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
