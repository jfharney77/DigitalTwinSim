"""A headset between a PC and a telephone, with one door inside. Drawn from the idea and not from a picture."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, SOUNDS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("link", "program", "Windows program that takes the telephone's calls", (2, 2, 96, 8), dict(
        novice="A program that comes with Windows. It connects a telephone to the PC, so that a call rings and is spoken in the PC. It has to be set up once.",
        standard="Phone Link, a part of Windows. It takes an Android telephone's calls over Bluetooth, so the PC needs Bluetooth. Not a part of the headset.",
        expert="Microsoft Phone Link over Bluetooth. Drawn, not a component.")),
    _r("source", "computer", "PC or console with the dongle", (2, 15, 20, 28), dict(
        novice="Where the game runs. The dongle, a small plug that came with the headset, sits in its USB socket.",
        standard="The machine the game runs on, with the headset's 2.4 GHz dongle in a USB-C port.",
        expert="Host with the 2.4 GHz dongle.")),
    _r("headset", "headset", "The headset", (27, 15, 46, 28), dict(
        novice="The headset, seen from above and opened up. Inside are two radios, one door, and the part that takes away noise.",
        standard="A closed headset of 314 g. Drawn here as what decides whether a sound gets in: two radios, one switch and the noise cancelling.",
        expert="Closed-back, 314 g, hybrid ANC.")),
    _r("fast-radio", "part", "Radio to the dongle", (28.2, 19, 11, 10), dict(
        novice="The fast radio. It talks only to its own dongle.",
        standard="The 2.4 GHz radio. It is made for sound without delay and runs 70 hours, or 35 with noise cancelling.",
        expert="2.4 GHz link, 70 h, 35 h with ANC."), parent="headset"),
    _r("door", "choice", "One door", (43.6, 19, 12.8, 10), dict(
        novice="Not a real door. It stands for the fact that the headset listens to one radio at a time. A button on the right ear cup turns it.",
        standard="Drawn as a door: the choice of source. The headset uses one radio at a time, and a button on the right ear cup changes over.",
        expert="Exclusive source select; button on the right cup."), parent="headset"),
    _r("blue-radio", "part", "Bluetooth radio", (60.8, 19, 11, 10), dict(
        novice="The radio that telephones understand. It can remember one telephone.",
        standard="Bluetooth 5.3, for one paired device. It is off while the dongle is in use.",
        expert="Bluetooth 5.3, no multipoint, one paired device."), parent="headset"),
    _r("ears", "ear", "What the player hears", (28.2, 32.5, 25, 9.3), dict(
        novice="How many of the twenty sounds that matter reach the player's ears.",
        standard="How many of the evening's 20 sounds arrive, by whichever way.",
        expert="Cues that arrive, of 20."), parent="headset"),
    _r("quiet", "part", "Noise cancelling", (57.8, 32.5, 14, 9.3), dict(
        novice="Small microphones listen to the noise around you, and the headset plays the opposite of it. That works best for low, steady sounds like a fan. A telephone buzzing on wood is a low sound too.",
        standard="Takes away low sounds by up to 25 dB and changes high ones little. It can be turned off. It can't tell a fan from a telephone.",
        expert="ANC, up to 25 dB at low frequencies, little above."), parent="headset"),
    _r("phone", "phone", "Telephone", (78, 15, 20, 11), dict(
        novice="The player's own telephone. It is set to buzz, as it is in most rooms where somebody plays.",
        standard="A telephone set to vibrate. It rings three times in this evening.",
        expert="Phone on vibrate, three calls.")),
    _r("table", "room", "The table it lies on", (78, 32, 20, 11), dict(
        novice="Wood carries the buzzing across. That is how a telephone gets noticed in another part of the room without any radio.",
        standard="The table turns the buzzing into a low hum. It is the only way to the player that needs no radio.",
        expert="Acoustic path, low frequency.")),
    _r("count", "count", f"The evening's {SOUNDS} sounds, one square each", (2, 48, 96, 8), dict(
        novice="A count drawn here. Yellow squares were heard from the game, blue ones from the telephone, and orange ones were missed.",
        standard="Not a part. Yellow is heard from the game, blue from the telephone, orange is missed.",
        expert="Yellow game, blue phone, orange missed."), grid=[SOUNDS, 1]),
]

ANATOMY = IdeaAnatomy(
    id="awproheadset", name="Alienware Pro Wireless Gaming Headset", tagline="A headset for games with two radios, of which one is on",
    height=57.5, left_caption="The game", right_caption="The telephone",
    kind_labels={"program": "a program on the PC", "computer": "where the game runs", "headset": "the headset", "part": "its radios and noise cancelling", "choice": "a choice, drawn as a door", "ear": "what arrives",
                 "phone": "telephone", "room": "the room", "count": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A wireless headset for people who play games on a PC or a console. It can also be connected to a telephone, but it listens to one of the two at a time. While it plays the game, a call on the telephone doesn't reach it. "
               "You might still hear the telephone buzz on the table. This headset can also take away noise, though, and buzzing is noise. So both good qualities together make you miss calls. The way out costs nothing: connect the telephone "
               "to the PC, and the PC sends you everything together.",
        plain="A gaming headset that can hear the PC or the telephone, not both at once. With noise cancelling on, you don't hear the telephone buzz either. If the telephone is connected to the PC, you hear both.",
        standard="The Alienware Pro Wireless has a dongle for the game and Bluetooth for a telephone, and uses one at a time. Its noise cancelling is best at low sounds, and a telephone buzzing on a table is one. So with the game on, calls go "
                 "unnoticed. If the telephone is connected to the PC and not to the headset, both arrive through the dongle. At a console that way doesn't exist.",
        technical="2.4 GHz or Bluetooth 5.3, selected by button, no multipoint. ANC of up to 25 dB at low frequencies probably masks a vibrating phone. Phone Link on Windows brings calls into the 2.4 GHz stream.",
        expert="Single-active-source headset plus strong low-end ANC. Route the phone through the PC, or buy a dual-active one."),
    stats=[Stat(label="Radios", value="2.4 GHz dongle and Bluetooth 5.3"), Stat(label="In use at a time", value="one"), Stat(label="Paired devices", value="1"), Stat(label="Noise cancelling", value="up to 25 dB on low sounds"),
           Stat(label="By dongle", value="70 hours, 35 with noise cancelling"), Stat(label="Weight", value="314 g"), Stat(label="Price at the start", value="$230")],
)
