"""The AW2725QF's tour: up to the step where a quarter of the dots at twice the speed is half the work, and for whom it isn't."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "four-dots-act-as-one"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A look at one corner of a screen through a magnifying glass, before and after a stick is held for two seconds.",
            standard="Seven stops from the processor to the eye, through both modes of one monitor.", expert="AW2725QF: 2160p180 against 1080p360."),
    beats=[
        beat("a-screen-of-dots", "A screen is dots and pictures", "Dots and pictures", ["panel", "tenth"], dict(
            novice="The grid is a tiny corner of the screen, enlarged until each dot can be seen. The strip below is a tenth of a second. A screen is described by both: how many dots, and how many pictures in a second.",
            standard="In the middle, 64 of the panel's 8.3 million dots. Below, a tenth of a second in 36 fields. The two together describe a monitor: dots and pictures a second.",
            expert="Spatial and temporal resolution, one patch and 100 ms."), ms=20_000),
        beat("two-workers", "Two workers for every picture", "Who makes a picture", ["processor", "graphics"], dict(
            novice="Two parts of the computer make every picture. The processor works out what happens. The graphics card colours the dots. Fewer dots help the second and not the first.",
            standard="The processor works out each picture and the graphics card draws it. Only the drawing depends on the number of dots.",
            expert="CPU time per frame, GPU time per pixel."), ms=20_000, whole=True),
        beat("sunday-in-4k", "Sunday, every dot its own", "A beautiful game in 4K", ["panel", "graphics", "tenth"], dict(
            novice="On Sunday every dot shows something of its own: all yellow. Every second field below has a new picture, 180 in a second. The graphics card has its hands full.",
            standard="4K at 180 Hz: all dots yellow, a new picture in every second field. The graphics card draws 1,493 million dots a second, and its bar is full.",
            expert="2160p180, 1,493 Mpx/s."), whole=True),
        beat("hold-the-stick", "Hold the stick for two seconds", "Four dots become one", ["joystick", "panel"], dict(
            novice="On Monday the stick is held for two seconds. The picture now has a quarter of the dots. Each yellow dot has three blue neighbours that show the same as it does, so together they make one larger dot. Next, the "
                   "number of pictures will go from 180 to 360 a second.",
            standard="Two seconds on the joystick, and the picture has 1920 by 1080 dots. Each covers four on the panel, one yellow and three blue that repeat it. The rate is about to go from 180 to 360 Hz.",
            expert="2 × 2 doubling: one unique, three repeated. 360 Hz next."), whole=True, ms=26_000,
             question=question(L, dict(novice="From the sharp mode at 180 pictures a second to this one at 360: what happens to the dots the graphics card has to colour each second?",
                                       standard="From 4K at 180 Hz to 1080p at 360 Hz: what happens to the dots drawn each second?", expert="2160p180 to 1080p360: pixel rate?"),
                               [(dict(novice="They double, because there are twice as many pictures", standard="They double", expert="2×"), False),
                                (dict(novice="They are halved", standard="They halve", expert="0.5×"), True),
                                (dict(novice="They stay the same, because fewer dots and more pictures cancel out", standard="They stay the same", expert="Unchanged"), False)],
                               dict(novice="A quarter of the dots, twice as often. A quarter times two is a half.", standard="A quarter times two is a half: 746 million in place of 1,493.",
                                    expert="1/4 × 2 = 1/2."))),
        beat(SIGNATURE_STEP_ID, "Four dots act as one", "Twice the pictures", ["panel", "graphics", "tenth"], dict(
            novice="Every field of the strip is green now: 360 pictures a second. To get there the screen has given up three quarters of its picture. Look at the graphics card, whose bar has gone down to half. Four dots of the "
                   "panel do the work of one, so there is less to draw even though pictures come twice as fast. It is the same screen as on Sunday, and it has become another one.",
            standard="360 new pictures a second, one in every field. Each dot of the picture is a square of four on the panel, so three quarters of the panel repeat a neighbour. The graphics card draws half as much as "
                     "in 4K, 746 million dots a second. One monitor has become another, and the price is sharpness.",
            expert="1080p360 by doubling: 25% unique pixels, 2× frames, 746 Mpx/s, half of 2160p180."), whole=True, ms=36_000),
        beat("the-processor-is-the-limit", "The processor gets no relief", "The processor can't keep up", ["processor", "tenth"], dict(
            novice="In this game the processor is too slow. It needs four thousandths of a second for a picture, and the screen would like one every 2.8. So some fields stay dark, and 250 pictures a second is all there is. If your "
                   "games are like this, spend the money on the processor first.",
            standard="The processor needs 4 ms for a picture, and in the fast mode it would have 2.8. So 250 pictures arrive and 11 of 36 fields stay dark. No setting on the monitor changes that.",
            expert="CPU-bound: 250 fps. Neither GPU nor panel helps."), whole=True, ms=26_000),
        beat("back-to-work", "And back to 4K", "Back to 4K for work", ["panel", "second-computer"], dict(
            novice="For reading and writing the sharp mode is the right one, and only there can a second computer share the screen. If you would never leave this mode, a monitor without the other will serve you better. Try your own "
                   "games under the map on the first page.",
            standard="Text wants 4K, and a second picture is only allowed there. Whoever never leaves this mode pays for one they don't use. The processor's time can be tried under the map on the first page.",
            expert="PbP and text: 4K. No esports, no reason for dual mode."), whole=True, ms=22_000),
    ],
)
