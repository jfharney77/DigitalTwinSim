"""Map of the Dell Pro 5 Wireless Speakerphone (SL525), annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 54 coordinate space that the frontend renders as SVG, and
the lines between them listed in ``links``. Geometry is a functional block
diagram, a mental model of where sound goes, not a drawing of the product
(project scope guardrail). Dell does not publish the speakerphone's
internal design; the blocks are functions the product page names.

The drawing makes the twin's argument in space. The room is on the left and
is as large a part of the picture as the device: the talkers and the walls
both feed the microphones, and the speaker feeds the walls. The puck is in
the middle, its acoustic parts facing the room and its electronics behind
them. The desk (receiver, phone, cable, laptop) and the far end of the call
are on the right. The plan of the room, to scale, is a second drawing on
the main page (``GET /api/rooms``).
"""

from __future__ import annotations

from . import battery, room
from .leveling import L
from .models import MapLink, PuckAnatomy, PuckRegion, SourceLink, Stat

PRODUCT_PAGE = room.DELL_PAGE

_EST = " The room and every figure about it are the twin's estimates."

ANATOMY = PuckAnatomy(
    id="sl525",
    name="Dell Pro 5 Wireless Speakerphone · SL525",
    vendor="Dell Technologies",
    form_factor="Round desktop speakerphone, 4.92 in across and 1.54 in deep, 12.52 oz, IP64, with a USB-C wireless audio receiver (Dell)",
    generation="Bluetooth 5.3, four microphones, one 60 mm speaker; Dell's tech specs name it Pro Plus Wireless Speakerphone",
    year=2025,
    width=100,
    height=54,
    overview=L(
        novice=(
            "This is Dell's battery speakerphone, the Dell Pro 5 Wireless "
            "Speakerphone, model SL525. It is a round puck that sits on a "
            "table so that everyone in a room can join a call. It has four "
            "microphones, one loudspeaker and a battery, and it reaches a "
            "laptop or a phone by radio. Dell says its microphones pick up "
            "voices up to 2.5 metres away. This twin is about what that "
            "number leaves out, which is the room. A voice reaches a "
            "microphone directly and also as echo off the walls, and past "
            "a short distance the echo is the louder of the two. How short "
            "depends on the room, not on the puck. So the map gives the "
            "room as much space as the device. On the left are the people "
            "talking and the walls. In the middle is the puck. On the "
            "right are the things on the desk and the far end of the call. "
            "The range, the battery hours and the list of features are "
            "Dell's. Every figure about the room is this twin's estimate, "
            "and is labelled that way wherever it appears."
        ),
        plain=(
            "The Dell Pro 5 Wireless Speakerphone, SL525, is a battery "
            "speakerphone with four microphones and one speaker. Dell "
            "lists a 2.5 m pickup range. The map is built around what "
            "decides whether that range is useful: the room. Talkers and "
            "walls are on the left, the puck in the middle, the desk and "
            "the far end on the right. Past the room's critical distance, "
            "about half a metre in an ordinary meeting room, the "
            "microphones hear more echo than talker. Dell's figures are "
            "marked as Dell's; the room figures are the twin's estimates."
        ),
        standard=(
            "The Dell Pro 5 Wireless Speakerphone (SL525) is a "
            "battery-powered puck for a meeting table: four "
            "omni-directional MEMS microphones, one 60 mm speaker rated "
            "8 W RMS, Bluetooth 5.3 and a USB-C wireless audio receiver, "
            "certified for Microsoft Teams and Zoom. Dell lists a "
            "microphone pickup range of 98.40 inches, 2.5 m. The twin's "
            "one idea is that the room sets the reach, not the device. A "
            "talker's direct sound falls 6 dB with each doubling of "
            "distance while the room's reverberant sound does not fall at "
            "all, so past the critical distance, about 0.5 to 0.8 m in the "
            "three rooms the twin estimates, the microphones hear mostly "
            "room. The same reverberation is what the echo canceller has "
            "to remove when the far end talks. The map puts the room on "
            "the left, the puck in the middle and the desk and far end on "
            "the right. Dell's figures are read from its product page; "
            "every room, decibel and filter length is the twin's estimate."
        ),
        technical=(
            "SL525: 4 omni MEMS microphones (100 Hz to 14 kHz), 60 mm "
            "mono speaker (8 W RMS, 82 dB SPL), Bluetooth 5.3 plus a "
            "USB-C receiver, 8 paired / 2 connected, 12 h talk. Pickup "
            "range 98.40 in (Dell). The twin compares that with the "
            "critical distance sqrt(R / 16 pi) of three assumed rooms "
            "(0.47 to 0.83 m) and with the echo left outside an assumed "
            "128 ms or 256 ms canceller filter."
        ),
        expert=(
            "SL525. Pickup 2.5 m (Dell) against d_c 0.47 to 0.83 m in "
            "three assumed rooms; AEC tail assumed."
        ),
    ),
    regions=[
        PuckRegion(
            id="talkers", kind="room", label="Talkers", zone="room",
            x=2, y=6, w=16, h=14,
            description=(
                "The people in the room. Each voice reaches the microphones "
                "directly, falling 6 dB for every doubling of distance. The "
                "trace seats four of them 0.6, 1.0, 1.5 and 2.5 m from the "
                "puck. The seats and the speech level (about 60 dB at 1 m) "
                "are the twin's assumptions."
            ),
        ),
        PuckRegion(
            id="walls", kind="room", label="Walls and ceiling", zone="room",
            x=2, y=30, w=16, h=14,
            description=(
                "The room's surfaces. They return every sound in the room, "
                "a talker's voice and the speaker's output alike, as a "
                "reverberant field that is about equally loud everywhere "
                "and dies away over the reverberation time, T60. The twin "
                "estimates three rooms with T60 of 0.4, 0.5 and 0.7 s. Dell "
                "does not say what room its pickup range was measured in."
            ),
        ),
        PuckRegion(
            id="mics", kind="model", label="4 microphones", zone="puck",
            x=26, y=8, w=16, h=12,
            description=(
                "Four omni-directional digital MEMS microphones, 100 Hz to "
                "14 kHz, with a pickup range Dell gives as 98.40 inches and "
                "as up to 2.5 meters. Omni-directional means each one hears "
                "all directions equally, the room's echo included. How the "
                "four are combined is not on the page read." + _EST
            ),
        ),
        PuckRegion(
            id="speaker", kind="driver", label="60 mm speaker", zone="puck",
            x=26, y=32, w=16, h=12,
            description=(
                "One 60 mm dynamic speaker, mono: 8 W RMS, 82 dB sound "
                "pressure level and 86 dB peak by Dell's tech specs, 100 Hz "
                "to 14 kHz in talk mode and 90 Hz to 20 kHz in music mode. "
                "Dell does not give the distance the 82 dB is measured at. "
                "It sits a few centimetres from the microphones, so what it "
                "plays is the loudest thing they hear."
            ),
        ),
        PuckRegion(
            id="aec", kind="mode", label="Echo cancelling", zone="puck",
            x=48, y=6, w=16, h=10,
            description=(
                "The signal processing between microphones and radio. Dell "
                "lists Digital Signal Processing, Echo Cancellation, Full "
                "Duplex Audio and AI noise cancelling that can be switched "
                "off in its software. Dell publishes no filter length for "
                "the echo canceller; the twin assumes 128 ms, and 256 ms as "
                "a second case. Whether the AI processing also removes "
                "reverberation is not stated."
            ),
        ),
        PuckRegion(
            id="controller", kind="soc", label="Radio, controller", zone="puck",
            x=48, y=22, w=16, h=10,
            description=(
                "The radio and controller: Bluetooth 5.3 with a range Dell "
                "gives as 98.43 ft, up to 8 paired devices and 2 "
                "simultaneous connections, and the buttons for call, mute, "
                "volume and Microsoft Teams. The chip is not named on the "
                "page read."
            ),
        ),
        PuckRegion(
            id="battery", kind="battery", label="Battery", zone="puck",
            x=48, y=38, w=16, h=10,
            description=(
                "A lithium-polymer battery. Dell lists its capacity as "
                "\"3200\" with no unit, 12 hours in talk mode, 9 hours in "
                "music mode and up to 2.50 hours to recharge. The twin "
                "reads 3200 as mAh at an assumed 3.7 V, 11.84 Wh. Dell does "
                "not say the battery can be replaced."
            ),
        ),
        PuckRegion(
            id="receiver", kind="usb", label="USB-C receiver", zone="desk",
            x=70, y=6, w=12, h=8,
            description=(
                "The USB-C wireless audio receiver from the box, with a "
                "USB-A adapter. It gives the laptop a radio link to the "
                "puck without pairing through the operating system. Its "
                "radio and codec are not on the page read."
            ),
        ),
        PuckRegion(
            id="phone", kind="host", label="Phone", zone="desk",
            x=70, y=22, w=12, h=8,
            description=(
                "A phone on Bluetooth 5.3: the second of the two "
                "simultaneous connections Dell allows. Dell's Audio app for "
                "phones controls the speakerphone."
            ),
        ),
        PuckRegion(
            id="usb-c", kind="charger", label="USB-C cable", zone="desk",
            x=70, y=40, w=12, h=8,
            description=(
                "The attached USB-C cable, 29.53 inches. It charges the "
                "battery at 2.50 W minimum and 15 W maximum and is also a "
                "wired connection to a computer. No charger is in the box."
            ),
        ),
        PuckRegion(
            id="laptop", kind="host", label="Laptop", zone="desk",
            x=86, y=6, w=12, h=8,
            description=(
                "The computer running the call. Dell lists Windows 10 and "
                "11, macOS, ChromeOS and Linux, and certification for "
                "Microsoft Teams and Zoom."
            ),
        ),
        PuckRegion(
            id="far-end", kind="remote", label="Far end", zone="far",
            x=86, y=26, w=12, h=10,
            description=(
                "The people on the other end of the call. They hear what "
                "the microphones send: the talkers, the room, and whatever "
                "of their own voice the echo canceller did not remove."
            ),
        ),
    ],
    links=[
        MapLink(a="talkers", b="mics", kind="sound"),
        MapLink(a="walls", b="mics", kind="echo"),
        MapLink(a="walls", b="speaker", kind="echo"),
        MapLink(a="mics", b="aec", kind="signal"),
        MapLink(a="speaker", b="aec", kind="signal"),
        MapLink(a="aec", b="controller", kind="signal"),
        MapLink(a="controller", b="battery", kind="supply"),
        MapLink(a="controller", b="receiver", kind="radio"),
        MapLink(a="controller", b="phone", kind="radio"),
        MapLink(a="battery", b="usb-c", kind="charge"),
        MapLink(a="receiver", b="laptop", kind="signal"),
        MapLink(a="laptop", b="far-end", kind="call"),
    ],
    stats=[
        Stat(label="Microphone pickup range (Dell)", value="98.40 in; up to 2.5 meters"),
        Stat(label="Microphones (Dell)", value="4, omni-directional, digital MEMS, 100 Hz to 14 kHz"),
        Stat(label="Speaker (Dell)", value="60 mm dynamic, mono, 8 W RMS, 82 dB SPL, 86 dB peak"),
        Stat(label="Connections (Dell)", value="Bluetooth 5.3; 8 paired devices, 2 simultaneous"),
        Stat(label="Battery (Dell)", value="\"3200\", no unit; 12 hours talk mode, 9 hours music mode"),
        Stat(label="Recharge (Dell)", value="Up to 2.50 hours; 2.50 to 15 W"),
        Stat(label="Size and weight (Dell)", value="4.92 in diameter, 1.54 in deep, 12.52 oz, IP64"),
        Stat(label="Warranty (Dell)", value="3 years, Advanced Exchange"),
        Stat(label="Price (Dell US, 2026-12-19)", value="$189.99"),
        Stat(
            label="Critical distance in three rooms (the twin's estimate)",
            value=" / ".join(f"{room.critical_distance(r):.2f}" for r in room.ROOMS) + " m",
        ),
        Stat(label="Battery energy (the twin's reading of 3200)", value=f"{battery.energy_wh():.2f} Wh at an assumed 3.7 V"),
        Stat(label="Echo canceller filter length", value="Not published"),
        Stat(label="Room the pickup range was measured in", value="Not published"),
    ],
    sources=[
        SourceLink(
            label="Dell: Dell Pro 5 Wireless Speakerphone SL525 product page (pickup range, microphones, speaker, connections, battery, charging, size, features, warranty, price)",
            url=PRODUCT_PAGE,
        ),
    ],
)


MEETING_INTRO_TITLE = L(
    novice="A speakerphone hears the room as well as the people",
    plain="In range is not the same as close enough",
    standard="The room sets the reach, not the device",
    technical="SL525 meeting trace: pickup range against critical distance",
    expert="SL525: range vs d_c",
)

MEETING_INTRO = L(
    novice=(
        "Follow one meeting. The speakerphone is charged, joined to a "
        "laptop and a phone, and four people sit down between 0.6 and 2.5 "
        "metres from it. Dell says the microphones reach 2.5 metres, so "
        "all four are in range. Watch the other count beside it: how many "
        "sit close enough that their voice arrives louder than its own "
        "echo off the walls. In an ordinary meeting room that distance is "
        "about half a metre, and the count is zero. Then the far end "
        "talks, the room throws their voice back into the microphones, and "
        "you see how much of it an echo canceller could miss. Then someone "
        "moves the puck to the middle of the table. The range, the battery "
        "hours and the features are Dell's. The room, the distances and "
        "every decibel are this twin's estimates, made with textbook "
        "formulas that treat the room more simply than a real one."
    ),
    plain=(
        "Follow one meeting in a 6 x 4 m room. Four people sit 0.6 to "
        "2.5 m from the puck: 4 of 4 inside Dell's 2.5 m pickup range, 0 "
        "of 4 inside the room's critical distance of about 0.59 m. The "
        "far end's voice comes back from the walls, and an echo canceller "
        "with an assumed 128 ms filter leaves it about 11 dB down. Moving "
        "the puck to the middle of the table gains about 4 dB at the "
        "worst seat. Dell's figures are Dell's; the room figures are "
        "estimates."
    ),
    standard=(
        "Follow one meeting on an SL525 in an assumed 6 x 4 x 2.7 m room "
        "that rings for 0.7 s. Four people sit 0.6, 1.0, 1.5 and 2.5 m "
        "from the puck. Two counts run side by side: seats inside Dell's "
        "2.5 m pickup range, 4 of 4, and seats inside the room's critical "
        "distance, 0 of 4. The gap between them is the lesson. When the "
        "far end talks, an echo canceller with an assumed 128 ms filter "
        "leaves their voice about 11 dB down, and double-talk is clipped "
        "by suppression. Moving the puck to the middle of the table "
        "brings the worst seat from 2.5 m to 1.5 m, and the day ends with "
        "half of Dell's 12 talk hours used. The room view underneath "
        "draws the same four seats in three rooms."
    ),
    technical=(
        "Meeting trace: charged, paired (2 of 8, 2 of 2), seated, far "
        "end, double-talk, puck moved, day end. Assumed room 64.8 m3, "
        "T60 0.7 s: d_c 0.59 m, DRR -12.6 dB at 2.5 m, residual echo "
        "-11.0 dB at a 128 ms tail. Battery: rated = left + used on every "
        "step."
    ),
    expert=(
        "In range 4/4, inside d_c 0/4 (0.59 m, est.). Residual -11 dB at "
        "128 ms (assumed). 50 % after 6 h."
    ),
)
