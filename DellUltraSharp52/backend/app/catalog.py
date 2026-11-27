"""Configuration catalog for the U5226KW monitor twin — backend data, not
frontend code. Categories map onto the desk map via ``region_ids`` so the UI
can light up where an option lives. A monitor is a fixed product, so most
"options" here are not things you order: they are the ways a computer can be
connected, the ways the panel can be cut, and the features switched on in the
monitor's menu. Copy is written for a technically skilled reader new to the
product; vocabulary (PBP, PIP, iMST, KVM, upstream, Alt Mode, DSC) is spelled
out on first use. Figures are Dell's or a standard's where cited; everything
else is illustrative."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

_PANEL = ["panel-q1", "panel-q2", "panel-q3", "panel-q4"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="panel",
        name="The panel",
        blurb=(
            "One sheet of glass: 51.5 inches, 6144 x 2560 pixels, curved. "
            "Every region any computer is given is cut from it."
        ),
        limits="15,728,640 pixels in total, however they are shared (Dell's resolution)",
        region_ids=[*_PANEL, "backlight"],
        options=[
            CatalogOption(
                id="ips-black-6k",
                name="51.5-inch IPS Black, 6144 x 2560 at 120 Hz",
                summary="The only panel offered; the stand is the one thing you choose.",
                details=(
                    "Dell's figures: 21:9, 4200R curve, 129 pixels per "
                    "inch, 400 nits, 2000:1 contrast, 99% DCI-P3, 8-bit "
                    "plus FRC colour, 120 Hz with variable refresh rate, an "
                    "ambient light sensor. IPS Black is LG Display's name "
                    "for an IPS panel with roughly twice the contrast of "
                    "ordinary IPS. It is an LCD: the pixels shutter a "
                    "backlight and do not emit light. Dell bills the "
                    "monitor as the world's first 52-inch 6K display and "
                    "says it emits up to 60% less blue light than "
                    "competing monitors; both are Dell's claims. Reported "
                    "launch prices were US$2,899.99 with the stand and "
                    "$2,799.99 without, available from January 6, 2026."
                ),
            ),
            CatalogOption(
                id="single-backlight",
                name="One backlight, no local dimming listed",
                summary="Display power does not depend on how the panel is shared.",
                details=(
                    "Dell lists no local dimming zones. The twin therefore "
                    "treats the backlight as a single light, so the "
                    "display's draw (Dell's operating figure, 63.6 W) is "
                    "the same with one computer on the panel or four, and "
                    "a region with nothing to show is still lit from "
                    "behind. Compare DellAlienwareOLED39, where every "
                    "pixel is its own light."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="single-cable",
        name="The one-cable connection",
        blurb=(
            "The Thunderbolt 4 upstream port carries power, video and USB "
            "together. It is what makes the monitor a dock, and there is "
            "one of it."
        ),
        limits="One port; up to 140 W; DisplayPort 1.4 Alt Mode; 40 Gb/s (Dell)",
        region_ids=["tb-in", "cable-a", "pc-a"],
        options=[
            CatalogOption(
                id="tb4-upstream",
                name="Thunderbolt 4 upstream, up to 140 W",
                summary="Charging, the picture, the hub and Ethernet on one cable.",
                details=(
                    "Dell lists the port as Thunderbolt 4, 40 Gb/s, with "
                    "DisplayPort 1.4 Alt Mode and power delivery up to "
                    "140 W in Extended Power Range (EPR). 140 W is 28 V at "
                    "5 A, the first EPR rung of USB Power Delivery 3.1; it "
                    "needs a laptop and a cable that support EPR, and a "
                    "laptop without it will settle at 100 W or less. The "
                    "negotiation itself is the subject of the "
                    "DellThunderboltDock twin. A laptop that wants more "
                    "than 140 W under load, such as a mobile workstation, "
                    "will charge slowly or draw on its battery here; that "
                    "dock goes to 300 W for Dell systems and this monitor "
                    "does not."
                ),
            ),
            CatalogOption(
                id="full-panel-on-dp14",
                name="The full panel through a DisplayPort 1.4 link",
                summary="About 56.6 Gb/s of pixels into a 25.92 Gb/s link.",
                details=(
                    "6144 x 2560 at 120 Hz and 30 bits per pixel is about "
                    "56.6 Gb/s before blanking. DisplayPort 1.4's fastest "
                    "rate (HBR3: four lanes of 8.1 Gb/s, 8b/10b coded) "
                    "carries 25.92 Gb/s. So the full panel needs Display "
                    "Stream Compression (DSC), a visually lossless codec "
                    "that is part of DisplayPort 1.4, at a ratio of at "
                    "least 2.18 to 1, or a lower refresh rate or colour "
                    "depth. A computer without DSC support will be offered "
                    "less than the panel's best mode. Dell's per-input "
                    "mode table was not in the pages opened for this twin; "
                    "the ratio is arithmetic, not a Dell figure."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="video-inputs",
        name="Video inputs for the other computers",
        blurb=(
            "Two DisplayPort and two HDMI inputs. They carry pixels only, "
            "so a computer here needs a second cable to be reached by the "
            "keyboard."
        ),
        limits="2 x DisplayPort 1.4, 2 x HDMI 2.1 (Dell); five video inputs in all with the Thunderbolt port",
        region_ids=["dp-1", "dp-2", "hdmi-1", "video-b", "video-c", "video-d"],
        options=[
            CatalogOption(
                id="dp14-input",
                name="DisplayPort 1.4 input",
                summary="25.92 Gb/s of video; a quarter of the panel fits uncompressed.",
                details=(
                    "The usual input for a desktop's graphics card. A "
                    "quarter of the panel (3072 x 1280 at 120 Hz) is about "
                    "14.2 Gb/s and fits as it is. Half the panel (3072 x "
                    "2560) is about 28.3 Gb/s and needs slight compression "
                    "or 8-bit colour. The whole panel needs DSC."
                ),
            ),
            CatalogOption(
                id="hdmi21-input",
                name="HDMI 2.1 input",
                summary="Dell lists up to 6144 x 2560 at 120 Hz with VRR.",
                details=(
                    "HDMI 2.1's fastest link is 48 Gb/s on the wire, about "
                    "42.7 Gb/s of video after 16b/18b coding. Dell lists "
                    "the full resolution at 120 Hz on these inputs but "
                    "the pages opened do not say which link rate the ports "
                    "train to, so the twin uses the standard's maximum and "
                    "says so. The monitor has two HDMI inputs; the map "
                    "draws one, because four computers use four inputs."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="usb-upstream",
        name="USB upstream ports",
        blurb=(
            "The second cable. Each computer that is not on Thunderbolt "
            "needs one of these for the KVM switch to reach it."
        ),
        limits="3 x USB-C upstream at 10 Gb/s, data (Dell); with Thunderbolt, four upstream paths",
        region_ids=["usbc-up-1", "usbc-up-2", "usbc-up-3", "usb-b", "usb-c", "usb-d"],
        options=[
            CatalogOption(
                id="usbc-upstream",
                name="USB-C upstream, 10 Gb/s",
                summary="A data path to one computer. No video, no charging.",
                details=(
                    "Dell lists three USB-C upstream ports at 10 Gb/s, and "
                    "lists DisplayPort Alt Mode and power delivery only on "
                    "the Thunderbolt port. Each upstream port is paired "
                    "with a video input in the monitor's menu so that the "
                    "KVM switch knows which computer a region belongs to. "
                    "Four upstream paths is the twin's reading of where "
                    "Dell's figure of up to four PCs comes from: there "
                    "are five video inputs, and the fifth computer would "
                    "have a picture but no keyboard."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="partitioning",
        name="Sharing the panel",
        blurb=(
            "Picture-by-picture cuts the panel into regions, one per "
            "computer. The regions always add up to the panel."
        ),
        limits="Up to four computers (Dell); partition shapes are the twin's equal splits",
        region_ids=["scaler", *_PANEL],
        options=[
            CatalogOption(
                id="pbp-2",
                name="Picture-by-picture, two regions",
                summary="3072 x 2560 each: two 31-inch screens with no bezel between.",
                details=(
                    "Picture-by-picture (PBP) shows two or more inputs "
                    "side by side, each drawn natively in its own "
                    "rectangle. An equal two-way cut gives 3072 x 2560, "
                    "7,864,320 pixels and a 31-inch diagonal each. The "
                    "monitor tells each computer the new shape, so nothing "
                    "is stretched."
                ),
            ),
            CatalogOption(
                id="pbp-4",
                name="Picture-by-picture, four regions",
                summary="3072 x 1280 each: a quarter of the panel, about 26 inches.",
                details=(
                    "The four-PC arrangement Dell advertises. An equal two "
                    "by two cut gives each computer 3,932,160 pixels, a "
                    "wide 2.4 : 1 rectangle about 26 inches across the "
                    "diagonal. That is fewer pixels than a 2560 x 1600 "
                    "laptop screen, on a larger area: plenty for a "
                    "terminal, a chart or a dashboard, tight for a full "
                    "desktop. Four equal columns (1536 x 2560) is the "
                    "other even cut. Dell's own list of shapes was not in "
                    "the pages opened."
                ),
            ),
            CatalogOption(
                id="imst",
                name="Internal multi-stream transport (iMST)",
                summary="One computer, several 'monitors' on the one panel.",
                details=(
                    "Dell lists iMST: with it, a single computer on one "
                    "cable sees each partition as an individual monitor, "
                    "so windows snap and maximise inside a partition as "
                    "they would on separate screens. It is the "
                    "multi-monitor habit without the monitors, for one "
                    "PC. The trace does not use it; it is the same "
                    "partitioning seen from one computer's side."
                ),
            ),
            CatalogOption(
                id="pip",
                name="Picture-in-picture (PIP)",
                summary="A second input in a small window over the first.",
                details=(
                    "Dell lists PIP as well. The inset covers part of the "
                    "main picture, so the two inputs are not given "
                    "separate pixels and the pixel ledger in this twin "
                    "does not apply; the trace does not use it."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="kvm",
        name="KVM switch",
        blurb=(
            "One keyboard and mouse, pointed at one computer at a time. "
            "It switches USB; it does not move video or power."
        ),
        limits="Up to four PCs with one keyboard and mouse (Dell)",
        region_ids=["kvm", "peripherals"],
        options=[
            CatalogOption(
                id="kvm-4",
                name="Built-in KVM for up to four PCs",
                summary="The downstream ports follow whichever computer is in use.",
                details=(
                    "KVM stands for keyboard, video, mouse. In this "
                    "monitor the video part is done by picture-by-picture "
                    "and the switch moves the USB devices: keyboard, "
                    "mouse and anything else on the downstream ports. To "
                    "the computers a switch is an unplug and a plug-in, "
                    "so a webcam in a call or a drive mid-copy is cut off "
                    "when the keyboard moves. How the owner is chosen "
                    "(a menu, a hotkey, Dell Display and Peripheral "
                    "Manager software) is not covered in the pages "
                    "opened."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="downstream",
        name="Downstream ports",
        blurb=(
            "Where the desk's devices plug in. They belong to the "
            "computer the KVM switch points at."
        ),
        limits="5 x USB-A 10 Gb/s, USB-C 10 Gb/s with up to 27 W each (Dell)",
        region_ids=["usb-hub", "peripherals"],
        options=[
            CatalogOption(
                id="usb-a",
                name="USB-A, 10 Gb/s",
                summary="Five ports; one with Battery Charging 1.2.",
                details=(
                    "Dell lists four USB-A ports at 10 Gb/s and a fifth "
                    "with Battery Charging 1.2. One sits in the pop-out "
                    "quick-access panel on the front edge (reported at "
                    "10 W)."
                ),
            ),
            CatalogOption(
                id="usb-c-27w",
                name="USB-C downstream, up to 27 W",
                summary="Enough to charge a phone or run a webcam.",
                details=(
                    "Dell lists USB-C downstream ports at 10 Gb/s with "
                    "power delivery up to 27 W; two are in the pop-out "
                    "front panel. Dell's page gives the number of "
                    "downstream USB-C ports as two in one table and four "
                    "in another; the twin uses two."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="network",
        name="Wired network",
        blurb="A 2.5 Gb Ethernet port behind the hub.",
        limits="One RJ45, 2.5 GbE (Dell)",
        region_ids=["ethernet"],
        options=[
            CatalogOption(
                id="gbe-25",
                name="2.5 Gb Ethernet",
                summary="A USB network adapter inside the monitor.",
                details=(
                    "The port is reached through the hub, so in the twin "
                    "it belongs to the computer that has the keyboard and "
                    "moves with it. Whether it can be pinned to one "
                    "computer is not stated in the pages opened. A "
                    "desktop that must stay on the wire should use its "
                    "own port."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb=(
            "An internal supply feeds the display, one laptop and the "
            "ports. Most of the nameplate is for what the monitor passes "
            "on."
        ),
        limits="63.6 W operating, 430 W maximum, 0.5 W standby; 100-240 V AC (Dell)",
        region_ids=["psu", "backlight", "tb-in"],
        options=[
            CatalogOption(
                id="internal-psu",
                name="Internal power supply",
                summary="No brick on the desk for the monitor, and none for laptop A.",
                details=(
                    "Dell's figures are 63.6 W in operation and 430 W at "
                    "maximum. The difference is 140 W for a laptop, the "
                    "USB ports, two 9 W speakers and full brightness. The "
                    "twin's ledger at steady use is 239.64 W: 63.6 "
                    "display, 130 laptop, 33 ports, 13.04 loss, with the "
                    "draws and the 8% loss illustrative. PhysicsDisplay "
                    "makes the same point with a 90 W laptop on a 27-inch "
                    "monitor: the wall meter jumps and the room barely "
                    "warms, because delivered power is not display power."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="deleted",
        name="What is not on the desk",
        blurb=(
            "The twin's hero counters. Each is something a conventional "
            "desk for the same computers would hold."
        ),
        limits="Counterfactual: one monitor and keyboard per computer, one dock per laptop",
        region_ids=[],
        options=[
            CatalogOption(
                id="no-dock",
                name="No dock",
                summary="Power, display, USB and network for one laptop come from the monitor.",
                details=(
                    "Every function a dock provides is a block inside the "
                    "monitor on the map, and nothing but a cable lies "
                    "between laptop A and the monitor. The count is "
                    "honest about its limit: there is one power-delivery "
                    "port, so a second laptop keeps its own charger. "
                    "DellThunderboltDock is the box this replaces, and it "
                    "does more of some things: up to 300 W for Dell "
                    "systems, Thunderbolt 5, remote management."
                ),
            ),
            CatalogOption(
                id="no-extra-monitors",
                name="No second, third or fourth monitor",
                summary="Four regions of one panel in place of four panels.",
                details=(
                    "The regions have no bezels between them and can be "
                    "re-cut in the menu. They also come out of one fixed "
                    "pixel count, so four computers have a quarter each, "
                    "where four 27-inch 4K monitors would give each "
                    "computer 8.3 million pixels of its own."
                ),
            ),
        ],
    ),
]
