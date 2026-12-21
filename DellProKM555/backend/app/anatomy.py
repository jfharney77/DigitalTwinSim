"""Map of the Dell Pro 5 Silent Compact Keyboard and Mouse (KM555) as two
devices on one desk, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 54 coordinate space that the frontend renders as SVG, and
the lines between them listed in ``links``. Geometry is a functional block
diagram, a mental model of where the charge goes, not a drawing of the
product (project scope guardrail). Dell does not publish either device's
internal design; the blocks are the functions any device of this kind needs,
and the descriptions say which statements are Dell's.

The drawing makes the twin's argument in space. The keyboard is the top row
and the mouse the bottom row, each read left to right from its cells. The
rows differ in one block: the mouse has a boost converter between its single
cell and everything else, and an optical sensor where the keyboard has a key
matrix. On the right is what both talk to: the USB receiver in one computer
and a second computer over Bluetooth. The frontend draws each device's cells
with the charge left in them from the trace.
"""

from __future__ import annotations

from . import cells, load
from .engine import KB_MONTHS, MOUSE_MONTHS, figures
from .leveling import L
from .models import KmAnatomy, KmRegion, MapLink, SourceLink, Stat

PRODUCT_PAGE = cells.PRODUCT_PAGE

#: The price on Dell's US page when it was read (``cells.READ_ON``).
PRICE = "$49.99"

_FIG = figures()
_KB_UA = f"{_FIG.kb_implied_ua:.1f}"
_MOUSE_UA = f"{_FIG.mouse_implied_ua:.1f}"
_KB_M = f"{KB_MONTHS:.1f}"
_MOUSE_M = f"{MOUSE_MONTHS:.1f}"
_PER_HOUR = f"{_FIG.keystrokes_per_awake_hour:,.0f}"
_SHARE = f"{100 * _FIG.keystroke_share_of_battery:.1f}"
_K = f"{load.boost_factor():.2f}"
_CLAIM_MIN = f"{load.mouse_move_h_for() * 60:.0f}"
_CLAIM_H = f"{load.keyboard_awake_h_for():.1f}"

ANATOMY = KmAnatomy(
    id="km555",
    name="Dell Pro 5 Silent Compact Keyboard and Mouse · KM555",
    vendor="Dell Technologies",
    form_factor="Compact wireless keyboard with number pad, 14.32 oz, on two AAA cells, and a 2.36 oz mouse on one AA (Dell)",
    generation="Dell Secure Link USB receiver (2.4 GHz) and Bluetooth 5.1",
    # Dell's battery-life and recycled-content footnotes are dated April and
    # May 2024; the page gives no launch date.
    year=2024,
    width=100,
    height=54,
    overview=L(
        novice=(
            "This is a wireless keyboard and mouse from Dell that run on "
            "ordinary throwaway batteries: two AAA cells in the keyboard and "
            "one AA in the mouse. Dell gives one battery figure for the "
            "pair, up to 36 months, and does not say what kind of use that "
            "assumes. This twin asks what would have to be true for each "
            "device to last that long, using its own estimates of the cells "
            "and the currents. The answer is different for each one. The "
            "keyboard spends nearly all its charge on being awake and almost "
            "none on the keystrokes, so its life depends on how many hours "
            "a day it stays awake. The mouse spends most of its charge "
            "while it is moving, so its life depends on how long it moves. "
            "The map shows the keyboard as the top row and the mouse as the "
            "bottom row, each starting from its cells on the left, with the "
            "computers they talk to on the right."
        ),
        plain=(
            "The Dell Pro 5 Silent Compact Keyboard and Mouse (KM555) run on "
            "two AAA cells and one AA. Dell states up to 36 months of "
            "battery life for the pair and does not describe the usage "
            "behind it. On the twin's estimates the two devices spend their "
            "charge differently: the keyboard on hours awake, hardly at all "
            "on keystrokes, and the mouse on time spent moving. The map has "
            "the keyboard on top and the mouse below, each read left to "
            "right from its cells, and the computers on the right."
        ),
        standard=(
            "The Dell Pro 5 Silent Compact Keyboard and Mouse (KM555) is a "
            "wireless pair on primary cells: 2 x AAA in the keyboard and 1 x "
            "AA in the mouse, with a Dell Secure Link USB receiver and "
            "Bluetooth 5.1. Dell states \"up to 36 months of battery life\" "
            "for both, based on a usage model it does not publish, and no "
            "capacity or current. The twin's one idea is that battery life "
            "is set by time awake and not by work done. On its estimates a "
            f"keystroke is 12 µC and an hour awake is {_PER_HOUR} "
            f"keystrokes' worth, so keystrokes are {_SHARE}% of the "
            "keyboard's draw; the mouse's sensor draws milliamps whenever "
            "it moves, so movement time sets its life and it runs out "
            "first. The map draws the keyboard above the mouse, each from "
            "its cells to its radio, and the two hosts on the right."
        ),
        technical=(
            "KM555: 2 x AAA (keyboard), 1 x AA through a boost converter "
            "(mouse), Secure Link receiver and Bluetooth 5.1. Dell: up to 36 "
            f"months. Twin: {_KB_UA} µA and {_MOUSE_UA} µA implied averages "
            "on 1,100 and 2,500 mAh; keyboard 150 µA awake, 5 µA asleep, 12 "
            "µC a keystroke; mouse 1.8 mA moving at 3 V. All estimates."
        ),
        expert=(
            f"KM555. Dell: 36 months, 2 x AAA + 1 x AA. Twin: {_KB_UA} / "
            f"{_MOUSE_UA} µA implied; awake time, not keystrokes. Estimates."
        ),
    ),
    regions=[
        KmRegion(
            id="kb-cells", kind="battery", label="2 x AAA", zone="keyboard",
            x=4, y=5, w=14, h=16,
            description=(
                "The keyboard's two AAA cells. Dell lists \"2 x AAA "
                "Batteries for Keyboard\" in the box and gives no chemistry "
                "or capacity. The twin's estimate is two alkaline cells in "
                "series: 3.0 V and about 1,100 mAh, since cells in series "
                "share one current and so keep one cell's milliamp-hours. "
                f"On that estimate Dell's 36 months is an average of {_KB_UA} "
                "µA, and the default desk here empties the pair in "
                f"{_KB_M} months."
            ),
        ),
        KmRegion(
            id="kb-controller", kind="controller", label="Controller", zone="keyboard",
            x=24, y=5, w=16, h=16,
            description=(
                "The chip that runs the keyboard and decides whether it is "
                "awake or asleep. Awake, it scans the keys and keeps the "
                "radio link ready: 150 µA on the twin's estimate. Asleep, it "
                "waits for a key to wake it: 5 µA on the twin's estimate. "
                "Dell does not publish either current or how long the "
                "keyboard waits before it sleeps. This block is where the "
                "keyboard's battery life is decided: on the twin's estimate "
                f"it meets Dell's 36 months up to about {_CLAIM_H} hours "
                "awake on each working day."
            ),
        ),
        KmRegion(
            id="kb-keys", kind="input", label="Key matrix", zone="keyboard",
            x=46, y=3, w=16, h=8,
            description=(
                "The keys. Dell describes plunger keyswitches, quiet keys, "
                "a compact layout with full-sized arrow keys and a number "
                "pad, a Copilot key, spill resistance and up to 18 "
                "programmable shortcuts. Pressing a key closes a contact; "
                "the charge that costs is in the radio packets that report "
                "it, not in the key."
            ),
        ),
        KmRegion(
            id="kb-radio", kind="radio", label="Radio", zone="keyboard",
            x=46, y=15, w=16, h=8,
            description=(
                "The keyboard's radio: 2.4 GHz to the Dell Secure Link "
                "receiver, or Bluetooth 5.1 (Dell). A keystroke is sent as "
                "two short packets, key down and key up. The twin's estimate "
                "is 1 ms at 6 mA for each, 12 µC a keystroke, so one hour "
                f"awake costs what {_PER_HOUR} keystrokes do and keystrokes "
                f"come to {_SHARE}% of the keyboard's draw on the default "
                "desk. Dell publishes no radio figures."
            ),
        ),
        KmRegion(
            id="mouse-cell", kind="battery", label="1 x AA", zone="mouse",
            x=4, y=32, w=14, h=16,
            description=(
                "The mouse's single AA cell. Dell lists \"1 x AA for Mouse\" "
                "in the box and gives no chemistry or capacity. The twin's "
                "estimate is an alkaline cell of about 2,500 mAh at 1.5 V. "
                f"On that estimate Dell's 36 months is an average of "
                f"{_MOUSE_UA} µA at the cell, and the default desk here "
                f"empties it in {_MOUSE_M} months."
            ),
        ),
        KmRegion(
            id="mouse-boost", kind="dcdc", label="Boost", zone="mouse",
            x=22, y=34, w=10, h=12,
            description=(
                "A boost converter. One 1.5 V cell cannot run an optical "
                "sensor directly, so the twin assumes a converter that "
                "raises it to a 3 V rail at 85% efficiency. The cell then "
                f"gives up {_K} mAh for each one the rail delivers: twice "
                "for the voltage and the rest in the converter. Dell does "
                "not describe the mouse's circuit; the converter, its rail "
                "and its efficiency are the twin's estimate."
            ),
        ),
        KmRegion(
            id="mouse-controller", kind="controller", label="Controller", zone="mouse",
            x=36, y=34, w=12, h=12,
            description=(
                "The chip that runs the mouse and puts it to sleep when it "
                "is left alone. Awake and still, the mouse draws 50 µA at "
                "its rail; asleep, 5 µA. Both figures are the twin's "
                "estimate. Dell lists an on/off switch, a connection mode "
                "button and a low-battery LED, and no currents."
            ),
        ),
        KmRegion(
            id="mouse-sensor", kind="sensor", label="Optical sensor", zone="mouse",
            x=50, y=31, w=16, h=8,
            description=(
                "The optical sensor that watches the desk surface. Dell "
                "states optical movement detection with resolution "
                "adjustable up to 4,020 dpi. While the mouse moves, the "
                "sensor lights the surface and takes pictures of it many "
                "times a second, and the radio reports each movement: 1.8 "
                "mA at the rail on the twin's estimate, 36 times the mouse "
                "awake and still. That is why the mouse's battery life "
                "follows the time it spends moving. On the twin's estimate "
                f"it meets Dell's 36 months only below about {_CLAIM_MIN} "
                "minutes of movement a working day."
            ),
        ),
        KmRegion(
            id="mouse-radio", kind="radio", label="Radio", zone="mouse",
            x=50, y=42, w=16, h=8,
            description=(
                "The mouse's radio: 2.4 GHz to the Dell Secure Link "
                "receiver, or Bluetooth 5.1 (Dell). The twin does not "
                "separate its current from the sensor's: the 1.8 mA while "
                "moving is the twin's estimate for both together."
            ),
        ),
        KmRegion(
            id="receiver", kind="peripheral", label="Receiver", zone="desk",
            x=74, y=20, w=11, h=10,
            description=(
                "The Dell Secure Link USB Receiver (WR3), USB Type-A, which "
                "both devices share. Dell says it can be stored inside the "
                "mouse or the keyboard. It is powered by the computer, so "
                "it costs the cells nothing."
            ),
        ),
        KmRegion(
            id="host-rf", kind="client", label="Computer", zone="desk",
            x=88, y=20, w=10, h=10,
            description=(
                "The computer the receiver is plugged into. Dell lists "
                "Windows, macOS, ChromeOS, Android, Ubuntu and Red Hat "
                "Enterprise Linux as compatible, and offers Dell Peripheral "
                "Manager on Windows 10 and 11 for DPI, polling rate and "
                "shortcuts."
            ),
        ),
        KmRegion(
            id="host-bt", kind="client", label="Second computer", zone="desk",
            x=76, y=38, w=20, h=10,
            description=(
                "A second computer, connected over Bluetooth 5.1. Dell: "
                "\"you can effortlessly connect and switch between two "
                "devices via Bluetooth and RF dongle\". Dell does not say "
                "whether Bluetooth and the receiver draw the same current; "
                "the twin uses one set of estimates for both."
            ),
        ),
    ],
    links=[
        MapLink(a="kb-cells", b="kb-controller", kind="power"),
        MapLink(a="kb-controller", b="kb-keys", kind="power"),
        MapLink(a="kb-controller", b="kb-radio", kind="power"),
        MapLink(a="mouse-cell", b="mouse-boost", kind="power"),
        MapLink(a="mouse-boost", b="mouse-controller", kind="power"),
        MapLink(a="mouse-controller", b="mouse-sensor", kind="power"),
        MapLink(a="mouse-controller", b="mouse-radio", kind="power"),
        MapLink(a="kb-radio", b="receiver", kind="radio"),
        MapLink(a="mouse-radio", b="receiver", kind="radio"),
        MapLink(a="receiver", b="host-rf", kind="usb"),
        MapLink(a="kb-radio", b="host-bt", kind="radio"),
        MapLink(a="mouse-radio", b="host-bt", kind="radio"),
    ],
    stats=[
        Stat(label="Battery life (Dell)", value="Up to 36 months, one figure for the keyboard and the mouse"),
        Stat(label="Basis of that figure (Dell)", value="\"Dell analysis of battery life usage model calculations, Apr 2024\"; the model is not described"),
        Stat(label="Batteries in the box (Dell)", value="2 x AAA for the keyboard, 1 x AA for the mouse"),
        Stat(label="Average current 36 months implies (the twin's estimate)", value=f"Keyboard {_KB_UA} µA, mouse {_MOUSE_UA} µA at the cells"),
        Stat(label="The default desk here (the twin's estimate)", value=f"Keyboard {_KB_M} months, mouse {_MOUSE_M} months"),
        Stat(label="Cell capacity, currents, usage pattern", value="Not published; the twin's estimates"),
        Stat(label="Low-battery threshold", value="Not published"),
        Stat(label="Wireless (Dell)", value="Dell Secure Link USB Receiver (WR3), USB Type-A, 2.4 GHz; Bluetooth 5.1"),
        Stat(label="Hosts (Dell)", value="Switches between two devices, one on the receiver and one on Bluetooth"),
        Stat(label="Keyboard (Dell)", value="Plunger keys, quiet, compact with number pad, spill resistant, Copilot key, up to 18 programmable shortcuts"),
        Stat(label="Mouse (Dell)", value="Optical, adjustable up to 4,020 dpi, 3 buttons, scroll wheel, ambidextrous"),
        Stat(label="Weight (Dell)", value="Keyboard 14.32 oz; mouse 2.36 oz"),
        Stat(label="Size (Dell)", value="Keyboard 1.02 x 15.71 x 5 in; mouse 1.50 x 2.36 x 4.13 in"),
        Stat(label="Recycled plastic, marketing copy (Dell)", value="Up to 64% post-consumer"),
        Stat(label="Recycled plastic, footnote and table (Dell)", value="Keyboard 70%, mouse 54% post-consumer"),
        Stat(label="Warranty (Dell)", value="3 years, Advanced Exchange Service"),
        Stat(label=f"Dell Price, US, read {cells.READ_ON} (Dell)", value=PRICE),
    ],
    sources=[
        SourceLink(
            label=(
                "Dell: Dell Pro 5 Silent Compact Keyboard and Mouse KM555 "
                "product page (battery life and its footnote, cells in the "
                "box, wireless, two hosts, keyboard and mouse features, "
                "weights, sizes, recycled content, warranty, price)"
            ),
            url=PRODUCT_PAGE,
        ),
    ],
)


INTRO_TITLE = L(
    novice="Two devices, three batteries, and one claim of 36 months",
    plain="What 36 months asks of a keyboard and of a mouse",
    standard="One desk: battery life is set by time awake, not by work done",
    technical="KM555 charge trace: awake hours, movement time, 36 months",
    expert="KM555 primary-cell trace",
)

INTRO = L(
    novice=(
        "Follow a keyboard and a mouse from the day they are unpacked to the "
        "month each one's batteries run out. Dell says up to 36 months for "
        "the pair. Watch the two battery levels as you play, and the ledger "
        "under the map, which shows what each device spent its charge on. "
        "The keyboard spends almost all of it on hours awake and almost "
        "none on the keys you press. The mouse spends most of it while "
        "moving, and runs out first. The 36 months and the three batteries "
        "are Dell's. How much charge the batteries hold and how much "
        "current the devices draw are this twin's estimates. The two "
        "sliders beside the map let you change the hours awake and the "
        "time the mouse moves."
    ),
    plain=(
        "Follow one desk: unpacked, connected, a working day, an evening, a "
        "weekend, month 12, month 24, then the month the mouse's cell is "
        "spent and the month the keyboard's are. The ledger shows what each "
        "device spent its charge on: the keyboard on hours awake, the mouse "
        "on movement. The 36 months and the cells are Dell's. Capacities "
        "and currents are the twin's estimates. Two sliders change the "
        "hours awake and the mouse's movement."
    ),
    standard=(
        "Follow a keyboard on two AAA cells and a mouse on one AA through a "
        "first day, a first week, two years and the month each runs out. "
        "Two ledgers run beside the map, one per device, and place every "
        "milliamp-hour on every step: awake, asleep and keystrokes for the "
        "keyboard; moving, idle, asleep and converter loss for the mouse. "
        "Dell states up to 36 months and the cells in the box; the "
        "capacities, currents and usage pattern are the twin's estimates. "
        "Two sliders recompute both lives for other hours awake and other "
        "movement times."
    ),
    technical=(
        "Desk trace: unbox, pair, 8 h awake, 16 h asleep, week one, month "
        "12, month 24, mouse cell spent, keyboard pair spent. Invariants: "
        "each device's capacity = its draws by cause + remaining. Dell: 36 "
        "months, 2 x AAA, 1 x AA. Everything else estimated."
    ),
    expert=(
        f"1,100 / 2,500 mAh. Default desk {_KB_M} / {_MOUSE_M} months. "
        f"Keystrokes {_SHARE}% of the keyboard's draw. Estimates."
    ),
)
