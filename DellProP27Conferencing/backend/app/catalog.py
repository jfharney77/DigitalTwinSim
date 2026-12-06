"""Configuration catalog for the P2726DEB conferencing-monitor twin: backend
data, not frontend code. Categories map onto the desk map via ``region_ids``
so the UI can light up where an option lives. A monitor is a fixed product,
so the "options" here are not things you order: they are the parts built
into it, the ways a computer can be connected, and the settings in its menu.

Every option names where its facts were read (``source``), and
``tests/test_catalog.py`` holds each to one of the labels below. Nothing here
is from memory: a fact that neither document carries is not in the catalog.
"""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption

#: The only places a catalog fact may come from.
STORE = "Dell US store page, read 2026-12-05"
GUIDE = "Dell User's Guide, rev A00 (Polish translation), read 2026-12-05"
BOTH = "Dell US store page and User's Guide, read 2026-12-05"
SOURCES = (STORE, GUIDE, BOTH)


def _opt(oid: str, name: str, summary: str, source: str, *, standard: str, novice: str, expert: str) -> CatalogOption:
    return CatalogOption(
        id=oid, name=name, summary=summary, source=source,
        details=L(standard=standard, novice=novice, expert=expert),
    )


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="panel",
        name="The panel",
        blurb=L(
            standard="A 27-inch 2560 x 1440 IPS panel. One input is shown at a time.",
            novice=(
                "The screen itself: 27 inches from corner to corner, with 2,560 "
                "dots across and 1,440 down. It shows one computer's picture at "
                "a time."
            ),
            expert="27-inch QHD IPS; one input at a time.",
        ),
        limits="One picture at a time: this model has no picture-by-picture (Dell's guide lists it for the 34-inch model only)",
        region_ids=["panel", "scaler"],
        options=[
            _opt(
                "qhd-ips-100hz", "27-inch IPS, 2560 x 1440 at 100 Hz",
                "The only panel offered.", BOTH,
                standard=(
                    "Dell's figures: 16:9, 350 nits, 1500:1 contrast, 99% sRGB, "
                    "109 pixels per inch, 5 ms grey-to-grey in fast mode and 8 ms "
                    "in normal mode, refresh from 48 to 100 Hz. The stand adjusts "
                    "150 mm in height, tilts from -5 to +21 degrees, swivels 45 "
                    "degrees each way and pivots 90 degrees each way."
                ),
                novice=(
                    "These are Dell's figures. The screen is in the usual wide "
                    "shape, 16 to 9. Its brightness is 350 nits, and its brightest "
                    "white is 1,500 times brighter than its darkest black. It can "
                    "redraw the picture up to 100 times a second. The stand lets "
                    "you raise the screen by 150 mm, tilt it, turn it left and "
                    "right, and rotate it upright."
                ),
                expert=(
                    "Dell: 350 nits, 1500:1, 99% sRGB, 109 ppi, 5 ms (fast), "
                    "48 to 100 Hz. Stand: 150 mm height, tilt, swivel, pivot."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="camera",
        name="The camera",
        blurb=L(
            standard=(
                "A USB webcam built into the monitor, with a manual shutter. "
                "Three different things can stop it showing you, and they are "
                "not the same."
            ),
            novice=(
                "A webcam built into the screen. It connects to the computer "
                "through USB, inside the screen. There are three different ways "
                "it can stop showing you, and each one behaves differently."
            ),
            expert="Built-in USB webcam with manual shutter; three distinct ways to lose the image.",
        ),
        limits="USB 2.0 interface (Dell's guide); present only on the computer the USB upstream is switched to (the twin's reading)",
        region_ids=["camera"],
        options=[
            _opt(
                "webcam-4mp", "4 megapixel webcam with AI auto framing",
                "The camera a call selects.", BOTH,
                standard=(
                    "Dell's store page lists the camera resolution as 4 "
                    "megapixel. The guide lists video modes of 2560 x 1440 at 30 "
                    "frames a second and 1920 x 1080 or 1280 x 720 at 30 or 60, "
                    "an 81 degree field of view, 2x digital zoom, AI auto "
                    "framing for one person within 1.5 m, and a tilt of 0 to 20 "
                    "degrees. A white LED lights while the camera is in use. An "
                    "earlier reading of the store page for this twin's spec "
                    "reported 5 MP in the description; on re-reading, no such "
                    "figure was found."
                ),
                novice=(
                    "Dell's shop page says the camera has 4 megapixels. Dell's "
                    "guide says it can send a picture as sharp as the screen "
                    "itself, 2,560 by 1,440 dots, 30 times a second. It sees a "
                    "view 81 degrees wide and can keep one person centred in the "
                    "picture as they move, which Dell calls AI auto framing. It "
                    "can be tilted up and down by 20 degrees. A white light comes "
                    "on whenever a program is using it."
                ),
                expert=(
                    "4 MP (store). Guide: QHD at 30 fps, FHD/HD at 30/60, 81 "
                    "degree FOV, 2x digital zoom, single-user auto framing, 0 to "
                    "20 degree tilt, in-use LED."
                ),
            ),
            _opt(
                "manual-shutter", "Manual shutter",
                "Blanks the image; the camera stays connected.", GUIDE,
                standard=(
                    "A slider on the front of the monitor. Dell's guide: slide "
                    "left to close, and once closed the camera replaces the "
                    "image with a black pattern; slide right to open. The "
                    "camera remains a USB device on the computer throughout, so "
                    "a call keeps it selected and the image returns when the "
                    "shutter opens. This is the trace's shutter phase."
                ),
                novice=(
                    "A small slider on the front of the screen that you move "
                    "with a finger. Dell's guide says that when it is closed the "
                    "camera sends a black pattern in place of the picture. The "
                    "camera does not disappear from the computer, so the call "
                    "program still has it, and the picture comes straight back "
                    "when you slide the shutter open."
                ),
                expert="Front slider; closed, the camera sends a black pattern and stays enumerated.",
            ),
            _opt(
                "osd-webcam-off", "Webcam and presence sensor, off in the menu",
                "Removes the camera from the computer altogether.", GUIDE,
                standard=(
                    "Dell's guide separates the shutter from the menu setting "
                    "'Webcam and presence sensor'. Turning that off disables "
                    "the whole webcam module, so the camera and the sensor are "
                    "not visible to the system. The trace does not use it; it "
                    "is here because it is the contrast that makes the shutter "
                    "clear."
                ),
                novice=(
                    "The screen's own menu has a setting that turns the camera "
                    "off completely. Dell's guide says this is different from "
                    "the shutter: with the setting off, the computer cannot see "
                    "that there is a camera at all. The twin's playback does not "
                    "use this setting. It is listed so you can compare it with "
                    "the shutter."
                ),
                expert="OSD setting disables the webcam module: not visible to the system.",
            ),
            _opt(
                "windows-hello-ir", "Infrared camera for Windows Hello",
                "Face sign-in uses a second, infrared camera.", BOTH,
                standard=(
                    "The store page lists the monitor as Windows Hello "
                    "compatible. The guide's front view names an infrared LED "
                    "and an IR camera that supports face recognition, separate "
                    "from the RGB camera, and lists Windows Hello certification "
                    "for face authentication."
                ),
                novice=(
                    "Windows Hello is the Windows feature that signs you in by "
                    "recognising your face. Dell's guide shows that the screen "
                    "has a second camera for this, one that sees infrared "
                    "light, beside the ordinary one, and a small infrared lamp."
                ),
                expert="Separate IR camera and IR LED; Windows Hello face certified.",
            ),
        ],
    ),
    CatalogCategory(
        id="audio",
        name="Microphones, speakers and call buttons",
        blurb=L(
            standard=(
                "Two microphones and two 5 W speakers, presented to a computer "
                "over USB as a speakerphone, with call buttons on the front."
            ),
            novice=(
                "Two microphones and two speakers in the screen. For a call "
                "they reach the computer through USB, working together as a "
                "speakerphone. There are buttons on the front for calls."
            ),
            expert="2 mics, 2 x 5 W, USB speakerphone path, front call buttons.",
        ),
        limits="The microphones reach a computer over USB only (Dell's guide)",
        region_ids=["mics", "speakers"],
        options=[
            _opt(
                "mics-2", "Two digital microphones",
                "Beamforming and noise cancellation, set in the menu.", GUIDE,
                standard=(
                    "Dell's guide lists two digital microphones. Two menu "
                    "settings shape what they pick up: Mic Beamforming narrows "
                    "the pickup angle to 50 degrees either side of centre from "
                    "90, and Mic Noise Cancellation favours a voice in front "
                    "and reduces noise from the sides. A mute button on the "
                    "front lights red while the microphones are muted."
                ),
                novice=(
                    "Dell's guide lists two microphones. Using two lets the "
                    "screen tell where a sound comes from, so it can favour "
                    "the voice in front of it and turn down noise from the "
                    "sides. Dell calls this beamforming. A button on the front "
                    "mutes the microphones and glows red while they are muted."
                ),
                expert="2 digital mics; beamforming +/-50 degrees (else +/-90); mute LED red.",
            ),
            _opt(
                "speakers-2x5w", "Two 5 W speakers",
                "The call's sound, and ordinary playback.", BOTH,
                standard=(
                    "Two speakers of 5 W each (store page and guide); the "
                    "guide gives a frequency response of 150 Hz to 20 kHz. No "
                    "headphone jack appears in the guide's connector list for "
                    "this model."
                ),
                novice=(
                    "Two speakers of 5 watts each, by Dell's figures. Dell's "
                    "list of this model's sockets does not include one for "
                    "headphones."
                ),
                expert="2 x 5 W, 150 Hz to 20 kHz (Dell). No audio jack listed.",
            ),
            _opt(
                "two-audio-paths", "Two audio paths: USB speakerphone and display audio",
                "Only the USB path has the microphones.", GUIDE,
                standard=(
                    "With both a USB cable and an HDMI or DisplayPort cable "
                    "connected, Dell's guide says the computer shows two audio "
                    "devices from the monitor. The echo-cancelling "
                    "speakerphone path runs over USB, carries the microphone "
                    "signal and is the one the guide says conferencing "
                    "applications need. The display audio path runs over the "
                    "video connection and is for playback only: the "
                    "microphone is not supported on it. The twin models the "
                    "USB path."
                ),
                novice=(
                    "A computer can send sound to this screen in two ways. One "
                    "goes through USB and includes the microphones; Dell's "
                    "guide says this is the one a call program needs. The "
                    "other travels with the picture and can only play sound. "
                    "It has no microphone. So a computer that has only a "
                    "picture cable to the screen can play music through it but "
                    "cannot hold a call with it."
                ),
                expert="USB echo-cancelling speakerphone (record + playback) vs display audio (playback only).",
            ),
            _opt(
                "call-buttons", "Teams, call, mute and volume buttons",
                "They work only with a USB upstream connected.", GUIDE,
                standard=(
                    "The front carries a Microsoft Teams button, a hook switch "
                    "for answering and ending calls, microphone mute and "
                    "volume keys. Dell's guide says that with no USB upstream "
                    "cable, pressing the Teams, hook or mute button shows a "
                    "warning on screen. It lists the monitor as certified for "
                    "Microsoft Teams and Zoom, with launch, answer, end and "
                    "reject working on Teams only and volume and mute on both."
                ),
                novice=(
                    "Buttons on the front of the screen start Microsoft Teams, "
                    "answer and end calls, mute the microphones and change the "
                    "volume. They talk to the computer through USB. Dell's "
                    "guide says that if no USB cable to a computer is "
                    "connected, pressing them only brings up a warning."
                ),
                expert="Teams, hook, mute, volume; need a USB upstream. Teams and Zoom certified (guide).",
            ),
        ],
    ),
    CatalogCategory(
        id="upstream",
        name="USB upstream ports",
        blurb=L(
            standard=(
                "Two ways for a computer to reach the hub: USB-C, which also "
                "carries video and power, and USB-B, which carries data only."
            ),
            novice=(
                "The two sockets through which a computer can reach everything "
                "built into the screen. One is a USB-C socket that also carries "
                "the picture and charges a laptop. The other, USB-B, carries "
                "USB only."
            ),
            expert="USB-C (video, data, PD) and USB-B (data) upstream.",
        ),
        limits="Two upstream ports, so two computers; the guide itself says only 'several'",
        region_ids=["usbc-up", "usbb-up", "pd"],
        options=[
            _opt(
                "usbc-upstream-90w", "USB-C upstream with DisplayPort 1.4 Alt Mode and 90 W",
                "One cable for a laptop: picture, data and charging.", BOTH,
                standard=(
                    "USB 5 Gb/s, DisplayPort 1.4 Alt Mode at up to 2560 x 1440 "
                    "and 100 Hz, and USB Power Delivery up to 90 W with "
                    "profiles of 5 V, 9 V and 15 V at 3 A and 20 V at 4.5 A "
                    "(Dell's guide; the store page gives the 90 W)."
                ),
                novice=(
                    "The socket for a laptop. One cable carries the laptop's "
                    "picture to the screen, connects the laptop to everything "
                    "in the screen, and charges the laptop with up to 90 "
                    "watts. All three figures are Dell's."
                ),
                expert="USB-C: 5 Gb/s, DP 1.4 Alt Mode QHD at 100 Hz, PD 90 W (20 V x 4.5 A).",
            ),
            _opt(
                "usbb-upstream", "USB-B upstream",
                "The second computer's path to the hub.", GUIDE,
                standard=(
                    "One USB-B upstream port at 5 Gb/s. A computer on HDMI or "
                    "DisplayPort needs this second cable to see the hub, the "
                    "camera, the microphones and the Ethernet port."
                ),
                novice=(
                    "A second USB socket for a computer. A computer that sends "
                    "its picture through HDMI or DisplayPort needs this extra "
                    "cable as well, or it will not see the camera, the "
                    "microphones or anything plugged into the screen."
                ),
                expert="USB-B upstream, 5 Gb/s: required with HDMI or DP for any USB function.",
            ),
            _opt(
                "usbc-prioritization", "USB-C Prioritization (menu setting)",
                "High resolution or high data speed on the USB-C cable.", GUIDE,
                standard=(
                    "Dell's guide describes a menu item that gives priority to "
                    "high resolution or to high data speed when the USB-C port "
                    "is carrying DisplayPort Alt Mode, and a table in which "
                    "USB devices run at 480 Mb/s when high resolution is "
                    "selected. The guide's tables for this model do not say "
                    "which setting is the default or which one 2560 x 1440 at "
                    "100 Hz needs, so the twin states the setting exists and "
                    "claims no speed for the trace. The webcam is a USB 2.0 "
                    "device and is within 480 Mb/s either way."
                ),
                novice=(
                    "A USB-C cable has a fixed number of wires inside, and the "
                    "picture and USB data have to share them. A setting in the "
                    "screen's menu chooses which gets more. Dell's guide says "
                    "that when the picture is given priority, USB devices run "
                    "at a slower speed. The guide does not make clear which "
                    "way this model is set when new, so the twin does not say."
                ),
                expert=(
                    "OSD: High Resolution vs High Data Speed in Alt Mode; USB "
                    "falls to 480 Mb/s in the former. Default for this model "
                    "not found."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="video",
        name="Video inputs and output",
        blurb=L(
            standard="HDMI and DisplayPort inputs for a second computer, and a DisplayPort output.",
            novice=(
                "Sockets for the picture from a second computer, and one that "
                "passes a picture on to another screen."
            ),
            expert="HDMI in, DP 1.4 in, DP 1.4 out (MST).",
        ),
        limits="Video inputs carry no USB: a computer on one of them needs the USB-B cable too",
        region_ids=["hdmi-in", "scaler"],
        options=[
            _opt(
                "hdmi-in", "HDMI input",
                "The desktop's picture in the trace.", BOTH,
                standard=(
                    "One HDMI port, up to 2560 x 1440 at 100 Hz. The store "
                    "page lists HDMI 2.1; the guide specifies HDMI 2.1 TMDS "
                    "and footnotes that FRL, DSC, HDR and several other "
                    "optional features are not supported."
                ),
                novice=(
                    "One HDMI socket, the kind most computers and televisions "
                    "use. By Dell's figures it carries the full picture, 2,560 "
                    "by 1,440 dots, at up to 100 pictures a second."
                ),
                expert="HDMI 2.1 TMDS, QHD at 100 Hz; no FRL, DSC or HDR.",
            ),
            _opt(
                "dp-in", "DisplayPort 1.4 input",
                "An alternative to HDMI for the second computer.", GUIDE,
                standard="One DisplayPort 1.4 input, up to 2560 x 1440 at 100 Hz. Not used in the trace and not drawn on the map.",
                novice=(
                    "A DisplayPort socket, another kind of picture connection. "
                    "A second computer can use it in place of HDMI. The twin's "
                    "playback does not use it, so it is not drawn on the map."
                ),
                expert="DP 1.4 in, QHD at 100 Hz. Not drawn.",
            ),
            _opt(
                "dp-out-mst", "DisplayPort 1.4 output (MST)",
                "Daisy-chains a second monitor.", GUIDE,
                standard=(
                    "One DisplayPort output for monitors that support "
                    "Multi-Stream Transport, shipped with a rubber plug in "
                    "it. The guide gives how many 2560 x 1440 monitors can be "
                    "chained at each link rate. Not used in the trace and not "
                    "drawn on the map."
                ),
                novice=(
                    "A socket that passes a picture on to a second screen, so "
                    "that two screens can run from one cable to the computer. "
                    "The twin's playback does not use it."
                ),
                expert="DP 1.4 out, MST. Not drawn.",
            ),
        ],
    ),
    CatalogCategory(
        id="kvm",
        name="USB KVM",
        blurb=L(
            standard=(
                "The menu pairs a USB upstream port with each video input, so "
                "choosing a computer's picture also hands it the hub."
            ),
            novice=(
                "KVM stands for keyboard, video, mouse. It lets two computers "
                "share one keyboard, one screen and one mouse. Choosing a "
                "computer's picture also gives that computer everything "
                "plugged into, and built into, the screen."
            ),
            expert="OSD pairs a USB upstream with each video input; the hub follows the input.",
        ),
        limits="One hub, one upstream at a time: the built-in devices cannot be shared out between two computers",
        region_ids=["kvm", "usb-hub", "usbc-up", "usbb-up"],
        options=[
            _opt(
                "usb-kvm", "USB KVM with two upstream ports",
                "What moves the camera along with the keyboard.", GUIDE,
                standard=(
                    "Dell's guide says the monitor supports USB KVM. Its menu "
                    "has a USB item that assigns a USB upstream port to the "
                    "DisplayPort and HDMI inputs, so that the downstream ports "
                    "are used by the currently selected source, and a KVM "
                    "setup guide for connecting several computers with one "
                    "keyboard and mouse. The guide never says in one sentence "
                    "that the webcam, microphones and speakers follow the "
                    "selected upstream. It implies it three times: its "
                    "troubleshooting entry for a microphone or webcam that "
                    "does not work says to switch the USB source in the menu "
                    "when both USB-C and USB-B are connected; the webcam's "
                    "interface is USB; and the microphone signal is said to "
                    "reach the computer over USB. The twin's trace is that "
                    "reading."
                ),
                novice=(
                    "Dell's guide says the screen can share a keyboard and "
                    "mouse between computers, and that its menu ties each "
                    "picture input to a USB socket. The guide does not say "
                    "outright that the camera and microphones are switched "
                    "too. But it does say that if the camera or microphone is "
                    "not working and two computers are connected, you should "
                    "switch the USB source in the menu. That only makes sense "
                    "if they are behind the same switch as the keyboard, and "
                    "that is how the twin draws it."
                ),
                expert=(
                    "USB KVM; OSD assigns an upstream to DP/HDMI. Device "
                    "following is implied by the guide (troubleshooting, USB "
                    "webcam, USB mic path), not stated."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="downstream",
        name="Downstream ports and network",
        blurb=L(
            standard="Four USB ports for the desk's own devices and a Gigabit Ethernet port, all on the hub.",
            novice=(
                "Four USB sockets for things like a keyboard, a mouse or a "
                "phone, and a socket for a wired network. All of them belong "
                "to whichever computer is selected."
            ),
            expert="4 downstream USB, RJ45 1 GbE; all behind the hub.",
        ),
        limits="At most 34 W to downstream ports: 2 x 4.5 W + 10 W + 15 W (arithmetic on Dell's figures)",
        region_ids=["ports", "ethernet", "usb-hub"],
        options=[
            _opt(
                "usb-a-rear", "Rear USB-A, 5 Gb/s",
                "For the keyboard and mouse.", GUIDE,
                standard="Two rear USB-A downstream ports at 5 Gb/s, up to 0.9 A each (Dell's guide). At 5 V that is 4.5 W each, the twin's arithmetic.",
                novice=(
                    "Two USB sockets on the back, the natural place for a "
                    "keyboard and a mouse. Dell's guide says each can supply "
                    "up to 0.9 amps, which at USB's 5 volts is 4.5 watts."
                ),
                expert="2 x USB-A 5 Gb/s, 0.9 A each.",
            ),
            _opt(
                "usb-a-bc12", "Quick-access USB-A with BC 1.2",
                "A charging port at the front.", GUIDE,
                standard="One quick-access USB-A port at 5 Gb/s with BC 1.2 charging: 5 V at 1.5 A typical, 2 A maximum, 10 W (Dell's guide).",
                novice=(
                    "One easy-to-reach USB socket that can charge a phone "
                    "faster than an ordinary USB socket, up to 10 watts by "
                    "Dell's figure."
                ),
                expert="USB-A BC 1.2, 2 A max (10 W).",
            ),
            _opt(
                "usb-c-15w", "Quick-access USB-C, up to 15 W",
                "Where the phone charges in the trace.", BOTH,
                standard="One quick-access USB-C downstream port at 5 Gb/s, up to 15 W (5 V at 3 A), data and charging but no video (Dell).",
                novice=(
                    "One easy-to-reach USB-C socket that supplies up to 15 "
                    "watts, Dell's figure. The twin's playback has a phone "
                    "charging here. It cannot carry a picture."
                ),
                expert="USB-C downstream, 5 Gb/s, 15 W, no video.",
            ),
            _opt(
                "rj45", "RJ45 Gigabit Ethernet",
                "A wired network that follows the selected computer.", BOTH,
                standard=(
                    "One RJ45 port, up to 1000 Mb/s, with MAC address "
                    "pass-through and Wake-on-LAN (Dell's guide; the store "
                    "page lists Gigabit Ethernet). The guide says it needs a "
                    "USB upstream connection, USB-C or A-to-B."
                ),
                novice=(
                    "A socket for a wired network cable, at up to 1,000 "
                    "megabits a second by Dell's figure. Dell's guide says it "
                    "works only when a USB cable to a computer is connected, "
                    "because inside the screen it is a USB device."
                ),
                expert="1 GbE over USB, MAC pass-through, WoL; needs an upstream.",
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb=L(
            standard=(
                "An internal supply that feeds the display, charges a laptop "
                "and powers the USB ports. Most of its maximum is for other "
                "devices."
            ),
            novice=(
                "The screen plugs straight into the wall and has its power "
                "supply inside. That supply runs the screen, charges a laptop "
                "and powers the USB sockets. Most of the power it can draw is "
                "for those other things, not for the screen."
            ),
            expert="Internal PSU: display, 90 W PD, port power.",
        ),
        limits="205 W maximum at the wall (Dell), at full brightness with every USB port fully loaded",
        region_ids=["psu", "pd"],
        options=[
            _opt(
                "internal-psu", "Internal power supply: 20.9 W on mode, 205 W maximum",
                "The gap between the two figures is the hub.", BOTH,
                standard=(
                    "Dell's figures: 0.3 W off, 0.5 W standby, 1.0 W networked "
                    "standby, 20.9 W on mode as defined in EU 2019/2021, and "
                    "205 W maximum, footnoted as the maximum brightness and "
                    "contrast setting with maximum power loading on all USB "
                    "ports. The port ceilings Dell publishes sum to 124 W: 90 "
                    "W of power delivery, 15 W, 10 W and two ports at 0.9 A. "
                    "So at least 60% of the maximum is power the monitor can "
                    "hand on, and at most 81 W is its own. The sums are the "
                    "twin's arithmetic; the monitor's own draw in a call is "
                    "not published and the trace's 26 W is illustrative."
                ),
                novice=(
                    "Dell gives two very different numbers. In normal use, "
                    "measured in a standard way, the screen takes about 21 "
                    "watts. At most it can draw 205 watts. Dell's footnote "
                    "explains the larger number: it is measured with the "
                    "screen at full brightness and every USB socket supplying "
                    "as much as it can. Add up what the sockets can supply, 90 "
                    "watts to a laptop and up to 34 to the four small sockets, "
                    "and you get 124 watts. So well over half of the 205 is "
                    "power passing through to other things."
                ),
                expert=(
                    "Dell: 0.3 / 0.5 / 20.9 / 205 W. Max is full brightness "
                    "with all USB ports loaded; port ceilings total 124 W."
                ),
            ),
        ],
    ),
]
