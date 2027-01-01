"""The long-life battery's tour: nothing to see on the first day, and a working day's difference in the third year."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "same-size-other-years"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through three years in the life of two laptop batteries that look the same.",
            standard="Seven stops through three years with two packs of the same size. Part of the decline is assumed, and the facts say which part.", expert="Cycle fade of two 55.8 Wh packs over 660 cycles."),
    beats=[
        beat("two-packs", "Two packs of the same size", "Two laptops, two packs of the same size", ["ordinary-pack", "long-pack"], dict(
            novice="Two laptops that you couldn't tell apart, drawn open. In each is a battery, and each square of it is one watt hour, a small portion of energy. Count them if you like. There are as many on the left as on "
                   "the right.",
            standard="Two laptops with a pack of 55.8 Wh each, one square for each watt hour. There are as many on the left as on the right.", expert="Two 55.8 Wh packs, 1 Wh a cell."), ms=20_000),
        beat("a-line-on-the-form", "Twenty dollars for a name", "One line on the order form", ["order-form", "ordinary-warranty", "long-warranty"], dict(
            novice="The right one cost twenty dollars more. For that it has a longer name and a longer warranty. The form doesn't say that it holds more, because it doesn't.",
            standard="The right pack costs $20 more and has three years of warranty, not one. Dell says that it is made for 1,000 charges. It holds no more than the other.",
            expert="+$20: 3-year warranty, 1,000 rated cycles, same Wh.")),
        beat("the-first-evening", "The first evening", "The first day", ["ordinary-pack", "working-day", "long-pack"], dict(
            novice="After the first working day, both packs look the same. Yellow was used, green is left. If you had to decide today, the twenty dollars would look like a waste.",
            standard="On the first evening both packs have used 40 Wh and have 15.8 left. The $20 can't be seen anywhere.", expert="Day 1: identical, 15.8 Wh spare."), whole=True, ms=20_000),
        beat("too-small-for-the-day", "The charger comes along", "After two years", ["ordinary-pack", "working-day", "years"], dict(
            novice="Each charge takes a little away for good. After two years the dark part of the left pack has reached the top of the working day. One square is orange: the day needs it, and it isn't there. From now on "
                   "the charger comes along.",
            standard="After two years the left pack holds 39.4 Wh, and the day needs 40. The dark part has grown down to the working day.", expert="440 cycles: 39.4 Wh, just under demand."), ms=22_000),
        beat("three-years-on", "Three years on, on the left", "After three years, the ordinary pack", ["ordinary-pack", "ordinary-hours", "ordinary-warranty"], dict(
            novice="After three years the left pack has lost almost half of its squares and lasts six hours. Its warranty ended long ago. The right pack isn't shown for a moment.",
            standard="After three years the left pack holds 31.2 Wh and runs 6.2 hours, two years after the end of its warranty. The right pack is left blank for a moment.", expert="660 cycles: 31.2 Wh, 6.2 h."), ms=26_000,
             question=question(L, dict(novice="The other pack was charged just as often, and it was the same size when new. How is it doing after these three years?",
                                       standard="The other pack started with the same 55.8 Wh and had the same charges. What does it hold now?", expert="Long-life pack at 660 cycles?"),
                               [(dict(novice="Just the same, since both packs were the same size", standard="Also about 31 Wh, since both had the same size", expert="Same, 31 Wh"), False),
                                (dict(novice="It is weaker than on the first day, and still lasts through the working day", standard="About 47 Wh, enough for the day", expert="About 47 Wh"), True),
                                (dict(novice="It is as good as new, since it is the long-life one", standard="Still nearly 55.8 Wh", expert="Still about 56 Wh"), False)],
                               dict(novice="It loses something with every charge as well, only less.", standard="It wears as well, but each charge takes about a third as much.",
                                    expert="Fade per cycle is 0.025 percent against 0.067."))),
        beat(SIGNATURE_STEP_ID, "The same size, and other years", "After three years, the long-life pack", ["long-pack", "working-day", "ordinary-pack"], dict(
            novice="Look at the two side by side. Three years ago you couldn't tell them apart. The right one has a dark edge too, but it is thin, and below it the whole working day is still there. The twenty dollars "
                   "didn't buy a bigger battery. They bought its third year.",
            standard="Two packs that were equal on the first day. The right one still holds 46.6 Wh, covers the working day and has 6.6 left over. The left one gave up a year ago. The $20 bought no more energy. They "
                     "bought the later years. How exact these numbers are is another matter: 1,000 charges is Dell's figure, 300 isn't.",
            expert="46.6 against 31.2 Wh at 660 cycles. Capacity at purchase equal; capacity retained isn't. The 300 is secondary."), whole=True, ms=36_000),
        beat("paid-for-nothing", "When it buys nothing", "The laptop that goes back after a year", ["ordinary-pack", "long-pack", "order-form"], dict(
            novice="And here is a firm that gives its laptops back after a year. Both packs still last through the day. For this firm the twenty dollars were for nothing. It depends on who has the laptop in "
                   "the third year, and on how often it is charged.",
            standard="After one year both packs still cover the day. Whoever gives the laptop back then, or leaves it at a socket, gets nothing for the $20. Try other charges and ages under the map on the first page.",
            expert="At 220 cycles both suffice. No benefit for one-year leases or docked machines on this model."), whole=True, ms=24_000),
    ],
)
