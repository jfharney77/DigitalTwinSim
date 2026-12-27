"""Map of the Dell Pro 5 Earbuds (EB525) and the hosts around them, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 54 coordinate space that the frontend renders as SVG, and
the lines between them listed in ``links``. Geometry is a functional block
diagram, a mental model of who can reach the ears and how, not a drawing of
the product (project scope guardrail). Dell does not publish the earbuds'
internal design; the blocks are functions the product page and the User's
Guide name.

The drawing makes the twin's argument in space. Hosts are a column on the
left: four boxes for five paired devices, because two of them are at home.
The earbuds are on the right. Between them are exactly two radio paths, one
for the USB-C receiver and one for Bluetooth, which is Dell's limit of two
simultaneous connections drawn as geometry. Both paths end on one block, the
earbuds' controller, and one line leaves it for the speakers. Many hosts on
the left, two paths in the middle, one way to the ears.
"""

from __future__ import annotations

from .leveling import L
from .models import EarbudAnatomy, EarbudRegion, MapLink, SourceLink, Stat

PRODUCT_PAGE = "https://www.dell.com/en-us/shop/clientaudiovideo/apd/dell-pro-5-earbuds-eb525/n65pt/-"
USERS_GUIDE = "https://dl.dell.com/content/manual15092354-dell-pro-plus-earbuds-eb525-user-s-guide.pdf?language=en-us"
DELL_AUDIO_GUIDE = "https://dl.dell.com/content/manual5560296-dell-audio-mobile-app-user-s-guide.pdf?language=en-us"

_HOST_NOTE = (
    " The hosts in this twin are invented for the example; what Dell states "
    "is the limits: up to 8 paired devices and 2 simultaneous connections."
)

ANATOMY = EarbudAnatomy(
    id="eb525",
    name="Dell Pro 5 Earbuds · EB525",
    vendor="Dell Technologies",
    form_factor="True wireless earbuds, 6 g each, with a 50.4 g charging case and a USB-C wireless audio receiver (Dell)",
    generation="Bluetooth 5.3, multipoint; sold at launch as Dell Pro Plus Earbuds",
    year=2025,
    width=100,
    height=54,
    overview=L(
        novice=(
            "These are Dell's wireless earbuds for work calls. Dell now "
            "sells them as the Dell Pro 5 Earbuds; the guide in the box "
            "still uses the launch name, Dell Pro Plus Earbuds. The model "
            "number, EB525, is the same. This twin is about one thing. A "
            "person has several devices, such as a laptop, a phone and a "
            "desk PC, and all of them would like to play sound into the "
            "same two ears. Dell says the earbuds can remember up to eight "
            "devices and be connected to two of them at once. The twin adds "
            "the last step: however many are remembered or connected, you "
            "hear one. The map shows the devices on the left and the "
            "earbuds on the right, with two radio paths between them. One "
            "path uses a small USB-C receiver that plugs into a computer "
            "and that Dell recommends for computers. The other is ordinary "
            "Bluetooth, as a phone uses. Which device wins when two want "
            "the ears is not something Dell publishes, so the twin uses a "
            "simple rule of its own and says so wherever it appears."
        ),
        plain=(
            "The Dell Pro 5 Earbuds (EB525), launched as the Dell Pro Plus "
            "Earbuds, are Bluetooth 5.3 earbuds for calls. Dell states they "
            "pair with up to eight devices and connect to two at once. The "
            "twin shows the next step down: one host is heard at a time. "
            "Hosts are on the left of the map, the earbuds on the right, "
            "and two radio paths lie between: the USB-C receiver, which "
            "Dell recommends for a computer, and direct Bluetooth. Dell "
            "does not publish which host wins when two have audio, so the "
            "rule shown is the twin's own."
        ),
        standard=(
            "The Dell Pro 5 Earbuds (EB525), launched as the Dell Pro Plus "
            "Earbuds and still named that way in the User's Guide, are "
            "Bluetooth 5.3 earbuds certified for Microsoft Teams and Zoom. "
            "Dell states three things this twin is built on: up to 8 paired "
            "devices, 2 simultaneous connections, and a USB-C wireless "
            "audio receiver that the guide calls the recommended mode on a "
            "computer. The twin's one idea is the count below those two: "
            "one pair of ears, so one host heard at a time. The map puts "
            "the hosts on the left, the earbuds on the right, and exactly "
            "two radio paths between them. Dell does not publish how the "
            "earbuds choose between two connected hosts, so the arbitration "
            "shown, a call outranks media and the host already heard keeps "
            "the audio between equals, is the twin's own model."
        ),
        technical=(
            "EB525 (Dell Pro 5 Earbuds, ex Pro Plus): Bluetooth 5.3 "
            "multipoint, 8 paired and 2 simultaneous per Dell, plus the "
            "HR024 USB-C receiver. Map: hosts, two radio paths, controller, "
            "speakers; uplink noise model; DDPM. Arbitration between the "
            "two connected hosts is unpublished and modelled by the twin."
        ),
        expert=(
            "EB525. Paired 8, connected 2 (Dell); heard 1 (the twin). "
            "Receiver and Bluetooth paths. Arbitration is the twin's model."
        ),
    ),
    regions=[
        EarbudRegion(
            id="laptop", kind="host", label="Laptop", zone="hosts",
            x=2, y=2, w=17, h=11,
            description=(
                "The work laptop, where the Teams call arrives. It reaches "
                "the earbuds through the USB-C receiver plugged into it, "
                "not through its own Bluetooth. Dell's guide calls the "
                "receiver the recommended mode on a computer and notes "
                "that the earbuds' mute button does not sync with the "
                "system over plain Bluetooth." + _HOST_NOTE
            ),
        ),
        EarbudRegion(
            id="phone", kind="host", label="Phone", zone="hosts",
            x=2, y=15, w=17, h=11,
            description=(
                "The phone, connected directly over Bluetooth. It plays the "
                "music in the trace, is paused when the laptop's call takes "
                "the audio, and resumes when the call ends. Dell's Dell "
                "Audio app runs here: Dell lists equaliser presets, "
                "sidetone and device updates for the EB525 in it."
                + _HOST_NOTE
            ),
        ),
        EarbudRegion(
            id="desk-pc", kind="host", label="Desk PC", zone="hosts",
            x=2, y=28, w=17, h=11,
            description=(
                "A desk PC that is in the pairing list and in the room, and "
                "has no link all day. Dell allows two simultaneous "
                "connections, and the laptop and the phone hold them. Dell's "
                "guide lists a double pinch on both earbuds for "
                "multi-device toggling; the twin does not model what that "
                "gesture does." + _HOST_NOTE
            ),
        ),
        EarbudRegion(
            id="elsewhere", kind="host", label="Two at home", zone="hosts",
            x=2, y=41, w=17, h=11,
            description=(
                "A tablet and a PC at home: two more entries in the pairing "
                "list, out of range all day. They bring the list to five of "
                "the eight devices Dell says it can hold. A pairing is a "
                "stored record and needs no link. Dell does not say what "
                "happens when a ninth device is paired, and the twin does "
                "not guess."
            ),
        ),
        EarbudRegion(
            id="receiver", kind="usb", label="USB-C receiver", zone="hosts",
            x=22, y=3, w=10, h=8,
            description=(
                "The Dell Wireless Audio Receiver (HR024 on the product "
                "page), a USB-C dongle. Dell's guide shows it as a part of "
                "the charging case, says opening the case lid pairs the "
                "earbuds with it automatically, and says its LED turns blue "
                "when they are connected. Dell does not describe its radio; "
                "the guide says the earbuds support Bluetooth only for "
                "wireless communication. The twin counts its link as one "
                "of the two simultaneous connections, which Dell does not "
                "state."
            ),
        ),
        EarbudRegion(
            id="receiver-link", kind="radio", label="Receiver link", zone="air",
            x=35, y=5, w=22, h=4,
            description=(
                "The radio path between the receiver and the earbuds. Dell "
                "gives a range of 30 m for the receiver and for connected "
                "mobile devices. The laptop's call travels here in both "
                "directions."
            ),
        ),
        EarbudRegion(
            id="bluetooth-link", kind="radio", label="Bluetooth 5.3", zone="air",
            x=22, y=22, w=35, h=4,
            description=(
                "The direct Bluetooth path, version 5.3 per Dell. The phone "
                "uses it. The desk PC would use it too, if a connection "
                "were free. Dell does not publish the audio codecs the "
                "earbuds use, so the twin names none."
            ),
        ),
        EarbudRegion(
            id="ddpm", kind="management", label="Dell Display and Peripheral Manager", zone="hosts",
            x=22, y=41, w=35, h=11,
            description=(
                "Dell Display and Peripheral Manager, a Windows application. "
                "Dell says it customises the earbud controls for calls and "
                "media, holds equaliser presets (Speech, Bass Boost, Treble "
                "Boost), toggles adaptive ANC and sidetone, and delivers "
                "firmware updates. For a fleet, Dell points to the "
                "cloud-based Dell Device Management Console. Management "
                "carries no audio and does not change which host is heard."
            ),
        ),
        EarbudRegion(
            id="multipoint", kind="soc", label="One host heard", zone="earbuds",
            x=61, y=2, w=11, h=29,
            description=(
                "The earbuds' own controller, drawn as the place where both "
                "radio paths end and one line leaves for the speakers. Dell "
                "lists Multipoint as a feature with two simultaneous "
                "connections. Which of the two is heard when both have "
                "audio is not published, so the rule here is the twin's "
                "model: a call outranks media, and between equals the host "
                "already heard keeps the audio. The block is a function, "
                "not a chip Dell names."
            ),
        ),
        EarbudRegion(
            id="speakers", kind="driver", label="Speakers", zone="earbuds",
            x=76, y=2, w=22, h=8,
            description=(
                "The two speakers, 11.6 mm per Dell's guide. Everything "
                "heard ends here, from one host at a time."
            ),
        ),
        EarbudRegion(
            id="listening-mode", kind="mode", label="ANC or transparency", zone="earbuds",
            x=76, y=12.5, w=22, h=8,
            description=(
                "The listening mode. Dell names an Adaptive ANC mode, which "
                "it says adjusts noise cancellation to the surroundings, "
                "and an Enhanced transparency mode for awareness. A "
                "two-second pinch and hold on either earbud moves between "
                "ANC on, off and transparency (Dell's guide). The mode is "
                "a setting on what is heard, and it is not a source."
            ),
        ),
        EarbudRegion(
            id="mic-model", kind="model", label="Mics + AI noise model", zone="earbuds",
            x=76, y=23, w=22, h=8,
            description=(
                "The uplink: microphones and the noise model, used only "
                "while a call is live. Dell describes the microphone as "
                "AI-powered, engineered to recognise the wearer's voice and "
                "filter background noise, and lists a voice processing "
                "unit. The earbuds are Microsoft Teams Open Office "
                "certified, a test of how well the microphone suppresses "
                "surrounding office talk. Dell does not publish the number "
                "of microphones."
            ),
        ),
        EarbudRegion(
            id="case", kind="charger", label="Charging case", zone="case",
            x=61, y=41, w=37, h=11,
            description=(
                "The charging case. It charges by USB-C or on a wireless "
                "charger (Dell's guide), its button starts Bluetooth "
                "pairing when held for three seconds, and the guide shows "
                "the receiver as one of its parts. Dell gives up to 8 hours "
                "of playback and 5 hours of talk for the earbuds alone. The "
                "trace models no battery: its day is far shorter than "
                "either figure and no step depends on charge. The planner "
                "on the day page adds the two up for a longer day."
            ),
        ),
    ],
    links=[
        MapLink(a="laptop", b="receiver", kind="usb"),
        MapLink(a="receiver", b="receiver-link", kind="receiver"),
        MapLink(a="receiver-link", b="multipoint", kind="receiver"),
        MapLink(a="phone", b="bluetooth-link", kind="bluetooth"),
        MapLink(a="desk-pc", b="bluetooth-link", kind="bluetooth"),
        MapLink(a="bluetooth-link", b="multipoint", kind="bluetooth"),
        MapLink(a="multipoint", b="speakers", kind="downlink"),
        MapLink(a="multipoint", b="mic-model", kind="uplink"),
    ],
    stats=[
        Stat(label="Paired devices, maximum (Dell)", value="8"),
        Stat(label="Simultaneous connections, maximum (Dell)", value="2"),
        Stat(label="Hosts heard at once (the twin's claim)", value="1"),
        Stat(label="Which connected host is heard", value="Not published; the twin's model"),
        Stat(label="Wireless (Dell)", value="Bluetooth 5.3, plus a USB-C wireless audio receiver"),
        Stat(label="Range (Dell)", value="30 m"),
        Stat(label="Certifications (Dell)", value="Microsoft Teams Open Office; Zoom"),
        Stat(label="Listening modes (Dell)", value="Adaptive ANC; Enhanced transparency"),
        Stat(label="Dust and water (Dell)", value="IP54, earbuds only"),
        Stat(label="Battery, earbuds alone (Dell)", value="Up to 8 h playback, 5 h talk"),
        Stat(label="Audio codecs", value="Not published"),
        Stat(label="Times in the trace", value="Illustrative"),
    ],
    sources=[
        SourceLink(
            label="Dell: Dell Pro 5 Earbuds EB525 product page (8 paired devices, 2 simultaneous connections, Bluetooth 5.3, certifications, ANC modes, microphone, DDPM, battery)",
            url=PRODUCT_PAGE,
        ),
        SourceLink(
            label="Dell: Dell Pro Plus Earbuds EB525 User's Guide, Rev. A01 (receiver, pairing, control table, LEDs, range, troubleshooting, battery, firmware)",
            url=USERS_GUIDE,
        ),
        SourceLink(
            label="Dell: Dell Audio mobile app User's Guide, Rev. A09 (equaliser presets, sidetone, in-ear detection, device updates for EB525)",
            url=DELL_AUDIO_GUIDE,
        ),
    ],
)


DAY_INTRO_TITLE = L(
    novice="Many devices want your ears, and you only ever hear one",
    plain="Eight can pair, two can connect, one is heard",
    standard="One pair of ears, eight hosts, one heard at a time",
    technical="EB525 day trace: paired, connected, heard",
    expert="EB525 multipoint trace",
)

DAY_INTRO = L(
    novice=(
        "Follow one pair of earbuds through a working day. They remember "
        "five devices. Two of those connect in the morning: a laptop, "
        "through a small USB-C receiver, and a phone, over Bluetooth. Music "
        "plays from the phone. Then a call rings on the laptop, and the "
        "earbuds have to choose, because they cannot play both. Watch three "
        "numbers as you play. Paired is how many devices the earbuds "
        "remember, and Dell says that can be up to eight. Connected is how "
        "many have a live link, and Dell says that can be two. Heard is how "
        "many you can actually hear, and it is never more than one. The "
        "rule for who wins is this twin's own, since Dell does not publish "
        "one. Times are made up for the example, and there is no battery in "
        "this model."
    ),
    plain=(
        "Follow one day. Five devices are paired; the laptop connects "
        "through the USB-C receiver and the phone over Bluetooth. Music "
        "plays from the phone, a call rings on the laptop, and the call "
        "takes the audio while the music is paused. Watch paired (Dell's "
        "limit is eight), connected (Dell's limit is two) and heard, which "
        "never passes one. The rule for who wins is the twin's own model. "
        "Times are illustrative and no battery is modelled."
    ),
    standard=(
        "Follow one pair of earbuds through a working day. Five hosts are "
        "in the pairing list. Two connect: the laptop through the USB-C "
        "receiver and the phone over Bluetooth, which uses both of the "
        "simultaneous connections Dell allows. Music plays from the phone; "
        "a Teams call rings on the laptop; the call takes the audio and the "
        "phone is paused. Three counts run beside the map and never trade "
        "places: heard is at most one, connected at most Dell's two, paired "
        "at most Dell's eight. The table underneath gives the arbitration "
        "rule case by case. That rule is the twin's own model, because Dell "
        "publishes none. Times are illustrative, and the twin models no "
        "battery."
    ),
    technical=(
        "Day trace: closed case, lid open, receiver link, Bluetooth link, "
        "DDPM, phone media, call on laptop preempts, answer (uplink), "
        "transparency, hang up and resume, dock. Invariant: heard <= 1 <= "
        "connected <= 2 <= paired <= 8 where a link exists. Limits are "
        "Dell's; arbitration is the twin's."
    ),
    expert=(
        "Paired 5 of 8, connected 2 of 2, heard 1. Call preempts media "
        "(twin's rule). No battery modelled."
    ),
)
