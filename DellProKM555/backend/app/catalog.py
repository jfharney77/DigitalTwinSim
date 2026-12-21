"""Catalog for the KM555 keyboard and mouse twin: backend data, not frontend
code. Categories map onto the map via ``region_ids`` so the UI can light up
where an entry lives. The KM555 is one fixed product, so the entries are not
things you order: they are what Dell states and what the twin estimates,
kept apart. Every figure is Dell's, from the product page read on
2026-12-19, unless the entry says it is the twin's."""

from __future__ import annotations

from . import cells, load
from .anatomy import PRICE
from .engine import KB_MONTHS, MOUSE_MONTHS, figures
from .leveling import L
from .models import CatalogCategory, CatalogOption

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
_DOUBLE = f"{load.keyboard_months(keystrokes=2 * load.KEYSTROKES):.1f}"
_WEEKENDS = f"{load.keyboard_months(active_days=7, typing_days=5):.1f}"
_TWO_H = f"{load.mouse_months(2.0):.1f}"
_QUARTER_H = f"{load.mouse_months(0.25):.1f}"
_KB_WH = f"{cells.KEYBOARD_PACK.wh:.1f}"
_MOUSE_WH = f"{cells.MOUSE_PACK.wh:.2f}"

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="cells",
        name="The cells: three in the box",
        blurb=(
            "Dell lists two AAA cells for the keyboard and one AA for the "
            "mouse, and gives no chemistry or capacity. The capacities here "
            "are the twin's estimates for ordinary alkaline cells."
        ),
        limits="About 1,100 mAh in the keyboard's pair and 2,500 mAh in the mouse's cell (estimates)",
        region_ids=["kb-cells", "mouse-cell", "mouse-boost"],
        options=[
            CatalogOption(
                id="aaa-pair",
                name="Two AAA cells in the keyboard",
                summary="Dell: \"2 x AAA Batteries for Keyboard\", included.",
                details=L(
                    novice=(
                        "The keyboard takes two AAA batteries, and Dell "
                        "puts them in the box. Two batteries end to end "
                        "give twice the voltage, 3 volts, which is enough "
                        "to run the keyboard's chip directly. They do not "
                        "give twice the charge: the same current flows "
                        "through both, so the pair runs down like one "
                        "cell. This twin assumes ordinary alkaline cells "
                        "holding about 1,100 milliamp-hours. Dell gives no "
                        "figure. On that estimate, lasting Dell's 36 "
                        f"months allows the keyboard about {_KB_UA} "
                        "millionths of an amp on average."
                    ),
                    standard=(
                        "Two AAA cells in series: 3.0 V nominal and one "
                        "cell's milliamp-hours, about 1,100 mAh for "
                        f"alkaline at low drain ({_KB_WH} Wh nominal). The "
                        "capacity is the twin's estimate; Dell names no "
                        "chemistry. On it, 36 months is an average of "
                        f"{_KB_UA} µA."
                    ),
                    expert=(
                        f"2 x AAA series, 1,100 mAh (estimate). 36 months "
                        f"= {_KB_UA} µA."
                    ),
                ),
            ),
            CatalogOption(
                id="aa-cell",
                name="One AA cell in the mouse",
                summary="Dell: \"1 x AA for Mouse\", included.",
                details=L(
                    novice=(
                        "The mouse takes one AA battery, also in the box. "
                        "An AA is bigger than an AAA and holds more than "
                        "twice the charge: about 2,500 milliamp-hours for "
                        "an ordinary alkaline cell, on this twin's "
                        "estimate. So although the mouse has one battery "
                        "and the keyboard two, the mouse has more charge "
                        "to spend. Lasting 36 months allows it about "
                        f"{_MOUSE_UA} millionths of an amp on average, "
                        "more than twice the keyboard's allowance."
                    ),
                    standard=(
                        "One alkaline AA: about 2,500 mAh at 1.5 V "
                        f"({_MOUSE_WH} Wh nominal), the twin's estimate. "
                        "It holds 2.27 times the charge of the keyboard's "
                        "series pair, so 36 months allows an average of "
                        f"{_MOUSE_UA} µA at the cell."
                    ),
                    expert=(
                        f"1 x AA, 2,500 mAh (estimate). 36 months = "
                        f"{_MOUSE_UA} µA at the cell."
                    ),
                ),
            ),
            CatalogOption(
                id="boost-converter",
                name="A boost converter in the mouse",
                summary="The twin's assumption; Dell does not describe the circuit.",
                details=L(
                    novice=(
                        "One AA battery gives 1.5 volts, and that falls as "
                        "the battery empties. An optical sensor needs "
                        "more. So a mouse on a single cell has a small "
                        "converter that raises the voltage, and this twin "
                        "assumes one that makes 3 volts and wastes 15% of "
                        "what passes through it. Raising the voltage is "
                        "not free: to deliver one milliamp-hour at 3 "
                        "volts the cell has to give up two at 1.5 volts, "
                        f"and {_K} once the converter's waste is added. "
                        "Dell says nothing about this part."
                    ),
                    standard=(
                        "Assumed: a boost converter from the 1.5 V cell to "
                        "a 3 V rail at 85%. The cell gives up "
                        f"{_K} mAh per mAh at the rail (3.0 / (1.5 x "
                        "0.85)), with the cell taken at its nominal "
                        "voltage. The twin's estimate throughout."
                    ),
                    expert=f"Boost 1.5 to 3 V at 85%: k = {_K} (estimate).",
                ),
            ),
            CatalogOption(
                id="low-battery-led",
                name="Low-battery indicators",
                summary="Dell lists a low-battery LED on the keyboard and on the mouse.",
                details=L(
                    novice=(
                        "Both the keyboard and the mouse have a small "
                        "light that warns when the batteries are running "
                        "low. Dell lists the lights and does not say how "
                        "much charge is left when they come on. The trace "
                        "in this twin runs each battery all the way to "
                        "the estimated capacity, so the warning would "
                        "come some time before the last step for each "
                        "device."
                    ),
                    standard=(
                        "Dell lists a low-battery LED on each device and "
                        "publishes no threshold. The trace runs each cell "
                        "to its estimated capacity; the indicator would "
                        "light earlier."
                    ),
                    expert="Low-battery LEDs (Dell); threshold unpublished.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="awake-and-asleep",
        name="The keyboard: awake hours, not keystrokes",
        blurb=(
            "Dell states up to 36 months for the pair and no current for "
            "either device. On the twin's estimates the keyboard spends "
            f"{_SHARE}% of its charge on keystrokes and the rest on hours."
        ),
        limits=f"36 months holds up to about {_CLAIM_H} hours awake a working day (estimate)",
        region_ids=["kb-controller", "kb-keys", "kb-radio"],
        options=[
            CatalogOption(
                id="battery-life-claim",
                name="Up to 36 months of battery life",
                summary="Dell's one battery figure, for both devices.",
                details=L(
                    novice=(
                        "Dell's page says the pair gets up to 36 months of "
                        "battery life. A footnote says this is based on "
                        "Dell's own usage model calculations from April "
                        "2024, and that results vary with use. Dell does "
                        "not say what the usage model is: how many hours "
                        "a day, how much typing, how much mouse movement. "
                        "It also gives the same figure for the keyboard "
                        "and the mouse, which are different machines on "
                        "different batteries. On this twin's default "
                        f"desk the keyboard comes out at {_KB_M} months "
                        f"and the mouse at {_MOUSE_M}."
                    ),
                    standard=(
                        "\"Up to 36 months of battery life\", footnoted "
                        "\"Based on Dell analysis of battery life usage "
                        "model calculations, Apr 2024. Results vary "
                        "depending on use, operating conditions and other "
                        "factors.\" The usage model is not published. On "
                        "the twin's default desk the keyboard reaches "
                        f"{_KB_M} months and the mouse {_MOUSE_M}."
                    ),
                    expert=(
                        f"Dell: up to 36 months, model unpublished. Twin: "
                        f"{_KB_M} / {_MOUSE_M} months."
                    ),
                ),
            ),
            CatalogOption(
                id="awake-current",
                name="Awake between keystrokes",
                summary="150 µA, the twin's estimate; the figure the keyboard's life leans on most.",
                details=L(
                    novice=(
                        "While the keyboard is awake it keeps checking "
                        "its keys and keeps its radio link ready, whether "
                        "or not anyone is typing. This twin estimates "
                        "that at 150 millionths of an amp. Eight hours of "
                        "it every working day is most of what the "
                        "keyboard ever spends. Leave the keyboard awake "
                        "at weekends too and its batteries last about "
                        f"{_WEEKENDS} months on these estimates, not "
                        f"{_KB_M}. Dell does not publish this current, "
                        "and if the real figure were twice the estimate "
                        "the life would be about half."
                    ),
                    standard=(
                        "Awake, the keyboard scans its matrix and holds "
                        "its link: 150 µA on the twin's estimate, against "
                        "5 µA asleep. Awake hours are most of the weekly "
                        "draw, so seven awake days give "
                        f"{_WEEKENDS} months against {_KB_M}. The result "
                        "is close to inversely proportional to this one "
                        "estimate."
                    ),
                    expert=(
                        f"150 µA awake, 5 µA asleep (estimates). 7 awake "
                        f"days: {_WEEKENDS} months."
                    ),
                ),
            ),
            CatalogOption(
                id="keystroke-charge",
                name="One keystroke",
                summary="12 µC, the twin's estimate: two radio packets.",
                details=L(
                    novice=(
                        "Pressing a key makes the keyboard send two very "
                        "short radio messages, one when the key goes down "
                        "and one when it comes up. This twin estimates "
                        "each at one thousandth of a second at 6 "
                        "thousandths of an amp. That is a tiny amount of "
                        "charge. An hour of simply being awake costs as "
                        f"much as about {_PER_HOUR} keystrokes. So on "
                        "the default desk all the typing comes to about "
                        f"{_SHARE}% of what the keyboard spends, and "
                        "typing twice as much gives "
                        f"{_DOUBLE} months and not {_KB_M}."
                    ),
                    standard=(
                        "Two 1 ms packets at 6 mA: 12 µC a keystroke "
                        "(estimate). An hour awake at 150 µA is 540,000 "
                        f"µC, {_PER_HOUR} keystrokes. Keystrokes are "
                        f"{_SHARE}% of the default week, and doubling "
                        f"them gives {_DOUBLE} months against {_KB_M}."
                    ),
                    expert=(
                        f"12 µC a keystroke; 1 h awake = {_PER_HOUR}. 2x "
                        f"typing: {_DOUBLE} months."
                    ),
                ),
            ),
            CatalogOption(
                id="silent-keys",
                name="Silent keys and the layout",
                summary="Dell: plunger keyswitches, quiet keys, compact layout with a number pad.",
                details=L(
                    novice=(
                        "Dell sells this keyboard on being quiet and "
                        "small. Its page describes silent keys, a compact "
                        "layout that still has full-sized arrow keys and "
                        "a number pad, a Copilot key, protection against "
                        "spills, lettering that does not wear off and up "
                        "to 18 shortcut keys you can program. None of "
                        "that changes the battery arithmetic on this "
                        "page."
                    ),
                    standard=(
                        "Dell: plunger keyswitches, quiet keys, compact "
                        "form with full-sized arrow keys and number pad, "
                        "Copilot key, spill resistant, anti-fade, up to "
                        "18 programmable shortcuts. Dell publishes no "
                        "sound level."
                    ),
                    expert="Plunger, quiet, compact with numpad, 18 shortcuts (Dell).",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="mouse-movement",
        name="The mouse: movement time",
        blurb=(
            "Dell states an optical sensor adjustable up to 4,020 dpi and "
            "no current. On the twin's estimates the sensor draws milliamps "
            "whenever the mouse moves, so movement time sets its life."
        ),
        limits=f"36 months holds below about {_CLAIM_MIN} minutes of movement a working day (estimate)",
        region_ids=["mouse-controller", "mouse-sensor", "mouse-radio"],
        options=[
            CatalogOption(
                id="optical-sensor",
                name="Optical sensor",
                summary="Dell: optical, adjustable DPI up to 4,020, three buttons, scroll wheel.",
                details=L(
                    novice=(
                        "The mouse finds out how it has moved by lighting "
                        "the desk under it and taking pictures of the "
                        "surface many times a second. Dell says the "
                        "sensor's resolution can be set up to 4,020 dots "
                        "per inch. Lighting and photographing take real "
                        "current: this twin estimates 1.8 thousandths of "
                        "an amp while the mouse is moving, 36 times what "
                        "it draws sitting still. Dell publishes no "
                        "current."
                    ),
                    standard=(
                        "Dell: optical movement detection, adjustable up "
                        "to 4,020 dpi, 3 buttons, programmable scroll "
                        "wheel, ambidextrous. The twin's estimate is 1.8 "
                        "mA at the 3 V rail while tracking and 50 µA "
                        "awake and still."
                    ),
                    expert="Optical, up to 4,020 dpi (Dell). 1.8 mA moving (estimate).",
                ),
            ),
            CatalogOption(
                id="movement-time",
                name="Minutes of movement a day",
                summary="The habit that sets the mouse's battery life, on the twin's estimates.",
                details=L(
                    novice=(
                        "A mouse is not moving for most of the time a "
                        "hand is on it. What counts for the battery is "
                        "the minutes it is actually sliding. On this "
                        "twin's estimates a mouse that moves a quarter of "
                        f"an hour each working day lasts {_QUARTER_H} "
                        "months on one AA, one that moves half an hour "
                        f"lasts {_MOUSE_M}, and one that moves two hours "
                        f"lasts {_TWO_H}. Dell's 36 months is met only "
                        f"below about {_CLAIM_MIN} minutes a day."
                    ),
                    standard=(
                        "Months on one AA by movement per working day, on "
                        f"the twin's estimates: 15 minutes {_QUARTER_H}, "
                        f"30 minutes {_MOUSE_M}, 2 hours {_TWO_H}. The "
                        f"life crosses 36 months at {_CLAIM_MIN} minutes."
                    ),
                    expert=(
                        f"15 min: {_QUARTER_H}; 30 min: {_MOUSE_M}; 2 h: "
                        f"{_TWO_H} months. 36 at {_CLAIM_MIN} min."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="wireless",
        name="Wireless: a receiver and Bluetooth",
        blurb=(
            "Dell states a Dell Secure Link USB receiver on 2.4 GHz and "
            "Bluetooth 5.1, and switching between two devices."
        ),
        limits="Two hosts: one on the receiver, one on Bluetooth (Dell)",
        region_ids=["kb-radio", "mouse-radio", "receiver", "host-rf", "host-bt"],
        options=[
            CatalogOption(
                id="secure-link-receiver",
                name="Dell Secure Link USB Receiver (WR3)",
                summary="Dell: USB Type-A receiver, 2.4 GHz, stored inside the mouse or keyboard.",
                details=L(
                    novice=(
                        "A small USB plug comes in the box. It goes into "
                        "the computer and both the keyboard and the mouse "
                        "talk to it by radio. Dell says it can be tucked "
                        "inside the mouse or the keyboard for carrying. "
                        "It takes its power from the computer, so it "
                        "costs the batteries nothing."
                    ),
                    standard=(
                        "Dell Secure Link USB Receiver (WR3), USB Type-A, "
                        "2.4 GHz, shared by both devices and stowable in "
                        "either. Host-powered."
                    ),
                    expert="WR3 receiver, USB-A, 2.4 GHz (Dell).",
                ),
            ),
            CatalogOption(
                id="bluetooth-and-two-hosts",
                name="Bluetooth 5.1 and a second computer",
                summary="Dell: \"connect and switch between two devices via Bluetooth and RF dongle\".",
                details=L(
                    novice=(
                        "The pair can also connect over Bluetooth, with "
                        "no receiver. Dell says you can keep two "
                        "computers connected, one through the receiver "
                        "and one over Bluetooth, and switch between them "
                        "with a key on the keyboard and a button on the "
                        "mouse. Dell does not say whether one kind of "
                        "link uses more battery than the other, and this "
                        "twin uses the same estimates for both."
                    ),
                    standard=(
                        "Bluetooth 5.1 beside the receiver; two hosts, "
                        "switched by a mode key and a connection mode "
                        "button (Dell). Dell publishes no current for "
                        "either link; the twin does not distinguish them."
                    ),
                    expert="Bluetooth 5.1 + receiver, two hosts (Dell). One current model.",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="the-pair",
        name="The pair: materials, warranty, price",
        blurb="What Dell states about the product as bought.",
        limits=f"{PRICE} on Dell's US page, read {cells.READ_ON}",
        region_ids=[],
        options=[
            CatalogOption(
                id="recycled-plastic",
                name="Recycled plastic: two figures on one page",
                summary="Dell's copy says up to 64%; its footnote and table say 70% and 54%.",
                details=L(
                    novice=(
                        "Dell's page says the pair is made with up to 64% "
                        "recycled plastic. The footnote to that sentence, "
                        "and the specification table lower down, give two "
                        "different numbers: 70% for the keyboard and 54% "
                        "for the mouse. Neither device is 64%. The page "
                        "does not explain how the three numbers fit "
                        "together, so this twin shows all of them."
                    ),
                    standard=(
                        "Marketing copy: \"up to 64% post-consumer "
                        "recycled plastic\". Footnote (internal analysis, "
                        "May 2024) and specification table: keyboard 70%, "
                        "mouse 54%. The page does not reconcile them; "
                        "both are shown."
                    ),
                    expert="PCR plastic: 64% in copy; 70% / 54% in table (Dell).",
                ),
            ),
            CatalogOption(
                id="warranty-and-price",
                name="Warranty and price",
                summary=f"Dell: 3-year limited warranty with Advanced Exchange Service; {PRICE}.",
                details=L(
                    novice=(
                        "Dell gives the pair a three-year warranty and "
                        "says a replacement is normally sent the next "
                        "working day if one is needed. That is the same "
                        "length as the battery claim. The price on Dell's "
                        f"US page was {PRICE} on the day it was read for "
                        "this twin. Replacement batteries are the owner's "
                        "to buy."
                    ),
                    standard=(
                        "3-year Limited Hardware Warranty with Advanced "
                        "Exchange Service (Dell), the same 36 months as "
                        f"the battery figure. Dell Price {PRICE}, US page, "
                        f"read {cells.READ_ON}."
                    ),
                    expert=f"3-year warranty, Advanced Exchange. {PRICE}.",
                ),
            ),
        ],
    ),
]
