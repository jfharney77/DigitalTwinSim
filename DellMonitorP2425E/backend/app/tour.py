"""The P2425E's tour: who gets the extra lines, and when nobody does."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "menus-pay-once"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk past two office screens that look almost the same, to find out what a little more height is worth.",
            standard="Seven stops at two 24-inch monitors, 1,080 lines and 1,200, with a table, a film and a call.", expert="16:10 against 16:9 at 1,920 wide: rows, video, scaling."),
    beats=[
        beat("two-screens", "Two screens side by side", "Two screens of the same width", ["flat-glass", "tall-glass"], dict(
            novice="These are two office monitors, both sold as 24 inches. The one this page is about is on the right. It is a little taller. One stripe stands for 20 lines of dots, "
                   "so the left screen has 54 stripes and the right one has 60.",
            standard="The P2425H on the left has 1,080 lines and the P2425E on the right has 1,200. They are equally many dots wide. A stripe is 20 lines.",
            expert="P2425H, 1,080 lines. P2425E, 1,200. Same 1,920 across."), ms=20_000),
        beat("a-sheet-of-paper", "Real paper as a yardstick", "A sheet of paper between them", ["sheet", "flat-glass", "tall-glass"], dict(
            novice="Between them is a sheet of paper, as tall as it really is. Look at its upper edge. It stands a little above the top stripe on the left, and well below the top stripe on the right.",
            standard="A sheet of A4 at its real size covers 1,100 lines. It is half a millimetre too tall for the glass on the left and has 100 lines to spare on the right.",
            expert="A4 at 1:1 is 1,100 lines."), whole=True, ms=20_000),
        beat("the-flatter-one", "A table on the flatter screen", "A table on the flatter screen", ["flat-glass", "rows-flat"], dict(
            novice="Now a table is open on the left. The blue stripes above and below it are menus and the bar with the clock. You can't work in those. What is left for the table is yellow, and it is 42 rows. "
                   "In a moment the same table opens on the right.",
            standard="Menus and bars take 240 lines, in blue. The table gets the other 840, which is 42 rows. Next comes the same program on the taller screen.",
            expert="240 of chrome, 840 of table, 42 rows. Next: 1,200 lines."), whole=True, ms=26_000,
             question=question(L, dict(novice="The right screen has 11% more lines. How much more of the table will you see on it?",
                                       standard="1,200 lines are 11% more than 1,080. How many more rows of the table is that?", expert="+11.1% lines: how many more rows?"),
                               [(dict(novice="Less than 11%, because the menus take part of it", standard="Less than 11%", expert="Under 11%"), False),
                                (dict(novice="Exactly 11%, because one line is one line", standard="Exactly 11%", expert="11%"), False),
                                (dict(novice="More than 11%, because the menus don't grow", standard="More than 11%", expert="Over 11%"), True)],
                               dict(novice="Six rows are added to 42, and that is 14%. The menus are as tall as before, so they take nothing from the extra lines.",
                                    standard="960 lines against 840 is 14.3% more. The menus stay at 240.", expert="960 / 840 = 1.143."))),
        beat(SIGNATURE_STEP_ID, "The menus take their share only once", "The same table on the taller one", ["tall-glass", "rows-tall", "rows-flat"], dict(
            novice="Compare the blue stripes on both screens. There are just as many on the right as on the left. The menus have taken their share and want no more. So all 120 extra lines are yellow, and that "
                   "makes 48 rows and not 42. It works out as a seventh more table from a ninth more screen.",
            standard="The blue stripes are the same twelve on both screens. All six extra stripes are yellow: 48 rows against 42. The menus are paid for once, so 11% more lines give 14% more table.",
            expert="Same 12 stripes of chrome, six more of content. +11.1% height, +14.3% rows."), whole=True, ms=36_000),
        beat("the-black-bars", "A film gets nothing", "A film, and two black bars", ["tall-glass", "flat-glass"], dict(
            novice="Here is a film on both. It is the same size left and right. The grey stripes at the top and the bottom of the right screen are black. If you mostly watch films, this monitor's extra height "
                   "is money for two black bars.",
            standard="A 16:9 film is as wide as the screen and 1,080 lines high on both. On the P2425E 120 lines stay black, 60 above and 60 below.",
            expert="16:9 video: identical size, 60 + 60 lines black."), whole=True),
        beat("the-buttons", "Room for the buttons", "A call, with the buttons underneath", ["tall-glass"], dict(
            novice="When somebody shows you their screen in a call, those same lines are useful again. The buttons fit below the picture. On the left they lie on top of it.",
            standard="A shared 16:9 screen leaves the same 120 lines free, and the buttons of the call fit there. On the sister they cover the picture.",
            expert="Shared 16:9 plus controls below, with no overlay."), whole=True, ms=16_000),
        beat("larger-letters", "What takes it all back", "Larger letters take it all back", ["tall-glass", "letters", "rows-tall"], dict(
            novice="Last, everything on the right is made a quarter larger. The menus grow, the rows grow, and 36 rows are left. That is fewer than the left screen shows with small letters. If you need large "
                   "letters, buy a larger screen. Try your own size under the map on the first page.",
            standard="At 125% the P2425E shows 36 rows, fewer than its sister at 100%. The gain is used up at about 110%. Whoever needs larger letters needs a larger monitor.",
            expert="125%: 36 rows. Break-even near 110%."), whole=True, ms=24_000),
    ],
)
