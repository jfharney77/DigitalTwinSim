"""36 months of repairs in a laptop that is sold after 12, and the name on the card.

The ledger splits the contract into months that have gone by, months that the
person with the laptop can use, and months that are there and open to nobody.
A transfer never adds a month. It moves them from the third row to the second.
"""

from __future__ import annotations

from math import ceil

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import OTHER_COUNTRY_DAYS, SAME_COUNTRY_DAYS, SOLD_AFTER, TERM, months
from .leveling import L

ACT_PHASE = "name"
ACT_TITLE = "Sell the laptop, and see who can use the repairs in it"
INTRO = L(
    novice="Somebody buys a laptop and pays for three years of repairs with it. After one year they sell it. Two years of repairs are still in it, already paid for. But Dell keeps "
           "a card for that laptop, and the card still names the first owner. Watch what one form does to those two years.",
    standard="A repair contract belongs to the laptop, and Dell's record of it carries a name. Sell the laptop, and 24 paid months stay behind the old name until somebody sends "
             "Dell a form.",
    expert="Entitlement follows the service tag; the owner of record doesn't change until an ownership transfer is processed.")


def split(gone: float, works: bool) -> tuple[float, float, float]:
    """Months gone by, usable and idle, when ``gone`` have passed and the card fits the person or doesn't."""
    gone = round(min(gone, TERM), 1)
    left = round(TERM - gone, 1)
    return (gone, left, 0.0) if works else (gone, 0.0, left)


def after_transfer(sold: float, waited: float, business_days: int | None) -> tuple[float, float, float]:
    """Sold after ``sold`` months, form sent ``waited`` months later. ``None`` days: no form can be sent."""
    if business_days is None:
        return split(sold + waited, False)
    return split(sold + waited + months(business_days), True)


def book(parts: tuple[float, float, float]):
    gone, usable, idle = parts
    return ledger("The 36 months of repairs", "months",
                  [("Gone by", gone), ("Open to the person who has the laptop", usable), ("Paid for, and open to nobody", idle)], "What was bought with the laptop", "arithmetic")


def _step(label: str, when: str, gone: float, works: bool, prose: dict[str, str], *, holder: str, name: str, country: str, service: str, form: int, lines, lit, hold: int = 3) -> dict:
    """``form`` is how many of the form's four lines are filled in."""
    parts = split(gone, works)
    _, usable, idle = parts
    begun = ceil(parts[0])
    first, second = "second", "on"
    looks = [
        look("holder", holder, tone=first if holder == "first owner" else second),
        look("tag", "7 characters", tone="on"),
        look("card-number", "same tag", tone="on"),
        look("card-name", name, tone=first if name == "first owner" else second),
        look("card-country", country, tone="warn" if country == "the old one" else "good"),
        look("first-owner", tone="second"),
        look("second-owner", tone="on" if holder == "second owner" else "off"),
        look("repair-service", service, tone="good" if works else "warn"),
        look("month-strip", f"{usable:g} usable" if works else f"{idle:g} idle", tone="good" if works else "warn",
             cells=[("off", begun), ("good" if works else "warn", TERM - begun)]),
        *[look(f"form-{part}", tone="good" if i < form else "off") for i, part in enumerate(("tag", "name", "address", "buyer"))],
    ]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["holder", "card-name", "month-strip", *lit], looks=looks, lines=lines, hold=hold, book=book(parts),
                readouts=[readout("name on Dell's card", name), readout("months open to the owner", f"{usable:g}")])


SOLD = SOLD_AFTER
MOVED = SOLD + months(SAME_COUNTRY_DAYS)
SETTLED = MOVED + months(OTHER_COUNTRY_DAYS)


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A number on the underside", dict(
            novice="On the underside of every Dell laptop is a small label with seven letters and digits. It is called the service tag, and no other machine has the same one. When "
                   "you ask Dell for help, this is the first thing you read out.",
            standard="Every Dell laptop carries a service tag of seven characters. It names this one machine, and everything Dell knows about the machine hangs on it.",
            expert="The service tag is the key to the asset record."),
             when="the day of purchase", lit=["laptop", "tag"], looks=[look("tag", "7 characters"), look("holder", "first owner", tone="second")]),
        step(L, SETUP, "A card at Dell with the same number", dict(
            novice="Dell keeps a record for each tag, drawn here as a card. It holds the number, the country and a name, and it shows how many months of repairs are left. "
                   "The strip at the bottom has one square for each month: 36 squares for three years.",
            standard="At Dell there is a record under the same tag, drawn here as a card: the contract, the country and an owner. The contract in this story is 36 months of repairs, one "
                     "square each.",
            expert="Asset record: entitlement, country, owner of record. Here a 36-month term."),
             when="the same day", lit=["card", "card-number", "card-name", "card-country", "month-strip"],
             looks=[look("card-number", "same tag"), look("card-name", "first owner", tone="second"), look("card-country", "home", tone="good"), look("tag", "7 characters"),
                    look("month-strip", f"{TERM} months", tone="good", cells=[("good", TERM)])],
             lines=[line("tag", "card")]),
        _step("Bought new", "the first year", 0, True, dict(
            novice="The first owner has the laptop, and the card has the first owner's name. If the screen fails, they ring Dell, the name fits, and somebody comes to repair it. All 36 "
                   "squares are green.",
            standard="Laptop and card name the same person, so all 36 months are open to them.",
            expert="Owner of record matches the holder. 36 of 36 months usable."),
              holder="first owner", name="first owner", country="home", service="comes out", form=0, lit=["first-owner", "repair-service"],
              lines=[line("first-owner", "laptop", tone="second"), line("tag", "card"), line("card", "repair-service", tone="good")]),
        _step("Sold after a year", "month 12", SOLD, False, dict(
            novice="The laptop now belongs to somebody else. Twelve months have gone by and 24 are left, all of them paid for. But nobody told Dell. The card still has the old name. By "
                   "Dell's rule the new owner has to send a form before they can use what is left. Many used laptops stay in this state for good.",
            standard="The laptop has changed hands and the card hasn't. 24 paid months sit behind the first owner's name, and Dell's rule is that the new owner needs a transfer to use them.",
            expert="Holder and owner of record differ. 24 months stranded until a transfer."),
              holder="second owner", name="first owner", country="home", service="who is this?", form=0, lit=["second-owner", "repair-service"],
              lines=[line("laptop", "second-owner"), line("tag", "card"), line("card", "repair-service", tone="warn", moving=False)], hold=4),
        _step("One form, and the name changes", "two weeks later", MOVED, True, dict(
            novice="On the day of the sale the two of them filled in Dell's form: the tag, the first owner's name, the first owner's address, and who has the laptop now. Two weeks later "
                   "the card has the new name. Nothing was bought and no month was added. The same months that were orange are green, less the half month that the form took.",
            standard="The form went in on the day of the sale and took up to ten business days, half a month. The card names the second owner, and 23.5 months are open to them. Nothing "
                     "was bought.",
            expert="Transfer filed at sale, 10 business days. 23.5 months usable, none added."),
              holder="second owner", name="second owner", country="home", service="comes out", form=4, lit=["form", "repair-service", "second-owner"],
              lines=[line("first-owner", "form", tone="second", label="name, address"), line("form", "card", tone="on"), line("tag", "card"),
                     line("card", "repair-service", tone="good"), line("repair-service", "second-owner", tone="good")], hold=5),
        _step("The second owner moves abroad", "the same week", MOVED, False, dict(
            novice="Now the second owner moves to another country and takes the laptop along. The name on the card is right, but the country is not. A contract holds only in the country "
                   "where the laptop was bought. The 23.5 months are shut away again.",
            standard="The name fits and the country doesn't. A contract holds only where the laptop was bought, so 23.5 months are idle again.",
            expert="Contract is valid in the country of sale only. 23.5 months idle."),
              holder="second owner", name="second owner", country="the old one", service="not here", form=0, lit=["card-country", "repair-service"],
              lines=[line("laptop", "second-owner"), line("tag", "card"), line("card", "repair-service", tone="warn", moving=False)]),
        _step("A second form, for the new country", "three weeks later", SETTLED, True, dict(
            novice="A second form asks Dell to move the contract to the new country. That takes about three weeks, and it works only if this kind of repair exists there. Here it does. "
                   "22.8 months are left to use. Had the service not existed there, they would have run out unused.",
            standard="A second transfer, up to 15 business days, moves the contract to the new country and leaves 22.8 months. It works only where the service exists, and some kinds, "
                     "accident cover among them, can't always move.",
            expert="International transfer, 15 business days: 22.8 months left. Subject to service availability; Complete Care, Same Day, Depot and Parts Only may not move."),
              holder="second owner", name="second owner", country="the new one", service="comes out", form=4, lit=["form", "card-country", "repair-service"],
              lines=[line("form", "card", tone="on"), line("tag", "card"), line("card", "repair-service", tone="good"), line("repair-service", "second-owner", tone="good")], hold=4),
    ])


def _answer(sold: float, waited: float, days: int | None):
    parts = after_transfer(sold, waited, days)
    _, usable, idle = parts
    if days is None:
        return book(parts), (f"The form can't be sent, and {idle:g} paid months are open to nobody." if idle else "The form can't be sent, and by now the contract has run out."), "warn"
    slept = round(TERM - sold - usable, 1)
    if not usable:
        return book(parts), f"The contract ran out before the form was through: {TERM - sold:g} paid months went by unused.", "warn"
    return (book(parts), f"The new owner can use {usable:g} months, and {slept:g} went by while Dell had the old {'country' if days == OTHER_COUNTRY_DAYS else 'name'}.",
            "good" if usable >= slept else "warn")


WHAT_IF = what_if(
    "Sell it on another day",
    L(novice="Choose when the laptop is sold, how long the new owner waits before sending the form, and whether the form can be filled in at all. Look for the point where waiting "
             "costs more months than it saves.",
      standard="Choose the month of the sale, how long the form lies around, and what stands in the way. Time runs whether or not anybody can use it.",
      expert="Vary time of sale, delay before filing, and the type of transfer. The term runs regardless."),
    [("sold", "Sold after", [(f"{m} months", m) for m in (6, 12, 18, 24, 30)], 1),
     ("waited", "Form sent", [("the same day", 0), ("1 month later", 1), ("3 months later", 3), ("6 months later", 6), ("a year later", 12)], 0),
     ("kind", "What kind of sale", [("same country", SAME_COUNTRY_DAYS), ("to another country", OTHER_COUNTRY_DAYS), ("first owner unknown", None)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The second owner, and the number that stays",
    second="The first owner",
    good="Repairs that can be used, and a form filled in",
    warn="Repairs that are there and can't be used",
    off="Gone by, or left empty",
    ledger={"Gone by": "off", "Open to the person who has the laptop": "good", "Paid for, and open to nobody": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
