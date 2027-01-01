"""The laptop, the card that Dell keeps for it, and the form that changes one line on the card."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, TERM
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("first-owner", "person", "First owner", (2, 2, 24, 17), dict(
        novice="The person who bought the laptop new and paid for the repairs. Blue on this map always means the first owner.",
        standard="Bought the laptop new, with 36 months of repairs. Blue stands for this person everywhere on the map.",
        expert="Original purchaser and first owner of record. Shown in blue.")),
    _r("laptop", "laptop", "The laptop", (34, 2, 32, 17), dict(
        novice="An ordinary Dell laptop. The repairs were bought for this machine, so they go wherever it goes.",
        standard="The machine that the contract was sold for. The contract follows it and not the person.",
        expert="The covered asset.")),
    _r("tag", "mark", "Service tag", (36, 8, 13.5, 9), dict(
        novice="A small label on the underside with seven letters and digits. No two machines share one. Dell finds everything about a laptop through it.",
        standard="Seven characters on the underside that name this one machine. It never changes, whoever owns it.",
        expert="7-character unique asset identifier."), parent="laptop"),
    _r("holder", "mark", "In the hands of", (50.5, 8, 13.5, 9), dict(
        novice="Who really has the laptop on their desk at this moment. This is not a part of the laptop. It is drawn here to compare it with the name on the card below.",
        standard="Drawn here, not a part: who has the laptop now. Compare it with the name on the card below.",
        expert="Actual holder, to compare with the owner of record. Not a component."), parent="laptop"),
    _r("second-owner", "person", "Second owner", (74, 2, 24, 17), dict(
        novice="The person who bought the laptop used. Yellow on this map always means the second owner.",
        standard="Bought the laptop used, after a year. Yellow stands for this person.",
        expert="Buyer on the secondary market. Shown in yellow.")),
    _r("form", "form", "The transfer form", (2, 25, 24, 17.5), dict(
        novice="A page on Dell's website with a few lines to fill in. Either of the two people can send it. Nobody at Dell may fill it in for them.",
        standard="Dell's web form for a transfer of ownership. Either owner can send it, and Dell's staff can't complete it for them.",
        expert="Online ownership transfer form; new or previous owner may submit.")),
    *[_r(f"form-{id}", "line", label, (3.5, 28.4 + 3.4 * i, 21, 2.9), desc, parent="form") for i, (id, label, desc) in enumerate([
        ("tag", "Service tag", dict(
            novice="The first line: the number from the underside. The new owner can read it off the laptop.",
            standard="Line one: the tag, which the buyer can read off the laptop.",
            expert="Service tag.")),
        ("name", "First owner's name", dict(
            novice="The second line: the name under which the laptop was first bought. Only the first owner knows for certain how it was written.",
            standard="Line two: the name on the original purchase. Dell calls the previous owner's details essential.",
            expert="Previous owner's name, as registered.")),
        ("address", "First owner's address", dict(
            novice="The third line: the address given when it was bought. On the day of the sale it takes a minute to ask. Two months later it may be impossible to find out.",
            standard="Line three: the address on the original purchase. It is easy to ask for on the day of the sale and hard to find later.",
            expert="Previous owner's address, as registered.")),
        ("buyer", "New owner's details", dict(
            novice="The last line: who has the laptop now and where they live.",
            standard="Line four: the new owner's name and address.",
            expert="New owner's details."))])],
    _r("card", "record", "Dell's card for this tag", (34, 25, 32, 17.5), dict(
        novice="Dell's record of this one laptop, drawn as a card from a card index. In truth it is an entry in a computer.",
        standard="Dell's record for the tag, drawn as an index card. It ties the contract to a name and a country.",
        expert="Asset record: entitlement, owner of record, country.")),
    *[_r(f"card-{id}", "entry", label, (35 + 10.25 * i, 30, 9.5, 11), desc, parent="card") for i, (id, label, desc) in enumerate([
        ("number", "Number", dict(
            novice="The same seven characters as on the underside of the laptop. This is how the card and the machine belong together.",
            standard="The service tag. It ties the card to the machine and never changes.",
            expert="Record key.")),
        ("name", "Name", dict(
            novice="Who Dell believes the owner to be. Blue means the first owner and yellow the second. A sale doesn't change it. Only the form does.",
            standard="The owner as Dell knows it. A sale leaves it alone, and only a transfer changes it.",
            expert="Owner of record.")),
        ("country", "Country", dict(
            novice="Where the repairs are valid. It starts as the country where the laptop was bought. Green means that the laptop is there, orange that it isn't.",
            standard="Where the contract holds: the country of purchase, until it is moved.",
            expert="Service country."))])],
    _r("repair-service", "service", "Dell's repair service", (74, 25, 24, 17.5), dict(
        novice="The people who answer the telephone and come to repair the laptop. They look at the card first.",
        standard="The support desk and its technicians. They work from the card, so they see the name and the country on it.",
        expert="Support and dispatch, working from the asset record.")),
    _r("month-strip", "months", f"The {TERM} months of repairs, one square each", (2, 47, 96, 9), dict(
        novice="One square for each month that was paid for. Grey months have gone by, and a month that has begun is counted as gone. Green ones can be used by the person who has the "
               "laptop. Orange ones are paid for, and nobody can use them.",
        standard="Drawn here, not a part: 36 months, one square each. Grey has gone by, a month that has begun included. Green is open to whoever has the laptop, orange to nobody.",
        expert="Contract term by month: elapsed grey, usable green, stranded orange."), grid=[TERM, 1]),
]

ANATOMY = IdeaAnatomy(
    id="ownership-transfer", name="Dell Ownership Transfer", tagline="A form that puts a new name on a laptop's repair contract",
    height=58, left_caption="Before the sale", right_caption="After the sale",
    kind_labels={"person": "people", "laptop": "the laptop", "mark": "on or about the laptop", "form": "the form", "line": "lines of the form", "record": "Dell's record",
                 "entry": "entries on the card", "service": "repair service", "months": "months, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="When you buy a Dell laptop you can pay for years of repairs with it. If you sell the laptop early, the repairs that are left go with it, because they were bought for "
               "that machine. Most people don't know this. There is one snag. Dell's record still has the name of the person who bought it first. Before the new owner can use the "
               "repairs, somebody has to send Dell a form, and the form asks for that first name and address.",
        plain="A laptop's repair contract stays with the laptop when it is sold, but Dell's record keeps the old owner's name. A form changes the name. It needs the first owner's name "
              "and address, so it is best filled in on the day of the sale.",
        standard="A Dell repair contract hangs on the laptop's service tag, and Dell's record of it carries an owner. After a sale the contract is still there and the name is wrong. A "
                 "transfer of ownership corrects it in up to ten business days. It asks for the first owner's name and address, which are easy to get on the day of the sale and hard "
                 "to get later.",
        technical="Entitlement is bound to the service tag; use by a new owner requires an ownership transfer. 7 to 10 business days in-country, 15 across borders and only where the "
                  "service exists. Previous owner's details are mandatory.",
        expert="Tag-bound entitlement, owner of record updated by form. Previous owner's name and address required; 7 to 10 business days, 15 international."),
    stats=[Stat(label="What it changes", value="the owner on Dell's record"), Stat(label="What it asks for", value="service tag, first owner's name and address, new owner"),
           Stat(label="Who can send it", value="either owner"), Stat(label="In the same country", value="7 to 10 business days"),
           Stat(label="To another country", value="15 business days, if the service exists there"), Stat(label="Many at once", value="up to 5,000 in one file"),
           Stat(label="Price", value="none named by Dell")],
)
