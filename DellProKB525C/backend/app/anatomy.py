"""The keyboard on the left, and every gate a press has to pass on its way to the microphone.

The four touch keys stand in a row above the letters in life. They are stacked
here so that each one's line can be followed.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, KEYS, PAIRS, PROGRAMMABLE
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_WISH = {"microphone": "mute or open the microphone", "camera": "switch the camera on or off", "share": "show your screen to the others", "chat": "open the chat of the meeting"}
_KEY = {k: dict(novice=f"A key you only touch. It asks the meeting to {_WISH[k]}. It lights up when somebody is there to hear it.",
                standard=f"Touch key that asks the meeting program to {_WISH[k]}. Lit while a meeting it can reach is running.",
                expert=f"Touch control: {k}.") for k in KEYS}

REGIONS = [
    _r("keyboard", "keyboard", "The keyboard, KB525C", (2, 2, 34, 42.5), dict(
        novice="A quiet office keyboard with one cable, for $34.99. Everything inside this frame belongs to it. Everything to the right doesn't.",
        standard="Dell's quiet wired keyboard KB525C, $34.99. It owns the keys and the cable, and none of the gates to the right.",
        expert="KB525C, wired USB.")),
    _r("letters", "typing", "Letter keys", (3.5, 6, 16, 37), dict(
        novice="The ordinary keys. A letter goes straight to the PC and needs nobody's help, so typing works on every step of this story.",
        standard="The ordinary keys. No program stands between them and the PC.",
        expert="Standard HID keys."), parent="keyboard", grid=[6, 10]),
    *[_r(f"key-{k}", "touch", k.capitalize(), (21.5, 6 + 6.7 * i, 13, 6.2), _KEY[k], parent="keyboard") for i, k in enumerate(KEYS)],
    _r("programmable", "typing", f"{PROGRAMMABLE} free keys", (21.5, 33, 13, 10), dict(
        novice="Fifteen ordinary keys that can be taught another job in Dell's program, for example to press three keys at once.",
        standard="Up to 15 keys that can be given another job in Dell's program, such as a shortcut.",
        expert="15 programmable keys, assigned in DDPM."), parent="keyboard", grid=[5, 3]),
    _r("dell-program", "gate-dell", "Dell's program", (42, 2, 11, 42.5), dict(
        novice="The first gate. A program from Dell that has to be installed on the PC and running. It hears the press and passes it on. Its name is Dell Display and Peripheral Manager.",
        standard="Dell Display and Peripheral Manager. Without it no press gets any farther. It also teaches the free keys their shortcuts.",
        expert="DDPM. Required for touch controls and key assignment.")),
    _r("zoom-door", "gate-other", "Zoom's way in", (58.5, 2, 11, 12.5), dict(
        novice="The second gate, and it belongs to Zoom. It lets Dell's program speak to a Zoom meeting, if the meeting runs in the Zoom program and not on a web page.",
        standard="Zoom's side of the link. Open for the desktop program, not for the browser.",
        expert="Zoom desktop 5.9.3 or later. No web client.")),
    _r("teams-door", "gate-other", "Teams' way in", (58.5, 17, 11, 12.5), dict(
        novice="The same gate for Teams. It belonged to Microsoft, and Microsoft took it away on 30 June 2026. Neither Dell nor the owner of the keyboard can put it back.",
        standard="Microsoft's side of the link: a way for other makers' keys and buttons to steer a meeting. Retired on 30 June 2026.",
        expert="Teams third-party meeting control API. Retired 2026-06-30, MC1266901.")),
    _r("front-window", "gate-pc", "The window in front", (58.5, 32, 11, 12.5), dict(
        novice="A detour. A shortcut goes to whatever window you have in front of you at that moment. It reaches the meeting only if that window is the Teams meeting.",
        standard="Where a shortcut ends up. Windows gives it to the window in front, so it reaches Teams only while Teams is that window.",
        expert="Foreground window; shortcuts are focus-bound.")),
    _r("zoom-meeting", "meeting", "Zoom meeting", (75, 2, 10, 12.5), dict(
        novice="A meeting in Zoom. Only the meeting can mute you. It does so when it is asked, or when you click in its window.",
        standard="A meeting in Zoom. It carries out what the key asks for.", expert="Zoom client.")),
    _r("teams-meeting", "meeting", "Teams meeting", (75, 17, 10, 27.5), dict(
        novice="A meeting in Microsoft Teams. Its own buttons on the screen always work. The question is who else it listens to.",
        standard="A meeting in Teams. Its own buttons and shortcuts work on every step.", expert="Teams desktop client.")),
    _r("devices", "device", "Mic and camera", (89.5, 2, 9, 42.5), dict(
        novice="The real microphone and camera, in the laptop, the monitor or a headset. No wire runs from the keyboard to them. Many have a switch of their own, and that one needs nobody's "
               "consent.",
        standard="The real devices, in a laptop, monitor or headset. The keyboard is not wired to them. A mute switch on a headset is, which makes it the safer one.",
        expert="Audio and video endpoints. Hardware mute lives here.")),
    _r("pairs", "count", "Eight pairs: the four keys in Zoom, then the four keys in Teams", (2, 48.5, 96.5, 8.5), dict(
        novice="Not a part. Each field is one key in one meeting program. Green works, dark waits for something that can be put right on this PC, orange has ended for good.",
        standard="Drawn here, not a part: 4 keys in 2 programs. Green works, dark waits for something on this PC, orange has ended.",
        expert="4 × 2 matrix: works, blocked locally, retired."), grid=[PAIRS, 1]),
]

ANATOMY = IdeaAnatomy(
    id="kb525c", name="Dell Pro 5 Collaboration Keyboard (KB525C)", tagline="A quiet office keyboard with four keys for online meetings",
    height=59, left_caption="The keyboard", right_caption="What the keys are meant to control",
    kind_labels={"keyboard": "the keyboard", "typing": "ordinary keys", "touch": "touch keys", "gate-dell": "Dell's gate", "gate-other": "Zoom's and Microsoft's gates",
                 "gate-pc": "the detour for shortcuts", "meeting": "meetings", "device": "microphone and camera", "count": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is an office keyboard with four extra keys for online meetings: microphone, camera, share and chat. They look as if they switched something. In fact each press is a request. "
               "It goes to a program from Dell on the PC, then to Zoom or Microsoft Teams, and the meeting does what it was asked, if all of them play along. On 30 June 2026 Microsoft stopped "
               "playing along. Since then the four keys do nothing in Teams. In Zoom they still work, and so does everything else on the keyboard.",
        plain="An office keyboard with four keys for online meetings. A press is a request that passes through Dell's program and then Zoom or Teams. Microsoft closed that way in Teams on 30 June "
              "2026, so the keys now work only in Zoom.",
        standard="The KB525C is a quiet wired keyboard with four touch keys for meetings: microphone, camera, share and chat. They switch nothing themselves. A press passes through Dell's program "
                 "and through a way in that Zoom or Microsoft provides. Microsoft retired its own on 30 June 2026, so 4 of the 8 pairs of key and program have ended with nothing broken in the "
                 "keyboard.",
        technical="A USB keyboard whose collaboration controls are API calls made by Dell Display and Peripheral Manager. Zoom's desktop client still accepts them. Teams' third-party API was "
                  "retired on 2026-06-30. Three Teams shortcuts on programmable keys are the workaround, bound to window focus.",
        expert="KB525C: DDPM-mediated touch controls. Zoom desktop only since the Teams API retirement of 2026-06-30."),
    stats=[Stat(label="Touch keys", value="microphone, camera, share, chat"), Stat(label="They work in", value="Zoom's desktop program"), Stat(label="In Teams", value="until 30 June 2026"),
           Stat(label="Programmable keys", value="up to 15"), Stat(label="Connection", value="one cable, USB-C with a USB-A adapter"), Stat(label="Price", value="$34.99")],
)
