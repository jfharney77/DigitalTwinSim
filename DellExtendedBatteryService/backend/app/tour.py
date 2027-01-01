"""The battery service's tour: up to the month in which the cover ends with the battery."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "cover-ends-with-the-battery"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through four years with a laptop, to find the day on which a cover for its battery is over.",
            standard="Seven stops through the Extended Battery Service, up to the replacement that ends it.", expert="EBS: one claim, and when the contract is complete."),
    beats=[
        beat("four-years-of-squares", "Four years in 48 squares", "A part that is sure to wear out", ["strip", "battery"], dict(
            novice="Each square at the top is one month with a new laptop, and each row is a year. The blue row is the battery's warranty. Below is the battery itself. It will get weaker, as every battery does.",
            standard="48 months, a row for each year, and the battery that has to last through them. Only the first row is covered by its warranty.", expert="48-month calendar; battery warranty covers 12."), ms=21_000),
        beat("the-laptop-decides", "The laptop gives the mark", "Who says that it is worn", ["battery", "check"], dict(
            novice="The laptop keeps measuring its battery and gives it a mark. For what comes next, only this mark or a test by Dell counts.",
            standard="Whether a battery is worn is settled by the laptop's own reading or by a test, and the terms give no figure for it.", expert="Health indicator or diagnostic decides; no threshold published.")),
        beat("without-it", "Without the cover", "Nobody buys the service", ["strip", "payer"], dict(
            novice="If nobody buys anything more, 36 squares stay dark. A battery that gets weak in them is yours to pay for.",
            standard="Without the service, 36 of the 48 months are the owner's own risk.", expert="Uninsured from month 13."), whole=True),
        beat("one-ticket", "All squares paid, and one ticket", "Three years are bought", ["strip", "ticket", "shop"], dict(
            novice="Now three more years are bought, in the first year, while they are still sold. All the squares have a colour. And there is a ticket, good for one new battery.",
            standard="Three years of service, bought within the first year. All 48 months are covered, and the service holds one replacement.", expert="3-year EBS: 48 of 48, one replacement."), whole=True, ms=25_000,
             question=question(L, dict(novice="You paid until the end of the fourth year. In month 18 Dell sent a new battery. In month 30 that one is weak. Who pays for the next?",
                                       standard="Cover was bought to month 48, and the battery was replaced in month 18. The new one is worn in month 30. Who pays?", expert="Claim at 18, second failure at 30, term to 48. Who pays?"),
                               [(dict(novice="Dell, because the cover runs until month 48", standard="Dell, until month 48", expert="Dell: term still running"), False),
                                (dict(novice="You, because the cover ended with the new battery", standard="You, the cover ended with the replacement", expert="Owner: contract complete at 18"), True),
                                (dict(novice="Each pays half, because the battery is a year old", standard="Half each", expert="Pro rata"), False)],
                               dict(novice="The cover was good for one battery. When that one came, the cover was over, apart from 90 days in which the new one is looked after.",
                                    standard="The service is complete when one replacement has been received. Only the new battery's first 90 days are still covered.", expert="One replacement, 90-day tail, terminated."))),
        beat(SIGNATURE_STEP_ID, "The cover ends with the battery", "Worn in month 18, and replaced", ["strip", "ticket", "new-battery", "payer"], dict(
            novice="Month 18. The laptop calls its battery poor, and Dell sends a new one. The ticket is torn off. Three green squares follow, and then orange, 27 of them. Those months were paid for. In none of them would Dell send "
                   "another battery. What was bought turns out to be one battery, and not three years.",
            standard="In month 18 the one replacement is used. After 90 days the cover is over, with 27 paid months still on the calendar. The service sold one battery, with a last day on which it could be fetched.",
            expert="Claim at month 18 completes the contract. 27 paid months forfeited: a prepaid battery with an expiry date."), whole=True, ms=36_000),
        beat("later-looks-better", "Later costs less", "The same, but in month 40", ["strip", "new-battery"], dict(
            novice="If the same thing happens in month 40, only 5 squares turn orange. The new battery is the same one. The owner can't choose the month, though. The battery and the laptop do.",
            standard="In month 40 the same replacement wastes 5 months. The owner has no say in the moment.", expert="Month 40: 5 forfeited. Timing isn't the owner's."), whole=True),
        beat("never-used", "The ticket nobody needed", "It is never found worn", ["strip", "ticket", "payer"], dict(
            novice="And some batteries never get a bad mark in four years. Then the ticket stays where it is. One dealer lists the cover at 179 dollars and a battery at about 112. So think about how hard the battery will be worked before you "
                   "pay in advance.",
            standard="A battery that is never called poor uses up the service without a replacement. At one dealer's list prices the service costs $179.00 and a battery $112.49, so it pays only where wear is likely.",
            expert="No claim, no value. $179.00 against $112.49: buy for heavy cyclers only."), whole=True, ms=27_000),
    ],
)
