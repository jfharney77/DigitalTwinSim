"""Catalog for the SL525 speakerphone twin: backend data, not frontend code.
Categories map onto the map via ``region_ids`` so the UI can light up where
an entry lives. A speakerphone is one fixed product, so the entries are not
things you order: they are what Dell's page lists, grouped by block, and a
last category that keeps the twin's estimates apart from Dell's figures.
Every figure is Dell's, read on 2026-12-19 (``sources.json``), unless the
entry says it is the twin's."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="microphones",
        name="Microphones and pickup range",
        blurb="Four omni-directional microphones and the 2.5 m figure this twin is built on.",
        limits="Pickup range 98.40 in (Dell). The room it was measured in: not published",
        region_ids=["mics", "talkers"],
        options=[
            CatalogOption(
                id="four-omni-mems",
                name="4 omni-directional digital MEMS microphones",
                summary="Dell's count, pattern and technology, 100 Hz to 14 kHz.",
                details=(
                    "Dell's tech specs: Number of Microphones 4, Polar "
                    "Pattern Omni-directional, Microphone Technology "
                    "Digital Micro-electromechanical Systems (MEMS), "
                    "Microphone Frequency Response 100Hz - 14kHz. The "
                    "feature copy says the four give sound capture from "
                    "every angle. How their signals are combined is not on "
                    "the page read, so the twin models one omni-directional "
                    "pickup point."
                ),
            ),
            CatalogOption(
                id="pickup-range",
                name="Pickup range 98.40 in, up to 2.5 meters",
                summary="The distance Dell states, and what the twin sets beside it.",
                details=L(
                    novice=(
                        "Dell gives one number for how far away a person "
                        "can sit: 98.40 inches in the list of "
                        "specifications, and up to 2.5 meters in the "
                        "description, which are the same distance. Dell "
                        "calls the product ideal for huddle spaces, home "
                        "offices and small conference rooms. It does not "
                        "say what kind of room the number was measured "
                        "in. That matters, because the same 2.5 metres "
                        "sounds very different in a soft, quiet room and "
                        "in a hard, echoing one. The twin works out a "
                        "second distance for each room, the critical "
                        "distance, past which the microphones hear more "
                        "echo than voice. In the twin's three rooms it is "
                        "between about 0.5 and 0.8 metres."
                    ),
                    standard=(
                        "Dell's tech specs give Microphone Pickup Range "
                        "98.40\" and the feature copy says \"up to 2.5 "
                        "meters between you and the device\", for huddle "
                        "spaces, home offices or small conference rooms. "
                        "No test room, speech level or pass criterion is "
                        "published. The twin sets the room's critical "
                        "distance beside it: 0.47, 0.59 and 0.83 m in its "
                        "three estimated rooms."
                    ),
                    expert="98.40 in / 2.5 m (Dell); test conditions unpublished. d_c 0.47 to 0.83 m (est.).",
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="speaker",
        name="Speaker",
        blurb="One 60 mm driver, a few centimetres from the microphones.",
        limits="8 W RMS, 82 dB SPL, 86 dB peak (Dell). Measuring distance: not published",
        region_ids=["speaker", "walls"],
        options=[
            CatalogOption(
                id="speaker-60mm",
                name="60 mm dynamic speaker, mono",
                summary="Dell's driver, output and the two frequency ranges.",
                details=(
                    "Dell's tech specs: Speaker Size/Type 60 mm/Dynamic, "
                    "RMS Output Power 8 W, Sound Pressure Level 82 dB, Peak "
                    "Audio Output 86 dB, Speaker Output Mode Mono, and a "
                    "frequency response of 100Hz - 14kHz in talk mode and "
                    "90Hz - 20kHz in music mode. The distance the 82 dB is "
                    "measured at is not given, so the twin does not turn it "
                    "into a level at a seat."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processing",
        name="Echo cancellation and noise processing",
        blurb="What Dell lists by name, with no figures behind any of it.",
        limits="Filter length, convergence and double-talk behaviour: not published",
        region_ids=["aec"],
        options=[
            CatalogOption(
                id="echo-cancellation",
                name="Echo cancellation and full-duplex audio",
                summary="Listed features; the twin's 128 ms filter is an assumption.",
                details=L(
                    novice=(
                        "When the other side of a call speaks, their voice "
                        "comes out of the puck's speaker and straight back "
                        "into its microphones. Echo cancellation is the "
                        "processing that removes it so they do not hear "
                        "themselves. Full duplex means both sides can talk "
                        "at the same time without one being cut off. Dell "
                        "lists both as features and gives no numbers for "
                        "either. An echo canceller can only remove the "
                        "echo that arrives within the stretch of time it "
                        "keeps track of. The twin assumes that stretch is "
                        "128 thousandths of a second, and shows 256 as a "
                        "second case. Both are the twin's guesses."
                    ),
                    standard=(
                        "Dell's features list reads Digital Signal "
                        "Processing, Echo Cancellation, Full Duplex Audio. "
                        "The copy describes full duplex as both parties "
                        "speaking and listening simultaneously. No filter "
                        "length, echo return loss or double-talk figure is "
                        "published. The twin assumes a 128 ms filter and "
                        "shows 256 ms beside it; the echo outside the "
                        "filter is then -60 x tail / T60 dB."
                    ),
                    expert="AEC + full duplex listed (Dell), no figures. Tail 128 / 256 ms assumed.",
                ),
            ),
            CatalogOption(
                id="ai-noise-cancelling",
                name="AI noise cancelling",
                summary="Dell's AI-based noise cancellation on the microphones.",
                details=(
                    "Dell's tech specs list Artificial Intelligence Noise "
                    "Cancelling (AINC): Yes, and the copy says it filters "
                    "background noise and enhances human voices on both "
                    "ends of the call. It can be switched on and off in "
                    "Dell Display and Peripheral Manager. Whether it also "
                    "reduces reverberation is not stated. If it does, the "
                    "twin's direct-to-reverberant figures describe what the "
                    "processing has to undo, not what the far end hears."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="connections",
        name="Connections",
        blurb="Bluetooth, a USB-C receiver in the box and the attached cable.",
        limits="8 paired devices, 2 simultaneous connections (Dell)",
        region_ids=["controller", "receiver", "phone", "laptop", "usb-c"],
        options=[
            CatalogOption(
                id="bluetooth-5-3",
                name="Bluetooth 5.3, multipoint",
                summary="Up to 8 paired devices and 2 connected at once; range 98.43 ft.",
                details=(
                    "Dell's tech specs: Bluetooth Standard Bluetooth 5.3, "
                    "Bluetooth Range 98.43 ft, Maximum Number of Paired "
                    "Devices Supported 8, Maximum Number of Simultaneous "
                    "Connections 2. Codecs are not listed on the page read."
                ),
            ),
            CatalogOption(
                id="usb-c-receiver",
                name="USB-C wireless audio receiver, with USB-A adapter",
                summary="In the box; a radio link to the laptop.",
                details=(
                    "The box holds the speakerphone, a wireless audio "
                    "receiver, a USB-A adapter, a travel pouch and "
                    "documents. Dell's copy says the receiver is for added "
                    "reliability. Its radio and codec are not on the page "
                    "read."
                ),
            ),
            CatalogOption(
                id="usb-c-cable",
                name="Attached USB-C cable, 29.53 in",
                summary="A wired connection, and how the battery charges.",
                details=(
                    "Dell lists Host Interface USB-C and Cable Length "
                    "29.53\", and describes the built-in wired USB-C "
                    "connection as a direct connection. The same cable "
                    "charges the battery. Charger Included: No."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="battery",
        name="Battery and charging",
        blurb="Twelve hours of talk from a capacity Dell lists without a unit.",
        limits="12 h talk, 9 h music, 2.50 h recharge (Dell). Capacity unit: not published",
        region_ids=["battery", "usb-c"],
        options=[
            CatalogOption(
                id="battery-3200",
                name="Lithium polymer, capacity \"3200\"",
                summary="Dell's figure has no unit; the twin reads it as mAh.",
                details=(
                    "Dell's tech specs: Battery Rechargeable Yes, Battery "
                    "Chemistry Lithium Polymer (Li-Polymer), Battery "
                    "Capacity 3200. No unit is given. The twin reads it as "
                    "3,200 mAh and assumes a 3.7 V cell, 11.84 Wh, which "
                    "puts talk mode at about 0.99 W and music mode at about "
                    "1.32 W on average. Dell does not list the battery as "
                    "replaceable."
                ),
            ),
            CatalogOption(
                id="run-time",
                name="12 hours talk mode, 9 hours music mode",
                summary="Dell's two run times and the footnote behind the first.",
                details=(
                    "Dell's tech specs give 12 Hour (talk mode) and 9 Hour "
                    "(music mode). The headline is \"Up to 12 hours\", with "
                    "the footnote: based on Dell analysis (talk time mode) "
                    "of battery life usage, Apr 2025; results vary."
                ),
            ),
            CatalogOption(
                id="charging",
                name="Recharge up to 2.50 hours, 2.50 to 15 W",
                summary="Dell's recharge time and charging power range.",
                details=(
                    "Maximum Battery Recharge Time 2.50 Hour; Minimum "
                    "Charging Power 2.50 W; Maximum Charging Power 15 W. "
                    "On the twin's 11.84 Wh reading the average over a "
                    "2.5 hour charge is 4.74 W."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="estimates",
        name="The twin's estimates",
        blurb="Everything on these pages that is not on Dell's.",
        limits="Diffuse-field formulas: a mental model, to a decibel or two",
        region_ids=["talkers", "walls"],
        options=[
            CatalogOption(
                id="three-rooms",
                name="Three rooms",
                summary="A huddle room and one meeting room with and without a treated ceiling.",
                details=(
                    "Huddle room 3 x 3.5 x 2.7 m with a reverberation time "
                    "of 0.5 s; meeting room 6 x 4 x 2.7 m at 0.7 s "
                    "untreated and 0.4 s with an absorbent ceiling. The "
                    "sizes and times are the twin's choices of ordinary "
                    "rooms, not measurements of any room."
                ),
            ),
            CatalogOption(
                id="critical-distance",
                name="Critical distance and direct-to-reverberant ratio",
                summary="Where a voice and its echo are equally loud, and the ratio past it.",
                details=(
                    "From Sabine's absorption A = 0.161 V / T60 and the "
                    "room constant R = A / (1 - A / S): critical distance "
                    "sqrt(R / 16 pi), and a direct-to-reverberant ratio of "
                    "-20 log10(r / critical distance) dB at r metres. The "
                    "handbook shortcut 0.057 sqrt(V / T60) reads 7 to 13 % "
                    "shorter in these rooms; both are shown. Consonant "
                    "loss is Peutz's rule."
                ),
            ),
            CatalogOption(
                id="residual-echo",
                name="Echo left outside the canceller's filter",
                summary="-60 x filter length / T60 dB, for two assumed filters.",
                details=(
                    "For an echo that decays exponentially by 60 dB per "
                    "T60, the energy arriving after a filter of a given "
                    "length is -60 x length / T60 dB relative to the whole. "
                    "The twin assumes 128 ms and 256 ms. The suppression "
                    "hold after each interruption is the time for the room "
                    "to decay an assumed 30 dB, less the filter length."
                ),
            ),
        ],
    ),
]
