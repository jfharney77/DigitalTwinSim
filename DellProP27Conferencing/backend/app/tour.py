"""The narrated tour of the Dell Pro P 27 Conferencing Monitor: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: ten beats that
follow one video call across a shared desk, pin the trace at the moments that
carry the story, and narrate each one. The frontend player owns the clock;
nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``call-follows-the-switch``: the monitor is switched to
the desktop mid-call and the camera, microphones and speakers leave the
laptop with the keyboard. Every claim the scripts make is one the engine, the
anatomy or ``tests/test_engine.py`` already makes; each beat's
``trace_cursor`` is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``DeskAnatomy`` is unchanged. The peel happens after the signature
beat, which needs the whole desk in view:

    0  the desk and the picture: computers, cables, sockets, input select,
       panel
    1  everything behind the switch: the switch, the hub, camera,
       microphones, speakers, Ethernet
    2  power: power delivery, the downstream ports, the power supply
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import DeskAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "call-follows-the-switch"

_DESK = 0
_BEHIND_THE_SWITCH = 1
_POWER = 2


def layer_map(anatomy: DeskAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"pd", "ports", "power"}:
            layers[region.id] = _POWER
        elif region.kind in {"kvm", "hub", "camera", "capture", "driver", "nic"}:
            layers[region.id] = _BEHIND_THE_SWITCH
        else:
            layers[region.id] = _DESK
    return layers


def build_tour(anatomy: DeskAnatomy) -> Tour:
    """The call tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    devices = ["camera", "mics", "speakers", "ethernet"]

    steps = [
        TourStep(
            id="a-call-room-in-a-monitor",
            title="A call room inside a monitor",
            script=L(
                novice=(
                    "This is a map of a desk that two computers share. The "
                    "two computers are on the left: a laptop above and a "
                    "desktop below. Everything inside the dashed outline on "
                    "the right is one 27-inch screen from Dell. The big "
                    "rectangle is the screen's surface. Below it are things "
                    "you might expect to find as separate gadgets on a "
                    "desk: a camera, microphones, speakers, a network "
                    "socket and some USB sockets. They are all built into "
                    "the screen. Notice the tall block in the middle marked "
                    "as a switch. Every line from the camera and the "
                    "microphones back to a computer runs through it. Keep "
                    "that in mind. Nothing is switched on yet, and the "
                    "screen takes half a watt, which is Dell's figure."
                ),
                standard=(
                    "The Dell Pro P 27 Conferencing Monitor, drawn as a "
                    "desk. A laptop and a desktop on the left; the "
                    "monitor's functions inside the outline on the right. "
                    "The panel is at the top. Below it, a camera, two "
                    "microphones, two speakers, an Ethernet port and four "
                    "USB ports all hang from one hub, and the hub reaches "
                    "the computers through one upstream switch. The "
                    "desktop is cabled but not selected, the laptop is not "
                    "plugged in, and the monitor is in standby at 0.5 W "
                    "(Dell's figure)."
                ),
                expert=(
                    "P2726DEB desk map. Two hosts left, monitor right. All "
                    "conferencing devices behind one hub and one upstream "
                    "switch. Standby."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_DESK,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="one-cable-for-the-laptop",
            title="One cable for the laptop",
            script=L(
                novice=(
                    "The laptop is plugged in with a single cable, the "
                    "thin shape that has just lit. Three things use that "
                    "cable. Power flows to the laptop, so its charger can "
                    "stay in the bag: the screen and the laptop have "
                    "agreed on up to 90 watts, which is Dell's figure. The "
                    "laptop's picture flows the other way, through the "
                    "block that chooses whose picture to show, and onto "
                    "the screen. And there is a USB connection, which the "
                    "next step will follow. Look at where the small power "
                    "block sits. It is joined to the laptop's socket and "
                    "nothing else on this side. That will matter later."
                ),
                standard=(
                    "The laptop is on the USB-C upstream port, the one "
                    "socket on this monitor that is a charger, a video "
                    "input and a USB upstream at once. Power Delivery has "
                    "settled a contract of up to 90 W (Dell's figure) and "
                    "DisplayPort Alt Mode has lit the panel at 2560 x "
                    "1440. Note the wiring of the power delivery block: it "
                    "joins the USB-C port to the power supply and does not "
                    "touch the switch below. The laptop draws about 65 W "
                    "(illustrative)."
                ),
                expert=(
                    "USB-C attach: PD up to 90 W (Dell), DP Alt Mode to "
                    "the panel. PD is wired outside the upstream switch."
                ),
            ),
            camera=frame("laptop", "cable-usbc", "usbc-up", "pd", "scaler", "panel"),
            region_ids=["laptop", "cable-usbc", "usbc-up", "pd", "scaler", "panel"],
            layer_reveal=_DESK,
            trace_cursor=1,
            duration_ms=28_000,
        ),
        TourStep(
            id="five-devices-behind-one-hub",
            title="Five devices behind one hub",
            script=L(
                novice=(
                    "Now follow the USB connection. From the laptop's "
                    "socket it goes down to the switch, and from the "
                    "switch to a hub, which is simply one USB connection "
                    "shared out among several things. Hanging from the hub "
                    "are the camera, the pair of microphones, the pair of "
                    "speakers and the network socket. The laptop has just "
                    "found all of them, one after another, exactly as if "
                    "someone had plugged five gadgets into it. They have "
                    "taken the laptop's colour on the map. The important "
                    "thing is the shape of the drawing. There is one line "
                    "into the hub. So all of these go to the same "
                    "computer, whichever computer that is."
                ),
                standard=(
                    "The USB side. The upstream switch connects one of the "
                    "two upstream ports to the hub, and the laptop has "
                    "enumerated what is behind it: the hub, the camera, "
                    "the microphones, the speakers and the Ethernet "
                    "adapter. Dell's guide lists the webcam's interface as "
                    "USB 2.0, says the microphone signal reaches the "
                    "computer over USB and says the network port needs a "
                    "USB upstream. One hub with one upstream side means "
                    "one host for all five. The counter for devices split "
                    "between computers reads 0 and cannot read anything "
                    "else."
                ),
                expert=(
                    "Upstream switch to hub; laptop enumerates hub, "
                    "camera, mics, speakers, NIC. One upstream, one host."
                ),
            ),
            camera=frame("usbc-up", "kvm", "usb-hub", *devices, "ports"),
            region_ids=["kvm", "usb-hub", *devices],
            layer_reveal=_DESK,
            trace_cursor=2,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-room-is-part-of-the-call",
            title="The room is part of the call",
            script=L(
                novice=(
                    "The call has started. The other person's voice comes "
                    "out of the speakers, bounces off the walls and goes "
                    "back into the microphones, which sit in the same "
                    "frame. Software has to remove that echo. Its main "
                    "filter only remembers a short stretch of sound, so "
                    "the room matters. In our example, a small furnished "
                    "office goes quiet in about a third of a second. The "
                    "same office with bare walls rings for more than "
                    "twice as long. Dell does not say how long this "
                    "monitor's filter is."
                ),
                standard=(
                    "The call now uses the speakers and the microphones "
                    "together, and the room joins them. By Sabine's "
                    "equation, with estimated absorption, a small "
                    "furnished office takes 0.34 seconds to lose 60 "
                    "decibels of echo and the same office bare takes "
                    "0.84. An echo canceller's filter has a fixed length. "
                    "Echo that outlasts it is left to suppression, which "
                    "can clip both talkers. Dell does not publish this "
                    "monitor's filter length."
                ),
                expert=(
                    "Sabine T60, estimated absorption: 0.34 s furnished, "
                    "0.84 s bare. Echo past the AEC tail goes to "
                    "suppression. Tail unpublished by Dell."
                ),
            ),
            camera=frame("usb-hub", "camera", "mics", "speakers"),
            region_ids=["mics", "speakers"],
            layer_reveal=_DESK,
            trace_cursor=3,
            duration_ms=30_000,
        ),
        TourStep(
            id="shutter-blanks-the-camera-stays",
            title="The shutter blanks the image; the camera stays",
            script=L(
                novice=(
                    "A call has started on the laptop, using the camera, "
                    "the microphones and the speakers. Now the person "
                    "slides the little shutter across the camera. Read the "
                    "camera's label on the map: shutter closed. The "
                    "picture of the room has stopped. Dell's guide says "
                    "the camera sends a black pattern in its place. But "
                    "the camera is still the laptop's colour. It has not "
                    "gone anywhere, the call still has it, and the "
                    "microphones still work. Slide the shutter back and "
                    "the picture returns at once. That is one way for a "
                    "camera to stop showing you. The next two beats are "
                    "about another."
                ),
                standard=(
                    "Mid-call, the manual shutter is closed. Dell's guide "
                    "says the camera then replaces the image with a black "
                    "pattern. The camera is still enumerated on the laptop "
                    "and still selected by the call: three of three "
                    "devices in use, camera image no. The guide "
                    "distinguishes this from switching the webcam off in "
                    "the monitor's menu, which removes the camera from the "
                    "system. Opening the shutter restores the image with "
                    "nothing to re-enumerate or reselect."
                ),
                expert=(
                    "Shutter closed: black pattern (Dell), device still "
                    "enumerated and selected. Reversible with no "
                    "re-enumeration."
                ),
            ),
            camera=frame("usb-hub", "camera", "mics", "speakers"),
            region_ids=["camera"],
            layer_reveal=_DESK,
            trace_cursor=4,
            duration_ms=28_000,
        ),
        TourStep(
            id="about-to-switch",
            title="About to switch computers",
            script=L(
                novice=(
                    "The shutter is open again and the call is going well. "
                    "Now the person wants to look at something on the "
                    "desktop computer. The desktop has been wired to the "
                    "screen all along, with a picture cable and a USB "
                    "cable, both waiting at the bottom of the map. One "
                    "choice in the screen's menu will bring up the "
                    "desktop's picture and hand it the keyboard and mouse. "
                    "The call will carry on running on the laptop. Before "
                    "the switch is made, think about what will happen to "
                    "it."
                ),
                standard=(
                    "The call is back to three devices and an image. The "
                    "desktop is cabled on HDMI and USB-B, and the "
                    "monitor's USB menu pairs that USB-B port with the "
                    "HDMI input. Selecting the desktop will therefore move "
                    "two things: the panel's input, and the hub's upstream "
                    "side. The call stays on the laptop."
                ),
                expert="HDMI paired with USB-B in the OSD. Selecting it moves input and hub upstream.",
            ),
            camera=frame("desktop", "cable-hdmi", "cable-usbb", "hdmi-in", "usbb-up", "kvm", "usb-hub"),
            region_ids=["kvm"],
            layer_reveal=_DESK,
            trace_cursor=5,
            question=TourQuestion(
                prompt=L(
                    novice="The person switches the screen to the desktop to check something, and the call keeps running on the laptop. Which of the screen's camera, microphones and speakers does the call still have?",
                    standard="The monitor is switched to the desktop while the call runs on the laptop. What does the call keep of the monitor's camera, microphones and speakers?",
                    expert="Switch to the desktop mid-call. What does the laptop's call keep?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="All three. They are busy in a call, so they stay with the laptop, and only the keyboard and mouse move across",
                        standard="All three: devices in use stay with the laptop, and only the keyboard and mouse move",
                        expert="All three; only keyboard and mouse move",
                    )),
                    TourChoice(text=L(
                        novice="The camera goes, but the microphones and speakers stay, because sound can travel along the laptop's cable without the switch",
                        standard="The microphones and speakers: audio has its own path to the laptop, and only the camera moves",
                        expert="Audio stays, camera moves",
                    )),
                    TourChoice(correct=True, text=L(
                        novice="None of them. The camera, the microphones and the speakers all go to the desktop together with the keyboard and mouse",
                        standard="None: the camera, microphones and speakers move to the desktop with the keyboard and mouse",
                        expert="None; all move with the hub",
                    )),
                ],
                explanation=L(
                    novice="The camera, the microphones and the speakers are USB devices on the same hub as the keyboard sockets, and the hub connects to one computer at a time. When it moves, everything on it moves. The call on the laptop is left using 0 of 3 of the screen's devices. Being in use does not hold a device back, any more than it would if you pulled its plug.",
                    standard="All three are USB devices behind the one hub, and the switch moves the hub's upstream side. The laptop's call is left using 0 of 3. In use or not, a device goes where its hub goes; the microphone has no path to the laptop except USB.",
                    expert="One hub, one upstream: the call is left with 0 of 3. In-use state does not pin a USB device.",
                ),
            ),
            duration_ms=24_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The call's devices follow the switch",
            script=L(
                novice=(
                    "The switch has been made, and the map has changed "
                    "colour. The screen's surface now belongs to the "
                    "desktop, which is what the person asked for. But look "
                    "below it. The hub, the camera, the microphones, the "
                    "speakers and the network socket have all turned the "
                    "desktop's colour too, in the same instant. To the "
                    "laptop it was as if all five had been unplugged. The "
                    "call is still running on the laptop, and it now has "
                    "none of the screen's three devices. This is the idea "
                    "of the whole product, seen from its awkward side. The "
                    "call's equipment lives in the screen, so it goes "
                    "wherever the screen's USB connection goes. Nothing "
                    "was split between the two computers, and nothing "
                    "could be. One thing did not move: the laptop is still "
                    "charging, because power never went through the "
                    "switch."
                ),
                standard=(
                    "The monitor is on the desktop: HDMI to the panel, "
                    "USB-B to the hub. The hub and all five devices behind "
                    "it have re-enumerated on the desktop in one step, and "
                    "the laptop saw them detach. The call on the laptop is "
                    "using 0 of 3 monitor devices and has lost 3; with a "
                    "webcam and headset attached to the laptop itself it "
                    "would still have 3. Devices split between computers "
                    "is 0, as on every step. Power delivery is outside the "
                    "switch, so the laptop is still charging on its "
                    "contract of up to 90 W (Dell's figure). That the "
                    "conferencing devices follow the USB upstream is the "
                    "twin's reading of Dell's guide, which tells a user "
                    "whose webcam or microphone is not working to switch "
                    "the USB source."
                ),
                expert=(
                    "HDMI + USB-B selected: hub and five devices on the "
                    "desktop. Laptop call 0 of 3, lost 3. Split 0. PD "
                    "unaffected."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["laptop", "desktop", "kvm", "usb-hub", "camera", "mics", "speakers"],
            layer_reveal=_DESK,
            trace_cursor=6,
            duration_ms=38_000,
        ),
        TourStep(
            id="back-but-not-in-the-call",
            title="Back on the laptop, not back in the call",
            script=L(
                novice=(
                    "The desk has been peeled away to leave only what is "
                    "behind the switch. The person has switched back to "
                    "the laptop, and everything here has turned the "
                    "laptop's colour again. The laptop has found all five "
                    "devices once more. So is the call whole again? Not "
                    "yet. As far as the call program knows, its camera and "
                    "microphone were unplugged, and some new ones have "
                    "just appeared. Some programs start using them without "
                    "being asked and some do not. In this playback the "
                    "counter says three devices are back and waiting to be "
                    "chosen. On the next step the person chooses them by "
                    "hand, and only then is the call back to three of "
                    "three."
                ),
                standard=(
                    "Only the far side of the switch is shown. Selecting "
                    "USB-C again returns the hub to the laptop, which "
                    "enumerates the five devices afresh. Present is not "
                    "the same as in use: the call's old endpoints went "
                    "away at the switch, and whether an application "
                    "adopts the new ones by itself depends on the "
                    "operating system and the application. The trace "
                    "shows the conservative case: 0 of 3 in use, 3 "
                    "pending, and a manual reselection on the following "
                    "step. Compare the shutter, which cost nothing to "
                    "undo."
                ),
                expert=(
                    "Back to USB-C: devices re-enumerate, call still 0 of "
                    "3 with 3 pending. Reselection is application "
                    "dependent."
                ),
            ),
            camera=frame("kvm", "usb-hub", *devices, "ports"),
            region_ids=["kvm", "usb-hub", "camera", "mics", "speakers"],
            layer_reveal=_BEHIND_THE_SWITCH,
            trace_cursor=7,
            duration_ms=32_000,
        ),
        TourStep(
            id="where-the-watts-go",
            title="Where the watts go",
            script=L(
                novice=(
                    "Now only the power parts are left. The call is over. "
                    "The large block is the power supply inside the "
                    "screen, the small one at the top charges the laptop, "
                    "and the one at the bottom is the four USB sockets, "
                    "where a phone is charging. Dell gives two numbers for "
                    "this screen. In normal use it takes 20.9 watts. At "
                    "most it can draw 205 watts. The second number is so "
                    "much bigger because Dell measures it with every "
                    "socket supplying all it can: up to 90 watts to a "
                    "laptop and up to 34 to the four USB sockets. That is "
                    "124 of the 205 going to other things. Right now the "
                    "wall supplies about 79 watts, and only about 21 of "
                    "them are for the screen."
                ),
                standard=(
                    "The power layer at the end of the call. The ledger "
                    "on this step is 20.9 W for the monitor, 45 W to the "
                    "laptop and 13 W to downstream ports, 78.9 W at the "
                    "wall, and it has closed on every step. Dell's two "
                    "headline figures are 20.9 W on mode and 205 W "
                    "maximum, the maximum defined with every USB port "
                    "fully loaded. Dell's port ceilings sum to 124 W: 90 W "
                    "of power delivery and 34 W downstream. Most of the "
                    "nameplate is power handed on, which is the "
                    "PhysicsDisplay app's point about any monitor with a "
                    "hub. Draws in the trace are illustrative."
                ),
                expert=(
                    "78.9 = 20.9 + 45 + 13. Dell: 20.9 W on mode, 205 W "
                    "max with ports loaded; port ceilings 124 W."
                ),
            ),
            camera=frame("pd", "ports", "psu"),
            region_ids=["pd", "ports", "psu"],
            layer_reveal=_POWER,
            trace_cursor=9,
            duration_ms=30_000,
        ),
        TourStep(
            id="what-the-switch-cost",
            title="What one switch cost",
            script=L(
                novice=(
                    "The whole desk again, with the call over. Putting the "
                    "camera, the microphones and the speakers inside the "
                    "screen makes a tidy desk: one cable to the laptop, "
                    "nothing clipped on top, nothing else to plug in. The "
                    "price is that they belong to the screen and not to "
                    "either computer. During this call, one press of the "
                    "switch took three devices away from the call, and "
                    "getting them back needed a second press and a visit "
                    "to the call program's settings. If you remember one "
                    "thing, make it this: on this desk, switching "
                    "computers also switches the camera."
                ),
                standard=(
                    "The desk after the call. The tally: one hub, five "
                    "devices, never split; one switch away and back, "
                    "three devices lost to the call and a manual "
                    "reselection to recover them; power delivery "
                    "untouched throughout. The shutter, the menu's webcam "
                    "setting and the upstream switch are three different "
                    "ways to lose the image, and only the first leaves "
                    "the call's device in place. The ports and power "
                    "figures are Dell's; the watts drawn and the "
                    "application's behaviour on return are illustrative."
                ),
                expert=(
                    "One hub, five devices, split 0 throughout. Round "
                    "trip: 3 lost, manual reselect. PD untouched."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_DESK,
            trace_cursor=9,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="p2726deb-tour",
        title="One call, two computers",
        intro=L(
            novice=(
                "A guided walk through one video call on a desk that two "
                "computers share, narrated beat by beat. Sit back and "
                "watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through one call on a shared desk. Watch "
                "it play, or pause and explore; Resume tour brings the "
                "camera back."
            ),
            expert="Narrated call trace. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: DeskAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
