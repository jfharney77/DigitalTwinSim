"""The AW3226Q's tour: up to the evening when both screens show the same 40 pictures, and the one when they don't."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-same-forty-on-both"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk between two screens, to find out when a faster one shows you more.",
            standard="Seven stops between a 165 Hz screen and a 240 Hz one, counting pictures.", expert="165 Hz against 240 Hz at 4K, by frame count."),
    beats=[
        beat("two-screens", "Two screens, one second each", "One second, cut into places", ["this-screen", "fast-screen"], dict(
            novice="Here are two gaming screens of the same size. Each square is one chance to show a new picture, and each screen is drawn as one second. The left one, the one "
                   "this page is about, has 165 squares. The right one has 240 and costs 350 dollars more.",
            standard="Two 32-inch 4K screens from one maker, each drawn as one second. The AW3226Q on the left has 165 places for a new picture. The AW3225QF has 240, and "
                     "costs $350 more.",
            expert="AW3226Q, 165 Hz, and AW3225QF, 240 Hz, one cell a refresh. $350 apart."), ms=22_000),
        beat("the-card-draws", "The pictures come from the middle", "Somebody has to draw the pictures", ["card", "game"], dict(
            novice="A screen can't invent pictures. They come from the graphics card in the middle, a part inside the computer. It has to work out more than eight million dots for "
                   "each one. An elaborate game takes it longer than a simple one.",
            standard="Every picture is drawn by the graphics card in the middle, 8.3 million dots at a time. The game decides how long that takes.",
            expert="GPU-bound: 8.3 MP a frame."), whole=True),
        beat("at-the-desk", "Sixty while you work", "Work at the desk", ["this-screen", "fast-screen", "card"], dict(
            novice="Moving through a letter makes about 60 new pictures a second. Yellow squares show the ones you saw. Both screens have squares to spare. Tonight comes a new "
                   "game, and it is so heavy that the card makes only 40 pictures a second.",
            standard="Desk work brings about 60 pictures a second, in yellow on both sides. Tonight's game is much heavier: the card will manage about 40.",
            expert="60 fps at the desk. Next: a 40 fps title."), whole=True, ms=25_000,
             question=question(L, dict(novice="The game runs at 40 pictures a second. How many more will the faster screen show than this one?",
                                       standard="At 40 pictures a second, how many more does the 240 Hz screen show than this one?", expert="At 40 fps: extra frames shown at 240 Hz?"),
                               [(dict(novice="75, because it has 75 more squares", standard="75", expert="75, the Hz gap"), False),
                                (dict(novice="None, because there are only 40 to show", standard="None", expert="Zero"), True),
                                (dict(novice="200, because 240 less 40 is 200", standard="200", expert="200, the idle slots"), False)],
                               dict(novice="The computer made 40 pictures, and that is all there is to show on any screen.",
                                    standard="A screen can only show what was drawn. Both show 40.", expert="Frames shown = min(fps, Hz)."))),
        beat(SIGNATURE_STEP_ID, "The same forty on both", "A heavy game: the same 40 on both", ["this-screen", "fast-screen", "price-gap"], dict(
            novice="Count the yellow squares. There are 40 on the left and 40 on the right. They are the same pictures. The right screen has 200 squares with nothing in them, and the "
                   "left one has 125. For this game, the 350 dollars more would have bought empty squares.",
            standard="Forty yellow squares on each side, and they are the same pictures. The 240 Hz screen leaves 200 places empty, this one 125. In a game like this the extra $350 "
                     "buys places that nothing fills.",
            expert="40 = 40. 200 idle refreshes against 125. The premium buys nothing you can count here."), whole=True, ms=34_000),
        beat("with-tricks", "Even with help", "The card helps itself", ["tricks", "card", "this-screen"], dict(
            novice="The card can enlarge smaller pictures and make up others in between. Say it gets to 110. The left screen still has room for all of them.",
            standard="With upscaling and pictures made up in between, say 110. That is smoother, and it is still under 165.",
            expert="Upscaling and frame generation to about 110 fps: still below the cap."), whole=True, ms=20_000),
        beat("where-it-loses", "Where this is the wrong screen", "A light, quick game: 75 are lost", ["this-screen", "beyond", "fast-screen"], dict(
            novice="Now a light game, and the card makes 240 pictures a second. The left screen is full. The 75 blue squares are pictures it had to leave out. If you play this kind of "
                   "game every evening, buy the other one.",
            standard="In a light game the card makes 240. This screen fills up at 165, and the 75 in blue appear only on the faster one. Whoever plays mainly this should pay for "
                     "the 240 Hz.",
            expert="240 fps: 75 frames, 31%, dropped here. Esports players want the 240 Hz panel."), whole=True, ms=28_000),
        beat("what-is-left", "What the faster one always has", "In the evening a film", ["this-screen", "fast-screen"], dict(
            novice="A film has only 24 pictures, so both are the same again. To be fair, the faster screen also draws each single picture a little sooner, by about two thousandths of a "
                   "second. Before you buy, look up how many pictures your computer makes in the games you play.",
            standard="A film's 24 pictures are the same on both. One small edge stays with the faster screen at any speed: it finishes each picture 1.9 ms sooner. "
                     "Look up your own games' numbers before choosing.",
            expert="24 fps: equal. The 240 Hz panel keeps a 1.9 ms scanout edge throughout. Check your own fps first."), whole=True, ms=26_000),
    ],
)
