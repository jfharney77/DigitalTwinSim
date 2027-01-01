"""The WH527's tour: two ways of keeping sound out, and what falls between them."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .facts import BANDS
from .leveling import L

SIGNATURE_STEP_ID = "the-gap-is-where-words-are"
_BARS = [f"band-{b}" for b in BANDS]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a headset that cancels noise, to find out which sounds it can remove and which it can't.",
            standard="Six stops through an on-ear headset with noise cancelling, one sound at a time.", expert="WH527: ANC and passive attenuation by octave."),
    beats=[
        beat("the-headset", "An office headset, cut open", "One ear cup, cut open", ["cup", "cable"], dict(
            novice="On the left is one side of the headset, cut open. It rests on the ear, and it gets its power from the computer through the cable. Dell gives no figures for "
                   "how much noise it removes, so the numbers on the right were measured on similar headsets.",
            standard="The WH527 rests on the ear and is powered by its cable. Dell publishes no figures for its cancelling. The ones here belong to similar products that "
                     "were measured.",
            expert="WH527, on-ear, bus powered. Attenuation data are proxies."), ms=22_000),
        beat("low-to-high", "Sound from low to high", "Sound, sorted from low to high", ["sound-out", *_BARS], dict(
            novice="On the right, sound is sorted into eight bands. Low sounds, such as a hum, are on the left. High sounds, such as a hiss, are on the right.",
            standard="Eight bands of sound from 63 Hz to 8 kHz, each twice as high as the last.", expert="Octaves, 63 Hz to 8 kHz."), ms=18_000),
        beat("mirror-image", "A sound and its mirror image", "Cancelling: a sound and its mirror image", ["mic-outside", "mic-inside", "chip", "speaker"], dict(
            novice="Microphones hear the noise. The chip works out its mirror image, and the speaker plays it, so that the two cancel. That takes a moment. A steady sound is still "
                   "the same a moment later, and a sudden one is not.",
            standard="The chip answers each sound with its mirror image, a moment late. That is no trouble for a steady hum. It is for a sound that is quick or keeps changing.",
            expert="Anti-phase playback with finite latency: fine for stationary LF only."), ms=24_000),
        beat("the-fan-goes", "The fan disappears", "The fan in the ceiling", ["sound-out", "chip", "sound-in", "band-63", "band-125", "band-250"], dict(
            novice="A fan hums in the ceiling. Its sound fills the three lowest bands, and the electronics quiet all three, in yellow. Hardly anything of it reaches the ear.",
            standard="A fan's hum lies in the three lowest bands. The electronics take 19 to 26 decibels off each, and hardly anything is left.",
            expert="Fan, 63 to 250 Hz: 19 to 26 dB off."), whole=True, ms=24_000,
             question=question(L, dict(novice="The headset is on in an open office, with cancelling on. Which sound do you still hear best?",
                                       standard="Cancelling is on in an open office. Which sound is still clearest?", expert="ANC on, open plan: what remains?"),
                               [(dict(novice="The ventilation, because it never stops", standard="The ventilation", expert="HVAC"), False),
                                (dict(novice="The person talking at the next desk", standard="The voice at the next desk", expert="Nearby speech"), True),
                                (dict(novice="The traffic outside, because it is the loudest", standard="The traffic outside", expert="Traffic"), False)],
                               dict(novice="Ventilation and traffic are mostly low and steady, which is what the electronics are good at. A voice is higher and changes all the time.",
                                    standard="Ventilation and traffic are low and steady, and the electronics remove them. A voice reaches into the bands in between.",
                                    expert="HVAC and traffic are LF. Speech extends to 1 to 2 kHz."))),
        beat(SIGNATURE_STEP_ID, "The gap is where the words are", "The colleague at the next desk", ["sound-out", "sound-in", *_BARS], dict(
            novice="A colleague is on the telephone. Look at the two short orange bars in the middle. The electronics are too slow for these sounds, and the cushion is too thin. Of "
                   "the four bands that a voice fills, these two come through, and much of what makes one word different from another lies in them. The voice is weaker, and "
                   "you can still follow it. With the hum gone there is also nothing left to cover it.",
            standard="A voice fills four bands and two get through, at 1 and 2 kHz. The electronics end below them, and the cushion begins above. In tests of speech the most important "
                     "bands for words lay at 1,370 and 1,600 Hz, in this gap. And since the hum has gone, the voice stands out more than before.",
            expert="1 and 2 kHz octaves under 10 dB, exactly where band importance peaks (1,370 and 1,600 Hz). Less masking, too."), whole=True, ms=38_000),
        beat("without-the-cable", "What the price leaves out", "The cable is pulled out", ["cable", "chip", "cushion"], dict(
            novice="Pull out the cable and the cancelling stops, because there is no battery. The hum is back and only the cushion works. So this is a headset for a desk near a "
                   "fan. Against voices, quiet music or a closed door does more.",
            standard="Without the cable there is no cancelling. The WH527 suits a desk beside something that hums. Against talk, music without words or a closed door does more. Try "
                     "other sounds under the map on the first page.",
            expert="No bus power, no ANC. Right for steady LF at a desk; use masking or a door for speech."), whole=True, ms=26_000),
    ],
)
