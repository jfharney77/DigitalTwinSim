"""The XE5's tour: up to the third year, in which nothing happened, and what that costs."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "nothing-happened-and-that-was-it"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through five years in the life of a PC that nobody sees.",
            standard="Seven stops through the 60 months in which an XE5 can be bought.", expert="XE5: 60 months, one qualification."),
    beats=[
        beat("a-pc-in-a-machine", "A machine with a PC in it", "A PC inside a machine", ["device", "pc-inside"], dict(
            novice="In the lower middle is a machine that examines blood in a hospital. Inside it sits a small desktop PC. The firm that makes the machine bought the PC from Dell and built it in.",
            standard="A blood analyser, and in it an ordinary desktop, the Pro Slim Plus XE5. The buyer of the PC is the maker of the analyser.",
            expert="XE5 embedded in an analyser. The customer is the OEM."), ms=20_000),
        beat("the-paper", "Tested together", "The approval names the PC", ["pc-inside", "approval"], dict(
            novice="The machine was tested with exactly this PC in it. The approval beside it says so. A different PC means more tests, and in this story one round of them costs 60,000 "
                   "dollars.",
            standard="The approval holds for the analyser with this PC. Another PC means another round of tests, $60,000 in this story.",
            expert="Approval bound to the configuration. $60k a requalification, illustrative.")),
        beat("five-years-ahead", "Sixty squares", "Tested and approved", ["months"], dict(
            novice="This row is five years, one square for a month. In the green months the same PC will still be for sale. In the blue ones at the end there is a new one beside it.",
            standard="Sixty months, the longest time that Dell keeps this PC on sale. Green is unchanged, blue is the changeover at the end.",
            expert="60 months: 51 static, 9 of overlap."), whole=True, ms=20_000),
        beat("a-year-later", "One year on", "The ordinary line moves on", ["model-2", "tests-ordinary", "months"], dict(
            novice="After a year the ordinary PC in the top row has been replaced by a better one. Its orange frame means that a maker who used it would have to test again. That happens "
                   "about once a year. Now let two more years go by.",
            standard="After twelve months the ordinary line has its second model, which means a second test. It will go on like this about once a year. Now let two more years pass.",
            expert="Month 12: mainstream line requalifies. Skip to month 36."), whole=True, ms=25_000,
             question=question(L, dict(novice="Three years have passed. How often has the machine with this PC been tested again?",
                                       standard="After 36 months, how many new tests has the analyser with the XE5 needed?", expert="Requalifications with the XE5 by month 36?"),
                               [(dict(novice="Three times, once for every year", standard="Three", expert="Three, one a year"), False),
                                (dict(novice="Not once", standard="None", expert="Zero"), True),
                                (dict(novice="Once, when half the time was over", standard="One", expert="One, at mid-life"), False)],
                               dict(novice="The PC is the same one, so there was nothing new to test.",
                                    standard="The parts are the same as in month 0, so the approval still holds.", expert="Static bill of materials, valid approval."))),
        beat(SIGNATURE_STEP_ID, "Nothing happened, and that was it", "Three years, and nothing has happened", ["months", "tests-ordinary", "tests-this"], dict(
            novice="Look at the two bars on the left. With ordinary PCs there would have been four rounds of tests by now. With this one there was the first, and then nothing. No new model, no "
                   "surprise, no work. Usually that would be no story at all. For this maker it is what the money was for: 180,000 dollars that didn't have to be spent.",
            standard="Four tests against one. For three years this PC has had no news, and its buyer has paid for exactly that. In this story it is worth $180,000 so far.",
            expert="Four qualifications against one: $180k avoided. Absence of change is the deliverable."), whole=True, ms=34_000),
        beat("an-old-chip", "The price of standing still", "Word that the end is coming", ["newer-chips", "notice", "months"], dict(
            novice="Here is what it costs. Three newer kinds of chip have come out, and this PC is still sold with the old one. Whoever wants a fast PC should buy a different one. A letter "
                   "has also arrived: in six months there will be a successor.",
            standard="The chip is three generations old and still sold as new. That is the price. Notice of the successor has come six months ahead, going by "
                     "what the model before this one promised.",
            expert="Three generations behind at month 45. Notice at six months, an XE4 figure."), whole=True, ms=26_000),
        beat("side-by-side", "Two at once, then one", "The last one is sold", ["successor", "pc-inside", "months"], dict(
            novice="For the last nine months the old and the new were both on sale, so the maker could test the new one without stopping work. Two rounds of tests in five years, and not five. "
                   "One warning: Dell writes \"up to\" five years. Ask for the dates in writing.",
            standard="During the overlap the maker built with the old one and tested the new. That makes two tests in five years against five. Dell's sheet says \"up to\" five years "
                     "and names no months, so get the dates in writing.",
            expert="Overlap used to qualify the successor: two against five. \"Up to\" is a ceiling; contract the dates."), whole=True, ms=28_000),
    ],
)
