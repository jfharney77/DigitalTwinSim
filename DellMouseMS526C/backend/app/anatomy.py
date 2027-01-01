"""The mouse from above, the PC with its guard and its sealed room, and the 100 people of the office."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, PRICE
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_BUTTON = dict(novice="An ordinary mouse button. The mouse has the same shape on both sides, so left-handed people can use it as well.",
               standard="One of the two main buttons. The shape is symmetrical.",
               expert="Primary button, ambidextrous shell.")

REGIONS = [
    _r("mouse", "device", "The mouse, from above", (2, 2, 30, 36), dict(
        novice="The mouse itself. It works like any other, moves with up to 6,000 steps to the inch, and hangs on a cable.",
        standard="Dell Pro 5 Wired Fingerprint ESS Mouse MS526C. USB cable of 1.8 m, up to 6,000 dpi.",
        expert="MS526C, wired USB, 6,000 dpi.")),
    _r("button-left", "input", "Left button", (4, 5.5, 8.5, 8), _BUTTON, parent="mouse"),
    _r("wheel", "input", "Wheel", (13.5, 5.5, 7, 8), dict(
        novice="For scrolling. It can be pressed as a third button.", standard="Scroll wheel, and the third button.", expert="Wheel and middle click."), parent="mouse"),
    _r("button-right", "input", "Right button", (21.5, 5.5, 8.5, 8), _BUTTON, parent="mouse"),
    _r("sensor", "sensor", "Fingerprint sensor", (8, 15.5, 18, 7.5), dict(
        novice="A small field that you put a finger on. It reads the pattern of the skin and gives it to the chip below it, and to nobody else.",
        standard="Reads the finger and hands the pattern to the chip under it.",
        expert="Input to the on-board matcher."), parent="mouse"),
    _r("chip", "security", "Chip that compares", (4, 27, 26, 9.5), dict(
        novice="The strongbox of the mouse. It remembers the fingers that were set up here, and compares each new one with them. What leaves it is \"yes\" or \"no\", never a finger. Its papers, "
               "a certificate, were burned in at the factory.",
        standard="Stores the fingerprints and makes the comparison inside the mouse. It holds the certificate that was burned in at the factory. Only the result goes over the cable.",
        expert="Match-on-chip, template store, embedded Microsoft-issued certificate."), parent="mouse"),
    _r("old-reader", "legacy", "An older reader on a cable", (2, 43, 30, 9), dict(
        novice="A fingerprint reader without papers. It may be a good one, but the guard has no way of knowing that. It works only when the guard has been sent home.",
        standard="A fingerprint reader without the certificate. With the protection on, Windows doesn't show it at all.",
        expert="Non-ESS sensor, not enumerated under ESS.")),
    _r("pc", "desktop", "The PC, with Windows", (43, 2, 35, 50), dict(
        novice="An ordinary desktop computer with Windows. The guard and the sealed room are drawn here to show how Windows checks a finger. They aren't things you could touch.",
        standard="A desktop PC with Windows 11. The guard and the sealed room stand for Enhanced Sign-in Security, which is software.",
        expert="Windows 11 desktop with ESS.")),
    _r("pin", "input", "PIN", (45, 7, 12, 13), dict(
        novice="A number that you type. It always works, and nobody can take it away. It is the way in when the finger doesn't work.",
        standard="The way back. A PIN always exists and can't be switched off.",
        expert="PIN fallback, mandatory."), parent="pc"),
    _r("account", "access", "Your account", (63, 7, 13, 13), dict(
        novice="Your desk inside the computer, with your files. Its color shows how you got in: green by a finger that was checked, orange by a finger without protection, blue by a PIN.",
        standard="The Windows account. Green means signed in by a protected finger, orange by a finger without the protection, blue by PIN.",
        expert="User session, colored by sign-in path."), parent="pc"),
    _r("guard", "security", "The guard", (45, 27, 12, 23), dict(
        novice="Asks every reader for its papers. A reader without them gets no further. Somebody with the right to do so can send the guard home, and then nobody asks.",
        standard="Stands for the check of the certificate. It can be switched off, and then it is off for the whole PC.",
        expert="ESS certificate validation. System-level toggle."), parent="pc"),
    _r("room", "vault", "Sealed room", (63, 27, 13, 23), dict(
        novice="A part of Windows that other programs can't look into. Here the \"yes\" of the reader is received and the account is unlocked.",
        standard="A part of Windows that is walled off from the rest. The result of the comparison arrives here, in a protected session.",
        expert="VBS-isolated biometric components."), parent="pc"),
    _r("people", "team", "100 people", (83, 2, 15, 50), dict(
        novice="One square for each person in the office. Green signs in with a protected finger, orange with a finger and no protection, and blue types a PIN.",
        standard="The office, one square for each person: green by protected finger, orange by finger with the protection off, blue by PIN.",
        expert="Sign-in method per user."), grid=[4, 25]),
]

ANATOMY = IdeaAnatomy(
    id="ms526c", name="Dell Pro 5 Wired Fingerprint ESS Mouse (MS526C)", tagline="A mouse that signs you in with a finger",
    height=54, left_caption="On the desk", right_caption="In the PC, and the whole office",
    kind_labels={"device": "the mouse", "input": "buttons and keys", "sensor": "sensor", "security": "compares and checks", "legacy": "a reader without papers", "desktop": "the PC", "access": "your account",
                 "vault": "a walled-off part of Windows", "team": "people in the office"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a computer mouse that knows your finger. Windows has a strict way of checking fingers, and for years it accepted only readers that were built into a laptop. This mouse hangs on a cable and is "
               "accepted all the same, for two reasons. It compares the finger by itself and only says yes or no. And it carries papers from the factory that prove what it is. There is one thing to know "
               "before buying it. Your finger is known to this one mouse, at this one PC. At the next desk you type your PIN.",
        plain="A mouse with a fingerprint reader that Windows' strictest sign-in accepts. It compares the finger itself and carries a certificate from the factory. The finger stays in this mouse, so at another desk "
              "you need your PIN.",
        standard="The MS526C is a wired mouse with a fingerprint reader that works with Windows' Enhanced Sign-in Security. That mode trusts only readers that compare the finger themselves and prove their origin with a "
                 "certificate from the factory. For desktop PCs it used to mean a PIN or no protection. The finger is known to one mouse at one PC and doesn't travel.",
        technical="Match-on-chip fingerprint sensor with an embedded Microsoft-issued certificate, accepted by Windows ESS over USB. Enrollment is per sensor and per PC. ESS is a system-level setting, and toggling it removes credentials.",
        expert="ESS-capable external sensor in a $45 mouse. Device-bound templates, system-wide toggle."),
    stats=[Stat(label="Price", value=f"${PRICE} when it was reported"), Stat(label="Goes over the cable", value="yes or no, never a finger"), Stat(label="Papers", value="a certificate from the factory"),
           Stat(label="Needs", value="Windows 11 with a 2026 update"), Stat(label="At another PC", value="set up the finger again"), Stat(label="As a mouse", value="up to 6,000 dpi, for either hand")],
)
