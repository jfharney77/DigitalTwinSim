"""ComfortView Plus's tour: up to the panel where the blue has stepped aside, and to what the stamp doesn't ask."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-blue-steps-aside"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through the blue light of a monitor, to see what a certificate for it measures. It isn't about health.",
            standard="Seven stops through the blue light of three monitors: how it is measured, how it is moved, and what the ratio leaves out.", expert="LBL ratio: shift, attenuation, luminance."),
    beats=[
        beat("the-blue-in-white", "The blue in a white page", "A white page, taken apart", ["page", "spectrum"], dict(
            novice="On the left is a monitor with a white page. White light holds many colours. On the right you see only its blue, sorted by kind, as a hill of small squares.",
            standard="The blue part of a white page's light, spread out from 400 to 500 nanometres. 100 parts in all.", expert="Blue region of native white, normalised to 100."), whole=True, ms=21_000),
        beat("the-band", "One band, one fraction", "One narrow band and one fraction", ["band", "ratio", "certificate"], dict(
            novice="One narrow strip of the blue is measured. The certificate divides the light in the strip by all the blue. The smaller the result, the better the grade.",
            standard="The certificate takes the light between 415 and 455 nanometres and divides it by all the blue. Limits: 50, 35 and 20%.", expert="415–455 over 400–500 nm; 50/35/20%."), whole=True),
        beat("half-and-half", "An ordinary monitor", "An ordinary panel", ["spectrum", "ratio"], dict(
            novice="An ordinary monitor has half of its blue in the band. The hill stands right on the border.",
            standard="An ordinary panel at the limit of its category: 50 parts in the band and 50 beside it.", expert="Category 3 at its limit."), whole=True, ms=18_000),
        beat("turn-it-yellow", "The old way", "The yellow setting", ["yellow", "page", "spectrum", "ratio"], dict(
            novice="The old way is a setting in the menu. The hill gets lower, and the page turns yellow. That bothers people, so they turn it off.",
            standard="The menu setting takes away blue of every kind. There is less in the band, and the page has a yellow cast.", expert="Flat attenuation: warm cast."), whole=True, ms=25_000,
             question=question(L, dict(novice="Another monitor has 15 parts fewer in the band. Its page is as white and as bright as that of an ordinary one. Where have the 15 parts gone?",
                                       standard="A panel has 15 parts fewer in the band, and its page is still white and as bright as before. Where are they?", expert="15 parts leave the band at constant white and luminance. Where to?"),
                               [(dict(novice="Away, because the panel makes less blue", standard="Gone, the panel makes less blue", expert="Attenuated"), False),
                                (dict(novice="Just beside the band, and still blue", standard="Beside the band, still as blue light", expert="Shifted to longer wavelengths"), True),
                                (dict(novice="Behind a yellow filter in front of the glass", standard="Held back by a yellow filter", expert="Absorbed by a filter film"), False)],
                               dict(novice="If blue were missing, the page would be yellow. It is white, so the blue must still be there, a little to one side.",
                                    standard="A white page needs its blue. The blue hasn't got less, it lies elsewhere.", expert="Constant white implies a shift and rules out attenuation."))),
        beat(SIGNATURE_STEP_ID, "The blue steps aside", "The blue steps aside", ["spectrum", "page", "ratio", "certificate"], dict(
            novice="Look at the hill. It is as big as at first and stands further to the right. 15 parts have stepped out of the yellow band, and they are still blue light. So the page is white. Somebody sitting in front of it notices "
                   "nothing, and what nobody notices, nobody turns off.",
            standard="The hill has moved to longer waves. 35 parts lie in the band and 65 beside it, and no light is missing. The page is white, the ratio is 35%, and there is no switch that somebody could turn off. That is the whole advantage.",
            expert="Peak moved past 455 nm. 35/65, same total, same white, category 2, always on."), whole=True, ms=36_000),
        beat("the-strictest", "The strictest grade", "A panel of the best category", ["spectrum", "ratio", "certificate"], dict(
            novice="The best grade allows a fifth of the blue in the band. The hill stands almost wholly beside it.",
            standard="Category 1 allows 20 parts of 100 in the band at full brightness.", expert="Category 1: 20/80."), whole=True, ms=18_000),
        beat("what-the-stamp-ignores", "What the stamp doesn't ask", "The second monitor at half brightness", ["brightness", "amount", "ratio", "certificate"], dict(
            novice="Now the second monitor is turned down to half. 17.5 parts are left in the band, fewer than in the best monitor. Look at the ratio: still 35%. The stamp measures the mix. The amount of light depends on a control that every "
                   "monitor has, and no certificate mentions it.",
            standard="Half the brightness leaves 17.5 parts in the band, fewer than category 1 at full brightness, and the ratio stays at 35%. Two monitors with the same stamp can send very different amounts of this light.",
            expert="Same ratio, half the emission. The certificate is silent on luminance."), whole=True, ms=28_000),
    ],
)
