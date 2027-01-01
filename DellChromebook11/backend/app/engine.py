"""Ten years of updates, month by month, for two Chromebooks that look alike.

The ledger splits the 120 months into gone before the purchase, used in class and
left. The last day never moves, so a later purchase only makes the first part
longer.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BOUGHT, DEALER, HALFWAY, LIFE, NEWER, OLDER, Model
from .leveling import L

ACT_PHASE = "years"
ACT_TITLE = "Buy at different times, and see what is left"
INTRO = L(
    novice="A Chromebook is a simple laptop that runs Google's software. Many schools use them. Google sends it new software for ten years and then stops. Those ten years do not begin on the day you buy it. They "
           "began when the model was new, and they run while it lies in a shop. Watch what that means for a school.",
    standard="Google fixes the last day of updates for every Chromebook model, ten years after its release. For the Chromebook 11 C1126M that is June 2036, whenever you buy it. Every month in a store room is a "
             "month less in class.",
    expert="AUE is per platform, not per purchase. C1126M: Jun 2036; CC11260: Jun 2035. Stock ages on the shelf.")

_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")


def month_name(when: tuple[int, int]) -> str:
    return f"{_MONTHS[when[1] - 1]} {when[0]}"


def between(a: tuple[int, int], b: tuple[int, int]) -> int:
    """Whole months from ``a`` to ``b``."""
    return (b[0] - a[0]) * 12 + b[1] - a[1]


def months(model: Model, bought: tuple[int, int], now: tuple[int, int]) -> tuple[int, int, int]:
    """Gone before the purchase, used since, and left, of the model's 120 months."""
    left_when_bought = max(0, min(LIFE, between(bought, model.last)))
    used = min(left_when_bought, max(0, between(bought, now)))
    return LIFE - left_when_bought, used, left_when_bought - used


def per_month(model: Model, bought: tuple[int, int]) -> float:
    """The price shared over every month that is left on the day of the purchase."""
    return model.price / (LIFE - months(model, bought, bought)[0])


def book(gone: int, used: int, left: int):
    return ledger("Google's ten years", "months", [("Gone before it was bought", gone), ("Used in class", used), ("Still to come", left)], "From release to last day", "arithmetic")


#: The calendar on the map runs from the older model's release to the newer one's last day.
_START = (OLDER.last[0] - 10, OLDER.last[1])
_SPAN = between(_START, NEWER.last)


def _strip(region: str, split: tuple[int, int, int], said: str = ""):
    gone, used, left = split
    text = said or (f"{gone} gone, {used} used, {left} left" if used else f"{gone} gone, {left} left")
    return look(region, text, tone="good" if left else "warn", cells=[("off", gone), ("on", used), ("good", left)])


def _calendar(now: tuple[int, int]):
    return look("calendar", month_name(now), tone="second", fill=between(_START, now) / _SPAN)


def _step(label: str, now: tuple[int, int], model: Model, bought: tuple[int, int], prose: dict[str, str], *, looks, lines, lit=(), when: str = "", hold: int = 3) -> dict:
    split = months(model, bought, now)
    strip = "newer-years" if model is NEWER else "older-years"
    laptop = "newer" if model is NEWER else "older"
    all_looks = [_calendar(now), _strip(strip, split), *looks]
    return step(L, ACT_PHASE, label, prose, when=when or month_name(now), lit=["calendar", strip, laptop, *lit], looks=all_looks, lines=lines, hold=hold, book=book(*split),
                readouts=[readout("price for each month left when bought", f"${per_month(model, bought):.2f}"), readout("last day", month_name(model.last))])


_TO_NEW = line("google", "newer", tone="second", weight=0.3)
_TO_OLD = line("google", "older", tone="second", weight=0.3)


def simulate() -> list[IdeaState]:
    whole = [look("older-years", "ends June 2035", tone="good", cells=[("good", LIFE)]), look("newer-years", "ends June 2036", tone="good", cells=[("good", LIFE)])]
    return number([
        step(L, SETUP, "A laptop that lives on updates", dict(
            novice="These two are Chromebooks: small, cheap laptops that run Google's software. Every few weeks Google sends them a new version, which closes holes that thieves could use. Without that a laptop "
                   "still starts, but no school should give it to a child.",
            standard="Two school laptops that run ChromeOS. Every few weeks Google sends both a new version with repairs. The updates are what keeps such a laptop fit for a school.", expert="ChromeOS devices: security posture depends on AUE."),
             when="every few weeks", lit=["google", "older", "newer"], looks=[look("google", "new version", tone="second"), look("older", f"${OLDER.price}", tone="on"), look("newer", f"${NEWER.price}", tone="on")],
             lines=[_TO_OLD, _TO_NEW]),
        step(L, SETUP, "Ten years for each, fixed at both ends", dict(
            novice="Google sends updates for ten years. Each strip below is one model's ten years, with a cell for every month. They look alike, but the upper one began a year earlier and so ends a year earlier. "
                   "Neither end can be moved.",
            standard="Every model gets ten years from its release: 120 cells of a month each. The CC11260 ends in June 2035 and the C1126M in June 2036. Both dates are on Google's list, and buying does not change them.",
            expert="120 months from platform release. AUE Jun 2035 and Jun 2036."),
             when="on Google's list", lit=["google", "older-years", "newer-years"], looks=[look("google", "2 last days", tone="second"), *whole]),
        _step("A school buys the newer one", BOUGHT, NEWER, BOUGHT, dict(
            novice="It is January 2027. A school buys the C1126M for $490. Seven of its months are gone already, the dark ones on the left. It has 113 months of updates to come, which makes $4.34 for each month.",
            standard="In January 2027 a school buys the C1126M for $490. Seven months have passed since its release, and 113 are left. That is $4.34 for each of them.", expert="Jan 2027, C1126M, $490: 113 months, $4.34 each."),
              looks=[look("newer", "$4.34 a month", tone="on"), look("google", "until 2036", tone="second")], lines=[_TO_NEW], lit=["google"]),
        _step("The school next door buys the older one", BOUGHT, OLDER, BOUGHT, dict(
            novice="The school next door buys the CC11260 in the same week. It looks nearly the same, stands in the same shop and even costs ten dollars more. But it has 19 months behind it, and 101 to come. Nobody "
                   "in the shop has to point that out.",
            standard="In the same week another school buys the CC11260, for $500. It looks much the same. Nineteen of its months are gone, and 101 are left, at $4.95 each. Dell's shop page does not name the last day.",
            expert="Same week, CC11260, $500: 101 months, $4.95 each. AUE not shown on the product page."),
              looks=[_strip("newer-years", months(NEWER, BOUGHT, BOUGHT)), look("older", "$4.95 a month", tone="on"), look("newer", "$4.34 a month", tone="on"), look("google", "until 2035", tone="second")], lines=[_TO_OLD], lit=["google", "newer", "newer-years"], when="the same week", hold=4),
        _step("New in the box, three years on", DEALER, NEWER, DEALER, dict(
            novice="January 2030. A dealer still has some C1126M, never opened and with the film on the screen. They count as new, and they cost $490 as before. But the ten years ran on in the dark of the store "
                   "room. Forty-three months are gone, more than a third, and nobody has used one of them.",
            standard="In January 2030 a dealer sells the last C1126M, new and unopened, for the old price. The clock ran on in the box: 43 of the 120 months are gone, and 77 are left. Each now costs $6.36.",
            expert="Jan 2030, new old stock at $490: 77 months, $6.36 each. 36% of AUE burnt on the shelf."),
              looks=[look("dealer", "still sealed", tone="warn"), look("newer", "$6.36 a month", tone="warn"), look("google", "until 2036", tone="second")], lines=[line("dealer", "newer", tone="on", weight=0.4)], lit=["dealer"], hold=5),
        _step("Five years in class", HALFWAY, NEWER, BOUGHT, dict(
            novice="January 2032, in the first school. Five classes have used their Chromebooks, and four years and five months of updates are still to come. Whether the laptops last that long is another matter: "
                   "a battery wears out and children drop things. Google promises the software and not the hinge.",
            standard="In January 2032 the first school has used 60 months and has 53 to come. The date is the most it can get. Batteries wear out and screens break, and Google's list promises nothing about those.",
            expert="60 months used, 53 left. AUE is a ceiling, not a service life."),
              looks=[look("newer", "worn, works", tone="on"), look("google", "still sends", tone="second"), _strip("older-years", months(OLDER, BOUGHT, HALFWAY)), look("older", "worn, works", tone="on")],
              lines=[_TO_NEW, _TO_OLD], lit=["google", "older", "older-years"]),
        _step("The last day", NEWER.last, NEWER, BOUGHT, dict(
            novice="June 2036. The laptops still start in the morning, but no new version will come. The school's rules for them may stop working, and Google no longer helps. Next door this day came a year ago. A "
                   "family that keeps a laptop for three years would never have noticed the difference.",
            standard="In June 2036 the updates end. The laptop still starts, but the school's settings may stop working as intended, and Google gives no help. Next door it was over a year earlier. The extra year was "
                     "worth something only to those who used it.",
            expert="AUE reached. Policies unsupported. The 12-month difference pays only if you run to the end."),
              looks=[look("newer", "no more updates", tone="warn"), look("google", "stops", tone="off"), _strip("older-years", months(OLDER, BOUGHT, NEWER.last)), look("older", "ended last year", tone="off")], lines=[],
              lit=["google", "older-years"], hold=4),
    ])


def _answer(model: Model, bought: int, years: int):
    start = (bought, 1)
    gone, used, left = months(model, start, (bought + years, 1))
    each = model.price / used
    if used < years * 12:
        short = years * 12 - used
        return book(gone, used, left), f"Too late for that: the updates end {short} {'month' if short == 1 else 'months'} before you are done, in {month_name(model.last)}.", "warn"
    said = f"You use {used} months, at ${each:.2f} each, and {left} are left for whoever gets it next."
    return book(gone, used, left), said, "good"


WHAT_IF = what_if(
    "Which one, when, and for how long",
    L(novice="Choose a model, the January in which you buy it and how many years you mean to keep it. The prices are today's, whenever you buy. See when the two models are equally good for you, and when the "
             "updates end too early.",
      standard="Choose the model, the January you buy it and the years you keep it, at the prices of December 2026. For a short time either model does. For a long one the date decides.",
      expert="Model, purchase date and holding period against AUE, at Dec 2026 prices."),
    [("model", "Model", [("C1126M, until June 2036", NEWER), ("CC11260, until June 2035", OLDER)], 0),
     ("bought", "Bought in January", [(str(y), y) for y in (2027, 2028, 2029, 2030, 2031)], 0),
     ("years", "You keep it for", [(f"{n} years", n) for n in (3, 4, 5, 6, 7, 8, 9)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="In class, or for sale",
    second="Google, and today's date",
    good="Months of updates still to come",
    warn="Bought late, or out of updates",
    off="Gone before it was bought, or over",
    ledger={"Gone before it was bought": "off", "Used in class": "on", "Still to come": "good"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
