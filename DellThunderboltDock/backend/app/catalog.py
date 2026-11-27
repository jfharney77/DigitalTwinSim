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
                details=(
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
            ),
            CatalogOption(
                id="epr-240w",
                name="Non-Dell systems: up to 240 W (EPR, 48 V)",
                summary="The USB standard's ceiling: 48 V at 5 A.",
                details=(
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
            ),
            CatalogOption(
                id="epr-lower",
                name="EPR at 36 V or 28 V: 180 W or 140 W",
                summary="A laptop whose input stops short of 48 V stops lower on the ladder.",
                details=(
                    "The laptop chooses the rung. One whose charging input "
                    "accepts at most 36 V gets 36 V x 5 A = 180 W; one that "
                    "accepts 28 V gets 140 W. Dell's channel briefing lists "
                    "the same three tiers. Many thin laptops that advertise "
                    "'USB-C 140 W charging' are 28 V devices and will draw "
                    "140 W from this dock however large its adapter is."
                ),
            ),
            CatalogOption(
                id="spr-100w",
                name="Standard Power Range: up to 100 W",
                summary="20 V at 5 A — where every laptop without EPR stops.",
                details=(
                    "The Standard Power Range (SPR) is USB PD as it was "
                    "before 2021: fixed voltages of 5, 9, 15 and 20 V, and "
                    "up to 5 A with a suitable cable. Every contract starts "
                    "here, and a laptop without EPR ends here. One reviewer "
                    "measured an Apple M4 MacBook Air drawing 96 W from "
                    "this dock, and an older Dell XPS 15 negotiating 130 W, "
                    "limited by the laptops themselves."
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
                details=(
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
            ),
            CatalogOption(
                id="pass-through-not-heat",
                name="Delivered power is not heat",
                summary="Most of what the adapter supplies leaves the dock again.",
                details=(
                    "Of the 314.5 W the adapter supplies at the trace's "
                    "peak, 296.5 W goes back out through cables to the "
                    "laptop and the ports. Only the dock's own share, 18 W "
                    "in the twin (illustrative), is dissipated in the dock. "
                    "The same lesson appears in this repo's PhysicsDisplay "
                    "app, where a monitor's '220 W maximum' is mostly power "
                    "its USB-C hub hands to a laptop."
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
                details=(
                    "Thunderbolt 5 is Intel's implementation of USB4 "
                    "version 2. Its link has four lanes of 40 Gb/s; by "
                    "default two run each way, for 80 Gb/s in each "
                    "direction, twice Thunderbolt 4's 40 Gb/s. PCIe "
                    "tunnelling is specified up to 64 Gb/s. A laptop with "
                    "an older Thunderbolt 4 or USB4 port still works with "
                    "the dock at its own lower link speed, with fewer or "
                    "lower-resolution displays as a result."
                ),
            ),
            CatalogOption(
                id="bandwidth-boost",
                name="Bandwidth Boost, 120 Gb/s down and 40 Gb/s up",
                summary="One lane is turned around when the displays need it.",
                details=(
                    "When display traffic would exceed 80 Gb/s, the link "
                    "switches to an asymmetric arrangement: three lanes "
                    "towards the dock (120 Gb/s) and one back (40 Gb/s). "
                    "Intel calls this Bandwidth Boost. Total capacity is "
                    "unchanged at 160 Gb/s. In the twin, a third "
                    "uncompressed 4K 120 Hz stream is what triggers it."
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
                details=(
                    "Two full-size DisplayPort 2.1 connectors. Dell lists "
                    "configurations including three or four displays at 4K "
                    "120 Hz, two at 6K 60 Hz and one at 8K 60 Hz across "
                    "the dock's outputs. An uncompressed 4K 120 Hz 10-bit "
                    "stream is roughly 32 Gb/s (the twin's round figure), "
                    "so two fill most of an 80 Gb/s link."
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
                details=(
                    "Dell calls this a multi-function DisplayPort port: a "
                    "USB-C connector carrying DisplayPort 2.1 in alternate "
                    "mode, for a USB-C monitor, and supplying 7.5 W. A "
                    "fourth 4K 120 Hz display would need Display Stream "
                    "Compression to fit beside three others; the twin "
                    "stops at three."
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
                details=(
                    "A front USB-C data port at 10 Gb/s supplying up to "
                    "15 W, which is 5 V at 3 A: the most a USB-C port may "
                    "supply without any Power Delivery negotiation at all."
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
                details=(
                    "A drive here is reached through the PCIe tunnel. One "
                    "reviewer measured about 2,528 MB/s reading and "
                    "1,351 MB/s writing an NVMe drive through this dock, "
                    "the write figure about a fifth lower than a direct "
                    "connection. The twin's backup step uses a write rate "
                    "of 10.8 Gb/s, the same 1,351 MB/s."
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
                details=(
                    "Every network controller has a hardware (MAC) address. "
                    "With pass-through, a system-unique address held in the "
                    "laptop's firmware overrides the dock's own once the "
                    "dock is connected and the network driver has loaded "
                    "(Dell KB 000143263), so network access control and "
                    "address reservations follow the laptop. It depends on "
                    "the laptop supporting it."
                ),
            ),
            CatalogOption(
                id="wol-pxe",
                name="Wake-on-LAN and PXE boot",
                summary="Wake or network-boot a docked laptop.",
                details=(
                    "Dell lists both for this dock: Wake-on-LAN lets a "
                    "management system wake a docked laptop over the wired "
                    "network, and PXE (Preboot Execution Environment) lets "
                    "it boot an installer from the network before any "
                    "operating system is present."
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
                details=(
                    "Dell describes the console as letting IT administrators "
                    "centrally manage and configure Dell Pro Smart Docks, "
                    "peripherals and monitors, with a fleet summary view. "
                    "Access needs a Dell account tied to an organisation "
                    "email address or a Microsoft Entra account. Dell states "
                    "that Pro Smart Docks can be configured, deployed and "
                    "updated over Wi-Fi without the user connecting a PC."
                ),
            ),
            CatalogOption(
                id="firmware-policy",
                name="Over-the-air firmware policy",
                summary="Latest, a minimum version, or a pinned version, on check-in or a schedule.",
                details=(
                    "In the console's deployment tab an administrator "
                    "creates a firmware policy: always update to the "
                    "latest, hold a minimum version, or install a specific "
                    "one, applied when a dock checks in or at a scheduled "
                    "time (Dell's support video). The older path still "
                    "exists: Dell Command | Update on a connected Dell "
                    "laptop, or a firmware utility run as administrator."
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
                details=(
                    "On select Intel vPro laptops, Intel Active Management "
                    "Technology (AMT) can be reached through the dock's "
                    "wired network port, so a machine can be managed below "
                    "the operating system while docked (listed by Dell)."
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
                details=(
                    "PCIe devices can read and write a computer's memory "
                    "directly (direct memory access, DMA), and Thunderbolt "
                    "tunnels PCIe to whatever is plugged in. Kernel DMA "
                    "Protection, which Dell lists as supported, has the "
                    "operating system confine each such device to its own "
                    "memory region."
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
