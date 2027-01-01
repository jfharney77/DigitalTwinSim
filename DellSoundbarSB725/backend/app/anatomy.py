"""The way to the caller along the top, with a guard on it, and the room below, with none.

Orange in the room is a colleague who can follow both sides, blue one who hears
only one, dark one who hears nothing they could follow. The seats are made up
for this twin.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("caller", "caller", "The caller, far away", (2, 2, 24, 20), dict(
        novice="The person you are talking to, in another building. They judge your office by what the microphone sends them, and that may be very little of it.",
        standard="The other end of the call. What they hear tells them how the program works, and nothing about your room.", expert="Far end.")),
    _r("program", "program", "The program that sorts", (33, 2, 18, 20), dict(
        novice="Software in the bar that listens for human voices. It lets them through and holds back music and the clicking of keys. Dell says that it does the same with the sound that comes in from the caller.",
        standard="Noise cancellation that tells voices from noise. Dell says it works on both ends of the call. It only ever touches the call and never the air in the room.",
        expert="AINC, both directions of the stream. No effect on radiated sound.")),
    _r("microphone", "microphone", "Microphone", (58, 2, 15, 20), dict(
        novice="It picks up your voice and everything else around the desk. Dell's figure for its reach is about 2.3 meters.",
        standard="It hears whatever is within about 2.3 m, voices and noise alike. With the headset it is the small one on the arm.", expert="Pickup range about 2.3 m.")),
    _r("you", "person", "You", (80, 2, 18, 9), dict(
        novice="You are talking as loudly as people do across a table.", standard="Your own voice, at about 65 dB half a meter away. No device makes it quieter for the room.", expert="Near-end talker, 65 dB at 0.5 m.")),
    _r("radio", "noise", "Radio and keys", (80, 13, 18, 9), dict(
        novice="The noise of an ordinary desk: music, typing, a cup set down.", standard="Everything that isn't a voice. The program is made to hold this back.", expert="Non-speech noise.")),
    _r("speaker", "speaker", "Loudspeaker", (2, 28, 17, 10), dict(
        novice="The part of the bar that the caller's voice comes out of. It sends the sound to all sides, and your ear gets only a little of it. With a headset, it sits on your ears.",
        standard="The caller's voice at your desk. The number is the loudness half a meter away. The bar can reach 90 dB there, far more than a conversation needs.", expert="Playback level at 0.5 m; 90 dB maximum.")),
    _r("desk", "desk", "What leaves your desk", (2, 41, 17, 11), dict(
        novice="All the talk that starts at your desk and goes into the room: your voice, and with a loudspeaker the caller's as well.",
        standard="The voices that go out into the air at your desk. Drawn here as one block, not a part of the bar.", expert="Radiated speech at the workstation.")),
    _r("door", "doorway", "Door", (23.5, 28, 5.5, 24), dict(
        novice="In an open office there is none. On the last day you take the call in a small room, and then this door is between you and the others.",
        standard="Open stands for the open office. Shut stands for a small room, and takes away about 35 dB.", expert="Partition, about 35 dB when closed.")),
    _r("near", "colleagues", "Up to 3 m", (33, 28, 11, 24), dict(
        novice="The two colleagues at the next desks.", standard="Two colleagues, at 2 and 3 m.", expert="Listeners at 2, 3 m."), grid=[1, 2]),
    _r("neighbors", "colleagues", "Up to 8 m", (48, 28, 11, 24), dict(
        novice="Two colleagues a few desks away.", standard="Two colleagues, at 5 and 7 m. A voice as loud as in a conversation reaches just past them.", expert="Listeners at 5, 7 m."), grid=[1, 2]),
    _r("middle", "colleagues", "Up to 17 m", (63, 28, 15.5, 24), dict(
        novice="Four colleagues in the middle of the room.", standard="Four colleagues, between 9 and 16 m. They hear the bar once it is turned up.", expert="Listeners at 9, 11, 13, 16 m."), grid=[2, 2]),
    _r("far", "colleagues", "Farther away", (82.5, 28, 15.5, 24), dict(
        novice="Four colleagues at the other end of the room.", standard="Four colleagues, between 19 and 28 m.", expert="Listeners at 19, 22, 25, 28 m."), grid=[2, 2]),
]

ANATOMY = IdeaAnatomy(
    id="sb725", name="Dell Pro 7 Conferencing Soundbar SB725", tagline="A speaker bar with a microphone that clings to the lower edge of a monitor",
    height=54, left_caption="Above: the way to the caller", right_caption="Below: the room and twelve colleagues",
    kind_labels={"caller": "the other end", "program": "program in the bar", "microphone": "microphone", "person": "you", "noise": "noise", "speaker": "loudspeaker", "desk": "a place, not a part",
                 "doorway": "door", "colleagues": "colleagues, by distance"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a loudspeaker bar for calls, about as wide as a sheet of paper is long. It holds to the bottom of a monitor with magnets, so you can talk without wearing anything. A program inside "
               "listens for voices and keeps music and typing out of the call. The person at the other end believes that you sit alone in a quiet room. But the people around you hear the loudspeaker, and "
               "no program helps them. How many can follow depends on how loud it is and where they sit.",
        plain="A speaker bar for calls that sticks to the monitor. Its program keeps your office's noise away from the caller. It does nothing for your colleagues, who now hear the caller as well as you. It is made for a "
              "room with a door.",
        standard="The SB725 is a USB speaker bar with a microphone, held to the monitor by magnets. Its noise cancellation keeps music and keys out of the call. The loudspeaker plays into the room, where only distance "
                 "makes it weaker. At the loudness of a conversation, four of twelve colleagues in this story can follow both sides. With a headset nobody hears the caller. With a door nobody hears "
                 "anything.",
        technical="USB-A speakerphone bar with bidirectional AINC, 90 dB maximum at 0.5 m by a reseller's sheet. Speech in measured offices decays about 5.1 dB per doubling, so 65 dB at 0.5 m stays above 45 dB out to 7.6 m. "
                  "AINC changes the stream and not the radiated field.",
        expert="AINC fixes the uplink; radiated far-end speech is untouched. r(45 dB) is 7.6 m at 65 dB, D2,S 5.1. Use behind a door."),
    stats=[Stat(label="Size", value="297 mm wide, about 253 g"), Stat(label="Plug", value="USB-A"), Stat(label="Loudest", value="90 dB at 0.5 m, by a reseller"),
           Stat(label="Microphone reaches", value="about 2.3 m"), Stat(label="Holds on by", value="Magnets, on more than 50 Dell monitors"), Stat(label="Price", value="from $89.99")],
)
