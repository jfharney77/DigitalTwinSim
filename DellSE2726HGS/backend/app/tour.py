"""The SE2726HGS's tour: up to the step where no picture is finished, and what the cure leaves behind."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "never-quite-there"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk into one point of a screen, to find out why a very fast monitor can leave a shadow behind things that move.",
            standard="Six stops at one point of a 240 Hz screen: a clock that doesn't wait, and a knob with three settings.", expert="SE2726HGS: frame time against response time, and overshoot."),
    beats=[
        beat("one-point", "One point of two million", "One point, made enormous", ["point", "backlight"], dict(
            novice="The tall box is one point of the screen, drawn enormous. Behind it is a lamp that is always on. In the box is a drop of liquid crystal. As it turns, it lets "
                   "more light through or less.",
            standard="One point of the screen, enlarged. A light behind it is always on, and a liquid crystal turns to let it through or hold it back.", expert="One LC pixel over a constant backlight."), ms=20_000),
        beat("the-clock", "A clock that doesn't wait", "Pictures come on a clock", ["computer", "picture-time", "pictures"], dict(
            novice="The computer sends 240 pictures a second, and each has its own small square on the right. That leaves four thousandths of a second for each. Nobody asks the points "
                   "whether they are ready.",
            standard="240 pictures a second make 4.17 ms for each. The next one starts on time, whatever the points are doing.", expert="4.17 ms a frame, open loop."), whole=True, ms=20_000),
        beat("plenty-of-time", "At the office there is plenty of time", "An office picture, 60 a second", ["fast", "point", "picture-time"], dict(
            novice="In the office only sixty pictures come in a second. The setting is the gentlest, called Fast, in which a point needs five thousandths of a second to turn. "
                   "The bar at the top is less than a third full. Then the point rests, and the picture is right. In a moment there will be 240 pictures and not sixty.",
            standard="At 60 Hz a point has 16.7 ms and needs 5. It is done early and rests. Now the same setting is kept, and the rate goes up to 240, with 4.17 ms for each picture.",
            expert="60 Hz: 5 of 16.7 ms. Next: 240 Hz, same overdrive."), whole=True, ms=26_000,
             question=question(L, dict(novice="At 240 pictures a second, with points that need five thousandths of a second: how many of the 240 pictures are fully drawn, if every point changes?",
                                       standard="240 Hz, 5 ms to turn, and every point changes each time. How many of the 240 pictures are fully drawn?", expert="240 Hz, 5 ms GtG, full change: settled frames?"),
                               [(dict(novice="All 240, because the monitor is made for that many", standard="All 240", expert="240"), False),
                                (dict(novice="200, because five thousandths fit two hundred times into a second", standard="200, because 5 ms fit into a second 200 times", expert="200"), False),
                                (dict(novice="None, because each one is replaced before it is finished", standard="None", expert="0"), True)],
                               dict(novice="The pictures don't wait their turn. Each has four thousandths of a second, needs five, and is then replaced.",
                                    standard="Pictures don't queue. Each one has 4.17 ms and needs 5, so each is replaced before it is complete.", expert="No queueing: 4.17 < 5 for every frame."))),
        beat(SIGNATURE_STEP_ID, "Never quite there", "240 a second, and never finished", ["point", "picture-time", "pictures", "shadow"], dict(
            novice="The tall box isn't full. The drop has come five sixths of the way when the next picture calls it somewhere else. Every square on the right is orange, all 240 of them. The "
                   "monitor keeps its promise and shows every picture, and not one of them is ever what it should be. You see it as a shadow behind the ball.",
            standard="A point gets 4.17 of the 5 ms it needs and is about 83% of the way when the next picture arrives. That holds for all 240. Every picture is shown, none is ever complete, "
                     "and the setting that does this is called Fast. The eye sees a shadow behind what moves.",
            expert="83% reached at frame end, 0 of 240 frames settled. The panel refreshes at 240 Hz and resolves none of it in full."), whole=True, ms=36_000),
        beat("a-harder-push", "A harder push", "Super Fast", ["super-fast", "point", "pictures"], dict(
            novice="The menu has a cure. Super Fast pushes the drop harder, and it is done in three thousandths. The squares turn green. The shadow is short now.",
            standard="Super Fast needs 3 ms. All 240 pictures are complete, each for a little over a millisecond.", expert="3 ms: 240 of 240 settled, 28% of the time."), whole=True, ms=18_000),
        beat("past-the-mark", "Too hard a push", "The smallest number on Dell's page", ["extreme", "point", "seam"], dict(
            novice="The hardest push gives the smallest number on Dell's page, half a thousandth of a second. But now the drop swings past its mark, and the ball gets a bright line along "
                   "its edge. One fault has been traded for another. If you only read and write, none of this concerns you, because a still page is always finished.",
            standard="Extreme reaches 0.5 ms at its best, and it swings past the mark. Dell's guide speaks of minor visual artifacts. The best setting lies between the shadow and the seam, "
                     "and only your eye can find it. Try the settings under the map on the first page.",
            expert="0.5 ms minimum at max overdrive, with overshoot. Pick by eye; irrelevant for static content."), whole=True, ms=28_000),
    ],
)
