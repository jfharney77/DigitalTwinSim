"""The S3225QC's tour: lose the spot, get it back, and find out whom it belongs to."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-spot-follows-you"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk around a monitor that whispers in your ear from a metre away.",
            standard="Seven stops at a desk with an S3225QC, about aiming sound at a head that moves.", expert="S3225QC: head-tracked crosstalk cancellation at the desk."),
    beats=[
        beat("from-above", "A desk from above", "A desk seen from above", ["monitor", "air"], dict(
            novice="You are looking straight down. At the top is the edge of a monitor, with five loudspeakers in a strip under its screen. Below it is the air in front, in squares of ten "
                   "centimetres. The blue squares are your head.",
            standard="The monitor from above, five loudspeakers in a row, and the air in front of it in squares of 10 cm. The blue squares are a head one metre away.",
            expert="Plan view. Five drivers, 10 cm grid, listener at 1 m."), ms=20_000),
        beat("plain-stereo", "Both ears hear it", "Spatial Audio is off", ["speaker-1", "speaker-2", "your-left", "your-right"], dict(
            novice="A character in the game whispers at your left ear. The left loudspeakers play it, and it spreads through the room. Look at the two bars on the right: both ears hear "
                   "nearly the same. So the whisper comes from the screen.",
            standard="Without steering, a sound meant for the left ear reaches both: 58 to 42 in this twin's arithmetic. The brain puts it at the screen.",
            expert="Plain stereo: about 1.4 dB between the ears, no externalised cue."), whole=True, ms=20_000),
        beat("in-the-spot", "Five loudspeakers, one spot", "Switched on, and you sit still", ["speaker-3", "sensor", "air"], dict(
            novice="Now all five play together, each a slightly different version. At your left ear the versions add up. At your right ear they cancel. That only comes out right in one small "
                   "place, and you are sitting in it. Green means it works.",
            standard="Switched on, five versions of the sound add up at one ear and cancel at the other. The sums are right in a spot the size of a head. Green is a head inside it.",
            expert="Array on, cancellation at the listener, 10 dB. Green: on target."), whole=True),
        beat("a-hand-on-the-sensor", "Lose it by a hand's width", "Lean over with a hand on the sensor", ["sensor", "air", "your-left", "your-right"], dict(
            novice="Cover the little window under the screen with your hand and lean over by 20 centimetres. The yellow spot stays behind, and you are outside it. The whisper jumps back to the "
                   "screen. This is Dell's own test, and in a moment the hand comes off.",
            standard="Dell's own test: blind the sensor, move 20 cm. The spot stays where the head was and the two bars are nearly even. Next the hand comes off.",
            expert="Tracker blinded, 20 cm off axis: effect lost."), whole=True, ms=26_000,
             question=question(L, dict(novice="Suppose two people sit side by side at this monitor with the sensor working. Who hears the whisper at their ear?",
                                       standard="Two people sit side by side and the sensor works. Who gets the effect?", expert="Two seats, tracking on: who gets the cancellation?"),
                               [(dict(novice="Both, because there are five loudspeakers to share", standard="Both of them", expert="Both seats"), False),
                                (dict(novice="Only the person whose head it is following", standard="The one it is following", expert="The tracked one only"), True),
                                (dict(novice="Neither, because the two heads confuse the sensor", standard="Neither of them", expert="Neither"), False)],
                               dict(novice="All five loudspeakers are needed for one spot. There is nothing left to make a second one with.",
                                    standard="The five loudspeakers make one spot between them. The maker of the method had it working for one person at a time.",
                                    expert="All five drivers are spent on one target. The vendor describes it as single-user."))),
        beat(SIGNATURE_STEP_ID, "The spot follows you", "The hand is gone, and the spot comes to you", ["sensor", "air", "your-left", "your-right"], dict(
            novice="The hand is gone. Within a second the monitor has found your head and the spot has come to you. The bars are far apart again, and you hear the whisper at your ear. Now look "
                   "at the middle, where you sat before. It is empty. The spot didn't get wider. There is one, it goes with one head, and it leaves every other place behind.",
            standard="Uncovered, the sensor finds the head and the spot is there within a second: 91 to 9 again, 20 cm from where it was. The middle, where it was before, is ordinary air now. "
                     "The seat is moved and not widened. One head has it.",
            expert="Reacquired in under 1 s, 10 dB at the new position. The spot is steered, not enlarged: one target at a time."), whole=True, ms=36_000),
        beat("too-far-back", "It has an edge", "Push the chair back", ["best", "fading", "air"], dict(
            novice="Push the chair back to 1.40 metres, and the squares turn orange. The spot still follows, but it is weaker. The two blocks on the left show Dell's distances: best up to "
                   "1.20 metres, and fading after that.",
            standard="At 1.40 m the effect has mostly gone. Dell's best range ends at 1.20 m and its whole range at 1.50.",
            expert="1.40 m: partial. Optimum ends at 1.20 m, range at 1.50 m."), whole=True),
        beat("the-friend", "The price: one seat", "A friend pulls up a chair", ["air", "you", "friend"], dict(
            novice="Here is that second chair. Your squares are green and your friend's are blue. Your friend hears a good, ordinary monitor. For films with two people, switch the "
                   "feature off or buy something else. For one person at a desk, this is what the money is for.",
            standard="The friend, 70 cm to the side, gets 58 to 42, the same as with the feature off. For one person at a desk it is worth having. For two on a sofa it isn't. "
                     "Move the head yourself under the map on the first page.",
            expert="Second seat: plain stereo. A single-user, near-field feature."), whole=True, ms=26_000),
    ],
)
