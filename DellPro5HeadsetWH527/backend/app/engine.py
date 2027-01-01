"""Eight bands of sound, and who quiets each: the electronics, the cushion or nobody.

Each band goes to whoever takes off more, once the two together take off enough.
The dB come from two measured products (``facts.py``) and never from a step.
"""

from __future__ import annotations

from math import log2

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BANDS, CUSHION_POINTS, ELECTRONICS, FAN, HISS, QUIET_DB, VOICE
from .leveling import L

ACT_PHASE = "quiet"
ACT_TITLE = "Put it on in an office, and see which sounds are left"
INTRO = L(
    novice="A headset that cancels noise makes an office quiet, and yet you can still follow what the person at the next desk is saying. This twin shows why. Two different "
           "things in the headset keep sound out. One is good at low sounds and the other at high ones. There is a gap between them, and much of what makes words "
           "clear lies in that gap.",
    standard="The WH527 keeps noise out in two ways. Its electronics cancel low sounds, and its cushions block high ones. Between the two is a gap at 1 and 2 kHz, "
             "where much of what makes speech clear lies. Dell gives no figures, so the twin uses those of similar headsets.",
    expert="Hybrid ANC to about 500 Hz, passive from about 4 kHz, little at 1 to 2 kHz, where band importance for speech peaks. Curves are proxies.")

#: A full bar on the map.
FULL_DB = 40


def hz(band: int) -> str:
    return f"{band} Hz" if band < 1000 else f"{band // 1000} kHz"


def electronics_db(band: int, model: str | None) -> float:
    """What the electronics take off; ``None`` means switched off or without power."""
    return ELECTRONICS[model].get(band, 0.0) if model else 0.0


def cushion_db(band: int) -> float:
    """The straight line, by octave, through the two measured points, and never below zero."""
    (f0, d0), (f1, d1) = CUSHION_POINTS
    return max(0.0, d0 + (d1 - d0) * log2(band / f0) / log2(f1 / f0))


def owner(band: int, model: str | None, quiet_db: float = QUIET_DB) -> str:
    """Who quiets this band: "electronics", "cushion" or "through"."""
    e, c = electronics_db(band, model), cushion_db(band)
    if e + c < quiet_db:
        return "through"
    return "electronics" if e > c else "cushion"


def share(model: str | None, quiet_db: float = QUIET_DB) -> dict[str, int]:
    who = [owner(b, model, quiet_db) for b in BANDS]
    return {k: who.count(k) for k in ("electronics", "cushion", "through")}


def heard(sound: tuple[int, ...], model: str | None, quiet_db: float = QUIET_DB) -> list[int]:
    """The bands of a sound that still reach the ear."""
    return [b for b in sound if owner(b, model, quiet_db) == "through"]


def book(model: str | None, quiet_db: float = QUIET_DB):
    s = share(model, quiet_db)
    return ledger("Who quiets each band of sound", "bands", [("Quieted by the electronics", s["electronics"]), ("Quieted by the cushion", s["cushion"]),
                                                             ("Getting through", s["through"])], "All bands", "arithmetic")


ON = "HP2"
_TONE = {"electronics": "on", "cushion": "second", "through": "warn"}


def _bars(model: str | None) -> list:
    out = []
    for b in BANDS:
        db = electronics_db(b, model) + cushion_db(b)
        out.append(look(f"band-{b}", f"{db:.0f} dB", tone=_TONE[owner(b, model)], fill=min(1.0, db / FULL_DB)))
    return out


def _step(label: str, when: str, model: str | None, sound: tuple[int, ...], name: str, left: str, prose: dict[str, str], lit: list[str], hold: int = 3,
          power: bool = True) -> dict:
    through = heard(sound, model)
    looks = [
        *_bars(model),
        look("sound-out", name, tone="on", cells=[("on" if b in sound else "off", 1) for b in BANDS]),
        look("sound-in", left, tone="warn" if through else "good", cells=[("warn" if b in through else "off", 1) for b in BANDS]),
        look("cushion", "blocks", tone="second"),
        look("chip", "cancels" if model else "off", tone="on" if model else "off"),
        look("cable", "plugged in" if power else "pulled out", tone="good" if power else "warn"),
    ]
    lines = []
    if model:
        looks += [look("mic-outside", "listens"), look("mic-inside", "checks"), look("speaker", "answers")]
        lines = [line("mic-outside", "chip"), line("mic-inside", "chip"), line("chip", "speaker", weight=0.6)]
    else:
        looks += [look("mic-outside", tone="off"), look("mic-inside", tone="off"), look("speaker", tone="off")]
    s = share(model)
    return step(L, ACT_PHASE, label, prose, when=when, hold=hold, looks=looks, lines=lines, book=book(model),
                lit=[*lit, *(f"band-{b}" for b in BANDS), "sound-out", "sound-in"],
                readouts=[readout("bands that get through", f"{s['through']} of {len(BANDS)}"), readout("of this sound", f"{len(through)} of {len(sound)} bands")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "One ear cup, cut open", dict(
            novice="On the left is one side of the headset, cut open. A soft cushion rests on the ear. Behind it is a small speaker. One microphone listens outside the cup "
                   "and one listens inside, next to the ear. A chip sits between them. There is no battery. Power comes through the cable from the computer.",
            standard="One ear cup cut open: a cushion that rests on the ear, a speaker, a microphone outside, a microphone inside and a chip that joins them. The headset has "
                     "no battery and lives on the cable.",
            expert="On-ear cup: feedforward and feedback mics, DSP, 40 mm driver, bus powered."),
             when="08:55", lit=["cup", "cushion", "mic-outside", "mic-inside", "chip", "speaker", "cable"],
             looks=[look("cable", "plugged in", tone="good")]),
        step(L, SETUP, "Sound, sorted from low to high", dict(
            novice="Sound is air that swings back and forth. A slow swing is a low sound, like a hum. A fast one is a high sound, like a hiss. Here sound is sorted into eight "
                   "bands, the lowest on the left. Hz is the number of swings in a second, and each band is twice as high as the one before it.",
            standard="Sound sorted into eight bands from 63 Hz to 8 kHz, each twice as high as the last. Hz is swings a second. A fan hums at the left end, and the hiss of "
                     "an air vent sits at the right.",
            expert="Eight octave bands, 63 Hz to 8 kHz."),
             when="08:56", lit=[*(f"band-{b}" for b in BANDS), "sound-out"],
             looks=[look("sound-out", "an ordinary office", cells=[("on", len(BANDS))])]),
        step(L, SETUP, "Cancelling: a sound and its mirror image", dict(
            novice="The microphone outside hears a noise. The chip works out its mirror image, which pushes where the noise pulls, and the speaker plays it. The two meet at the "
                   "ear and cancel. The microphone inside checks what is left. All of this takes a moment, so it works best on a sound that stays the same.",
            standard="The microphones hear the noise, the chip works out its mirror image, and the speaker plays it, so that the two add up to almost nothing. The answer is always "
                     "a moment late. That matters little for a slow, steady hum and a great deal for a sound that is fast or changes.",
            expert="Hybrid ANC: feedforward plus feedback. Loop latency limits the usable bandwidth."),
             when="08:58", lit=["mic-outside", "mic-inside", "chip", "speaker"],
             looks=[look("mic-outside", "listens"), look("mic-inside", "checks"), look("chip", "mirrors"), look("speaker", "answers")],
             lines=[line("mic-outside", "chip"), line("mic-inside", "chip"), line("chip", "speaker", weight=0.6)]),
        _step("Put on, with cancelling off", "09:00", None, BANDS, "the whole office", "hum and voices", dict(
            novice="The headset is on and the electronics are still off. Only the cushion works. It is a thin wall, and a wall stops high sounds better than low ones. The hiss of "
                   "the air vent is gone. The hum is still there, and so are the voices.",
            standard="Only the cushion works. Like any thin wall it stops high sounds and lets low ones through. By the figures for a similar headset it quiets the two "
                     "highest bands, and six get through.",
            expert="Passive only: 4 and 8 kHz down by 21 and 36 dB. Six octaves open."), lit=["cushion"]),
        _step("Cancelling switched on", "09:01", ON, BANDS, "the whole office", "2 bands left", dict(
            novice="A press on the button, and the office seems to fall away. The electronics take care of the four lowest bands, in yellow. The cushion still holds the two "
                   "highest, in blue. Two bands in the middle stay orange. They are too fast for the electronics and too slow for the cushion.",
            standard="The electronics take the four bands up to 500 Hz, and the cushion keeps the two from 4 kHz. In between, at 1 and 2 kHz, neither takes off 10 dB, which "
                     "is about half as loud and is counted here as quiet.",
            expert="ANC to 500 Hz, passive from 4 kHz. 1 and 2 kHz below 10 dB."), lit=["cushion", "chip", "mic-outside", "mic-inside", "speaker"]),
        _step("The fan in the ceiling", "09:05", ON, FAN, "a fan", "almost nothing", dict(
            novice="Now listen to one sound at a time. A fan makes a low, steady hum, and all of it lies in the three lowest bands. The electronics cover all three. The fan is "
                   "still turning, and you hardly hear it.",
            standard="The fan's hum lies in the three lowest bands and hardly changes from one moment to the next. The electronics take 19 to 26 dB off each of them. Hardly "
                     "anything of it is left.",
            expert="Stationary LF noise, 63 to 250 Hz: 19 to 26 dB of ANC."), lit=["chip", "speaker"]),
        _step("The colleague at the next desk", "09:20", ON, VOICE, "a voice", "enough to follow", dict(
            novice="Someone at the next desk starts a phone call. A voice fills four bands. Two of them are quieted, so the voice sounds thin and far away. The other two are the "
                   "orange ones, and much of what tells one word from another lies there. You understand two words, and the thought you had is gone. The headset does exactly "
                   "what it did for the fan.",
            standard="A voice lies in four bands, 250 Hz to 2 kHz. The electronics quiet the lower two. The upper two get through, and tests of speech put the bands that "
                     "matter most for words at 1,370 and 1,600 Hz, right in the gap. The headset works just as it did for the fan. The sound is different.",
            expert="Speech, 250 Hz to 2 kHz: the lower half cancelled, the 1 to 2 kHz importance peak left."), lit=["chip", "cushion"], hold=5),
        _step("The cable is pulled out", "12:00", None, BANDS, "the whole office", "hum and voices", dict(
            novice="At noon the cable comes out of the computer. Without it the headset has no power, because there is no battery. The hum comes back at once, and only the "
                   "cushion goes on working. For a train or a walk this is the wrong headset.",
            standard="Without the cable there is no power and no cancelling. The cushion is left, with its two bands. A headset with a battery costs more and keeps cancelling away "
                     "from the desk.",
            expert="Bus powered: no USB, no ANC. Passive only."), lit=["cushion", "cable"], power=False),
    ])


_SOUNDS = {"fan": ("The fan", FAN), "voice": ("The voice", VOICE), "hiss": ("The hiss", HISS), "all": ("The office", BANDS)}


def _answer(sound: str, model: str | None, quiet_db: int):
    name, bands = _SOUNDS[sound]
    left = heard(bands, model, quiet_db)
    if not left:
        said, tone = f"{name} is gone: every one of its {len(bands)} bands is quieted by {quiet_db} dB or more.", "good"
    else:
        where = " and ".join([", ".join(map(hz, left[:-1])), hz(left[-1])]) if len(left) > 1 else hz(left[0])
        many = f"all {len(bands)} of its bands" if left == list(bands) else f"{len(left)} of its {len(bands)} bands"
        said = f"{name} gets through in {many}: {where}."
        tone = "warn"
    return book(model, quiet_db), said, tone


WHAT_IF = what_if(
    "Try another noise or another headset",
    L(novice="Choose a noise, a set of electronics that somebody has measured, and how much less counts as quiet. Changing the noise never changes who quiets which band. "
             "It only changes what you hear.",
      standard="Choose the noise, one of three measured sets of electronics, and the drop that counts as quiet. The cushion stays the same. See whether anything here makes the "
               "voice go away.",
      expert="Noise spectrum, ANC curve from the 2024 study, threshold. Passive curve fixed."),
    [("sound", "The noise", [("a fan", "fan"), ("a voice", "voice"), ("the hiss of a vent", "hiss"), ("everything at once", "all")], 1),
     ("electronics", "The electronics", [("of a 305 euro headphone", "HP2"), ("of a 330 euro headphone", "HP1"), ("of a 90 euro headphone", "HP3"), ("switched off", None)], 0),
     ("quiet", "Quiet means at least", [(f"{v} dB less", v) for v in (6, 10, 15, 20)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The sound outside, and the electronics",
    second="The cushion",
    good="Plugged in, or almost silent",
    warn="Getting through",
    ledger={"Quieted by the electronics": "on", "Quieted by the cushion": "second", "Getting through": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
