"""The way of a laptop from desk to desk, and two calendars of six years under it.

Above is where the laptops go; below is how many of their months are worked, for
the bought ones on the left and the rented ones on the right.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("your-desk", "desk", "Your desks", (2, 2, 24, 14), dict(
        novice="Where the company's people work on the laptops. Every laptop starts here, bought or rented.",
        standard="The company's own people. Bought or rented, a laptop starts here.",
        expert="First user.")),
    _r("workshop", "workshop", "Workshop", (37, 2, 26, 14), dict(
        novice="Where rented laptops arrive. They are checked, wiped and mended. Whoever sends them back should still delete their own files first.",
        standard="Dell's finance arm takes the machines back here and prepares them for a second owner. Dell's return service asks the customer to delete confidential data before they are "
                 "collected.",
        expert="Return to DFS, refurbish, remarket.")),
    _r("next-desk", "desk", "The next desk", (74, 2, 24, 14), dict(
        novice="A second owner, for whom a three-year-old laptop is good enough and cheaper.",
        standard="Whoever takes over the laptop. How long they keep it is not published. Here it is until the laptop is six years old.",
        expert="Second user, assumed to month 72.")),
    _r("cupboard", "cupboard", "Cupboards and drawers", (2, 21, 24, 13), dict(
        novice="Where laptops lie that nobody uses. A bought one costs nothing here. A rented one costs rent every month until somebody sends it back.",
        standard="Laptops without a user. A bought one ages for free, and a rented one goes on costing rent until it has arrived at the workshop.",
        expert="Idle stock. Unreturned leased units keep accruing.")),
    _r("scrap", "scrap", "Taken apart", (37, 21, 26, 13), dict(
        novice="Laptops that can't be made ready again. Their materials are won back as far as possible.",
        standard="The four of a hundred that are not used again, by Dell's figure. They go to be taken apart.",
        expert="4% not reused, recycled.")),
    _r("rent", "meter", "Rent paid", (74, 21, 24, 13), dict(
        novice="A meter that counts the rent for all the laptops. It stops for a laptop when that laptop has arrived at the workshop, and not when the contract ends. A full bar is 200,000 "
               "dollars.",
        standard="The rent for all laptops over the whole time, at 50 dollars a month for each with its accessories. The bar is full at 200,000 dollars.",
        expert="Cumulative rent at $50 per unit month; full scale $200,000."), gauge="right"),
    _r("bought", "calendar", "If you buy: six years, a row for each", (2, 39, 47, 19), dict(
        novice="The months of a hundred bought laptops, seventy-two squares for six years. Yellow means that your people work on them. Grey means that nobody does.",
        standard="Seventy-two squares of 100 months of work, for bought laptops. Yellow: with you. Grey: unused. The months are sorted by colour, so a row is not always one calendar "
                 "year.",
        expert="Owned: 72 cells of 100 use months. Yellow first user, grey idle."), grid=[12, 6]),
    _r("rented", "calendar", "If you rent: six years, a row for each", (51, 39, 47, 19), dict(
        novice="The months of a hundred rented laptops. Yellow means with you and blue with the next owner. Orange means in a drawer while the rent runs. Grey means that nobody works on them.",
        standard="The same for rented laptops. Yellow: with you. Blue: with the next owner. Orange: forgotten while the rent runs. Grey: unused. Months are sorted by colour and rounded to "
                 "whole squares.",
        expert="Leased: yellow first user, blue second, orange unreturned on rent, grey lost. Rounded to 100."), grid=[12, 6]),
]

ANATOMY = IdeaAnatomy(
    id="pcaas", name="APEX PC as a Service", tagline="Company laptops for a monthly price, taken back at the end",
    height=60, left_caption="With you", right_caption="With somebody else",
    kind_labels={"desk": "a desk with a user", "workshop": "workshop", "cupboard": "unused laptops", "scrap": "taken apart", "meter": "the rent", "calendar": "months of work"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A company can buy its laptops, or pay for them by the month and send them back after a few years. Dell's offer for the second way is called APEX PC as a Service. The price "
               "covers the laptop, help with it and taking it back. A laptop that goes back after three years is still good, so somebody else can use it for a few more. A bought one "
               "is often kept until nobody wants it. So the rented one works longer in all. But the rent runs until the laptop has arrived, even if it lies forgotten in a drawer.",
        plain="Laptops for a monthly price, with help and with taking them back. After three years they are still good and go to a second owner, so they work longer in all than laptops that "
              "are bought and kept until they are worthless. A laptop nobody sends back goes on costing rent.",
        standard="APEX PC as a Service supplies laptops, support and collection for a monthly price, for one to five years. At the end you renew or send them back. Dell says that 96% of returned "
                 "systems are used again. In this example, 100 rented laptops work 7,056 of their 7,200 months, and 100 bought ones 5,400. The rent goes on for every laptop that is not "
                 "sent back.",
        technical="Lease through Dell Financial Services with ProDeploy, ProSupport and asset recovery, 12 to 60 months. Flex-Down after mid-term for a share set at signing. Month-to-month "
                  "renewal at the same rent for units that are not returned.",
        expert="PCaaS: opex, 1 to 5 years, renew or return. Reuse extends asset life; unreturned units are the leak."),
    stats=[Stat(label="Contract", value="1 to 5 years, paid by the month"), Stat(label="At the end", value="Renew or send back"), Stat(label="Used again", value="96% of returned systems, says Dell"),
           Stat(label="Early return", value="After half the time, for an agreed share"), Stat(label="Not sent back", value="Rent goes on by the month"),
           Stat(label="Price in the study", value="About $50 a month with two accessories")],
)
