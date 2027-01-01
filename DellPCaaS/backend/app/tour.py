"""The tour: a hundred laptops, two calendars, and a second desk."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "back-while-it-is-wanted"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A walk with a hundred laptops, from the first desk to the cupboard, or to somebody else.",
            standard="Six stops: the months a hundred laptops can work, and who uses them when they are bought or rented.", expert="PCaaS against ownership, in use months."),
    beats=[
        beat("six-years-of-work", "Six years of work", "A laptop can work for six years", ["your-desk", "bought", "rented"], dict(
            novice="A hundred new laptops arrive. Suppose each can work for six years. The two calendars below have a row for each year. We will fill in one for buying and one for renting.",
            standard="A hundred laptops with six years of work in each, by assumption. Two calendars show how much of it is used, one for buying and one for renting.",
            expert="100 units, 72 months assumed life, two scenarios."), ms=18_000),
        beat("two-contracts", "Yours, or yours for a while", "Buy them, or rent them", ["cupboard", "workshop", "rent"], dict(
            novice="If you buy, the laptop is yours, and one day it is your problem. If you rent, a meter runs each month, and at the end the laptop goes to a workshop.",
            standard="Bought laptops stay until you get rid of them. Rented ones cost about 50 dollars a month each and go back to a workshop at the end.",
            expert="Own and dispose, or $50 per unit month and return."), whole=True, ms=20_000),
        beat("the-cupboard", "The cupboard", "Bought, and kept to the end", ["your-desk", "cupboard", "bought"], dict(
            novice="The bought ones are used for four and a half years, and then they are worth nothing to anybody. They lie in the cupboard. A quarter of the calendar on the left stays grey.",
            standard="The bought laptops work for 54 months and then lie in the cupboard. 1,800 of 7,200 months go unused. Next come the rented ones, which leave your desks after only 36 months.",
            expert="Owned: 54 of 72 months. Next: 36-month return."), whole=True, ms=26_000,
             question=question(L, dict(novice="The rented laptops leave after three years. In which case do the laptops work for longer, counting everyone who uses them?",
                                       standard="One company buys and keeps for 54 months, another gives back after 36. Whose laptops work longer in all?", expert="More total use months: 54-month ownership or 36-month return?"),
                               [(dict(novice="When they are bought, because they are kept a year and a half longer", standard="The bought ones", expert="Owned"), False),
                                (dict(novice="When they are given back, because somebody else can still use them", standard="The ones given back, if a second owner is found", expert="Returned, given reuse"), True),
                                (dict(novice="It makes no difference, a laptop is a laptop", standard="It makes no difference", expert="No difference"), False)],
                               dict(novice="A laptop of three years still finds a second user. One of four and a half years seldom does.",
                                    standard="After 36 months a laptop still finds a second desk, and after 54 hardly ever. The second owner makes up for more than the time you gave away.",
                                    expert="Reuse from month 36 outweighs 18 more months with the first owner."))),
        beat(SIGNATURE_STEP_ID, "Back while somebody wants it", "Rented, and given back after three years", ["your-desk", "workshop", "next-desk", "rented", "bought"], dict(
            novice="After three years all hundred go to the workshop. They are wiped and mended, and 96 move on to a second desk. Compare the calendars. On the right, yellow is followed by blue, and "
                   "only one square is grey. On the left the last quarter is empty. The laptops are the same. The rented ones left while somebody else still wanted them.",
            standard="All hundred go back after 36 months, and by Dell's figure 96 of them are used again. The calendar on the right has 7,056 months of work and the left one 5,400. The laptops are "
                     "the same. The ones on the right changed hands while they were still worth something.",
            expert="7,056 against 5,400 use months. Value of returning at 36: a second owner exists."), whole=True, ms=38_000),
        beat("twenty-leave", "When people leave", "Rented, and twenty people leave", ["your-desk", "workshop", "bought", "rented"], dict(
            novice="Twenty people leave after two years. On the left their laptops wait in the cupboard. On the right they go back early and find a new desk. That was only possible because it had been "
                   "agreed before.",
            standard="Twenty people leave in month 24. Bought laptops lie idle, and rented ones go back early, as agreed at signing. Without that clause the rent would have gone on for twenty empty "
                     "desks.",
            expert="Flex-Down pays only if the percentage is in the contract."), whole=True, ms=24_000),
        beat("in-the-drawer", "In the drawer", "Ten are forgotten in drawers", ["cupboard", "rent", "rented"], dict(
            novice="Here ten laptops lie forgotten in drawers. Nobody works on them, and the meter runs. It stops only when each one has arrived. Whoever rents needs a list of who has which laptop. "
                   "Under the map on the first page you can forget fifty.",
            standard="Ten laptops are a year late, and the rent ran on: 6,000 dollars. The end of the contract does not stop the meter, and the arrival does. Try longer contracts and more forgotten "
                     "laptops under the map on the first page.",
            expert="Holdover rent on 10 units: $6,000. Asset tracking is the control."), whole=True, ms=26_000),
    ],
)
