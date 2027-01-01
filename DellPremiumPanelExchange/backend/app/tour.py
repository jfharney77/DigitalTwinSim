"""The tour: two specks of the same size, and a list that treats them differently."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-lit-dot-goes-back"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along 100 new monitors, to find out which speck gets you another one.", standard="Seven stops through Dell's list of faults that a buyer has to accept, and one that isn't on it.",
            expert="Dell's pixel policy, with and without PPE."),
    beats=[
        beat("three-lamps", "What a screen is made of", "One point is three lamps", ["one-pixel"], dict(
            novice="In the middle of the drawing is one point of a screen, seen through a magnifying glass. It is three lamps: red, green and blue. A 4K screen has nearly 25 million such lamps.",
            standard="One pixel, magnified: three lamps. A 4K screen has 24.9 million of them, and each can fail alone.",
            expert="Three subpixels per pixel, 24.9 million on UHD."), ms=20_000),
        beat("black-and-white", "Two ways to be broken", "The same screen on black and on white", ["dark-picture", "white-picture"], dict(
            novice="On the left are two screens. The upper one shows a night sky, and a lamp that is always lit stands out in yellow. The lower one shows a white page, drawn in light blue, and "
                   "two lamps that are always dark are small black specks.",
            standard="A lamp that is stuck on shows on black, above. Lamps that are stuck off show on white, below, drawn in light blue.",
            expert="Bright defects on black, dark defects on white."), whole=True),
        beat("unpacked", "100 monitors on their first day", "100 monitors are unpacked", ["hundred", "dark-picture", "white-picture"], dict(
            novice="The tall block on the right is an office with 100 new monitors, one square each. The green ones are perfect. The six orange ones have a fault. The numbers are made up for this story.",
            standard="An illustrative batch of 100: 94 without a fault, and six with one, in orange.", expert="Illustrative: 6 of 100 with defects."), whole=True, ms=20_000),
        beat("cheaper-list", "The list for cheaper monitors", "The list for the cheaper series", ["lit-allowed", "dark-allowed", "hundred"], dict(
            novice="For its cheaper monitors Dell allows five faults, whether lit or dark. Both rows of places are green. One monitor has six, and only that one goes back. Next comes the list "
                   "for the better monitors.",
            standard="On the cheaper series five faults of either kind are accepted. Only the monitor with six is exchanged. The better list comes next.",
            expert="Standard list, 5 and 5: one exchange. PPE next."), whole=True, ms=26_000,
             question=question(L, dict(novice="A new UltraSharp, one of the better monitors, has two black specks. Both are easy to see on a white page. Will Dell exchange it?",
                                       standard="A new UltraSharp has two lamps that are always dark, both visible on white. Does Dell exchange it?", expert="UltraSharp, 2 dark subpixels. Exchanged?"),
                               [(dict(novice="Yes, because on a better monitor any fault counts", standard="Yes, any fault counts", expert="Yes, zero defects"), False),
                                (dict(novice="No, because up to five dark ones are allowed", standard="No, up to five dark ones are allowed", expert="No, 5 dark allowed"), True),
                                (dict(novice="Only during the first month after it was bought", standard="Only in the first month", expert="First month only"), False)],
                               dict(novice="The better list is strict about lamps that are always lit. For dark ones it allows five, like the cheaper one.",
                                    standard="The better list differs only for lit lamps. For dark ones the limit is five on both.", expert="PPE changes the bright limit only."))),
        beat(SIGNATURE_STEP_ID, "One lit speck is enough", "The better list: one lit lamp is enough", ["lit-allowed", "exchange", "dark-allowed"], dict(
            novice="Look at the upper row of places. On this list it is empty. One lamp out of almost 25 million is stuck on, and Dell sends another monitor. The lower row is as green as before, "
                   "so four people with two dark specks keep theirs. Both faults are one lamp in size. The list goes by how much they disturb, because a bright speck in a dark picture is seen every day.",
            standard="No lit lamp is allowed, so one in 24.9 million brings another monitor. Five dark ones still are, so four monitors with two of them stay. The faults are the same size, and the "
                     "list goes by what they do to the eye.",
            expert="0 bright: exchanged. 5 dark tolerated: four units with 2 dark stay."), whole=True, ms=36_000),
        beat("third-year", "The promise lasts", "A lit speck in the third year", ["warranty", "dark-picture", "exchange"], dict(
            novice="The bar at the bottom is the warranty. In the third year a lamp gets stuck on a monitor that was perfect until then. It is lit, so this one is exchanged too.",
            standard="The promise runs as long as the warranty. A lamp that sticks in the third year counts like one on the first day.",
            expert="Coverage equals warranty term."), whole=True),
        beat("the-price", "What you have to live with", "A dark speck in the same year", ["white-picture", "dark-allowed", "hundred"], dict(
            novice="Then a lamp goes dark on another monitor. That is allowed, and nothing happens. Five people keep a monitor with a fault. If you work on white pages all day, this promise covers "
                   "the wrong kind of speck for you.",
            standard="One more dark lamp, and no exchange. Five of the 100 keep a fault. For somebody who works on white all day the promise covers the wrong kind.",
            expert="Dark defects within limits stay: 5 of 100. Little value for work on white."), whole=True, ms=26_000),
    ],
)
