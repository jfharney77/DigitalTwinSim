"""The WB5023's tour: up to the last zoom that costs nothing, and past it."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-first-zoom-is-free"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a webcam, to find out how it can follow you without moving, and what that costs.",
            standard="Seven stops through a webcam that follows a face, up to the zoom where it runs out of real pixels.", expert="WB5023: crop range against output size."),
    beats=[
        beat("nothing-turns", "Nothing in here turns", "A camera with nothing in it that turns", ["you", "lens", "clip"], dict(
            novice="At the top left are you and the lens of a webcam. The clip can be tilted by hand. Apart from that nothing moves, and still this camera promises to keep you in the "
                   "middle of the picture.",
            standard="A fixed lens on a clip that tilts by hand. The WB5023 promises to follow you all the same, and it has to do that inside the picture.",
            expert="Fixed optics, digital framing."), ms=20_000),
        beat("more-than-needed", "More picture than the call needs", "The picture is bigger than the call", ["sensor", "frame"], dict(
            novice="Both grids use squares of the same size. The camera's picture has 400 of them. The frame that goes out over the call has only 225. The difference is what the camera "
                   "has to play with.",
            standard="The camera sees 2,560 × 1,440 points and a Full HD call sends 1,920 × 1,080. In squares of the same size that is 400 against 225.",
            expert="3.69 MP captured, 2.07 MP sent."), whole=True),
        beat("no-room-to-move", "Everything in view, no room to follow", "The whole view, shrunk to fit", ["sensor", "cut", "frame"], dict(
            novice="Without zoom the whole picture is used. The camera can't follow you now, because the piece it cuts out is as large as the picture itself. To follow, it has "
                   "to come closer.",
            standard="At 1 time the cut fills the picture and can't move. Following needs a smaller cut.", expert="1×: zero pan range."), whole=True, ms=20_000),
        beat("the-cut-follows", "You lean, and the cut goes along", "You lean aside, and the cut goes with you", ["you", "sensor", "zoom"], dict(
            novice="You lean to one side. The yellow piece gets a little smaller and slides after you. That is all there is to auto framing. The others on the call see you "
                   "in the middle again, and every pixel they get is still real.",
            standard="At 1.25 times the cut is 2,048 × 1,152 points and can slide. It is still larger than the frame, so nothing is lost.", expert="1.25×: crop pans, still oversampled."),
             whole=True, ms=26_000,
             question=question(L, dict(novice="Your call goes out at 1,920 × 1,080. How far can this camera zoom in before it has to make pixels up?",
                                       standard="On a 1,920 × 1,080 call, how far does the zoom go before pixels are made up?", expert="1:1 point at 1080p out?"),
                               [(dict(novice="Not at all, because digital zoom is always fake", standard="Not at all", expert="1×, no headroom"), False),
                                (dict(novice="Up to 1.33 times, where the cut is as large as the frame", standard="1.33 times", expert="1.33×"), True),
                                (dict(novice="Up to 4 times, because that is what it says on the box", standard="4 times", expert="4×, as specified"), False)],
                               dict(novice="The picture is 1,440 lines high and the call needs 1,080. Divide the two and you get 1.33.",
                                    standard="1,440 lines divided by 1,080 is 1.33. Up to there the cut has a point for every pixel.", expert="1,440 / 1,080."))),
        beat(SIGNATURE_STEP_ID, "The first zoom is free", "1.33 times: exactly enough", ["cut", "sensor", "frame"], dict(
            novice="Now count again. The yellow piece on the left has 225 squares, fifteen by fifteen, and the frame on the right has just as many. Each point becomes one pixel. "
                   "The camera has come a third closer and followed you, and it has not made up a single pixel. One hair further and it would have to.",
            standard="At 1.33 times the cut is 1,920 × 1,080, the same as the frame. Every point becomes a pixel, and none is made up. This much following costs nothing. It "
                     "is also the end of what is free.",
            expert="1.33×: 1:1. Everything up to here is lossless, everything after is upscaled."), whole=True, ms=36_000),
        beat("filled-in", "Then the filling in begins", "Twice, by hand", ["frame", "resizer", "cut"], dict(
            novice="At twice the zoom the yellow piece is down to 100 squares. The frame still needs 225, so the software fills the orange ones with colors from next door. Your face "
                   "gets larger. It doesn't get any clearer.",
            standard="At 2 times, 56% of the frame is orange: worked out from its neighbors. The face is larger and holds no more detail.", expert="2×: 44% native, soft."),
             whole=True),
        beat("one-in-nine", "One pixel in nine", "Four times, as far as it goes", ["sensor", "zoom", "frame"], dict(
            novice="The box says 4 times zoom, and here it is. One pixel in nine is real. If you want to look larger, move the chair or the camera. If your calls or films use all "
                   "of the camera's picture, there was no free zoom to begin with.",
            standard="At 4 times one pixel in nine came from the lens. Moving closer beats every step past 1.33. A call at the full 2,560 × 1,440 has no free zoom at all. Try your own "
                     "under the map.",
            expert="4×: 11% native. At 1440p out the lossless range is zero."), whole=True, ms=28_000),
    ],
)
