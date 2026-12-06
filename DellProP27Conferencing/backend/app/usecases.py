"""Use-case build sheets for the P2726DEB conferencing-monitor twin: backend
data. Every ``category_id``/``option_id`` must resolve against catalog.py
(enforced in tests/test_catalog.py). The two desks are representative, not
reported deployments. Counts quoted in the outcomes are the trace's own and
are pinned to it in tests/test_engine.py; watts are illustrative unless
labelled as Dell's figure."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="shared-desk",
        title="A shared desk: a laptop, a desktop and one call",
        summary=L(
            standard=(
                "A laptop on USB-C and a desktop on HDMI and USB-B share the "
                "monitor, its keyboard and its camera. The desk the twin's "
                "trace plays."
            ),
            novice=(
                "Two computers share one screen, one keyboard and one camera: "
                "a laptop on a single cable and a desktop on two. This is the "
                "desk that the twin's playback shows."
            ),
            expert="Laptop on USB-C, desktop on HDMI + USB-B, one hub: the trace's desk.",
        ),
        narrative=[
            L(
                standard=(
                    "The person at this desk has a work laptop and a desktop "
                    "for heavier jobs. The monitor's KVM function lets one "
                    "keyboard and mouse serve both: pick the desktop's input "
                    "and the keyboard goes with it. That is the feature "
                    "working as designed, and for most of the day it is "
                    "exactly what is wanted."
                ),
                novice=(
                    "The person at this desk has a work laptop and a desktop "
                    "computer for heavier jobs. The screen lets one keyboard "
                    "and one mouse serve both of them. Choose the desktop on "
                    "the screen and the keyboard and mouse now work the "
                    "desktop. For most of the day that is exactly what the "
                    "person wants."
                ),
                expert=(
                    "Two machines, one keyboard: selecting an input moves the "
                    "hub. Working as designed."
                ),
            ),
            L(
                standard=(
                    "The surprise comes during a call. The call runs on the "
                    "laptop and uses the monitor's camera, microphones and "
                    "speakers. A glance at something on the desktop means "
                    "switching input, and the camera and microphones are "
                    "behind the same switch as the keyboard. In the trace the "
                    "laptop's call goes from 3 of the monitor's devices to 0 "
                    "in one step, and after switching back the devices are "
                    "present again but have to be reselected."
                ),
                novice=(
                    "The surprise comes during a video call. The call is "
                    "running on the laptop and is using the camera, the "
                    "microphones and the speakers in the screen. The person "
                    "wants to look at something on the desktop and switches "
                    "over. The camera and microphones are behind the same "
                    "switch as the keyboard, so they go to the desktop too. "
                    "The people on the call can no longer see or hear this "
                    "desk through the screen. After switching back, the "
                    "camera and microphones are there again, but the call "
                    "program has to be told to use them."
                ),
                expert="Mid-call switch: call devices 3 to 0 in one step; reselect on return.",
            ),
            L(
                standard=(
                    "There are ways to live with it, and each is a choice "
                    "about where the call's devices are attached. Take the "
                    "call on the computer that is going to keep the hub. Or "
                    "give the call devices that are attached to the laptop "
                    "itself, such as its own camera and a headset, which the "
                    "monitor's switch cannot move; the counter beside the map "
                    "shows that case holding at 3. The DellProPlusEarbuds "
                    "twin asks the same question, which computer owns my "
                    "audio, of a wireless headset. Charging is never part of "
                    "the problem: the laptop draws on its 90 W contract "
                    "(Dell's figure) on every step."
                ),
                novice=(
                    "There are ways to live with this. One is to take the "
                    "call on whichever computer is going to keep the screen. "
                    "Another is to give the call a camera and a headset that "
                    "are connected to the laptop itself. The screen's switch "
                    "cannot move those. A counter beside the map shows that "
                    "case: it stays at three while the other drops to none. "
                    "Another twin in this collection, the Dell Pro Plus "
                    "Earbuds, asks the same question about a wireless "
                    "headset. Charging is never the problem here. The laptop "
                    "goes on charging whichever computer is on the screen."
                ),
                expert=(
                    "Mitigations: call on the host that keeps the hub, or "
                    "host-attached camera and headset. PD is unaffected."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="upstream", option_id="usbc-upstream-90w", qty=1,
                        rationale="The laptop's one cable: picture, hub and up to 90 W."),
            UseCaseItem(category_id="video", option_id="hdmi-in", qty=1,
                        rationale="The desktop's picture."),
            UseCaseItem(category_id="upstream", option_id="usbb-upstream", qty=1,
                        rationale="The desktop's path to the hub; without it the desktop has no keyboard, camera or microphone here."),
            UseCaseItem(category_id="kvm", option_id="usb-kvm", qty=1,
                        rationale="Pairs USB-B with the HDMI input, so one selection moves picture and hub together."),
            UseCaseItem(category_id="camera", option_id="webcam-4mp", qty=1,
                        rationale="The call's camera, on whichever computer has the hub."),
            UseCaseItem(category_id="audio", option_id="mics-2", qty=1,
                        rationale="The call's microphones, on the same computer as the camera."),
            UseCaseItem(category_id="audio", option_id="two-audio-paths", qty=1,
                        rationale="The call needs the USB speakerphone path; display audio has no microphone."),
            UseCaseItem(category_id="downstream", option_id="usb-a-rear", qty=2,
                        rationale="The shared keyboard and mouse."),
        ],
        outcomes=[
            Stat(label="Keyboards / cameras on the desk", value="1 / 1"),
            Stat(label="Call devices before, at and after the switch", value="3, 0, then 0 until reselected"),
            Stat(label="Devices split between computers", value="0 on every step"),
            Stat(label="Laptop charging through the switch", value="Unchanged (contract up to 90 W, Dell's figure)"),
        ],
    ),
    UseCase(
        id="hot-desk",
        title="A hot desk: one laptop, one cable",
        summary=L(
            standard=(
                "Whoever sits down plugs in one USB-C cable and has a "
                "charger, a display, a network connection and a call room."
            ),
            novice=(
                "A desk that anyone can use. Whoever sits down plugs in one "
                "cable and gets a charger, a big screen, a wired network and "
                "everything for a video call."
            ),
            expert="One USB-C cable: PD, display, 1 GbE, camera and speakerphone.",
        ),
        narrative=[
            L(
                standard=(
                    "With one computer there is nothing to switch, and the "
                    "design that surprises a shared desk is simply "
                    "convenient. The first three steps of the trace are this "
                    "desk: plug in, agree a power contract of up to 90 W "
                    "(Dell's figure), light the panel, and enumerate the hub "
                    "with the camera, microphones, speakers and Ethernet "
                    "behind it. The Teams and call buttons on the front work "
                    "because that same cable is a USB upstream."
                ),
                novice=(
                    "With only one computer there is nothing to switch "
                    "between, so the camera and microphones never go "
                    "anywhere. The first three steps of the twin's playback "
                    "are this desk. The laptop is plugged in. It starts to "
                    "charge. Its picture appears. Then it finds the camera, "
                    "the microphones, the speakers and the network socket. "
                    "The call buttons on the front of the screen work too, "
                    "because they use the same cable."
                ),
                expert="Single host: attach, PD, Alt Mode, enumerate. Nothing to mux.",
            ),
            L(
                standard=(
                    "Privacy at a shared desk is the shutter's job. Closing "
                    "it leaves the camera connected and sends a black "
                    "pattern (Dell's guide), so the next call does not need "
                    "the camera set up again, and anyone can see at a glance "
                    "that it is closed. The power ledger is the other thing "
                    "a facilities team will read: 20.9 W for the monitor in "
                    "Dell's on-mode measure, and whatever the laptop and a "
                    "charging phone take on top, up to a 205 W maximum that "
                    "is mostly theirs."
                ),
                novice=(
                    "At a desk many people use, the camera's shutter matters. "
                    "Sliding it closed leaves the camera connected but makes "
                    "it send black, by Dell's guide, and anyone can see that "
                    "it is closed. The other thing worth knowing is the "
                    "electricity. The screen itself takes about 21 watts in "
                    "normal use, Dell's figure. Whatever the laptop and a "
                    "charging phone take is added on top, and that is most "
                    "of what the screen draws from the wall."
                ),
                expert="Shutter blanks without detaching. 20.9 W on mode; the rest is PD and ports.",
            ),
        ],
        config=[
            UseCaseItem(category_id="upstream", option_id="usbc-upstream-90w", qty=1,
                        rationale="The only cable the laptop needs."),
            UseCaseItem(category_id="camera", option_id="manual-shutter", qty=1,
                        rationale="Privacy between calls without losing the device."),
            UseCaseItem(category_id="audio", option_id="call-buttons", qty=1,
                        rationale="Answer, mute and volume from the monitor, over the USB upstream."),
            UseCaseItem(category_id="downstream", option_id="rj45", qty=1,
                        rationale="Wired network for the laptop through the same cable."),
            UseCaseItem(category_id="downstream", option_id="usb-c-15w", qty=1,
                        rationale="A phone charging at the front."),
            UseCaseItem(category_id="power", option_id="internal-psu", qty=1,
                        rationale="One mains lead for the monitor, the laptop and the phone."),
        ],
        outcomes=[
            Stat(label="Cables to the laptop", value="1"),
            Stat(label="Charging (Dell's figure)", value="Up to 90 W"),
            Stat(label="Devices the laptop finds", value="5: hub, camera, microphones, speakers, Ethernet"),
            Stat(label="Wall draw in the trace's call (illustrative)", value="119 W of Dell's 205 W maximum"),
        ],
    ),
]
