"""The KB525C's tour: from a key that types to a key that only asks."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-key-only-asks"
_TOUCH = ["key-microphone", "key-camera", "key-share", "key-chat"]

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="Follow one touch of a key from the desk to the microphone, and meet everybody who has to agree on the way.",
            standard="Seven stops along the path of one key press, from the keyboard to the meeting.", expert="KB525C touch controls, hop by hop."),
    beats=[
        beat("it-types", "A keyboard that types", "One cable, and it types", ["keyboard", "letters"], dict(
            novice="On the left is the keyboard. It has a cable and quiet keys, and it types as soon as it is plugged in. Nothing else on this map is needed for that.",
            standard="The frame on the left is the keyboard. Letters go straight to the PC, with no program in between.",
            expert="HID typing: no dependencies."), ms=18_000),
        beat("four-keys", "Four keys and no wire", "Four keys that look like switches", [*_TOUCH, "devices"], dict(
            novice="These four keys are for meetings. The microphone and the camera are at the far right of the map, inside a laptop or a headset. No wire leads from the one to the other. In between "
                   "stand several gates.",
            standard="The four touch keys are on the left, the microphone and camera at the far right. The keyboard has no connection to them. What lies between belongs to other people.",
            expert="Controls left, endpoints right, no direct path."), whole=True, ms=20_000),
        beat("first-gate", "The first gate is Dell's", "Nothing installed yet", ["dell-program", *_TOUCH], dict(
            novice="The first meeting, and the keys are dark. Dell's program is missing on this PC. A key can only be heard if something listens.",
            standard="Without Dell's program running on the PC, no press goes anywhere, and all 8 fields at the bottom are dark.",
            expert="No DDPM, no controls."), ms=18_000, whole=True),
        beat("all-open", "All gates open", "Every gate open", ["dell-program", "teams-door", "teams-meeting", "devices"], dict(
            novice="Now everything is in place, and the keys light up. The touch travels along the yellow lines: Dell's program, the way in to Teams, the meeting, the microphone. Teams is the "
                   "one that mutes.",
            standard="With every gate open the keys light up. The press runs through Dell's program and the way in to Teams, and the meeting mutes the microphone.",
            expert="DDPM to Teams API to client: 8 of 8."), whole=True),
        beat("dark-in-the-browser", "Dark in the browser", "Joined in the browser", ["zoom-door", "zoom-meeting", "devices"], dict(
            novice="A meeting in the web browser looks the same, and the keys stay dark. Joining in the program would light them again. Remember that the microphone is open the whole time.",
            standard="In the browser the second gate is shut and the keys are dark. It can be put right by joining in the program. Until then the microphone is open, whatever was touched.",
            expert="Web client: no control path. Fix: desktop client."), whole=True,
             question=question(L, dict(novice="It is August 2026. Everything is installed, and you touch the microphone key in a Teams meeting. What happens?",
                                       standard="You press the microphone key in a Teams meeting in August 2026, with everything installed. What happens?",
                                       expert="August 2026, Teams desktop, DDPM running: effect of the mute key?"),
                               [(dict(novice="The microphone is off, because the keyboard has switched it off", standard="The microphone is off", expert="Muted"), False),
                                (dict(novice="Nothing. Everybody can still hear you", standard="Nothing", expert="No effect"), True),
                                (dict(novice="Dell's program mutes the microphone without Teams", standard="Dell's program mutes the PC instead", expert="DDPM falls back to system mute"), False)],
                               dict(novice="Microsoft took the way in to Teams away on 30 June 2026. The key still asks, and nobody is there to answer.",
                                    standard="The way in to Teams was retired on 30 June 2026. A press has nowhere to go.",
                                    expert="Third-party API retired 2026-06-30."))),
        beat(SIGNATURE_STEP_ID, "The key only asks", "The way in to Teams is taken away", ["teams-door", "key-microphone", "pairs"], dict(
            novice="The keyboard is in perfect order, and so is Dell's program. But the gate to Teams is gone. It was Microsoft's, and Microsoft closed it on 30 June 2026. The four keys on the left "
                   "are dark in every Teams meeting from now on, and four of the eight fields at the bottom have turned orange. A real switch would still work. These keys never switched anything. "
                   "They ask, and Teams no longer listens.",
            standard="Nothing in the keyboard broke. The gate to Teams belonged to Microsoft and was retired on 30 June 2026. Four of the 8 pairs ended that day, and the owner of the keyboard can't "
                     "reopen them. A switch would still work. This key only asks, and in Teams nobody answers.",
            expert="Hardware fine, DDPM fine, API gone. 4 of 8 retired by a third party."), whole=True, ms=36_000),
        beat("three-stand-ins", "Three stand-ins, with a catch", "Three shortcuts on other keys", ["programmable", "front-window", "teams-meeting"], dict(
            novice="Three other keys can be taught to do part of the job, along the blue lines. The catch is the window in front. While you write in another window, the key doesn't reach the meeting, and "
                   "you are not muted. If your office meets in Teams, use the switch on your headset. Try the other cases under the map on the first page.",
            standard="Shortcuts on three free keys take the blue detour and work only while Teams is the window in front. Chat has none. An office that meets in Teams is better served by a mute "
                     "switch on the headset.",
            expert="Focus-bound shortcuts for mute, camera, share. Prefer hardware mute."), whole=True, ms=26_000),
    ],
)
