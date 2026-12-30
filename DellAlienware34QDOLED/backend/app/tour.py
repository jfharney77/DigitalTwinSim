"""The AW3426DW's tour: up to the step where every edge of a letter is clean, and who has nothing from it."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "three-lamps-in-a-row"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A very close look at one letter E, to find out why black text on some monitors has pink and green edges and on this one doesn't.",
            standard="Seven stops round a single letter, from three lamps in a triangle to three lamps in a row.", expert="AW3426DW: glyph fringing, triad against stripe."),
    beats=[
        beat("one-letter", "One letter, twice", "One letter, a few pixels tall", ["old-e", "new-e", "real-size"], dict(
            novice="Here is a capital E, drawn twice. On the left it is on an older monitor, on the right on this one. Each small square is one dot of the screen. On your desk the whole "
                   "letter would be about 2 mm wide.",
            standard="The same capital E on an earlier QD-OLED monitor and on the AW3426DW, enlarged until the pixels show. In life it is 2.3 mm wide.",
            expert="Same 10 × 14 glyph on both panels, 0.2315 mm pitch."), ms=20_000),
        beat("inside-a-pixel", "Three lamps in every dot", "Three lamps in every pixel", ["old-pixel", "new-pixel"], dict(
            novice="Go closer and each dot turns out to be three lamps. The older panel has its green lamp on top. This one has all three side by side. Both have the same number of dots.",
            standard="Between the letters are one pixel of each panel: green above red and blue on the left, red, green and blue in a row on the right.",
            expert="Triad and stripe, same pitch."), ms=20_000),
        beat("lines-everywhere", "A coloured line at every edge", "The older panel, sharpening off", ["old-e", "edge-count"], dict(
            novice="Now look at the edges of the letter on the older panel. Orange squares have a thin coloured line above or below the letter, yellow ones at its side. The strip at the bottom "
                   "has laid all 80 edges in a line, and each of them is marked.",
            standard="On the triangle all 80 pixel edges of the E carry a coloured line: 52 on level edges in orange, 28 on upright edges in yellow. The strip below lays them out in a row.",
            expert="Greyscale on a triad: 80 of 80 edges fringed."), whole=True, ms=24_000),
        beat("sharpening-misses", "Sharpening misses the top and the bottom", "Sharpening switched on", ["old-e", "sharpening", "edge-count"], dict(
            novice="Windows has a setting that sharpens letters. With it on, the marks at the sides go away at best. Above and below nothing changes. On the desk the line on top of the letters "
                   "is pink.",
            standard="Sharpening in Windows helps the upright edges at best. The 52 level ones keep their lines, and on the desk the one on top is pink.",
            expert="ClearType on: 52 level edges remain."), whole=True, ms=26_000,
             question=question(L, dict(novice="Why does black text on this older kind of monitor have a pink line on top?",
                                       standard="Why did black text on older QD-OLED monitors have a pink line on top?", expert="Source of the magenta line above strokes?"),
                               [(dict(novice="Because it has too few pixels to draw a letter properly", standard="Too few pixels", expert="Pixel density"), False),
                                (dict(novice="Because the green lamp sits higher than the other two", standard="The green lamp sits higher than the other two", expert="G offset upward in the triad"), True),
                                (dict(novice="Because the cable or the graphics card mixes up the colours", standard="The cable or the graphics card", expert="Chroma subsampling"), False)],
                               dict(novice="Just above a black letter the nearest lamps are the red and the blue one. Green is farther up. Red and blue together look pink. Below the letter it is the "
                                           "other way round, and the line is green.",
                                    standard="The lamps nearest to the top of a letter are red and blue, because green sits above them. Red and blue make magenta. Below the letter green is nearest.",
                                    expert="R and B adjoin the stroke's top edge, G its bottom edge."))),
        beat(SIGNATURE_STEP_ID, "Three lamps in a row", "Lamps in a row, sharpening on", ["new-e", "new-pixel", "sharpening"], dict(
            novice="On the right are the same letter and the same number of dots, with the lamps in a row. None sits higher than the others, so the pink and the green line are gone. The "
                   "sharpening in Windows was made for lamps in a row, and now it cleans the sides as well. All 80 edges are clean. The letter on the left, with the same setting, still has 52 "
                   "marks.",
            standard="With the lamps in a row all three end at the same height, so nothing is left above or below. The sharpening finds the order it was written for and cleans the sides. "
                     "80 of 80 edges are clean, against 28 on the older panel, and not one pixel was added.",
            expert="Stripe plus ClearType: 80 of 80 clean, against 28 of 80. Same pixel count."), whole=True, ms=36_000),
        beat("a-film-tonight", "Nothing changes for a film", "A film, and nothing changes", ["new-e", "edge-count"], dict(
            novice="In the evening there is a film on the same screen. Films have no thin black letters on white, so nobody will see a difference to the older monitor in this respect. If you only "
                   "watch and play, this change is not for you.",
            standard="Films and games have few hard edges on white, so the order of the lamps does nothing for them. Somebody who only plays pays for a brighter panel and not for this.",
            expert="Video and games: no benefit from the stripe."), whole=True),
        beat("clean-not-finer", "Clean, and no finer", "A film, and nothing changes", ["real-size", "new-e"], dict(
            novice="One more limit. The letters are clean, but they are drawn with as many dots as before, 110 to an inch. A 4K monitor draws finer ones. Try other letters under the map on the "
                   "first page: an I has hardly any level edges, so it had little to lose.",
            standard="The pixels are as large as on the model before, 110 to the inch, so letters are clean and no finer. Other letters can be tried under the map on the first page.",
            expert="110 ppi unchanged. Other glyphs on page one."), whole=True, ms=20_000),
    ],
)
