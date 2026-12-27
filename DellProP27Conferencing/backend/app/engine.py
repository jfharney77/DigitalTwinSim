"""Pure call engine for the Dell Pro P 27 USB-C Hub Conferencing Monitor (P2726DEB).

``simulate()`` returns the deterministic trace of one video call on a shared
desk: the monitor in standby, a laptop plugged in by one USB-C cable, the
monitor's devices appearing on it, a call joined, the camera shutter closed
and opened, the monitor switched to a desktop on HDMI and USB-B, the switch
back, and the call ending. Same purity rule as every twin in this repo: no
FastAPI, no IO, no timers, no randomness. The frontend owns the playback
clock.

Very little of a step is authored. A step says whether the laptop is plugged
in, whose picture is on the panel, which upstream port the hub faces, whether
a host has enumerated it, which devices the call is using, where the shutter
is, and three wattages. Everything else is computed here and recomputed in
``tests/test_engine.py``:

* devices: every enumerated device is on ``usb_host``, so ``devices_split``
  is 0 by construction and the test checks it against the authored facts;
* the call: a device the call uses must be on the laptop, or the engine
  refuses the step; a device it stops using is counted as lost;
* the camera: ``camera_image`` is in use and shutter open, nothing else;
* power: ``wall == monitor + laptop + downstream``, each inside Dell's
  ceilings, or the engine refuses the step.

The 90 W contract, the port ceilings and the 0.5 / 20.9 / 205 W figures are
Dell's. The watts drawn on each step and the timings are illustrative. That
the camera, microphones, speakers and network port follow the selected USB
upstream is the twin's reading of Dell's guide, which implies it in three
places and states it in none (see README.md).
"""

from __future__ import annotations

from .leveling import L
from .models import DeskState, HostState

#: USB Power Delivery on the USB-C upstream port (Dell): up to 90 W, top
#: profile 20 V at 4.5 A.
PD_WATTS = 90.0
PD_VOLTS = 20.0
PD_AMPS = 4.5

#: Dell's power figures for the monitor. "On mode" is the EU 2019/2021
#: measurement; the maximum is "maximum brightness and contrast with maximum
#: power loading on all USB ports" (Dell's footnote, translated).
OFF_W = 0.3
STANDBY_W = 0.5
OPERATING_W = 20.9
MAX_WALL_W = 205.0

#: Downstream charging ceilings (Dell): two rear USB-A ports at up to 0.9 A,
#: one quick-access USB-A with BC 1.2 at up to 2 A (10 W), one quick-access
#: USB-C at up to 15 W. The 4.5 W is 5 V x 0.9 A, the twin's arithmetic.
USB_VOLTS = 5.0
REAR_USB_A_PORTS = 2
REAR_USB_A_W = USB_VOLTS * 0.9  # 4.5
FRONT_USB_A_BC12_W = 10.0
FRONT_USB_C_W = 15.0
DOWNSTREAM_MAX_W = REAR_USB_A_PORTS * REAR_USB_A_W + FRONT_USB_A_BC12_W + FRONT_USB_C_W  # 34
#: The most the monitor can hand to other devices, and what Dell's maximum
#: then leaves for the monitor itself. Arithmetic on Dell's figures.
HANDED_ON_MAX_W = PD_WATTS + DOWNSTREAM_MAX_W  # 124
OWN_MAX_W = MAX_WALL_W - HANDED_ON_MAX_W  # 81

#: The monitor's own draw with its speakers, microphones and camera working
#: in a call, and with the speakerphone idle. Illustrative.
IN_CALL_W = 26.0
SPEAKERPHONE_IDLE_W = 23.0

#: Every USB device built into the monitor, in the order the UI lists them.
DEVICES = ["hub", "camera", "microphones", "speakers", "ethernet"]
#: The three a call uses.
CALL_DEVICES = ["camera", "microphones", "speakers"]
#: Device id -> the map region that draws it.
DEVICE_REGION = {
    "hub": "usb-hub",
    "camera": "camera",
    "microphones": "mics",
    "speakers": "speakers",
    "ethernet": "ethernet",
}
#: Regions tinted with the USB host's colour: the switch, the devices and
#: the downstream ports behind the hub.
USB_OWNED_REGIONS = ["kvm", *DEVICE_REGION.values(), "ports"]

#: The two computers: (id, label, link, cables, [map regions on its video
#: path], [map regions on its USB path]).
HOSTS = [
    ("laptop", "Laptop", "usb-c", 1,
     ["laptop", "cable-usbc", "usbc-up"], ["laptop", "cable-usbc", "usbc-up"]),
    ("desktop", "Desktop", "hdmi+usb-b", 2,
     ["desktop", "cable-hdmi", "hdmi-in"], ["desktop", "cable-usbb", "usbb-up"]),
]
HOST_IDS = [h[0] for h in HOSTS]
#: The call in this trace runs on the laptop.
CALL_HOST = "laptop"


def _steps() -> list[dict]:
    """The call as a list of moments, before the ledgers are run."""
    return [
        dict(
            phase="off",
            label="Monitor in standby, laptop not plugged in",
            description=L(
                novice=(
                    "A 27-inch screen stands on a desk that two computers "
                    "share. A desktop computer under the desk is already "
                    "wired to it with two cables: one for its picture and "
                    "one for USB. A laptop is about to arrive. Built into "
                    "the screen are a camera, two microphones and two "
                    "speakers, everything a video call needs. Nothing is "
                    "selected yet, so the screen is asleep and takes half "
                    "a watt from the wall, which is Dell's figure. One "
                    "counter to keep an eye on is 'devices split between "
                    "computers'. It reads zero now and it will read zero on "
                    "every step, and that is the whole lesson."
                ),
                standard=(
                    "The monitor is on mains power in standby at 0.5 W "
                    "(Dell's figure). A desktop is already cabled to it "
                    "twice, HDMI for its picture and USB-B for data, but "
                    "its input is not selected. The laptop is not plugged "
                    "in. The camera, the two microphones, the two speakers "
                    "and the Ethernet port are USB devices behind the "
                    "monitor's hub, and with no upstream computer selected "
                    "the hub has no host, so none of them belongs to "
                    "anybody. Devices split between computers: 0, here and "
                    "on every step."
                ),
                expert=(
                    "Standby 0.5 W (Dell). Desktop cabled on HDMI + USB-B, "
                    "not selected. No upstream host; nothing enumerated."
                ),
            ),
            plugged=False, video="none", usb="none", enumerated=False,
            call=False, using=[], shutter=False,
            monitor=STANDBY_W, pd=0.0, down=0.0, duration=1000, cost=1,
        ),
        dict(
            phase="plug",
            label="The laptop plugs in: one cable, a 90 W contract, a picture",
            description=L(
                novice=(
                    "The laptop is plugged into the screen with one USB-C "
                    "cable. Three things travel along that one cable. "
                    "Power goes to the laptop: the two agree that the "
                    "screen may supply up to 90 watts, Dell's figure, so "
                    "the laptop's charger can stay in the bag. The "
                    "laptop's picture goes the other way and appears on "
                    "the screen. And a USB connection is made, although "
                    "the laptop has not yet found what is at the other end "
                    "of it. The screen itself now uses about 21 watts, "
                    "Dell's figure for normal use, and the laptop is "
                    "taking about 65 watts to charge, a made-up but "
                    "plausible number."
                ),
                standard=(
                    "The laptop is connected to the USB-C upstream port, "
                    "the one socket on this monitor that is a video input, "
                    "a USB upstream and a charger at once. USB Power "
                    "Delivery settles a contract of up to 90 W (Dell's "
                    "figure; the top profile is 20 V at 4.5 A), the "
                    "laptop's DisplayPort stream arrives in Alt Mode and "
                    "the panel lights at 2560 x 1440. The hub now faces "
                    "the laptop but has not been enumerated, so no device "
                    "is on any computer yet. The monitor draws 20.9 W "
                    "(Dell's on-mode figure) and the laptop about 65 W "
                    "(illustrative): 86.9 W at the wall with the "
                    "keyboard and mouse."
                ),
                expert=(
                    "USB-C attach: PD up to 90 W (Dell), DP Alt Mode, "
                    "panel lit. Hub faces laptop, not yet enumerated. "
                    "Wall 86.9 W; draws illustrative."
                ),
            ),
            plugged=True, video="laptop", usb="laptop", enumerated=False,
            call=False, using=[], shutter=False,
            monitor=OPERATING_W, pd=65.0, down=1.0, duration=1500, cost=1,
        ),
        dict(
            phase="enumerate",
            label="Five devices appear on the laptop",
            description=L(
                novice=(
                    "Over the next second or two the laptop discovers what "
                    "the cable leads to. First it finds a USB hub, which "
                    "is a box with several USB sockets, built into the "
                    "screen. Then, behind the hub, it finds a camera, a "
                    "pair of microphones, a pair of speakers and a network "
                    "socket. To the laptop these look exactly like things "
                    "plugged into its own USB ports, because that is what "
                    "they are: USB devices that happen to live inside the "
                    "screen. All five are now the laptop's. The keyboard "
                    "and mouse plugged into the back of the screen come "
                    "along with them."
                ),
                standard=(
                    "The laptop enumerates the monitor's USB tree: the hub "
                    "first, then the camera, the microphones, the speakers "
                    "and the Ethernet adapter behind it. Dell's guide "
                    "lists the webcam as a USB 2.0 device, says the "
                    "microphone signal reaches the computer over USB, and "
                    "says the RJ45 port needs a USB upstream. So each of "
                    "these is an ordinary USB device whose host is "
                    "whichever computer the hub's upstream side is "
                    "switched to. All five are on the laptop; devices "
                    "split between computers, 0. The desk's keyboard and "
                    "mouse on the rear USB-A ports arrive the same way."
                ),
                expert=(
                    "Enumeration: hub, then camera (USB 2.0), mics, "
                    "speakers, NIC. All five on laptop. Split 0."
                ),
            ),
            plugged=True, video="laptop", usb="laptop", enumerated=True,
            call=False, using=[], shutter=False,
            monitor=OPERATING_W, pd=65.0, down=1.0, duration=2000, cost=1,
        ),
        dict(
            phase="join",
            label="The call starts on the laptop",
            description=L(
                novice=(
                    "The person joins a video call on the laptop. The call "
                    "program looks for a camera, a microphone and a "
                    "speaker, finds the three in the screen and uses them. "
                    "A small white light beside the camera comes on to "
                    "show it is in use. The other people on the call can "
                    "now see and hear the desk. The counter 'monitor "
                    "devices the call is using' reads three of three. A "
                    "phone has also been put on charge at the front of the "
                    "screen. The wall now supplies about 119 watts, and "
                    "only 26 of them are for the screen itself. The rest "
                    "is passing through to the laptop and the phone."
                ),
                standard=(
                    "A call is joined on the laptop and the application "
                    "selects the monitor's camera, microphones and "
                    "speakers: three of three. The webcam LED lights white "
                    "(Dell's guide) and an image leaves the monitor over "
                    "USB. A phone is charging on the front USB-C port. The "
                    "power ledger is 26 W for the monitor with its "
                    "speakers and camera working, 80 W to the laptop and "
                    "13 W to downstream ports: 119 W at the wall, inside "
                    "Dell's 205 W maximum. Only the 90 W and 205 W are "
                    "Dell's; the draws are illustrative. Note what the "
                    "ledger says already: more than three quarters of the "
                    "wall draw is power handed on."
                ),
                expert=(
                    "Call on laptop uses camera, mics, speakers (3/3). "
                    "LED white. Wall 119 = 26 + 80 + 13; draws "
                    "illustrative."
                ),
            ),
            plugged=True, video="laptop", usb="laptop", enumerated=True,
            call=True, using=["camera", "microphones", "speakers"], shutter=False,
            monitor=IN_CALL_W, pd=80.0, down=13.0, duration=4000, cost=1,
        ),
        dict(
            phase="shutter",
            label="Shutter closed: the camera stays, the image goes",
            description=L(
                novice=(
                    "The person slides a small shutter across the camera "
                    "with a finger. This is a physical slider on the front "
                    "of the screen, not a button in a program. Look at "
                    "what changes and what does not. The camera is still "
                    "there as far as the laptop is concerned, and the call "
                    "is still using it. But the picture of the room has "
                    "stopped: Dell's guide says that with the shutter "
                    "closed the camera sends a black pattern in place of "
                    "the image. The microphones are untouched, so the "
                    "person can still be heard. 'Camera image' reads no, "
                    "and the call still counts three devices."
                ),
                standard=(
                    "The shutter is slid closed. Dell's guide calls it a "
                    "manual shutter and says that once it is closed the "
                    "camera replaces the image with a black pattern. The "
                    "camera is still enumerated on the laptop and the call "
                    "still holds it: three of three devices, camera image "
                    "no. The guide separates this from turning off the "
                    "webcam in the monitor's menu, which removes the "
                    "camera from the system altogether. So there are two "
                    "different ways for a camera to stop showing you, and "
                    "the switch in two steps' time will be a third. The "
                    "microphones are a separate device with their own "
                    "mute button and are not affected."
                ),
                expert=(
                    "Manual shutter closed: camera still enumerated and "
                    "selected, black pattern sent (Dell). Image false. "
                    "Mics unaffected."
                ),
            ),
            plugged=True, video="laptop", usb="laptop", enumerated=True,
            call=True, using=["camera", "microphones", "speakers"], shutter=True,
            monitor=IN_CALL_W, pd=80.0, down=13.0, duration=30_000, cost=1,
        ),
        dict(
            phase="shutter",
            label="Shutter opened: the image is back",
            description=L(
                novice=(
                    "The shutter is slid open again and the picture of "
                    "the room returns at once. Nothing had to be found "
                    "again or chosen again, because the camera never went "
                    "away. Remember how easy that was. The next step also "
                    "takes the camera away from the call, in a very "
                    "different manner, and getting it back will not be as "
                    "simple."
                ),
                standard=(
                    "The shutter is opened and the image returns with no "
                    "re-enumeration and no reselection, because the "
                    "device never left the laptop. The call is back to "
                    "what it was at the join: three devices in use, an "
                    "image leaving the monitor. This is the baseline for "
                    "the next step, which removes the camera from the "
                    "call by a different route."
                ),
                expert="Shutter open: image resumes, no re-enumeration. 3/3 in use.",
            ),
            plugged=True, video="laptop", usb="laptop", enumerated=True,
            call=True, using=["camera", "microphones", "speakers"], shutter=False,
            monitor=IN_CALL_W, pd=80.0, down=13.0, duration=30_000, cost=1,
        ),
        dict(
            phase="kvm",
            label="Switch to the desktop: every device moves at once",
            description=L(
                novice=(
                    "In the middle of the call the person needs something "
                    "on the desktop computer, and switches the screen over "
                    "to it. The desktop's picture appears. The keyboard "
                    "and mouse now work the desktop, which is what the "
                    "person wanted. But the camera, the microphones and "
                    "the speakers sit behind the same switch as the "
                    "keyboard, so they have gone to the desktop too. The "
                    "laptop sees all five devices unplugged at once, "
                    "exactly as if the cable had been pulled. The call is "
                    "still running on the laptop, but it now has none of "
                    "the screen's three devices: no camera in the screen, "
                    "no microphones, no speakers. Nothing was split. They "
                    "all moved together. The laptop is still charging, "
                    "because power does not go through the switch."
                ),
                standard=(
                    "The person switches the monitor to the desktop: "
                    "HDMI for video and, paired with it in the monitor's "
                    "USB menu, the USB-B upstream port. The hub's upstream "
                    "side moves from USB-C to USB-B, so the laptop sees "
                    "the hub and everything behind it detach, and the "
                    "desktop enumerates the same five devices. The "
                    "keyboard and mouse follow, which was the point. The "
                    "camera, microphones and speakers follow as well, "
                    "which was not: the call on the laptop is now using 0 "
                    "of 3 monitor devices and has lost 3. Devices split "
                    "between computers is still 0. Power is a separate "
                    "path: the laptop still draws 80 W (illustrative) on "
                    "its 90 W contract. With a webcam and headset plugged "
                    "into the laptop itself the call would still have 3. "
                    "What the call does next depends on the operating "
                    "system and the application, and the twin does not "
                    "predict it."
                ),
                expert=(
                    "Input to HDMI, USB upstream to USB-B. Hub and all "
                    "five devices re-enumerate on desktop. Call on laptop: "
                    "0/3, lost 3. Split 0. PD unchanged."
                ),
            ),
            plugged=True, video="desktop", usb="desktop", enumerated=True,
            call=True, using=[], shutter=False,
            monitor=SPEAKERPHONE_IDLE_W, pd=80.0, down=13.0, duration=5000, cost=4,
        ),
        dict(
            phase="return",
            label="Switch back: the devices return, the call has not taken them",
            description=L(
                novice=(
                    "The person switches the screen back to the laptop. "
                    "The laptop's picture returns, and the laptop finds "
                    "the hub, the camera, the microphones, the speakers "
                    "and the network socket all over again, as if they "
                    "had just been plugged in. So the devices are back. "
                    "The call is another matter. As far as the call "
                    "program knows, its camera and microphone were "
                    "unplugged a minute ago, and new ones have just "
                    "appeared. Whether it starts using them by itself "
                    "depends on the program and on the computer's "
                    "settings. In this trace it has not: three devices are "
                    "back on the laptop and waiting to be chosen."
                ),
                standard=(
                    "The monitor is switched back to USB-C. The laptop "
                    "enumerates the hub and its five devices again; all "
                    "five are on the laptop and none is split. Returning "
                    "the devices does not return them to the call. The "
                    "application lost its camera, microphone and speaker "
                    "endpoints at the switch, and these are fresh "
                    "arrivals. Whether an application picks them up by "
                    "itself varies with the operating system and the "
                    "application, so the trace shows the case that "
                    "surprises people: three devices present, 0 of 3 in "
                    "use, 3 waiting to be reselected."
                ),
                expert=(
                    "Back to USB-C: five devices re-enumerate on laptop. "
                    "Call still 0/3; 3 pending reselection (application "
                    "dependent)."
                ),
            ),
            plugged=True, video="laptop", usb="laptop", enumerated=True,
            call=True, using=[], shutter=False,
            monitor=SPEAKERPHONE_IDLE_W, pd=80.0, down=13.0, duration=5000, cost=2,
        ),
        dict(
            phase="return",
            label="The camera, microphones and speakers are chosen again",
            description=L(
                novice=(
                    "The person opens the call program's settings and "
                    "picks the screen's camera, microphones and speakers "
                    "again. The call is whole again: three of three "
                    "devices, and the others can see and hear the desk. "
                    "Count what one press of the switch cost. The call "
                    "lost three devices, the people on it lost the "
                    "picture and the sound from this desk for a while, "
                    "and somebody had to put things right by hand. None of "
                    "that is a fault. It follows from where the camera "
                    "lives."
                ),
                standard=(
                    "The camera, microphones and speakers are reselected "
                    "in the call application and the call is back to "
                    "three of three, with an image leaving the monitor. "
                    "The cost of the round trip is on the counters: three "
                    "devices lost, a stretch with none of the monitor's "
                    "devices in the call, and a manual step to recover. "
                    "The power ledger never moved from 80 W to the laptop "
                    "throughout, because charging is not behind the "
                    "switch."
                ),
                expert="Devices reselected: 3/3, image resumes. Lost 3 over the round trip.",
            ),
            plugged=True, video="laptop", usb="laptop", enumerated=True,
            call=True, using=["camera", "microphones", "speakers"], shutter=False,
            monitor=IN_CALL_W, pd=80.0, down=13.0, duration=20_000, cost=1,
        ),
        dict(
            phase="end",
            label="The call ends; the desk stays as it is",
            description=L(
                novice=(
                    "The call is over. The camera's light goes out and no "
                    "picture leaves the screen. The laptop keeps the "
                    "screen, the keyboard and all five devices, and its "
                    "battery is nearly full, so it takes less power. The "
                    "wall now supplies about 79 watts. Dell says this "
                    "screen can draw up to 205 watts, but that figure "
                    "counts every socket charging something as hard as it "
                    "can: up to 90 watts to a laptop and up to 34 to the "
                    "four small USB sockets. That is 124 of the 205 "
                    "handed on to other things. In normal use by Dell's "
                    "measure, the screen itself takes about 21."
                ),
                standard=(
                    "The call ends and the camera is released: LED off, "
                    "no image. All five devices stay on the laptop. The "
                    "ledger settles at 20.9 W for the monitor, 45 W to a "
                    "nearly full laptop and 13 W to ports: 78.9 W. Dell's "
                    "205 W maximum is defined with every USB port fully "
                    "loaded, and the port ceilings Dell publishes are 90 W "
                    "of power delivery, 15 W on the front USB-C, 10 W on "
                    "the BC 1.2 port and 0.9 A on each rear port. That is "
                    "124 W of the 205 that the monitor can hand on, "
                    "against a 20.9 W on-mode figure. Most of the "
                    "nameplate is not the display."
                ),
                expert=(
                    "Call ends, camera released. Wall 78.9 = 20.9 + 45 + "
                    "13. Dell max 205 W includes 124 W of port ceilings."
                ),
            ),
            plugged=True, video="laptop", usb="laptop", enumerated=True,
            call=False, using=[], shutter=False,
            monitor=OPERATING_W, pd=45.0, down=13.0, duration=10_000, cost=1,
        ),
    ]


def devices_on(usb_host: str, enumerated: bool) -> dict[str, str]:
    """Which computer each device is on. There is one upstream switch, so
    there is one answer for all five, or none before enumeration."""
    if not enumerated or usb_host == "none":
        return {}
    return {device: usb_host for device in DEVICES}


def camera_image(in_use: bool, shutter_closed: bool) -> bool:
    """A picture of the room leaves the monitor only when an application is
    using the camera and the shutter is open."""
    return in_use and not shutter_closed


def wall_watts(monitor: float, pd: float, downstream: float, contract: float) -> float:
    """The wall ledger. Refuses a step that breaks one of Dell's ceilings, so
    an illustrative draw can never be authored past a published limit."""
    if pd > contract:
        raise ValueError(f"laptop draws {pd} W on a {contract} W contract")
    if contract > PD_WATTS:
        raise ValueError(f"contract {contract} W exceeds Dell's {PD_WATTS} W")
    if downstream > DOWNSTREAM_MAX_W:
        raise ValueError(f"downstream {downstream} W exceeds the ports' {DOWNSTREAM_MAX_W} W")
    wall = round(monitor + pd + downstream, 3)
    if wall > MAX_WALL_W:
        raise ValueError(f"wall {wall} W exceeds Dell's {MAX_WALL_W} W maximum")
    return wall


def _active_regions(s: dict) -> list[str]:
    """What is lit, derived from the step's facts and never authored."""
    lit = ["psu"]
    if s["plugged"]:
        lit += ["laptop", "cable-usbc", "usbc-up", "pd"]
    for hid, _label, _link, _cables, video_path, usb_path in HOSTS:
        if s["video"] == hid:
            lit += [*video_path, "scaler", "panel"]
        if s["usb"] == hid:
            lit += [*usb_path, "kvm"]
    if s["enumerated"] and s["usb"] != "none":
        lit += [*DEVICE_REGION.values(), "ports"]
    return list(dict.fromkeys(lit))


def simulate() -> list[DeskState]:
    """The call as pure data, with every ledger run over it."""
    states: list[DeskState] = []
    elapsed = 0
    lost = 0
    previous_using: list[str] = []
    for i, s in enumerate(_steps()):
        elapsed += s["duration"]
        on = devices_on(s["usb"], s["enumerated"])
        using = list(s["using"])
        for device in using:
            if not s["call"] or on.get(device) != CALL_HOST:
                raise ValueError(f"step {i}: the call cannot use {device!r}, which is not on the {CALL_HOST}")
        lost += len([d for d in previous_using if d not in using]) if s["call"] else 0
        previous_using = using
        in_use = "camera" in using
        present = [d for d in CALL_DEVICES if on.get(d) == CALL_HOST]
        contract = PD_WATTS if s["plugged"] else 0.0
        owners: dict[str, str] = {}
        if s["video"] != "none":
            owners["panel"] = s["video"]
        if on:
            owners.update({region: s["usb"] for region in USB_OWNED_REGIONS})
        hosts = [
            HostState(
                id=hid,
                label=label,
                link=link,
                connected=s["plugged"] if hid == "laptop" else True,
                cables=cables if (hid != "laptop" or s["plugged"]) else 0,
                has_video=s["video"] == hid,
                has_usb=bool(on) and s["usb"] == hid,
                devices=[d for d in DEVICES if on.get(d) == hid],
                in_call=s["call"] and hid == CALL_HOST,
                charge_watts=s["pd"] if hid == "laptop" else 0.0,
            )
            for hid, label, link, cables, _video, _usb in HOSTS
        ]
        states.append(
            DeskState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=_active_regions(s),
                laptop_plugged=s["plugged"],
                video_host=s["video"],
                usb_host=s["usb"],
                devices_on=on,
                devices_split=sum(1 for host in on.values() if host != s["usb"]),
                camera_in_use=in_use,
                shutter_closed=s["shutter"],
                camera_image=camera_image(in_use, s["shutter"]),
                call_active=s["call"],
                call_camera="camera" in using,
                call_microphones="microphones" in using,
                call_speakers="speakers" in using,
                call_devices=len(using),
                cf_call_devices=len(CALL_DEVICES) if s["call"] else 0,
                reselect_pending=len([d for d in present if d not in using]) if s["call"] else 0,
                call_devices_lost=lost,
                pd_contract_watts=contract,
                pd_watts_to_laptop=s["pd"],
                downstream_watts=s["down"],
                monitor_watts=s["monitor"],
                wall_watts=wall_watts(s["monitor"], s["pd"], s["down"], contract),
                region_owners=owners,
                hosts=hosts,
                elapsed_ms=elapsed,
                cycle_cost=s["cost"],
            )
        )
    return states
