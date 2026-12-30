"""One ear cup of the WH527 cut open, and eight bands of sound with a bar for each.

The bars stand under the band of the strip above them and over that of the strip below.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .engine import FULL_DB, hz
from .facts import BANDS, FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


#: The strips and the bars share one ruler.
_X, _W = 49.0, 49.0
_PITCH = (_W - 1.2) / len(BANDS)

_WHAT = {
    63: "The deepest hum, felt as much as heard.", 125: "The hum of a fan or a transformer.", 250: "The upper part of a hum and the lowest part of a voice.",
    500: "The body of a voice, and the rumble of traffic.", 1000: "The middle of a voice. Words begin to be clear here.",
    2000: "The part of a voice where many consonants lie.", 4000: "The sharp edge of an s or of a keyboard.", 8000: "Hiss.",
}


def _band(i: int, b: int) -> IdeaRegion:
    return _r(f"band-{b}", "band", hz(b), (round(_X + 0.6 + _PITCH * i + 0.45, 3), 15, round(_PITCH - 0.9, 3), 25), dict(
        novice=f"{_WHAT[b]} The bar shows how much is taken off this band, in decibels, and a full bar is {FULL_DB}. Yellow means the electronics did most of it, blue the "
               "cushion. Orange means that less than 10 decibels went, so the band still gets through. A 0 means that the measurements list nothing for it.",
        standard=f"{_WHAT[b]} Bar: decibels taken off, {FULL_DB} at the top. Yellow is the electronics, blue the cushion, and orange means less than 10 dB. The figures are "
                 "those of similar headsets, and 0 means that nothing was listed.",
        expert=f"{hz(b)} octave. {_WHAT[b]} Attenuation, ANC plus passive, proxy data."), gauge="up")


REGIONS = [
    _r("cup", "cup", "One ear cup, cut open", (2, 2, 42, 38), dict(
        novice="One side of the headset, cut open. The top faces the room and the bottom rests on the ear. The other side is built the same way.",
        standard="One of the two ear cups, with the room above and the ear below. It rests on the ear and doesn't enclose it.",
        expert="On-ear cup in section; ambient at the top, ear at the bottom.")),
    _r("mic-outside", "mic", "Outer microphone", (11, 5.6, 24, 7.6), dict(
        novice="It listens to the room, so the chip learns of a noise a moment before the noise gets to the ear.",
        standard="It hears the noise before it reaches the ear, which gives the chip a head start.", expert="Feedforward mic."), parent="cup"),
    _r("chip", "chip", "Chip", (18, 17.4, 10, 9.6), dict(
        novice="A tiny computer. It turns the noise it hears into the mirror image that cancels it.",
        standard="It works out the opposite of the noise. The time this takes is what limits it to low sounds.", expert="ANC DSP."), parent="cup"),
    _r("speaker", "speaker", "Speaker", (32, 17.4, 10, 9.6), dict(
        novice="The same speaker plays your music, the other person's voice and the sound that cancels the noise.",
        standard="A 4 cm speaker. It plays the call and the cancelling sound together.", expert="40 mm driver."), parent="cup"),
    _r("mic-inside", "mic", "Inner mic", (4, 17.4, 10, 9.6), dict(
        novice="A second microphone. It listens next to the ear, to what is left of the noise, and tells the chip how well it is doing.",
        standard="It hears what is left over at the ear, and the chip corrects itself with it. Having both microphones is what \"hybrid\" means.", expert="Feedback mic."), parent="cup"),
    _r("cushion", "cushion", "Cushion, resting on the ear", (4, 30, 38, 8), dict(
        novice="A soft ring that rests on the ear. It works like a thin wall. High sounds stay outside, and low sounds go through. It needs no power.",
        standard="The cushion blocks high sounds without power. Because it rests on the ear and does not close around it, it does less than a large over-ear one.",
        expert="On-ear pad: passive loss from about 2 kHz up."), parent="cup"),
    _r("cable", "cable", "USB-C cable", (2, 44, 13, 10), dict(
        novice="Two metres of cable to the computer. It brings the sound and the power. Without it nothing electronic in the headset works.",
        standard="A 200 cm USB-C cable with an adapter for the older plug. It carries sound and power, and the headset has no battery.", expert="2 m USB-C, bus power.")),
    _r("buttons", "cable", "Buttons on the cable", (16.5, 44, 13, 10), dict(
        novice="Buttons for volume, for answering a call, for muting, and for switching the noise cancelling on and off.",
        standard="Controls on the cable: volume, answer, mute and the mode of noise cancelling.", expert="Inline remote: volume, call, mute, ANC.")),
    _r("arm-mic", "mic", "Microphone on the arm", (31, 44, 13, 10), dict(
        novice="The microphone for your own voice. It also removes noise, but for the person you are talking to. It does nothing for what you hear yourself.",
        standard="It picks up your voice and leaves out the office for the person at the other end. That is a separate thing from the quiet at your own ear.",
        expert="Boom mic, beamforming, transmit-side noise suppression.")),
    _r("sound-out", "sound", "The sound in the room", (_X, 2, _W, 10), dict(
        novice="Not a part of the headset. The yellow squares show which of the eight bands a sound fills, from low on the left to high on the right.",
        standard="Drawn here, not a part: which bands the sound outside fills, low on the left.", expert="Source spectrum by octave."), grid=[len(BANDS), 1]),
    *[_band(i, b) for i, b in enumerate(BANDS)],
    _r("sound-in", "sound", "What still reaches the ear", (_X, 44, _W, 10), dict(
        novice="Not a part of the headset. Orange squares are bands that get through to the ear. Dark squares are bands that are quiet or were never there.",
        standard="Drawn here, not a part: the bands of that sound that get past both the electronics and the cushion.", expert="Residual by octave."), grid=[len(BANDS), 1]),
]

ANATOMY = IdeaAnatomy(
    id="wh527", name="Dell Pro 5 Wired ANC Headset", tagline="WH527, an on-ear office headset with noise cancelling and a USB-C cable",
    height=56, left_caption="The headset: one ear cup, the cable and the arm", right_caption="Sound: low on the left, high on the right",
    kind_labels={"cup": "ear cup", "mic": "microphones", "chip": "chip", "speaker": "speaker", "cushion": "cushion", "cable": "cable and buttons",
                 "sound": "a sound, not a part", "band": "bands of sound"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is an office headset that makes noise go away. It has two ways of doing it, and they work on different sounds. Electronics listen to a noise and play its "
               "mirror image, and that works for low, steady sounds such as a fan. The cushion on the ear keeps out high sounds such as a hiss. Between low and high there "
               "is a gap where neither does much. Speech is understood in that gap, so the fan disappears and the person at the next desk does not. Dell gives no figures, "
               "so the numbers here were measured on similar headsets.",
        plain="An office headset with noise cancelling. Its electronics remove low hums and its cushion blocks high hiss. Sounds in between get through, and that is where words "
              "are. The numbers come from similar headsets, because Dell gives none.",
        standard="The WH527 is a wired on-ear headset for a desk. Its electronics cancel low, steady sounds and its cushions block high ones. In a headset of this kind the bands at "
                 "1 and 2 kHz fall between the two, and that is where speech is clearest. So a fan vanishes and a colleague's words come through. Dell publishes no figures for "
                 "this, and the ones here were measured on other products.",
        technical="On-ear, hybrid ANC, USB powered. With proxy curves, ANC gives 17 to 26 dB up to 500 Hz and the pad 21 dB or more from 4 kHz. At 1 and 2 kHz the sum stays "
                  "under 10 dB, and speech band importance peaks there.",
        expert="Hybrid ANC on-ear, bus powered. ANC to 500 Hz, passive from 4 kHz, 1 to 2 kHz open. Proxy data, no WH527 curve exists."),
    stats=[Stat(label="Price", value="$99.99"), Stat(label="Worn", value="on the ear"), Stat(label="Weight", value="about 185 g"), Stat(label="Cable", value="200 cm, USB-C"),
           Stat(label="Microphones", value="five"), Stat(label="Battery", value="none"), Stat(label="Noise taken off", value="no figure from Dell")],
)
