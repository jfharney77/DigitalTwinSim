"""The P8624QT's tour: from a sharp page that nobody at the back can read, to a tenth of it that everyone can."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-letter-not-the-pixel"
_SEATS = [f"row-{i}" for i in range(1, 7)]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="Take a seat in a classroom, and find out why a very large screen is not large enough.", standard="Six stops in a classroom with an 86-inch screen, seat by seat.", expert="P8624QT: legibility by visual angle."),
    beats=[
        beat("the-room-from-above", "A classroom from above", "A screen as wide as a door is high", ["wall-screen", *_SEATS], dict(
            novice="You are looking down into a classroom. The screen hangs on the wall at the left, and six rows of seats stand in front of it. The numbers are metres from the screen.",
            standard="A classroom from above. An 86-inch screen on the left wall and six rows of five, two to nine and a half metres away.", expert="Plan view: 86-inch panel left, 6 × 5 seats out to 9.5 m."), ms=20_000),
        beat("a-rule-for-letters", "A rule for letters", "How large a letter has to be", ["reach-easy", "reach-limit", "letter"], dict(
            novice="How large must a letter be? For every metre between it and you, it needs about four and a half millimetres. The two long bars will show how far the letters reach. In a moment a whole worksheet goes up on the wall, with clean, sharp letters one centimetre high.",
            standard="A letter needs 4.4 mm for every metre to be read easily, and 2.9 at the limit. The bars will show how far that carries. Next, a whole A4 page goes up, with capitals of one centimetre.",
            expert="4.4 mm per metre comfortable, 2.9 limit. Next: A4 at full height, 10 mm caps."), whole=True, ms=28_000,
             question=question(L, dict(novice="Suppose the last row can't read that page. Would a screen of the same size with four times as many dots help?",
                                       standard="Suppose the back row cannot read the page on this 4K screen. Would an 8K screen of the same size help?", expert="Back row fails at 4K. Does 8K at the same diagonal help?"),
                               [(dict(novice="Yes, because the letters would be twice as sharp", standard="Yes, it is twice as sharp", expert="Yes, 2× linear resolution"), False),
                                (dict(novice="No, because the letters would be just as small", standard="No, the letters stay the same height", expert="No, same visual angle"), True),
                                (dict(novice="A little, for the rows in the middle", standard="Yes, but only for the middle rows", expert="Only mid-room"), False)],
                               dict(novice="More dots make the edges finer and not the letter taller. From nine metres the edges can't be seen anyway.",
                                    standard="The height of the letter decides, and it is the same on both screens. Even from the first row one dot is already smaller than a good eye can separate.", expert="Cap height is unchanged; pitch is already sub-arcminute at 2 m."))),
        beat(SIGNATURE_STEP_ID, "The letter, not the dots", "The whole page on the wall", [*_SEATS, "reach-easy", "dots"], dict(
            novice="Here is the whole page. Look at the seats: one green row, and five orange ones. Now look at the green bar. It ends at 2.3 metres, just behind the first row. The box at the bottom says that each capital is twenty dots high, so it is drawn beautifully. It is simply a centimetre tall. The last row "
                   "sits four times as far away as the green bar reaches.",
            standard="The whole page is up, and one row of six can read it. A capital has 20 dots, so the drawing is clean. But 10 mm carries 2.3 m with ease and 3.45 at the limit, and the second row sits just beyond that. What runs out is the height of the letter, and not the screen's sharpness.",
            expert="5 of 30. 20 px caps, so sampling is fine; 10 mm subtends 15 arcmin only to 2.3 m. Angle-bound."), whole=True, ms=36_000),
        beat("twice-as-large", "Zoom in, lose half", "Twice as large", [*_SEATS, "worksheet"], dict(
            novice="The teacher makes everything twice as large. Three more rows can read, and half of the page is gone from the wall. The dark cells at the bottom left show it.",
            standard="Twice the size brings three more rows, two of them with effort, and costs half of the page.", expert="2×: 20 of 30 at or above the limit, 50% of the page."), whole=True, ms=20_000),
        beat("one-exercise", "Everyone reads, one exercise", "Five times, and one exercise at a time", [*_SEATS, "worksheet", "letter"], dict(
            novice="Now all thirty seats are green, and a tenth of the page is left. This is the price of a deep room. Either somebody pushes the page about, or somebody writes a page that is meant for a wall.",
            standard="Every seat reads easily, with a tenth of the page on the wall. That is the price: scroll, or write the page for the wall, about fifteen lines of it.", expert="5×: 30/0/0 at 10%. Author for the wall instead: about 15 lines at 41 mm caps."), whole=True, ms=24_000),
        beat("what-size-buys", "What the larger screen buys", "The same on a smaller screen", ["wall-screen", "row-5", "row-6"], dict(
            novice="A 55-inch screen next door shows the same piece of the page, and only the last two rows turn yellow. So the larger screen buys two rows in a deep room, and nothing in a short one. Try your own room under the map on the first page.",
            standard="With 55 inches and the same crop, the last two rows go from easy to effort. That is what the larger screen is worth here. In a short room it is worth less. Try the sizes, and 8K, under the map on the first page.",
            expert="55-inch, same crop: rows 5 and 6 drop to the limit band. Diagonal buys range, pixels don't."), whole=True, ms=24_000),
    ],
)
