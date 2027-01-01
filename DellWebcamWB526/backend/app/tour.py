"""The WB526's tour: down to the paper, up to the straight and blurred far edge, and back to you."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "straight-but-not-sharper"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short call in which a sheet of paper is shown, to find out what a camera can't put back.",
            standard="Seven stops with a webcam that bows: to the desk, through the software, and back to you.", expert="WB526 Document View: resolution budget under a perspective warp."),
    beats=[
        beat("on-the-monitor", "A camera on a monitor", "A camera on top of the monitor", ["camera", "camera-sees"], dict(
            novice="This is a webcam and the call around it, drawn as blocks. On the left are the camera and what it can look at. On the right are two pictures: the one it takes, and the one the "
                   "others get.",
            standard="The WB526, on top of a monitor. On the left is what it can look at, and on the right the picture it takes and the picture that is sent.",
            expert="WB526, scene left, frames right."), ms=20_000),
        beat("one-eye", "One lens, two things to see", "It can look at you or at the desk", ["person", "paper", "camera"], dict(
            novice="It has one lens. Level, it looks at you. Tipped forward, it looks at the desk. It can't do both.",
            standard="Level, it sees you. Tipped by about 60 degrees, it sees the desk. There is one lens, so it is one or the other.",
            expert="One lens: presenter or document."), ms=18_000),
        beat("the-call", "The others see you", "The call begins", ["person", "camera", "others-see"], dict(
            novice="The call begins, and the blue squares are you. The drawing you want to show lies on the desk, where nobody can see it.",
            standard="An ordinary call. You are in blue, and the drawing on the desk is out of sight.",
            expert="0° tilt, presenter in frame."), whole=True, ms=18_000),
        beat("a-road-into-the-distance", "The camera bows", "The camera is tipped forward", ["paper", "camera", "camera-sees", "tilt"], dict(
            novice="Now it looks down. The paper is there in yellow, and it looks like a road into the distance, wide in front and narrow at the back. The far edge has only half as many points as the "
                   "near one. And you are gone.",
            standard="Tipped down, it has the sheet at a slant. The far edge is half as wide as the near one, so it has half as many points. You are out of the picture.",
            expert="Trapezoid, 2:1 near to far. Presenter out."), whole=True, ms=26_000,
             question=question(L, dict(novice="The program will now pull the sheet straight, so that the far edge is as wide as the near one. What happens to the small print back there?",
                                       standard="The sheet is about to be pulled straight. What happens to the small print at the far edge?", expert="After the warp, detail at the far edge is:"),
                               [(dict(novice="It gets as clear as the print in front, because the slant is gone", standard="It gets as clear as the near edge", expert="Restored to near-edge level"), False),
                                (dict(novice="It gets larger, and stays as blurred as it was", standard="It gets larger and no clearer", expert="Upscaled, not added"), True),
                                (dict(novice="It is cut off, because there is too little of it", standard="It is left out", expert="Cropped"), False)],
                               dict(novice="The program can only spread out the points the camera has. It can't know what the camera didn't see.",
                                    standard="Straightening spreads the measured points over a larger space. It adds none.", expert="A warp resamples; it adds no information."))),
        beat(SIGNATURE_STEP_ID, "Straight, large and no sharper", "Four corners, and the sheet is straight", ["camera-sees", "software", "others-see", "measured", "sent"], dict(
            novice="Four dots on the corners, and the sheet lies straight in front of everybody. Now look at the two bars at the bottom. The upper one, what the camera has, hasn't moved. The lower one, what is "
                   "sent, is more than twice as long. The difference is filled in. In the orange rows at the top every point of the camera has to do the work of two or more.",
            standard="The sheet is straight and fills most of the picture. The camera has 1.29 million points of it, exactly as before, and 2.95 million are sent. The orange rows, the far edge, are "
                     "stretched to twice their width or more: large, and as blurred as they were.",
            expert="1.29 Mpx in, 2.95 out. Far rows upsampled 2× or more: bigger, same detail."), whole=True, ms=36_000),
        beat("a-hand", "What is left of you", "A hand points at a line", ["paper", "others-see"], dict(
            novice="You point at a line, and the dark shape on the sheet is your hand. It is all the others see of you. If the sheet slips now, the corners have to be marked again.",
            standard="A hand is all that is left of you, and it covers an eighth of the sheet. Move the paper and the corners have to be set again.",
            expert="1/8 occluded; any move means recalibrating."), whole=True, ms=20_000),
        beat("back-to-you", "Back to you, without the paper", "Tipped back up", ["person", "camera", "others-see"], dict(
            novice="Tip it back and you are there again, without the drawing. To show both, use a second camera. To make small print clear, bring the sheet closer before you mark the corners. Try it in the panel "
                   "under the map on the first page.",
            standard="Level again, you are back and the drawing is gone. For both at once you need a second camera. For small print, bring the sheet closer before you set the corners. The panel under the map "
                     "shows how much that does.",
            expert="Second camera for both. For legibility, fill the frame before the warp."), whole=True, ms=24_000),
    ],
)
