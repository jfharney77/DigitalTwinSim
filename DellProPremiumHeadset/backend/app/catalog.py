"""Catalog for the WL7024 headset twin: backend data, not frontend code.
Categories map onto the map via ``region_ids`` so the UI can light up where
an entry lives. A headset is one fixed product, so the entries are not things
you order: they are the four run times and the currents behind them, what
each feature costs, charging, the twin's day, the voice path, the headsets
beside it, and a last category that keeps what Dell publishes apart from
what it does not. Every figure is Dell's, read on 2026-12-19
(``sources.json``), unless the entry says it is derived or the twin's."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="run-times",
        name="Four run times, four currents",
        blurb=(
            "One 750 mAh pack and four published run times. Each run time "
            "is the pack drained at a different average current."
        ),
        limits="750 mAh; 26 to 80 hours; 9.4 to 28.8 mA (Dell's figures divided)",
        region_ids=["pack", "controller", "speakers", "anc", "mics"],
        options=[
            CatalogOption(
                id="listen-anc-off",
                name="Listening, ANC off: up to 80 h, 9.38 mA",
                summary="Dell's headline figure, and the cheapest thing the headset does.",
                details=L(
                    novice=(
                        "Dell says the headset plays for up to 80 hours on "
                        "a full battery with noise cancelling and the busy "
                        "light off. The battery holds 750 mAh, so playing "
                        "like this uses 750 divided by 80, about 9.4 mAh "
                        "every hour. Engineers call that rate a current of "
                        "about 9.4 milliamps. Dell's footnote says the 80 "
                        "hours comes from its own analysis in July 2024, "
                        "and that results vary with use. Dell does not say "
                        "how loud the music was in its test."
                    ),
                    standard=(
                        "Dell: \"Up to 80hrs (ANC Off & Busy light Off)\", "
                        "with the footnote \"Based on Dell analysis (busy "
                        "light and ANC off mode) of battery life usage, "
                        "July 2024\". 750 mAh over 80 hours is an average "
                        "of 9.375 mA. This is also the mode Dell's "
                        "fast-charge figure is measured in. The volume and "
                        "codec of the test are not stated."
                    ),
                    expert="80 h, busy light and ANC off (Dell): 750/80 = 9.375 mA.",
                ),
            ),
            CatalogOption(
                id="listen-anc-on",
                name="Listening, ANC on: up to 60 h, 12.50 mA",
                summary="Music with noise cancelling: 3.1 mA more.",
                details=(
                    "Dell: \"Up to 60hrs (ANC On & Busy light Off)\". 750 "
                    "mAh over 60 hours is 12.5 mA. This is the mode the "
                    "trace uses for music at work."
                ),
            ),
            CatalogOption(
                id="talk-anc-off",
                name="Talk, ANC off: up to 28 h, 26.79 mA",
                summary="A call without noise cancelling.",
                details=(
                    "Dell: \"Up to 28hrs (ANC Off & Busy light Off)\". 750 "
                    "mAh over 28 hours is about 26.79 mA, 17.4 mA more "
                    "than listening in the same ANC setting."
                ),
            ),
            CatalogOption(
                id="talk-anc-on",
                name="Talk, ANC on: up to 26 h, 28.85 mA",
                summary="The dearest of the four modes, and the one the trace's calls use.",
                details=(
                    "Dell: \"Up to 26hrs (ANC On & Busy light Off)\". 750 "
                    "mAh over 26 hours is about 28.85 mA, a little over "
                    "three times the 80-hour mode. The busy light, which "
                    "exists to be on during calls, is off in this figure "
                    "too; Dell publishes no talk time with it on."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="costs",
        name="What each feature costs",
        blurb=(
            "Subtract one of the four currents from another and the "
            "difference is the feature that changed."
        ),
        limits="ANC about 3 mA; a call about 16 to 17 mA (Dell's figures subtracted)",
        region_ids=["anc", "mics", "controller"],
        options=[
            CatalogOption(
                id="anc-cost",
                name="ANC while listening: about 3.1 mA",
                summary="12.50 mA with it on, 9.38 mA with it off.",
                details=L(
                    novice=(
                        "With noise cancelling on, music uses 12.5 mAh an "
                        "hour. With it off, about 9.4. The difference, "
                        "about 3.1, is what noise cancelling costs. It is "
                        "a third more than plain listening, but small "
                        "beside what a call costs. Both numbers come "
                        "straight from Dell's run times, so nothing here "
                        "is a guess."
                    ),
                    standard=(
                        "12.50 mA minus 9.375 mA is 3.125 mA: the cost of "
                        "Adaptive ANC while listening, from two of Dell's "
                        "figures and nothing else. With Dell's hours read "
                        "as rounded to the nearest hour it lies between "
                        "about 3.0 and 3.3 mA."
                    ),
                    expert="ANC, listening: 3.125 mA (2.96 to 3.29 with rounding).",
                ),
            ),
            CatalogOption(
                id="call-cost",
                name="A call over listening: about 16 to 17 mA",
                summary="The 54 hours between Dell's 80 and 26.",
                details=L(
                    novice=(
                        "A call uses about 26.8 mAh an hour with noise "
                        "cancelling off and 28.8 with it on. Music uses "
                        "about 9.4 and 12.5. So being on a call costs "
                        "about 17 more with noise cancelling off and "
                        "about 16 more with it on, five times what noise "
                        "cancelling itself costs. On a call the headset "
                        "sends your voice as well as receiving sound, "
                        "runs its seven microphones and cleans up what "
                        "they hear. Dell does not say how the extra is "
                        "shared between those jobs, so the twin does not "
                        "either."
                    ),
                    standard=(
                        "Talk minus listening is 17.4 mA with ANC off "
                        "(26.79 - 9.38) and 16.3 mA with ANC on (28.85 - "
                        "12.50). That is the uplink, the seven "
                        "microphones and the noise reduction on the "
                        "voice, taken together. Dell publishes no split, "
                        "and the twin draws none."
                    ),
                    expert="Call over listening: 17.4 mA (ANC off), 16.3 mA (ANC on). Split unpublished.",
                ),
            ),
            CatalogOption(
                id="anc-on-calls",
                name="ANC during a call: 2.1 mA, within rounding of 3.1",
                summary="The twin does not claim ANC is cheaper on calls.",
                details=(
                    "Dell's talk times, 28 and 26 hours, put ANC at 2.06 "
                    "mA during a call, a third less than the 3.1 mA it "
                    "costs while listening. Dell's hours are whole "
                    "numbers. If each is rounded to the nearest hour, "
                    "which is the twin's reading and not something Dell "
                    "states, the cost during a call lies between about "
                    "1.0 and 3.1 mA and the cost while listening between "
                    "about 3.0 and 3.3. The ranges overlap, so the two "
                    "figures are consistent within rounding."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="charging",
        name="Charging: the fifth figure",
        blurb=(
            "Dell's fast-charge line has to agree with the four run times, "
            "and it does."
        ),
        limits="15 minutes for 12 h of listening; 2.50 W (Dell). Full charge time: not published",
        region_ids=["dock", "usb-c", "pack"],
        options=[
            CatalogOption(
                id="fast-charge",
                name="15 minutes on the dock: 112.5 mAh",
                summary="Twelve hours of listening with ANC off, put back at 450 mA.",
                details=L(
                    novice=(
                        "Dell says fifteen minutes on the dock gives 12 "
                        "hours of listening, and its footnote says that "
                        "is with noise cancelling and the busy light off. "
                        "Listening like that uses about 9.4 mAh an hour, "
                        "so 12 hours is 112.5 mAh, about a seventh of the "
                        "battery. To put that back in a quarter of an "
                        "hour the dock must charge at 450 milliamps on "
                        "average. The twin's working day uses about 165 "
                        "mAh, so fifteen minutes on the dock buys back "
                        "two thirds of a day."
                    ),
                    standard=(
                        "Dell: \"Just 15 minutes on the charging dock "
                        "gives you 12 hours of listening time\", "
                        "footnoted \"Based on Dell analysis (busy light "
                        "and ANC off mode) of battery life usage, January "
                        "2024\". Twelve hours at 9.375 mA is 112.5 mAh, "
                        "15 % of the pack, at a mean 450 mA. The footnote "
                        "settles the mode; without it the line could have "
                        "meant 150 mAh at the ANC-on rate."
                    ),
                    expert="15 min = 12 h at 9.375 mA (footnote: ANC off) = 112.5 mAh, 450 mA mean.",
                ),
            ),
            CatalogOption(
                id="charging-power",
                name="2.50 W, and about 67 % of it reaching the cell",
                summary="Dell's charging power against the fast charge, at an assumed 3.7 V.",
                details=(
                    "Dell lists minimum and maximum charging power as 2.50 "
                    "W. 450 mA into a cell at 3.7 V is about 1.67 W, so "
                    "about 67 % of the charging power reaches the cell. "
                    "The 3.7 V is the twin's estimate: Dell publishes no "
                    "voltage or watt-hours for this pack, and this "
                    "efficiency is the only figure in the twin that "
                    "depends on it. Read at the ANC-on rate the same "
                    "line would need about 89 %, which is high for "
                    "charging through dock contacts and is one more "
                    "reason to take the footnote at its word."
                ),
            ),
            CatalogOption(
                id="dock",
                name="Charging dock and cable, both in the box",
                summary="Dock with a USB-C plug; Type-C to C cable; no charger.",
                details=(
                    "Dell's package contents: a charging dock with a "
                    "Type-C plug and a Type-C to C charging cable. Charger "
                    "included: No. Dell's feature copy calls dock charging "
                    "wireless; the product diagram on the same page labels "
                    "power contacts for dock charging on the headset. The "
                    "time to a full charge is not on the page read."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="day",
        name="A working day on the ledger",
        blurb=(
            "Dell's currents on a day the twin made up: eight hours worn "
            "with ANC on."
        ),
        limits="Every figure here is the twin's estimate",
        region_ids=["pack"],
        options=[
            CatalogOption(
                id="assumed-day",
                name="Eight hours worn, four on calls: 165.4 mAh, 4.5 days",
                summary="The day the trace follows.",
                details=L(
                    novice=(
                        "The twin follows a day with the headset on for "
                        "eight hours: four hours of calls and four of "
                        "music, noise cancelling on throughout. Four "
                        "hours of calls at about 28.8 mAh an hour is "
                        "about 115.4. Four hours of music at 12.5 is 50. "
                        "Together, about 165.4 mAh, a little over a fifth "
                        "of the battery, so one charge lasts about four "
                        "and a half days like this. The day is invented, "
                        "so this is an estimate."
                    ),
                    standard=(
                        "Four hours of talk at 28.85 mA and four of "
                        "listening at 12.5 mA, ANC on: 115.4 + 50 = 165.4 "
                        "mAh, 22 % of the pack, 4.5 days per charge. The "
                        "currents are Dell's figures divided; the day is "
                        "the twin's assumption, so the result is an "
                        "estimate."
                    ),
                    expert="4 h talk + 4 h listen, ANC on: 165.4 mAh, 4.5 days per charge (assumed day).",
                ),
            ),
            CatalogOption(
                id="day-table",
                name="Two, four and six hours of calls: 5.7, 4.5 and 3.8 days",
                summary="The same eight-hour day with more or less of it on calls.",
                details=(
                    "With 2 hours of calls the day takes 132.7 mAh and a "
                    "charge lasts 5.7 days. With 4 hours, 165.4 mAh and "
                    "4.5 days. With 6 hours, 198.1 mAh and 3.8 days. So "
                    "someone on calls most of the day gets through a "
                    "five-day week only with one visit to the dock, and "
                    "fifteen minutes there is enough. All three are the "
                    "twin's estimates on Dell's currents."
                ),
            ),
            CatalogOption(
                id="left-out",
                name="What the day leaves out",
                summary="The busy light, standby, volume and codec.",
                details=(
                    "Dell's four run times are all with the busy light "
                    "off, so a day with it on uses more than these "
                    "figures. The twin counts no draw while the headset "
                    "is off, and adds the fast charge at a flat rate "
                    "whatever the pack already holds. Dell's test volume "
                    "and codec are not stated. The run times are \"up "
                    "to\" figures, so the days per charge are upper "
                    "bounds for the day described."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="voice",
        name="Voice, noise cancelling and radio",
        blurb="What the blocks on the right of the map are, in Dell's words.",
        limits="7 microphones; Bluetooth 5.3; 8 paired, 2 connected; 98.4 ft (Dell)",
        region_ids=["mics", "anc", "controller", "busy-light", "receiver", "hosts"],
        options=[
            CatalogOption(
                id="seven-microphones",
                name="Seven omni-directional microphones, no boom",
                summary="Dell: number of microphones 7; boomless design.",
                details=(
                    "Dell lists seven omni-directional microphones with "
                    "noise reduction and names beamforming among the "
                    "features. Its copy calls the voice processing "
                    "dual-directional AI-based noise cancellation, which "
                    "reduces background noise on both sides of a call. "
                    "No pickup pattern, beamforming figure or microphone "
                    "placement is published, and the twin states none."
                ),
            ),
            CatalogOption(
                id="adaptive-anc",
                name="Adaptive ANC with transparency mode",
                summary="The 3 mA row of the ledger.",
                details=(
                    "Dell: Adaptive active noise cancellation adjusts to "
                    "the surroundings; transparency mode lets the room "
                    "in. An ANC button is on the ear cup. Dell publishes "
                    "no attenuation figure on the page read."
                ),
            ),
            CatalogOption(
                id="bluetooth-5-3",
                name="Bluetooth 5.3, eight paired, two connected",
                summary="Plus a USB-C receiver, a USB-A adapter and a 3.5 mm cable.",
                details=(
                    "Dell: Bluetooth 5.3, up to 8 devices and 2 "
                    "simultaneously, 98.4 ft operating distance, "
                    "Bluetooth LE Audio and Google Fast Pair among the "
                    "features, Microsoft Teams (Open Office) and Zoom "
                    "certification. The box holds a USB-C wireless audio "
                    "receiver, a USB-A adapter and a 3.5 mm audio cable. "
                    "Which host is heard when two are connected is the "
                    "subject of the DellProPlusEarbuds twin, not this one."
                ),
            ),
            CatalogOption(
                id="busy-light",
                name="Busy light: off in every figure Dell gives",
                summary="No run time is published with it on.",
                details=(
                    "The headset has busy light LEDs. Each of Dell's four "
                    "run times and both battery footnotes say busy light "
                    "off. What the light draws is not published, so the "
                    "twin cannot price it and says only that a day with "
                    "it on uses more."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="line",
        name="Beside Dell's other headsets",
        blurb="The same division on the headsets other twins model.",
        limits="Same 750 mAh as the WL527; every difference in hours is a difference in draw",
        region_ids=["pack"],
        options=[
            CatalogOption(
                id="wl527",
                name="Dell Pro 5 Wireless ANC Headset, WL527",
                summary="750 mAh; 95 / 60 h listening, 55 / 35 h talk; $209.99.",
                details=(
                    "Dell's WL527 page, read on 2026-12-19: 750 mAh, "
                    "listening 95 hours with ANC off and 60 with it on, "
                    "talk 55 and 35 hours, five microphones on a boom, "
                    "$209.99. The currents are 7.9, 12.5, 13.6 and 21.4 "
                    "mA. Listening with ANC on costs both headsets the "
                    "same 12.5 mA. On a call with ANC on the WL7024 draws "
                    "28.8 mA and the WL527 21.4. Dell's pages do not say "
                    "what the difference pays for. The "
                    "DellPro5WirelessHeadset twin follows the WL527's "
                    "pack over years; its page lists the battery as "
                    "replaceable, and the WL7024's page does not."
                ),
            ),
            CatalogOption(
                id="earbuds",
                name="Dell Pro Plus Earbuds, EB525",
                summary="A much smaller cell: 8 h playback and 5 h talk, by the DellProPlusEarbuds twin's record.",
                details=(
                    "The DellProPlusEarbuds twin records up to 8 hours of "
                    "playback and 5 hours of talk for the earbuds alone, "
                    "both with ANC on, and warns that Dell's two "
                    "documents differ on the figures with the case (32 "
                    "and 15 hours in one, 33 and 16.5 in the other). "
                    "Those figures were read for that twin and were not "
                    "re-read for this one. Dell publishes no earbud "
                    "capacity there, so no current can be divided out, "
                    "but the ratio is the same story: a call drains the "
                    "earbuds 1.6 times as fast as music, and this "
                    "headset 2.3 times as fast (60 hours against 26)."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="published",
        name="What Dell publishes, and what it does not",
        blurb="Kept apart, so no estimate is mistaken for a Dell figure.",
        limits="One Dell page read in full for the WL7024 on 2026-12-19",
        region_ids=[],
        options=[
            CatalogOption(
                id="read-today",
                name="Read on Dell's product page on 2026-12-19",
                summary="Every Dell figure in this twin.",
                details=(
                    "750 mAh lithium polymer; the four run times; the "
                    "15-minute fast charge and its footnote; 2.50 W; "
                    "seven microphones; Bluetooth 5.3; 8 devices and 2 at "
                    "once; 98.4 ft; 1.57-inch drivers at 32 ohm; 10.48 "
                    "oz; the box contents; the 3-year Advanced Exchange "
                    "warranty; and the $359.99 price."
                ),
            ),
            CatalogOption(
                id="not-published",
                name="Not on the page read",
                summary="Voltage, full-charge time, standby, codecs, the busy light's draw.",
                details=(
                    "The pack's voltage and watt-hours; the time to a "
                    "full charge; the level the fast charge is measured "
                    "from; standby and self-discharge; the volume and "
                    "codec of the run-time tests; any run time with the "
                    "busy light on; how a call's draw divides between "
                    "radio, microphones and processing; ANC attenuation. "
                    "The twin states none of these as Dell's."
                ),
            ),
            CatalogOption(
                id="not-read",
                name="Pages that could not be read",
                summary="Dell's support pages and datasheet for the WL7024.",
                details=(
                    "Dell's support page for the WL7024 and the datasheet "
                    "addresses tried returned 403 to the reader on "
                    "2026-12-19, so the User's Guide was not read. "
                    "Anything it says about charge time, codecs or the "
                    "busy light is not reflected here."
                ),
            ),
        ],
    ),
]
