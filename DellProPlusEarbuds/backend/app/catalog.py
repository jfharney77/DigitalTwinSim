"""Catalog for the EB525 earbuds twin: backend data, not frontend code.
Categories map onto the map via ``region_ids`` so the UI can light up where
an entry lives. Earbuds are one fixed product, so the entries are not things
you order: they are the limits Dell states, the two radio paths, the modes,
the management tools, and a last category that keeps the published figures
apart from the ones Dell does not publish. Every figure is Dell's, from the
product page or the User's Guide, unless the entry says it is the twin's."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="hosts",
        name="Hosts: paired, connected, heard",
        blurb=(
            "Three different counts. The first two limits are Dell's. The "
            "third is the twin's claim, and the trace checks it on every step."
        ),
        limits="Heard at most 1, connected at most 2, paired at most 8",
        region_ids=["laptop", "phone", "desk-pc", "elsewhere", "multipoint"],
        options=[
            CatalogOption(
                id="paired-eight",
                name="Paired: up to 8 devices",
                summary="Dell's limit on the pairing list.",
                details=(
                    "Dell's product page says the earbuds pair with up to 8 "
                    "devices. Pairing is started from the case: hold the case "
                    "button for three seconds with the lid open and the LED "
                    "blinks white (Dell's guide). A factory reset clears the "
                    "whole Bluetooth device list. Dell does not say what "
                    "happens when a ninth device is paired."
                ),
            ),
            CatalogOption(
                id="connected-two",
                name="Connected: 2 at once",
                summary="Dell's limit on live links, listed as Multipoint.",
                details=(
                    "Dell's product page lists a maximum of 2 simultaneous "
                    "connections. In the trace those are the laptop, through "
                    "the receiver, and the phone, over Bluetooth. Whether the "
                    "receiver's link counts as one of the two is not stated "
                    "by Dell; the twin counts it. Dell's guide lists a double "
                    "pinch on both earbuds for multi-device toggling."
                ),
            ),
            CatalogOption(
                id="heard-one",
                name="Heard: 1 at a time",
                summary="The twin's claim: two connected hosts are never mixed.",
                details=L(
                    novice=(
                        "This is the twin's own claim, not a sentence from "
                        "Dell. However many devices are remembered or "
                        "connected, the sound in your ears comes from one of "
                        "them at a time. When a second device wants to be "
                        "heard, the twin uses a simple rule: a call beats "
                        "music or video, and if both are the same kind the "
                        "device you are already hearing keeps going. Dell "
                        "does not publish its real rule, so real earbuds "
                        "may choose differently."
                    ),
                    standard=(
                        "The twin's claim, not Dell's wording: one host is "
                        "rendered at a time, whatever is paired or "
                        "connected. Its arbitration is a model: a call "
                        "outranks media, and between equals the host "
                        "already heard keeps the audio. Dell publishes no "
                        "arbitration order, so the product may differ."
                    ),
                    expert=(
                        "Twin's model: one host rendered; call over media, "
                        "incumbent on ties. Dell's order is unpublished."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="radio",
        name="Two radio paths",
        blurb="A computer gets the receiver. A phone gets Bluetooth.",
        limits="Range 30 m on either path (Dell)",
        region_ids=["receiver", "receiver-link", "bluetooth-link"],
        options=[
            CatalogOption(
                id="usb-c-receiver",
                name="USB-C wireless audio receiver",
                summary="The recommended mode on a computer, per Dell's guide.",
                details=L(
                    novice=(
                        "A tiny USB-C plug that gives one computer its own "
                        "link to the earbuds. Dell's product page calls it "
                        "the Dell Wireless Audio Receiver, HR024. Dell's "
                        "guide shows it as a part of the charging case, "
                        "says the earbuds pair with it by themselves when "
                        "the lid is opened, and calls it the recommended "
                        "way to connect a computer. The guide gives one "
                        "plain reason: over ordinary Bluetooth the mute "
                        "control on the earbuds does not stay in step with "
                        "the computer. Dell does not say what kind of radio "
                        "the receiver uses."
                    ),
                    standard=(
                        "The Dell Wireless Audio Receiver (HR024), a USB-C "
                        "dongle shown in Dell's guide as a part of the "
                        "case. Opening the lid pairs the earbuds with it "
                        "automatically, and the guide calls it the "
                        "recommended mode on a computer, noting that the "
                        "earbuds' mute button does not sync with the system "
                        "over Bluetooth. Its firmware is updated separately. "
                        "Dell does not describe its radio."
                    ),
                    expert=(
                        "HR024 USB-C receiver, stored in the case, auto "
                        "pairs on lid open. Recommended on a PC; mute sync "
                        "needs it. Radio unpublished."
                    ),
                ),
            ),
            CatalogOption(
                id="bluetooth-53",
                name="Bluetooth 5.3",
                summary="The direct path, as a phone uses.",
                details=(
                    "Dell lists Bluetooth 5.3. The guide also mentions an LE "
                    "Audio mode in its pairing notes. Dell does not publish "
                    "the audio codecs, so the twin names none."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="certifications",
        name="Certifications",
        blurb="What the product is certified for, in Dell's words.",
        limits="Claims are Dell's, with Dell's footnotes",
        region_ids=["mic-model"],
        options=[
            CatalogOption(
                id="teams-open-office",
                name="Microsoft Teams Open Office",
                summary="Dell calls these the world's first earbuds with it.",
                details=(
                    "Dell's product page calls these the world's first "
                    "Microsoft Teams Open Office certified earbuds, footnoted "
                    "as based on internal analysis of publicly available "
                    "data, July 2025. The page describes the Open Office "
                    "qualification as including the strictest test of how "
                    "the microphone suppresses surrounding noise and office "
                    "conversation from several directions."
                ),
            ),
            CatalogOption(
                id="zoom",
                name="Zoom",
                summary="Also Zoom certified, per Dell.",
                details="Dell's product page lists Zoom certification beside Teams.",
            ),
        ],
    ),
    CatalogCategory(
        id="listening",
        name="Listening modes",
        blurb="A setting on what is heard. Never a source of audio.",
        limits="One mode at a time; changed by a two-second pinch and hold",
        region_ids=["listening-mode"],
        options=[
            CatalogOption(
                id="adaptive-anc",
                name="Adaptive ANC",
                summary="Noise cancellation that adjusts to the surroundings.",
                details=(
                    "Dell says Adaptive ANC adjusts dynamically to the "
                    "surroundings. Active noise cancellation in general "
                    "works by playing the inverse of the outside sound. Dell "
                    "publishes no attenuation figure, so the twin shows the "
                    "mode and no decibels."
                ),
            ),
            CatalogOption(
                id="transparency",
                name="Enhanced transparency",
                summary="Lets the room in on purpose.",
                details=(
                    "Dell names an Enhanced transparency mode for awareness. "
                    "In the trace the wearer switches to it during the call "
                    "to hear a colleague; the host heard does not change."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="microphone",
        name="Microphone and the uplink",
        blurb="Used only in a call, and only on the way out.",
        limits="Uplink open only while a call is live",
        region_ids=["mic-model"],
        options=[
            CatalogOption(
                id="ai-microphone",
                name="AI noise-cancelling microphone",
                summary="Filters background noise from what the far end hears.",
                details=(
                    "Dell describes the microphone as AI-powered, engineered "
                    "to recognise the wearer's voice and filter out "
                    "background noise, and lists a voice processing unit and "
                    "MEMS microphones. It changes what the other person "
                    "hears, not what the wearer hears. Dell does not publish "
                    "the number of microphones."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="fit-controls",
        name="Fit and controls",
        blurb="What is in the box and under the fingers.",
        limits="Controls are pinches on the stem; volume is a swipe",
        region_ids=["speakers", "case"],
        options=[
            CatalogOption(
                id="ear-tips",
                name="Four ear-tip sizes",
                summary="XS, S, M and L; M is fitted.",
                details="Dell lists four ear-tip sizes, XS, S, M and L. The guide says M is installed and three more pairs are in the box.",
            ),
            CatalogOption(
                id="pinch-controls",
                name="Pinch controls",
                summary="Answer, end, mute, mode, and a Teams button.",
                details=(
                    "From the control table in Dell's guide: on the right "
                    "earbud a single pinch plays or pauses, or answers a "
                    "call and toggles the microphone during one; a double "
                    "pinch ends or rejects a call. A single pinch on the "
                    "left launches Teams. A two-second pinch and hold on "
                    "either side moves between ANC on, off and "
                    "transparency. A double pinch on both is multi-device "
                    "toggling."
                ),
            ),
            CatalogOption(
                id="ip54",
                name="IP54",
                summary="Dust and water resistance, earbuds only.",
                details="Dell rates the earbuds IP54 and says the resistance is not permanent. The guide says the charging case is not water resistant.",
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management",
        blurb="Settings and firmware for one person or a fleet.",
        limits="Dell Display and Peripheral Manager runs on Windows",
        region_ids=["ddpm", "phone"],
        options=[
            CatalogOption(
                id="ddpm",
                name="Dell Display and Peripheral Manager",
                summary="Controls, equaliser, ANC and firmware on a PC.",
                details=(
                    "Dell says the application customises earbud controls "
                    "for calls and media, offers equaliser presets (Speech, "
                    "Bass Boost, Treble Boost), toggles adaptive ANC and "
                    "sidetone, and delivers firmware updates."
                ),
            ),
            CatalogOption(
                id="dell-audio",
                name="Dell Audio mobile app",
                summary="The same job from a phone.",
                details=(
                    "Dell's guide says firmware can be updated with either "
                    "Dell Display and Peripheral Manager or Dell Audio. The "
                    "app's guide lists equaliser presets, sidetone, "
                    "microphone noise cancellation and in-ear detection."
                ),
            ),
            CatalogOption(
                id="device-management-console",
                name="Dell Device Management Console",
                summary="Dell's cloud console for a peripheral fleet.",
                details=(
                    "Dell's product page points IT to the cloud-based Dell "
                    "Device Management Console to manage a Dell peripheral "
                    "fleet, and to command line features of Dell Display and "
                    "Peripheral Manager. The twin shows no fleet numbers."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="published",
        name="Published and not published",
        blurb=(
            "What Dell states about battery, and what the twin leaves out "
            "because no Dell page read for it gives a figure."
        ),
        limits="Nothing here feeds the trace; the day planner uses the battery figures",
        region_ids=["case"],
        options=[
            CatalogOption(
                id="battery",
                name="Battery: Dell's figures",
                summary="Up to 8 h playback and 5 h talk, earbuds alone.",
                details=(
                    "Dell gives up to 8 hours of playback and 5 hours of "
                    "talk for the earbuds alone, both with ANC on, and 1 hour "
                    "of playback from a 5 minute charge in the case. Dell's "
                    "datasheet, read from a reseller's copy, gives under 2 "
                    "hours to a full charge. With the case, Dell's "
                    "two documents differ: the User's Guide says up to 32 "
                    "hours of playback and 15 of talk, and the product page "
                    "says up to 33 and 16.5 with ANC on. The case charges by "
                    "USB-C or on a wireless charger. None of this is in the "
                    "trace. The planner on the day page uses the 8 and 5 "
                    "hours and the quick charge, and assumes linear drain."
                ),
            ),
            CatalogOption(
                id="not-published",
                name="Not published",
                summary="Codecs, microphone count, ANC depth.",
                details=L(
                    novice=(
                        "Some things people often ask about earbuds are not "
                        "on any Dell page read for this twin: which audio "
                        "codecs they use (a codec is the method used to "
                        "squeeze sound into a radio link), how many "
                        "microphones there are, how much noise the "
                        "cancelling removes, and "
                        "which device wins when two connected devices both "
                        "play. The twin gives no number for any of them. "
                        "The last one it models with a rule of its own and "
                        "labels it."
                    ),
                    standard=(
                        "Not found on any Dell page read for this twin: "
                        "audio codecs, microphone count, "
                        "ANC attenuation, battery life with ANC off, the "
                        "receiver's radio, behaviour on a ninth pairing, "
                        "and the arbitration order between two connected "
                        "hosts. The twin states none of them; the last is "
                        "modelled and labelled as the twin's."
                    ),
                    expert=(
                        "Unpublished: codecs, mic count, ANC "
                        "depth, receiver radio, ninth pairing, arbitration."
                    ),
                ),
            ),
        ],
    ),
]
