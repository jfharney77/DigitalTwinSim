"""Catalog for the WL527 headset twin: backend data, not frontend code.
Categories map onto the map via ``region_ids`` so the UI can light up where
an entry lives. A headset is one fixed product, so the entries are not things
you order: they are the pack, the four run times and the currents behind
them, charging, the rest of the line, the twin's estimates, and a last
category that keeps what Dell publishes apart from what it does not. Every
figure is Dell's, read on 2026-12-18 (``sources.json``), unless the entry
says it is derived or the twin's."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="pack",
        name="The pack: a part, not a fixture",
        blurb=(
            "750 mAh of lithium polymer that Dell lists as replaceable, with "
            "a part number for the replacement."
        ),
        limits="750 mAh (Dell). Cycle life and fade: not published",
        region_ids=["pack", "spare-pack"],
        options=[
            CatalogOption(
                id="capacity-750",
                name="750 mAh, lithium polymer",
                summary="Dell's capacity and chemistry for the WL527's battery.",
                details=(
                    "Dell's tech specs: Battery Chemistry Lithium Polymer "
                    "(Li-Polymer), Battery Capacity 750 mAh, Battery "
                    "Rechargeable Yes. That is all Dell says about the cell. "
                    "Its voltage, its energy in watt-hours, how many cycles "
                    "it is rated for and how it fades are not on the pages "
                    "read. The WL5024 it follows also had 750 mAh, so the "
                    "longer run times of the WL527 come from a lower draw, "
                    "not a bigger pack."
                ),
            ),
            CatalogOption(
                id="replaceable-hb727",
                name="Battery Replaceable: Yes (HB727)",
                summary="The line of the tech specs this twin is built on.",
                details=L(
                    novice=(
                        "Dell's page for this headset has a line that most "
                        "headset pages do not: Battery Replaceable, Yes. It "
                        "also names the spare part, the Dell 750mAh Lithium "
                        "Ion Replacement Battery for Select Peripherals, "
                        "model HB727. A battery is the part of a wireless "
                        "headset that wears out first on a schedule you can "
                        "roughly predict, so being able to change it means "
                        "the headset can outlast its first battery. Dell's "
                        "buying guide gives the reason in its own words: "
                        "replaceable batteries and ear cushions extend "
                        "fleet life and reduce replacements. The pages read "
                        "did not give a price for the HB727 or say how the "
                        "swap is done, so the twin says neither."
                    ),
                    standard=(
                        "Dell's product page states \"Battery Replaceable: "
                        "Yes\" and lists the Dell 750mAh Lithium Ion "
                        "Replacement Battery for Select Peripherals, HB727, "
                        "under compatibility. Dell's buying guide lists "
                        "\"replaceable batteries and ear cushions, which "
                        "extend fleet life and reduce replacements\" among "
                        "what IT should confirm. The tech specs call the "
                        "fitted pack lithium polymer and the replacement "
                        "lithium ion; both are Dell's words. No price for "
                        "the HB727 and no swap procedure were on the pages "
                        "read."
                    ),
                    expert=(
                        "Dell: Battery Replaceable Yes; part HB727, 750 mAh. "
                        "Price and procedure not on the pages read."
                    ),
                ),
            ),
            CatalogOption(
                id="cushions-he527",
                name="Ear cushions are replaceable too (HE527)",
                summary="The other wearing part Dell sells separately.",
                details=(
                    "Dell lists the Dell Pro 5 Wireless ANC Headset Ear "
                    "Cushions, HE527, as a compatible part and says worn "
                    "cushions can be swapped instead of replacing the whole "
                    "headset. The twin models the pack only; cushions, "
                    "hinges and the headband have no wear model here."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="run-times",
        name="Four run times, four currents",
        blurb=(
            "Dell's hours are one pack drained at four rates. The current is "
            "750 mAh divided by the hours."
        ),
        limits="7.9 mA at the lightest, 21.4 mA at the heaviest (Dell's figures divided)",
        region_ids=["pack", "controller", "speakers", "anc", "mics"],
        options=[
            CatalogOption(
                id="listen-anc-off",
                name="Listening, ANC off: up to 95 hours",
                summary="7.9 mA on average. The figure Dell's page leads with.",
                details=(
                    "Dell's headline is \"up to 95 hours of battery life\", "
                    "with the footnote \"Based on Dell analysis (ANC off "
                    "mode), August 2026. Results vary depending on usage, "
                    "device, mode and other factors.\" The tech specs list "
                    "it as Battery Listening Time (ANC off). 750 mAh over 95 "
                    "hours is 7.9 mA. The WL5024's datasheet gives 78 hours "
                    "from the same capacity, 9.6 mA, so the WL527 draws "
                    "about 18 % less in this mode."
                ),
            ),
            CatalogOption(
                id="listen-anc-on",
                name="Listening, ANC on: 60 hours",
                summary="12.5 mA on average.",
                details=(
                    "Dell: Battery Listening Time (ANC on) 60 Hours. 750 "
                    "over 60 is 12.5 mA, so noise cancelling adds about "
                    "4.6 mA to listening. This is the listening current the "
                    "twin's default week uses."
                ),
            ),
            CatalogOption(
                id="talk-anc-off",
                name="Talk, ANC off: 55 hours",
                summary="13.6 mA on average.",
                details=(
                    "Dell: Battery Talk Time (ANC off) 55 Hours. 750 over 55 "
                    "is 13.6 mA: a call costs about 5.7 mA more than "
                    "listening when ANC is off."
                ),
            ),
            CatalogOption(
                id="talk-anc-on",
                name="Talk, ANC on: 35 hours",
                summary="21.4 mA on average. The heaviest published load.",
                details=(
                    "Dell: Battery Talk Time (ANC on) 35 Hours. 750 over 35 "
                    "is 21.4 mA, 2.7 times the draw of plain listening. This "
                    "is the call current the twin's default week uses."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="charging",
        name="Charging",
        blurb="USB-C at 2.5 W, a fast charge, and a stand sold separately.",
        limits="105 minutes to full at most; 2.50 W (Dell)",
        region_ids=["usb-c", "stand", "pack"],
        options=[
            CatalogOption(
                id="full-charge",
                name="Full recharge: 105 minutes at most",
                summary="Dell's maximum recharge time, at 2.50 W.",
                details=(
                    "Dell: Maximum Battery Recharge Time 105min; Minimum "
                    "Charging Power 2.50 W, Maximum Charging Power 2.50 W; "
                    "Charging Interface USB Type-C; Charger Included No. The "
                    "WL5024's datasheet gives 2.5 hours to full for the same "
                    "750 mAh at the same 2.5 W."
                ),
            ),
            CatalogOption(
                id="fast-charge",
                name="Fast charge: 15 minutes for up to 25 hours",
                summary="Dell's figure, and a sum that does not quite close.",
                details=L(
                    novice=(
                        "Dell says 15 minutes of charging gives up to 25 "
                        "hours of use, and does not say which kind of use. "
                        "If it means the lightest kind, listening with "
                        "noise cancelling off, 25 hours needs about 197 mAh "
                        "put into the pack. Dell also says the headset "
                        "charges at 2.5 watts. Fifteen minutes at 2.5 watts "
                        "is 0.625 watt-hours of energy. A battery like this "
                        "usually sits near 3.7 volts, which is the twin's "
                        "assumption because Dell gives no voltage, and at "
                        "3.7 volts 0.625 watt-hours is about 169 mAh, enough "
                        "for about 21 hours. So Dell's two figures are a "
                        "little apart. The twin shows both and does not "
                        "pick one."
                    ),
                    standard=(
                        "Dell: Fast Charging Time \"15 mins = Up to 25 "
                        "hrs.\", mode not stated. Read as listening with ANC "
                        "off, 25 hours is 197 mAh. Dell's charging power is "
                        "2.50 W, and 15 minutes at 2.5 W is 0.625 Wh, which "
                        "at an assumed 3.7 V nominal is about 169 mAh, or "
                        "about 21 hours, before any loss. The two published "
                        "figures agree only if the cell sat near 3.2 V. The "
                        "WL327's page gives the same two figures and there "
                        "they do agree: 25 hours at its 6.7 mA is 167 mAh. "
                        "The twin shows both and resolves neither; the "
                        "voltage is an assumption because Dell publishes "
                        "none."
                    ),
                    expert=(
                        "Dell: 15 min for up to 25 h, and 2.50 W. 25 h at "
                        "7.9 mA is 197 mAh; 0.625 Wh at an assumed 3.7 V is "
                        "169 mAh. Both shown."
                    ),
                ),
            ),
            CatalogOption(
                id="stand-hc527",
                name="Charging stand HC527, sold separately",
                summary="A place for the headset to rest, at full charge.",
                details=(
                    "The Dell Pro 5 Wireless Headset Charging Stand, HC527, "
                    "was listed at $39.99 in Dell's US shop on 2026-12-18. "
                    "How it charges the headset is not on the pages read. "
                    "The linear fade rule ignores where a pack rests; the "
                    "second estimate in the planner does not, and on it a "
                    "pack kept at 100 % reaches 80 % sooner."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="line",
        name="The line",
        blurb=(
            "Three wireless headsets with replaceable packs, and the model "
            "before them."
        ),
        limits="6.5 to 9.6 mA when listening with ANC off (Dell's figures divided)",
        region_ids=["pack"],
        options=[
            CatalogOption(
                id="wl327",
                name="Dell Pro 3 Wireless ANC Headset, WL327",
                summary="500 mAh, up to 75 hours: the smallest pack.",
                details=(
                    "Dell's product page: 500 mAh, listening 75 h (ANC off) "
                    "and 45 h (ANC on), talk 35 h and 20 h, 90 minutes to "
                    "full, Battery Replaceable Yes; $139.99 in Dell's US "
                    "shop on 2026-12-18. Its 6.7 mA is the lowest listening "
                    "draw of the two on sale, but on a call with ANC on it "
                    "draws 25 mA, more than the WL527, from two thirds of "
                    "the capacity. On the twin's default week that is about "
                    "75 cycles a year and 80 % in about 3.6 years."
                ),
            ),
            CatalogOption(
                id="wl527",
                name="Dell Pro 5 Wireless ANC Headset, WL527",
                summary="750 mAh, up to 95 hours: this twin's subject.",
                details=(
                    "Dell's product page: 750 mAh, listening 95 h and 60 h, "
                    "talk 55 h and 35 h, 105 minutes to full, Battery "
                    "Replaceable Yes; $209.99 in Dell's US shop on "
                    "2026-12-18, against Dell's estimated value of $229.99."
                ),
            ),
            CatalogOption(
                id="wl727",
                name="Dell Pro 7 Wireless ANC Headset, WL727",
                summary="Announced: 750 mAh, up to 115 hours, replaceable.",
                details=(
                    "Dell's buying guide lists it as coming in February "
                    "2027 with a 750 mAh replaceable battery and \"up to "
                    "115 hours of listening time\". That one figure is all "
                    "Dell gives, without an ANC mode, so the planner does "
                    "not offer this headset. 750 over 115 is 6.5 mA."
                ),
            ),
            CatalogOption(
                id="wl5024",
                name="Dell Pro Plus Wireless ANC Headset, WL5024",
                summary="The earlier model: 750 mAh, 78 hours, no pack on its parts list.",
                details=(
                    "Dell's datasheet (v.4, 02/2025): 750 mAh, listening up "
                    "to 78 h (ANC and busy light off) and 50 h (ANC on), "
                    "talk up to 34 h and 20 h, 2.5 hours to full, fast "
                    "charge 15 minutes for about 12 hours. Its replacement "
                    "parts are a charging stand, ear cushions and a "
                    "receiver; no battery is listed. The planner runs it as "
                    "a reference: the same fade rule, with nothing to "
                    "change at the end."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="estimates",
        name="The twin's estimates",
        blurb=(
            "Everything here is assumed by the twin. None of it is Dell's, "
            "and Dell publishes nothing that would confirm or correct it."
        ),
        limits="About 4.6 years to 80 % on the default week (estimate)",
        region_ids=["pack", "hosts"],
        options=[
            CatalogOption(
                id="assumed-week",
                name="The week: 20 h of calls, 20 h of listening, ANC on",
                summary="About 679 mAh, 0.9 of a full charge.",
                details=(
                    "An invented call-heavy office week. At Dell's ANC-on "
                    "currents it uses 20 x 21.4 + 20 x 12.5, about 679 mAh, "
                    "which is 0.905 equivalent full cycles, or about 47 a "
                    "year over 52 weeks. The planner takes any other week."
                ),
            ),
            CatalogOption(
                id="fade-rule",
                name="The fade rule: 0.04 % a cycle and 2.5 % a year",
                summary="Generic lithium-ion figures, applied linearly.",
                details=L(
                    novice=(
                        "The twin needs some rule for how a battery wears, "
                        "and Dell gives none, so it borrows two ordinary "
                        "figures for lithium batteries. One: a battery "
                        "loses about a fifth of its capacity over 500 full "
                        "charges, which is 0.04 % for each. Two: it loses "
                        "about 2.5 % a year just by ageing at room "
                        "temperature. The twin adds the two in a straight "
                        "line. Real batteries are less tidy. They wear "
                        "faster when hot or kept full, and the loss is not "
                        "a straight line. Treat the years as a rough guide."
                    ),
                    standard=(
                        "Assumed: 20 % capacity loss at 500 equivalent full "
                        "cycles (0.04 % a cycle) and 2.5 % a year of "
                        "calendar fade at room temperature, summed "
                        "linearly. On the default week that is 1.9 % a year "
                        "from cycling and 2.5 % from age, 4.4 % in all. "
                        "Temperature, resting charge level, charge rate and "
                        "the curvature of real fade are left out."
                    ),
                    expert=(
                        "Assumed: 0.04 %/EFC + 2.5 %/y, linear. No "
                        "temperature, SOC or rate terms."
                    ),
                ),
            ),
            CatalogOption(
                id="end-of-life",
                name="Changed at 80 %",
                summary="A common line for a worn pack; Dell names none.",
                details=(
                    "The twin calls a pack worn at 80 % of rated capacity. "
                    "At 80 % the WL527 would give about 76 of its 95 "
                    "listening hours, if run time scales with capacity, "
                    "which is one more assumption. That is close to the 78 "
                    "hours Dell's datasheet gives the WL5024 when new, so "
                    "many users would not change the pack this early. "
                    "The planner's years are years to this line, not to "
                    "failure."
                ),
            ),
            CatalogOption(
                id="second-estimate",
                name="A second estimate, from the shared ageing model",
                summary="A cross-check with unverified constants.",
                details=(
                    "The planner also reports twinkit.battery_aging, the "
                    "repository's model of laptop cells: power laws in time "
                    "and charge throughput whose constants were written "
                    "down from memory and not checked against the paper "
                    "they come from. Resting near 60 % it lands close to "
                    "the linear rule on the default week; kept at 100 % it "
                    "reaches 80 % more than a year sooner. It describes a "
                    "different cell chemistry and is shown as a second "
                    "opinion only."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="calls",
        name="Radio, noise and calls",
        blurb="What the pack is spent on.",
        limits="8 paired, 2 connected; Bluetooth 6.0 (Dell)",
        region_ids=["controller", "speakers", "anc", "mics", "receiver", "hosts"],
        options=[
            CatalogOption(
                id="bluetooth-6",
                name="Bluetooth 6.0 and the USB-C receiver",
                summary="Two ways to connect, and audio over USB as a third.",
                details=(
                    "Dell: Bluetooth 6.0, the Dell Wireless Audio Receiver "
                    "(HR024, USB-C, with a USB-A adapter in the box) or "
                    "audio over USB; up to eight paired devices and two "
                    "connected at once; wireless range 98.4 ft. Which of "
                    "two connected devices is heard is the subject of the "
                    "Dell Pro 5 Earbuds twin, not this one."
                ),
            ),
            CatalogOption(
                id="adaptive-anc",
                name="Adaptive ANC",
                summary="The mode that takes 95 hours to 60.",
                details=(
                    "Dell says Adaptive ANC reads the surroundings and "
                    "adjusts as they change; its buying guide says it "
                    "re-tunes more than 1,000 times a second. A "
                    "transparency mode is set in Dell's software. In "
                    "battery terms ANC is the largest choice a wearer "
                    "makes: 35 fewer listening hours on a charge."
                ),
            ),
            CatalogOption(
                id="microphones",
                name="Five microphones and a boom",
                summary="An AI-based noise-cancelling microphone, per Dell.",
                details=(
                    "Dell: five microphones, a uni-directional noise "
                    "cancelling design with beam-forming on a discreet boom "
                    "that rotates 130 degrees and mutes when flipped up; "
                    "Microsoft Teams (Open Office) and Zoom certified. Its "
                    "buying guide says the microphone model was trained on "
                    "more than 500 million voice samples."
                ),
            ),
            CatalogOption(
                id="management",
                name="Dell Display and Peripheral Manager",
                summary="Settings on the desktop; a console for a fleet.",
                details=(
                    "Dell lists Dell Display and Peripheral Manager for "
                    "Windows, the Dell Audio mobile app and the Dell Device "
                    "Management Console. Whether any of them reports "
                    "battery health, as opposed to charge level, is not on "
                    "the pages read, so the twin does not show a health "
                    "reading coming from Dell's software."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="published",
        name="Published and not published",
        blurb="What the twin could read, and what it had to leave out or estimate.",
        limits="Read on 2026-12-18",
        region_ids=[],
        options=[
            CatalogOption(
                id="read-today",
                name="Read on Dell's pages",
                summary="Every central figure of the headset.",
                details=(
                    "From the WL527 product page: 750 mAh, lithium polymer, "
                    "the four run times and the ANC-off footnote, fast "
                    "charge, 105 minutes, 2.50 W, Battery Replaceable Yes, "
                    "the HB727 part, the 3-year warranty with Advanced "
                    "Exchange, and the price. From the WL327 page: its "
                    "figures. From the buying guide: the line and the "
                    "WL727's date. From the WL5024 datasheet: its figures "
                    "and parts list."
                ),
            ),
            CatalogOption(
                id="not-published",
                name="Not published",
                summary="Left out, or estimated and labelled.",
                details=(
                    "Not on any page read: the pack's voltage and "
                    "watt-hours, its cycle life, any fade figure, the "
                    "capacity at which Dell would call it worn, the price "
                    "of the HB727, the swap procedure and whether it needs "
                    "tools, how the stand charges, whether Dell's software "
                    "reports battery health, and the WL727's run times "
                    "beyond one figure."
                ),
            ),
            CatalogOption(
                id="not-read",
                name="Not read",
                summary="Pages that might answer some of that.",
                details=(
                    "The WL527's user's guide and support articles were not "
                    "read: Dell's support site returned its product page as "
                    "an empty frame and refused the documents pages. That "
                    "support page titles the product Dell Pro Plus Wireless "
                    "ANC Headset WL527, the WL5024's name, which is the "
                    "twin's ground for calling the WL5024 the model before "
                    "it."
                ),
            ),
        ],
    ),
]
