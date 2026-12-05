"""Configuration catalog for the SD25TB5 dock twin — backend data, not
frontend code. Categories map onto the plug-in map via ``region_ids`` so the
UI can light up where an option lives. A dock is a fixed product, so most
"options" here are not things you order: they are the outcomes of the
handshake (which power rung a laptop lands on, which link mode is in use) and
the features an administrator switches on. Copy is written for a technically
skilled reader new to docks; USB and Thunderbolt vocabulary (PD, SPR, EPR,
CC, tunnel, Bandwidth Boost, MAC address pass-through) is spelled out on
first use. Figures are Dell's, Intel's or the USB standard's where cited;
everything else is illustrative."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_DISPLAYS = ["dp-1", "dp-2", "hdmi", "usbc-dp"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="host-power",
        name="Power to the laptop",
        blurb=(
            "The dock offers; the laptop asks. Which rung of the USB Power "
            "Delivery (PD) ladder a laptop lands on depends on the laptop, "
            "not on the dock or the socket."
        ),
        limits="One contract at a time, negotiated at every plug-in; 5 A is the cable limit on every standard rung",
        region_ids=["pd-controller", "host-cable", "host"],
        options=[
            CatalogOption(
                id="dell-300w",
                name="Dell systems: up to 300 W",
                summary="Dell's step beyond the standard, for Dell laptops only.",
                details=L(
                    standard=(
                        "Dell quotes up to 300 W of power delivery to Dell "
                        "systems from this dock. A Dell channel briefing narrows "
                        "that to 2025-and-later Dell Pro Max Plus and Premium "
                        "laptops with Thunderbolt 5. How the dock identifies "
                        "such a laptop, and the voltage and current it then "
                        "supplies, are not published. It cannot be an ordinary "
                        "Extended Power Range offer, because 300 W at the "
                        "standard's top voltage of 48 V would be 6.25 A and the "
                        "standard limits a cable to 5 A. The twin shows the "
                        "contract as 300 W with volts and amps not published."
                    ),
                    novice=(
                        "Dell says this dock can send up to 300 watts of power to Dell "
                        "laptops. A Dell briefing for resellers narrows that down: it "
                        "applies to Dell Pro Max Plus and Premium laptops from 2025 or "
                        "later that have Thunderbolt 5. Dell has not published how the "
                        "dock recognises such a laptop, or what voltage and current it "
                        "then supplies. It cannot be done by the ordinary USB charging "
                        "rules. Those rules, in their strongest form (called Extended "
                        "Power Range), top out at 48 volts and allow a cable to carry at "
                        "most 5 amps. Power is volts times amps, so 300 watts at 48 volts "
                        "would need 6.25 amps, which is over that limit. The twin "
                        "therefore shows the agreement as 300 watts, with the volts and "
                        "amps marked as not published."
                    ),
                    expert=(
                        "Up to 300 W to Dell systems; a channel briefing limits it to "
                        "2025+ Pro Max Plus and Premium laptops with Thunderbolt 5. "
                        "Identification and V/A are unpublished. Not a standard EPR "
                        "offer: 300 W at 48 V is 6.25 A against the 5 A cable limit. "
                        "Shown as 300 W, volts and amps not published."
                    ),
                ),
            ),
            CatalogOption(
                id="epr-240w",
                name="Non-Dell systems: up to 240 W (EPR, 48 V)",
                summary="The USB standard's ceiling: 48 V at 5 A.",
                details=L(
                    standard=(
                        "Extended Power Range (EPR), added in USB PD 3.1, raises "
                        "the voltage above the old 20 V limit to fixed steps of "
                        "28, 36 and 48 V. At 5 A, 48 V is 240 W, and that is "
                        "Dell's figure for non-Dell systems on this dock. EPR "
                        "needs all three parties to support it (source, sink "
                        "and cable), is entered only after a first ordinary "
                        "contract, and is held open by keep-alive messages from "
                        "the laptop; if they stop, the dock falls back to the "
                        "standard range."
                    ),
                    novice=(
                        "USB Power Delivery, or USB PD, is the set of rules by which a "
                        "charger and a device agree on how much power to send over a "
                        "USB-C cable. For years its top voltage was 20 volts. Extended "
                        "Power Range (EPR), added in version 3.1 of the rules, allows "
                        "higher fixed steps of 28, 36 and 48 volts. A cable may carry 5 "
                        "amps, and 48 volts times 5 amps is 240 watts. That is the figure "
                        "Dell gives for laptops from other makers on this dock. EPR has "
                        "conditions. The dock, the laptop and the cable must all support "
                        "it. It is only entered after an ordinary, lower agreement has "
                        "been made first. And the laptop has to keep sending 'still here' "
                        "messages to hold it open. If those stop, the dock drops back to "
                        "the standard range."
                    ),
                    expert=(
                        "EPR (USB PD 3.1): fixed 28, 36 and 48 V above the old 20 V "
                        "limit; 48 V x 5 A = 240 W, Dell's figure for non-Dell systems. "
                        "Needs source, sink and cable support, follows an SPR contract, "
                        "and is held by sink keep-alives, else fallback to SPR."
                    ),
                ),
            ),
            CatalogOption(
                id="epr-lower",
                name="EPR at 36 V or 28 V: 180 W or 140 W",
                summary="A laptop whose input stops short of 48 V stops lower on the ladder.",
                details=L(
                    standard=(
                        "The laptop chooses the rung. One whose charging input "
                        "accepts at most 36 V gets 36 V x 5 A = 180 W; one that "
                        "accepts 28 V gets 140 W. Dell's channel briefing lists "
                        "the same three tiers. Many thin laptops that advertise "
                        "'USB-C 140 W charging' are 28 V devices and will draw "
                        "140 W from this dock however large its adapter is."
                    ),
                    novice=(
                        "The laptop, not the dock, chooses how high to go. Think of the "
                        "available voltages as rungs on a ladder. A laptop whose charging "
                        "circuit accepts at most 36 volts gets 36 volts at 5 amps, which "
                        "is 180 watts. One that accepts 28 volts gets 140 watts. Dell's "
                        "briefing for resellers lists the same three levels. Many thin "
                        "laptops sold with 'USB-C 140 W charging' are 28-volt devices. "
                        "They will draw 140 watts from this dock, no matter how large the "
                        "dock's own power adapter is."
                    ),
                    expert=(
                        "The sink picks the rung: 36 V x 5 A = 180 W, 28 V = 140 W, the "
                        "three tiers in Dell's channel briefing. A '140 W USB-C' laptop "
                        "is a 28 V device and draws 140 W here regardless of the adapter."
                    ),
                ),
            ),
            CatalogOption(
                id="spr-100w",
                name="Standard Power Range: up to 100 W",
                summary="20 V at 5 A — where every laptop without EPR stops.",
                details=L(
                    standard=(
                        "The Standard Power Range (SPR) is "
                        + term("Standard Power Range", "USB PD as it was before 2021: fixed voltages of 5, 9, 15 and 20 V, and up to 5 A with a suitable cable")
                        + ". Every contract starts "
                        "here, and a laptop without EPR ends here. One reviewer "
                        "measured an Apple M4 MacBook Air drawing 96 W from "
                        "this dock, and an older Dell XPS 15 negotiating 130 W, "
                        "limited by the laptops themselves."
                    ),
                    novice=(
                        "The Standard Power Range (SPR) is USB charging as it worked "
                        "before 2021. It offers fixed voltages of 5, 9, 15 and 20 volts, "
                        "and up to 5 amps if the cable is good enough. The most it can "
                        "deliver is 20 volts at 5 amps, which is 100 watts. Every "
                        "charging agreement starts in this range, and a laptop that does "
                        "not support the newer Extended Power Range stays in it. One "
                        "reviewer measured an Apple M4 MacBook Air drawing 96 watts from "
                        "this dock, and an older Dell XPS 15 agreeing on 130 watts. In "
                        "both cases the limit was the laptop, not the dock."
                    ),
                    expert=(
                        "Pre-2021 USB PD: 5, 9, 15 and 20 V, up to 5 A. Every contract "
                        "starts here; non-EPR laptops end here. A reviewer measured 96 W "
                        "to an M4 MacBook Air and 130 W negotiated by an older XPS 15, "
                        "both laptop-limited."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="adapter",
        name="AC adapter and power budget",
        blurb=(
            "One 330 W adapter feeds the laptop, every downstream port and "
            "the dock itself. The power ledger is written against it."
        ),
        limits="330 W in total (Dell); the published maxima add up to more than that",
        region_ids=["adapter", "power-stage"],
        options=[
            CatalogOption(
                id="adapter-330w",
                name="330 W AC adapter",
                summary="The only source of power on the map.",
                details=L(
                    standard=(
                        "Dell lists a 330 W adapter. Add up the other published "
                        "figures: 300 W to a Dell laptop, plus 70.5 W of "
                        "downstream port budgets (four USB-A at 4.5 W, a USB-C "
                        "data port at 15 W, the multi-function USB-C at 7.5 W "
                        "and two Thunderbolt 5 ports at 15 W), is 370.5 W "
                        "before the dock's own draw. So the nameplates cannot "
                        "all be met at once. How the dock arbitrates when they "
                        "collide is not published; in the twin's trace the "
                        "total peaks at 314.5 W."
                    ),
                    novice=(
                        "The dock gets all its power from one mains adapter, which Dell "
                        "lists at 330 watts. Now add up the other figures Dell publishes. "
                        "A Dell laptop may get 300 watts. The other ports have budgets "
                        "that add up to 70.5 watts: four USB-A ports at 4.5 watts each, a "
                        "USB-C data port at 15, the USB-C port that can drive a display "
                        "at 7.5, and two Thunderbolt 5 ports at 15 each. That makes 370.5 "
                        "watts, before counting what the dock itself uses. So not every "
                        "port can get its full advertised power at the same moment. Dell "
                        "has not published how the dock decides who gets less when the "
                        "demands collide. In the twin's trace, the total reaches 314.5 "
                        "watts at its highest."
                    ),
                    expert=(
                        "330 W (Dell). Published budgets: 300 W to a Dell laptop plus "
                        "70.5 W downstream (4 x 4.5 W USB-A, 15 W USB-C data, 7.5 W MFDP, "
                        "2 x 15 W TB5) is 370.5 W before the dock's own draw. Arbitration "
                        "is unpublished; the trace peaks at 314.5 W."
                    ),
                ),
            ),
            CatalogOption(
                id="pass-through-not-heat",
                name="Delivered power is not heat",
                summary="Most of what the adapter supplies leaves the dock again.",
                details=L(
                    standard=(
                        "Of the 314.5 W the adapter supplies at the trace's "
                        "peak, 296.5 W goes back out through cables to the "
                        "laptop and the ports. Only the dock's own share, 18 W "
                        "in the twin (illustrative), is dissipated in the dock. "
                        "The same lesson appears in this repo's PhysicsDisplay "
                        "app, where a monitor's '220 W maximum' is mostly power "
                        "its USB-C hub hands to a laptop."
                    ),
                    novice=(
                        "Most of the power that goes into the dock comes straight back "
                        "out again. At the busiest moment in the trace the adapter "
                        "supplies 314.5 watts. Of that, 296.5 watts leaves through cables "
                        "to the laptop and to the things plugged into the ports. Only the "
                        "dock's own share, 18 watts in the twin (an illustrative figure), "
                        "turns into heat inside the dock. The same lesson appears in this "
                        "repo's PhysicsDisplay app. There, a monitor labelled '220 W "
                        "maximum' is mostly passing power on to a laptop through its "
                        "USB-C socket."
                    ),
                    expert=(
                        "At the trace's peak 314.5 W in, 296.5 W out through cables; only "
                        "the dock's own 18 W (illustrative) is dissipated. Compare "
                        "PhysicsDisplay's '220 W maximum' monitor."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="host-link",
        name="The link to the laptop",
        blurb=(
            "One Thunderbolt 5 link, trained at every plug-in. Everything "
            "that is not power is tunnelled through it."
        ),
        limits="Four lanes of 40 Gb/s: 160 Gb/s in total, split 80/80 or 120/40 (Intel)",
        region_ids=["tb-router", "host-cable"],
        options=[
            CatalogOption(
                id="tb5-symmetric",
                name="Thunderbolt 5, 80 Gb/s each way",
                summary="The default mode: two lanes in each direction.",
                details=L(
                    standard=(
                        "Thunderbolt 5 is "
                        + term("Thunderbolt 5", "Intel's implementation of USB4 version 2")
                        + ". Its link has four lanes of 40 Gb/s; by "
                        "default two run each way, for 80 Gb/s in each "
                        "direction, twice Thunderbolt 4's 40 Gb/s. PCIe "
                        "tunnelling is specified up to 64 Gb/s. A laptop with "
                        "an older Thunderbolt 4 or USB4 port still works with "
                        "the dock at its own lower link speed, with fewer or "
                        "lower-resolution displays as a result."
                    ),
                    novice=(
                        "Thunderbolt is a fast connection that carries screens, data and "
                        "power over one USB-C cable. Thunderbolt 5 is Intel's version of "
                        "the standard called USB4 version 2. Its cable has four lanes, "
                        "each carrying 40 gigabits a second. Normally two lanes run in "
                        "each direction, giving 80 gigabits a second each way, twice what "
                        "Thunderbolt 4 managed. Fast devices such as drives are reached "
                        "through it using PCIe, the link computers use internally, at up "
                        "to 64 gigabits a second. A laptop with an older Thunderbolt 4 or "
                        "USB4 port still works with the dock. It connects at its own "
                        "lower speed, and so drives fewer screens or screens with less "
                        "detail."
                    ),
                    expert=(
                        "Intel's USB4 v2 implementation: four 40 Gb/s lanes, two each way "
                        "by default for 80 Gb/s symmetric, twice Thunderbolt 4. PCIe "
                        "tunnelling to 64 Gb/s. Thunderbolt 4 and USB4 hosts link at "
                        "their own speed, with fewer or lower-resolution displays."
                    ),
                ),
            ),
            CatalogOption(
                id="bandwidth-boost",
                name="Bandwidth Boost, 120 Gb/s down and 40 Gb/s up",
                summary="One lane is turned around when the displays need it.",
                details=L(
                    standard=(
                        "When display traffic would exceed 80 Gb/s, the link "
                        "switches to an asymmetric arrangement: "
                        + term("Bandwidth Boost", "three lanes towards the dock (120 Gb/s) and one back (40 Gb/s)")
                        + ". "
                        "Intel calls this Bandwidth Boost. Total capacity is "
                        "unchanged at 160 Gb/s. In the twin, a third "
                        "uncompressed 4K 120 Hz stream is what triggers it."
                    ),
                    novice=(
                        "The cable has four lanes, normally two in each direction. "
                        "Screens need a great deal of data flowing one way, from the "
                        "laptop to the dock, and little coming back. So when the screens "
                        "would need more than 80 gigabits a second, the link turns one "
                        "lane around. Three lanes then carry data towards the dock, 120 "
                        "gigabits a second, and one carries data back, 40 gigabits a "
                        "second. Intel calls this Bandwidth Boost. The total stays the "
                        "same at 160 gigabits a second. In the twin, plugging in a third "
                        "full-quality 4K screen running at 120 pictures a second is what "
                        "sets it off."
                    ),
                    expert=(
                        "Above 80 Gb/s of display traffic the link goes asymmetric: three "
                        "lanes down (120 Gb/s), one up (40 Gb/s), 160 Gb/s total "
                        "unchanged. In the twin a third uncompressed 4K 120 Hz stream "
                        "triggers it."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="display-outputs",
        name="Display outputs",
        blurb=(
            "Four connectors, up to four displays. On a dock, pixels are "
            "most of the bandwidth."
        ),
        limits="Up to 4 displays (Dell); the modes available depend on the laptop's port and graphics",
        region_ids=_DISPLAYS,
        options=[
            CatalogOption(
                id="dp21",
                name="2 x DisplayPort 2.1",
                summary="The main monitor outputs.",
                details=L(
                    standard=(
                        "Two full-size DisplayPort 2.1 connectors. Dell lists "
                        "configurations including three or four displays at 4K "
                        "120 Hz, two at 6K 60 Hz and one at 8K 60 Hz across "
                        "the dock's outputs. An uncompressed 4K 120 Hz 10-bit "
                        "stream is roughly 32 Gb/s (the twin's round figure), "
                        "so two fill most of an 80 Gb/s link."
                    ),
                    novice=(
                        "DisplayPort is a standard socket for connecting monitors, and "
                        "the dock has two full-size ones of version 2.1. Dell lists "
                        "several arrangements the dock's screen outputs can drive between "
                        "them: three or four screens at 4K resolution refreshing 120 "
                        "times a second, two at 6K refreshing 60 times a second, or one "
                        "at 8K refreshing 60 times a second. A 4K picture at 120 "
                        "refreshes a second, sent with no compression and 10 bits for "
                        "each colour, needs roughly 32 gigabits a second; that is the "
                        "twin's round figure. So two such screens use most of an "
                        "80-gigabit link."
                    ),
                    expert=(
                        "Two full-size DP 2.1 outputs. Dell lists three or four displays "
                        "at 4K 120 Hz, two at 6K 60 Hz, one at 8K 60 Hz across the dock. "
                        "Uncompressed 4K 120 Hz 10-bit is about 32 Gb/s (the twin's round "
                        "figure), so two nearly fill 80 Gb/s."
                    ),
                ),
            ),
            CatalogOption(
                id="hdmi21",
                name="1 x HDMI 2.1",
                summary="For monitors and televisions without DisplayPort.",
                details=(
                    "One HDMI 2.1 output, driven from the same DisplayPort "
                    "tunnel as the others and converted in the dock. In "
                    "the trace the third display is connected here."
                ),
            ),
            CatalogOption(
                id="usbc-mfdp",
                name="1 x USB-C with DisplayPort 2.1",
                summary="A USB-C port that can also drive a display; 7.5 W.",
                details=L(
                    standard=(
                        "Dell calls this a multi-function DisplayPort port: a "
                        "USB-C connector carrying DisplayPort 2.1 in alternate "
                        "mode, for a USB-C monitor, and supplying 7.5 W. A "
                        "fourth 4K 120 Hz display would need Display Stream "
                        "Compression to fit beside three others; the twin "
                        "stops at three."
                    ),
                    novice=(
                        "This is a USB-C socket that can also run a monitor. Dell calls "
                        "it a multi-function DisplayPort port. It sends a DisplayPort 2.1 "
                        "screen signal through the USB-C plug, a trick known as alternate "
                        "mode, so a monitor with a USB-C socket can connect directly. It "
                        "also supplies 7.5 watts of power. A fourth 4K screen at 120 "
                        "refreshes a second would only fit alongside three others if the "
                        "picture data were squeezed using Display Stream Compression. The "
                        "twin stops at three screens."
                    ),
                    expert=(
                        "Dell's multi-function DisplayPort port: USB-C with DP 2.1 "
                        "alternate mode, 7.5 W. A fourth 4K 120 Hz display beside three "
                        "others would need DSC; the twin stops at three."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="usb-ports",
        name="USB ports",
        blurb="Five ordinary USB ports behind one hub, reached through the USB 3 tunnel.",
        limits="10 Gb/s per port; 4.5 W per USB-A port, 15 W on the USB-C data port (Dell)",
        region_ids=["usb-hub"],
        options=[
            CatalogOption(
                id="usb-a",
                name="4 x USB-A 3.2 Gen 2",
                summary="10 Gb/s, 4.5 W each: keyboards, webcams, receivers.",
                details=(
                    "Four USB-A ports (a reviewer counts three at the rear "
                    "and one at the front). Dell states that the dock's "
                    "ports supply power with or without a PC connected, so "
                    "a phone charges from an empty desk."
                ),
            ),
            CatalogOption(
                id="usb-c-data",
                name="1 x USB-C 3.2 Gen 2",
                summary="10 Gb/s data, 15 W.",
                details=L(
                    standard=(
                        "A front USB-C data port at 10 Gb/s supplying up to "
                        "15 W, which is 5 V at 3 A: the most a USB-C port may "
                        "supply without any Power Delivery negotiation at all."
                    ),
                    novice=(
                        "A USB-C socket on the front for data, at 10 gigabits a second. "
                        "It supplies up to 15 watts of power, which is 5 volts at 3 amps. "
                        "That is the most any USB-C socket is allowed to supply without "
                        "going through the Power Delivery process, in which the two ends "
                        "agree on a higher power level."
                    ),
                    expert=(
                        "Front USB-C, 10 Gb/s, 15 W: 5 V at 3 A, the maximum without any "
                        "PD negotiation."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="tb-downstream",
        name="Downstream Thunderbolt 5",
        blurb="Two more Thunderbolt 5 ports, for drives, displays or another dock.",
        limits="2 ports, 15 W each (Dell); their traffic shares the one host link",
        region_ids=["tb-down"],
        options=[
            CatalogOption(
                id="tb5-down",
                name="2 x Thunderbolt 5 downstream",
                summary="Fast storage and daisy-chained devices, tunnelled over PCIe.",
                details=L(
                    standard=(
                        "A drive here is reached through the PCIe tunnel. One "
                        "reviewer measured about 2,528 MB/s reading and "
                        "1,351 MB/s writing an NVMe drive through this dock, "
                        "the write figure about a fifth lower than a direct "
                        "connection. The twin's backup step uses a write rate "
                        "of 10.8 Gb/s, the same 1,351 MB/s."
                    ),
                    novice=(
                        "These two sockets pass the Thunderbolt connection onward, for "
                        "fast drives and for chaining further devices. A drive plugged in "
                        "here is reached using PCIe, the link computers use internally, "
                        "carried inside the Thunderbolt cable. One reviewer measured an "
                        "NVMe solid-state drive through this dock at about 2,528 "
                        "megabytes a second when reading and 1,351 when writing. The "
                        "writing speed was about a fifth lower than with the drive "
                        "plugged straight into the computer. The backup step in the twin "
                        "uses a writing rate of 10.8 gigabits a second, which is the same "
                        "1,351 megabytes a second."
                    ),
                    expert=(
                        "Storage here rides the PCIe tunnel. A reviewer measured about "
                        "2,528 MB/s read and 1,351 MB/s write to NVMe through the dock, "
                        "the write about a fifth below direct. The twin's backup step "
                        "uses 10.8 Gb/s, the same 1,351 MB/s."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="network",
        name="Wired network",
        blurb="2.5 Gb Ethernet, and the features that make a shared desk behave like the laptop's own port.",
        limits="One RJ-45 port, 2.5 GbE (Dell)",
        region_ids=["ethernet"],
        options=[
            CatalogOption(
                id="gbe-25",
                name="2.5 Gb Ethernet",
                summary="Wired network through the dock.",
                details=(
                    "A 2.5GBASE-T port. Beside the displays its traffic is "
                    "small: 2.5 Gb/s against a 96 Gb/s display load in the "
                    "trace. Dell does not publish which tunnel the "
                    "controller sits behind."
                ),
            ),
            CatalogOption(
                id="mac-pass-through",
                name="MAC address pass-through",
                summary="The network sees the laptop's address, not the dock's.",
                details=L(
                    standard=(
                        "Every network controller has a hardware (MAC) address. "
                        "With pass-through, a system-unique address held in the "
                        "laptop's firmware overrides the dock's own once the "
                        "dock is connected and the network driver has loaded "
                        "(Dell KB 000143263), so network access control and "
                        "address reservations follow the laptop. It depends on "
                        "the laptop supporting it."
                    ),
                    novice=(
                        "Every network port has a hardware address, called a MAC address, "
                        "that identifies it on the network. The dock's network port has "
                        "its own. With pass-through, an address that belongs to the "
                        "laptop and is stored in the laptop's built-in software replaces "
                        "the dock's address. This happens once the dock is connected and "
                        "the network driver has loaded (Dell KB 000143263). The office "
                        "network then sees the laptop, whichever desk it is at. Rules "
                        "about which machines may connect, and addresses set aside for "
                        "particular machines, follow the laptop. It only works if the "
                        "laptop supports it."
                    ),
                    expert=(
                        "A system-unique MAC held in the laptop's firmware overrides the "
                        "dock's once docked and the driver has loaded (Dell KB "
                        "000143263), so NAC and address reservations follow the laptop. "
                        "Laptop support required."
                    ),
                ),
            ),
            CatalogOption(
                id="wol-pxe",
                name="Wake-on-LAN and PXE boot",
                summary="Wake or network-boot a docked laptop.",
                details=L(
                    standard=(
                        "Dell lists both for this dock: Wake-on-LAN "
                        + term("Wake-on-LAN", "lets a management system wake a docked laptop over the wired network")
                        + ", and PXE (Preboot Execution Environment) lets "
                        "it boot an installer from the network before any "
                        "operating system is present."
                    ),
                    novice=(
                        "Dell lists two network features for this dock. Wake-on-LAN lets "
                        "the IT department's management system wake up a docked laptop by "
                        "sending it a signal over the wired network. PXE, the Preboot "
                        "Execution Environment, lets the laptop start up from the network "
                        "and load an installer from there, before it has any operating "
                        "system of its own."
                    ),
                    expert=(
                        "Both listed by Dell: Wake-on-LAN for waking a docked laptop over "
                        "the wire, PXE for network boot before any OS is present."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Fleet management",
        blurb=(
            "The 'smart' in the name: the dock has its own controller and "
            "Wi-Fi radio, and can be managed without a laptop attached "
            "(Dell's description)."
        ),
        limits="Needs a Dell account tied to an organisation; features vary by laptop (some need Intel vPro)",
        region_ids=["mgmt"],
        options=[
            CatalogOption(
                id="device-management-console",
                name="Dell Device Management Console",
                summary="A cloud console for docks, peripherals and monitors.",
                details=L(
                    standard=(
                        "Dell describes the console as letting IT administrators "
                        "centrally manage and configure Dell Pro Smart Docks, "
                        "peripherals and monitors, with a fleet summary view. "
                        "Access needs a Dell account tied to an organisation "
                        "email address or a Microsoft Entra account. Dell states "
                        "that Pro Smart Docks can be configured, deployed and "
                        "updated over Wi-Fi without the user connecting a PC."
                    ),
                    novice=(
                        "This is a website that IT staff use to look after the docks. "
                        "Dell describes it as letting administrators manage and set up "
                        "Dell Pro Smart Docks, accessories and monitors from one place, "
                        "with a summary view of all of them. To get in, you need a Dell "
                        "account tied to a work email address, or a Microsoft Entra "
                        "account. Dell states that Pro Smart Docks can be set up, rolled "
                        "out and updated over Wi-Fi without anyone connecting a computer "
                        "to them."
                    ),
                    expert=(
                        "Dell's cloud console for Pro Smart Docks, peripherals and "
                        "monitors, with a fleet summary. Access via a Dell account on an "
                        "organisation email or Microsoft Entra. Docks are configured, "
                        "deployed and updated over Wi-Fi with no PC attached (Dell)."
                    ),
                ),
            ),
            CatalogOption(
                id="firmware-policy",
                name="Over-the-air firmware policy",
                summary="Latest, a minimum version, or a pinned version, on check-in or a schedule.",
                details=L(
                    standard=(
                        "In the console's deployment tab an administrator "
                        "creates a firmware policy: always update to the "
                        "latest, hold a minimum version, or install a specific "
                        "one, applied when a dock checks in or at a scheduled "
                        "time (Dell's support video). The older path still "
                        "exists: Dell Command | Update on a connected Dell "
                        "laptop, or a firmware utility run as administrator."
                    ),
                    novice=(
                        "Firmware is the software built into the dock. In the console, an "
                        "administrator sets a rule for it. There are three kinds: always "
                        "move to the newest version, stay at or above a chosen version, "
                        "or install one particular version. The rule is applied either "
                        "when a dock next contacts the console or at a set time, "
                        "according to Dell's support video. The older ways still exist. A "
                        "connected Dell laptop can update the dock with the Dell Command "
                        "| Update program, or someone with administrator rights can run "
                        "an update tool by hand."
                    ),
                    expert=(
                        "Per Dell's support video: latest, minimum or pinned version, "
                        "applied at check-in or on a schedule. The older path remains: "
                        "Dell Command | Update on a connected Dell laptop, or the "
                        "firmware utility as administrator."
                    ),
                ),
            ),
            CatalogOption(
                id="port-disablement",
                name="Port disablement",
                summary="Switch off ports by policy.",
                details=(
                    "Dell lists port disablement among the dock's "
                    "manageability features: an administrator can turn "
                    "ports off, for instance USB storage in a regulated "
                    "office. Which ports can be disabled individually is "
                    "set out in Dell's Administrator's Guide."
                ),
            ),
            CatalogOption(
                id="power-button-sync",
                name="Dock Power Button Sync",
                summary="The dock's button acts as the laptop's power button.",
                details=(
                    "With a supported Dell laptop, pressing the dock's "
                    "power button wakes or powers the laptop, lid closed. "
                    "A reviewer noted that it does not work with Mac "
                    "laptops, another feature decided by what is on the "
                    "other end of the cable."
                ),
            ),
            CatalogOption(
                id="amt-over-thunderbolt",
                name="Intel AMT over Thunderbolt",
                summary="Out-of-band management of select Intel vPro PCs through the dock.",
                details=L(
                    standard=(
                        "On select Intel vPro laptops, Intel Active Management "
                        "Technology (AMT) can be reached through the dock's "
                        "wired network port, so a machine can be managed below "
                        "the operating system while docked (listed by Dell)."
                    ),
                    novice=(
                        "Some business laptops with Intel's vPro features include Intel "
                        "Active Management Technology, or AMT. It lets IT staff reach and "
                        "repair a machine even when its operating system is not running. "
                        "On select laptops of that kind, AMT can be reached through the "
                        "dock's wired network port, so the machine can still be managed "
                        "that way while it is docked. Dell lists this feature."
                    ),
                    expert=(
                        "On select vPro laptops AMT is reachable through the dock's wired "
                        "port, giving below-the-OS management while docked (listed by "
                        "Dell)."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="security-mounting",
        name="Security and mounting",
        blurb="What keeps the dock, and the laptop behind it, where they belong.",
        limits="Physical lock slots; DMA protection depends on the laptop's operating system and firmware",
        region_ids=["tb-router"],
        options=[
            CatalogOption(
                id="kernel-dma",
                name="Kernel DMA Protection",
                summary="A PCIe tunnel is a path into memory; the operating system fences it.",
                details=L(
                    standard=(
                        "PCIe devices can read and write a computer's memory "
                        "directly (direct memory access, DMA), and Thunderbolt "
                        "tunnels PCIe to whatever is plugged in. Kernel DMA "
                        "Protection, which Dell lists as supported, has the "
                        "operating system confine each such device to its own "
                        "memory region."
                    ),
                    novice=(
                        "PCIe is the fast link that parts inside a computer use, and a "
                        "device on it can read and write the computer's memory directly. "
                        "That is called direct memory access, or DMA. Thunderbolt extends "
                        "PCIe out through the cable to whatever is plugged in, so a "
                        "plugged-in device is a possible way into the computer's memory. "
                        "Kernel DMA Protection, which Dell lists as supported, is the "
                        "defence. The operating system keeps each such device inside its "
                        "own fenced-off part of memory."
                    ),
                    expert=(
                        "Thunderbolt tunnels PCIe, and PCIe devices have DMA. Kernel DMA "
                        "Protection (listed as supported) has the OS confine each device "
                        "to its own memory region."
                    ),
                ),
            ),
            CatalogOption(
                id="lock-slots",
                name="Kensington and Noble Wedge lock slots",
                summary="Two physical lock slots.",
                details=(
                    "Dell lists both slot types. A reviewer also notes "
                    "100 x 100 mm VESA mounting holes and a groove "
                    "underneath for routing the host cable to either side."
                ),
            ),
        ],
    ),
]
