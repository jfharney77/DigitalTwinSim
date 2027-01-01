"""The cover's tour: coffee in March, stairs in October, and four vouchers that don't help."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "four-left-and-none-for-today"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through five years with one laptop and three mishaps, to see who pays for which.",
            standard="Seven stops: a laptop, a cover for five years, and three mishaps that don't arrive one at a time.", expert="ADH cover: per-period limit against clustered incidents."),
    beats=[
        beat("bad-luck", "Things that happen to laptops", "What a warranty leaves out", ["coffee", "stairs", "car-door", "laptop"], dict(
            novice="Along the top are three things that happen to laptops: coffee, stairs and car doors. In the middle is the laptop. The maker's warranty doesn't pay for any of the three.",
            standard="Coffee, stairs and a car door. The ordinary warranty pays for none of them, and that is why a cover for accidents is sold.", expert="ADH risks, outside the limited warranty."), ms=20_000),
        beat("the-list-of-never", "What is never paid", "What no cover pays for", ["never", "contract"], dict(
            novice="The cover has its own list of things it never pays for. A stolen laptop is one of them. So is a scratch that only looks bad.",
            standard="Theft, loss, scratches, intent, fire and flood are left out, whatever else is in the contract.", expert="Exclusions first."), whole=True, ms=18_000),
        beat("five-of-them", "Five years, five vouchers", "The cover is bought for five years", ["year-1", "year-2", "year-3", "year-4", "year-5"], dict(
            novice="The owner buys five years. We draw them as five vouchers in a row, one on each year. The yellow one belongs to this year. The blue ones belong to the years that follow.",
            standard="Five years of cover, drawn as one voucher on each year. Yellow is this year, blue is still to come.", expert="Five periods."), whole=True, ms=20_000),
        beat("coffee-in-march", "Coffee in March", "Coffee on the keyboard", ["coffee", "laptop", "workshop", "year-1"], dict(
            novice="In March the coffee tips over. The laptop goes to the workshop, the first voucher goes with it, and the owner pays nothing. This is how everybody imagines it.",
            standard="The first mishap is repaired at Dell's cost, and the first voucher turns green. So far the cover does what people expect of it.", expert="Incident 1: covered."), whole=True, ms=24_000,
             question=question(L, dict(novice="Think of another laptop with the same cover. Nothing happens to it for two years. In the third year it falls down twice. How many of the two repairs are free?",
                                       standard="Another laptop has two years without a mishap and falls twice in the third. How many repairs are covered?", expert="Two quiet periods, then two incidents in period 3: how many covered?"),
                               [(dict(novice="One of them", standard="One", expert="1"), True),
                                (dict(novice="Both, because two quiet years were saved up", standard="Two", expert="2, from accumulation"), False),
                                (dict(novice="Both, and a third one would be free as well", standard="Two, and one more would be", expert="2, with 1 in reserve"), False)],
                               dict(novice="Each year has one voucher. The two from the quiet years are gone, and next year's can't be used early.",
                                    standard="One case in twelve months. Unused ones don't carry over, and later ones can't be drawn early.", expert="One per period, no carry-over, no advance."))),
        beat(SIGNATURE_STEP_ID, "Four left, and none for today", "Down the stairs in the same year", ["stairs", "laptop", "till", "year-1", "year-2"], dict(
            novice="Back to our laptop. It is October, still the first year, and it falls down the stairs. Look at the row of vouchers. Four are left, and every one of them has been paid for. But the one for "
                   "this year was used up by the coffee, and the others are for years that have not begun. So the owner goes to the till on the right and pays, with four vouchers in hand.",
            standard="The second mishap comes in the same twelve months. This year's voucher is used, and the four blue ones are not valid yet. The owner pays for the repair while four paid years hang on the "
                     "calendar.",
            expert="Incident 2 in period 1 is billable, with four prepaid periods outstanding."), whole=True, ms=36_000),
        beat("two-quiet-years", "Luck can't be saved up", "Two careful years", ["year-2", "year-3", "basket"], dict(
            novice="Two years go by and nothing happens. You might think that this makes up for the first year. It doesn't. At the end of each year its voucher falls into the basket.",
            standard="Two years without a mishap, and two vouchers lapse. Good years don't make up for a bad one.", expert="Periods 2 and 3 lapse."), whole=True, ms=20_000),
        beat("the-final-count", "The count at the end", "Five years are over", ["basket", "till", "year-1", "year-4"], dict(
            novice="After five years two vouchers were used, three lapsed, and the owner paid for one repair. For a firm with a thousand laptops the sum looks different, because its bad luck is spread over many "
                   "people. Try the spacing under the map on the first page.",
            standard="Two used, three lapsed and one bill. The cover suits bad luck that comes once a year. The same three mishaps in three years would all have been free. Under the map you can try it.",
            expert="2 covered, 3 lapsed, 1 billed. Spacing decides."), whole=True, ms=28_000),
    ],
)
