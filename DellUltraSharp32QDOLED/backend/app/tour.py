"""The U3226Q's tour: up to the night on which every screen gets checked."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "checked-while-nobody-watched"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short visit to a studio with twelve screens, to find out what a small meter in the edge of a monitor is good for.",
            standard="Eight stops in a studio of twelve monitors that measure themselves, up to the night on which all of them are checked.", expert="U3226Q: unattended validation across a fleet."),
    beats=[
        beat("one-of-twelve", "One monitor, and its room", "A screen with a meter in its edge", ["monitor", "studio"], dict(
            novice="On the left is a monitor for color work, seen from the front. On the right is the studio it stands in, with twelve of them. All twelve should show the same red as the "
                   "same red.",
            standard="One U3226Q on the left, and on the right the studio with twelve. The twelve have to agree on what a color looks like.", expert="One unit, and a 12-seat room."), ms=20_000),
        beat("the-hidden-eye", "An eye that folds out", "How it measures itself", ["meter", "spot", "schedule"], dict(
            novice="In the lower edge sits a meter for color. It swings out over the glass, warms up for twenty minutes and looks at one small spot. The screen shows it one color after "
                   "another. No computer is needed for that.",
            standard="The meter swings out of the lower edge, warms up for 20 minutes and reads test colors at one spot. The monitor runs all of this without a computer.",
            expert="Pivoting colorimeter, 20 min warm-up, single patch, host-free.")),
        beat("they-look-fine", "They all look fine", "200 hours later, all look fine", ["studio", "list"], dict(
            novice="After five weeks of work the squares are dark. The screens still work. Dark means that nobody has checked them. Color drifts so slowly that your eyes go along with it, so "
                   "looking is no help.",
            standard="Dark squares are screens that nobody has checked. After 200 hours that is all of them, and eyes that have adapted are no help.", expert="12 of 12 unverified."), whole=True),
        beat("four-by-lunch", "Four by lunch", "Someone goes round with a meter", ["person", "studio", "list"], dict(
            novice="A colleague goes round with a meter. After four hours four squares have color, and one of them is orange: that screen was off. Eight are still dark. There is nothing "
                   "wrong with how it is done. There just isn't enough time.",
            standard="By hand it takes about an hour for each screen. After a morning four are known, one of them off, and eight are not. The method is good. The time runs out.",
            expert="Manual: 4 of 12 in 4 h."), whole=True, ms=26_000,
             question=question(L, dict(novice="Suppose all twelve screens check themselves tonight. What do you know tomorrow that you don't know now?",
                                       standard="Twelve screens check themselves overnight. What do you know in the morning that you did not know before?", expert="What does a night of self-validation buy?"),
                               [(dict(novice="That the colors are now better than anyone could get by hand", standard="That the colors are better than by hand", expert="Higher accuracy"), False),
                                (dict(novice="Which of the screens are right and which are not", standard="Which of them are within the limit", expert="Pass or fail for all units"), True),
                                (dict(novice="That the small meters in the screens are all accurate", standard="That the built-in meters are accurate", expert="Meter accuracy"), False)],
                               dict(novice="The meters tell you about the screens. They make no color better than a careful person would, and they can't vouch for themselves.",
                                    standard="You get an answer for every screen. The method is no finer than by hand, and the meters are taken at their word.",
                                    expert="Coverage, not accuracy, and no statement on the instrument."))),
        beat(SIGNATURE_STEP_ID, "Checked while nobody watched", "At night every screen checks itself", ["studio", "list", "meter", "spot"], dict(
            novice="Three in the morning, and the room is empty. On all twelve desks the little eye has swung out. Look at the squares: not one is dark any more. Ten are green, two are "
                   "orange, and nobody was there. The measuring is no better than your colleague's. It's just that it got done, on every screen, and it'll get done again.",
            standard="In standby all twelve have measured themselves. No square is dark: ten are right and two are off. Nothing about the measurement is finer than by hand. What is new is "
                     "that none was left out, and that it took no one's time.",
            expert="12 of 12 validated in standby, 2 fail, 0 h. Same method, full coverage."), whole=True, ms=36_000),
        beat("put-right", "And two are put right", "The two that are off correct themselves", ["studio", "results", "meter"], dict(
            novice="The two orange ones don't wait for you. They correct their colors in about six minutes and measure again. If that fails three times, you get a warning.",
            standard="The two that were off correct themselves in about 6 minutes and are checked again. After three failed tries there is a warning.", expert="Express recalibration, 3 attempts, then alert."),
             whole=True, ms=20_000),
        beat("the-upright-one", "Turn it, and it is skipped", "One screen stands upright", ["studio", "schedule"], dict(
            novice="One square has gone dark again. Someone turned that screen on its side, and that way the meter doesn't work. It will be skipped every night, quietly. Turn it back once in a "
                   "while.",
            standard="An upright screen can't calibrate itself, says Dell's guide, so it is skipped and becomes the one unknown in the room.", expert="Portrait unsupported: silent gap in coverage."),
             whole=True, ms=20_000),
        beat("trust-the-meter", "Somebody still has to check the meter", "Who checks the meter?", ["person", "meter", "list"], dict(
            novice="Every green square is the word of a small meter that looks at one spot. If a meter is wrong, its square stays green. So once a year a person comes with a better one and compares. "
                   "If you have a single screen and already do this every month, you don't need a monitor that does it for you.",
            standard="Green means that a screen's own meter is content. Whether the meter is right takes a better one and a person, once in a while. With one screen and good habits, this monitor "
                     "saves you little. Try your own room under the map.",
            expert="Reference the internal sensor periodically. For a single well-kept seat the feature buys little."), whole=True, ms=30_000),
    ],
)
