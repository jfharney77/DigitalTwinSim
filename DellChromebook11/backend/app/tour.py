"""The Chromebook 11's tour: up to a new laptop that has lost a third of its life in a box."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-clock-runs-in-the-box"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along ten years, to find out why a new laptop can be old already.",
            standard="Seven stops along the ten years of a school laptop.", expert="Chromebook AUE, purchase date and shelf time."),
    beats=[
        beat("two-laptops", "Two laptops that look alike", "A laptop that lives on updates", ["older", "newer", "google"], dict(
            novice="At the top are two small laptops for schools, both from Dell and both in the shop today. They run Google's software. In the middle is Google, which sends them a new version every few weeks and so "
                   "keeps thieves out.",
            standard="Two of Dell's school laptops, the Chromebook 11 CC11260 and the C1126M. Google, in the middle, keeps both up to date.", expert="CC11260 and C1126M, both on sale, both on ChromeOS."), ms=20_000),
        beat("ten-years", "Ten years each", "Ten years for each, fixed at both ends", ["older-years", "newer-years"], dict(
            novice="Google does that for ten years. The two strips show them, one cell for each month. The lower strip is as long as the upper one, but it is shifted by a year. The left end is when the model came out, "
                   "and the right end is its last day.",
            standard="Each strip is ten years of updates, 120 months, from the release to the last day. The newer model's strip starts and ends a year later.", expert="120 months each, offset by 12."), whole=True),
        beat("bought-now", "January 2027", "A school buys the newer one", ["newer", "newer-years", "calendar"], dict(
            novice="A school buys the newer one. Seven months of its strip are dark, because they passed before the school came. A hundred and thirteen are green.",
            standard="In January 2027 the C1126M has 113 of its 120 months to come. At $490 that is $4.34 a month.", expert="113 months, $4.34 each."), whole=True, ms=20_000),
        beat("next-door", "The same week, next door", "The school next door buys the older one", ["older", "older-years"], dict(
            novice="The school next door takes the other one, because it looks the same. It has nineteen dark months and a hundred and one green ones, and it was ten dollars dearer. The shop's page says nothing about it.",
            standard="Another school buys the CC11260: 101 months to come, for $500. The shop page does not name the last day, so one has to know Google's list.", expert="101 months, $4.95 each; AUE not on the product page."), whole=True, ms=26_000,
             question=question(L, dict(novice="Three years later, in January 2030, a dealer sells a C1126M that has never left its box. How many months of updates does the buyer get?",
                                       standard="In January 2030 a dealer sells a C1126M, new and sealed. How many months of updates come with it?", expert="Sealed C1126M sold Jan 2030: months to AUE?"),
                               [(dict(novice="120, the full ten years, because it is new", standard="120, because it is new", expert="120"), False),
                                (dict(novice="113, as many as it had three years ago, because nobody has used it", standard="113, because nobody has used it", expert="113"), False),
                                (dict(novice="77, because the last day is still June 2036", standard="77, because the last day has not moved", expert="77"), True)],
                               dict(novice="From January 2030 to June 2036 are 77 months. The date belongs to the model and not to the box.",
                                    standard="The last day belongs to the model. January 2030 to June 2036 is 77 months.", expert="AUE is per platform: Jan 2030 to Jun 2036."))),
        beat(SIGNATURE_STEP_ID, "The clock runs in the box", "New in the box, three years on", ["dealer", "newer", "newer-years"], dict(
            novice="Here is the dealer with the last boxes. The film is still on the screen, and the price is the old one. But look at the strip: forty-three months are dark. More than a third of what Google promised "
                   "went by in a store room, and no child has used a day of it. The laptop is new. Its years are not.",
            standard="The box is sealed and the price is the old one, and 43 of the 120 months are gone. The clock started with the model and ran on in the store room. What was $4.34 a month in 2027 is $6.36 now, for a "
                     "laptop that nobody has used.",
            expert="43 months lost on the shelf. $6.36 per supported month against $4.34."), whole=True, ms=36_000),
        beat("in-class", "The date is not a promise", "Five years in class", ["newer", "newer-years", "older-years"], dict(
            novice="Back in the first school, five years in. The yellow months were used. The green ones are still to come, if the laptops live that long. The date tells you when the software stops. It does not say that "
                   "the battery and the hinges will get there.",
            standard="The first school has used five years and may use four and a half more. May, because Google's date covers the software and nothing else.", expert="AUE is an upper bound on service life."), whole=True, ms=22_000),
        beat("the-last-day", "June 2036", "The last day", ["newer-years", "older-years", "google"], dict(
            novice="And this is the last day. The laptops start as they always did, but nobody looks after them any more. For the school the extra year was a good bargain. For somebody who keeps a laptop for three years, it "
                   "would have been worth nothing. Try your own years on the first page.",
            standard="In June 2036 the updates stop. The later date paid off for a school that used it to the end. For anyone who sells or stops earlier it is worth nothing, unless they hand the laptop on. Try it under "
                     "the map on the first page.",
            expert="AUE reached. Extra year has value only if consumed or resold."), whole=True, ms=26_000),
    ],
)
