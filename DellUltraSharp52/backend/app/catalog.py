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

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_PANEL = ["panel-q1", "panel-q2", "panel-q3", "panel-q4"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="panel",
        name="The panel",
        blurb=(
            L(
                standard=(
                    "One sheet of glass: 51.5 inches, 6144 x 2560 pixels, curved. "
                    "Every region any computer is given is cut from it."
                ),
                novice=(
                    "The screen is one curved sheet of glass. It measures 51.5 "
                    "inches from corner to corner and has 6144 by 2560 pixels, the "
                    "dots that make up the picture. Every rectangle that any "
                    "computer is given is cut out of this one sheet."
                ),
                expert=(
                    "One curved 51.5-inch panel, 6144 x 2560; every region is cut "
                    "from it."
                ),
            )
        ),
        limits="15,728,640 pixels in total, however they are shared (Dell's resolution)",
        region_ids=[*_PANEL, "backlight"],
        options=[
            CatalogOption(
                id="ips-black-6k",
                name="51.5-inch IPS Black, 6144 x 2560 at 120 Hz",
                summary="The only panel offered; the stand is the one thing you choose.",
                details=(
                    L(
                        standard=(
                            (
                                "Dell's figures: 21:9, 4200R curve, 129 pixels per inch, 400 "
                                "nits, 2000:1 contrast, 99% DCI-P3, 8-bit plus FRC colour, 120 "
                                "Hz with variable refresh rate, an ambient light sensor. IPS "
                                "Black is "
                                + term("IPS Black", "LG Display's name for an IPS panel with roughly twice the contrast of ordinary IPS")
                                + ". It is an LCD: the pixels shutter a backlight and do not emit "
                                "light. Dell bills the monitor as the world's first 52-inch 6K "
                                "display and says it emits up to 60% less blue light than "
                                "competing monitors; both are Dell's claims. Reported launch "
                                "prices were US$2,899.99 with the stand and $2,799.99 without, "
                                "available from January 6, 2026."
                            )
                        ),
                        novice=(
                            "These are Dell's figures. The screen is much wider than it is "
                            "tall, in the proportion 21 to 9, with a gentle curve (4200R). "
                            "It has 129 pixels to the inch, a brightness of 400 nits, and a "
                            "contrast of 2000 to 1 between its brightest white and darkest "
                            "black. It shows 99% of a range of colours called DCI-P3 and "
                            "refreshes 120 times a second. It can also follow the "
                            "computer's own pace, which is called variable refresh rate, "
                            "and it has a sensor that measures the light in the room. IPS "
                            "Black is the name LG Display gives to a kind of screen with "
                            "roughly twice the contrast of the ordinary kind (IPS). It is "
                            "an LCD, which means its pixels block or pass a light behind "
                            "them and do not give off light themselves. Dell describes the "
                            "monitor as the world's first 52-inch 6K display, and says it "
                            "gives off up to 60% less blue light than competing monitors. "
                            "Both of those are Dell's claims. The reported prices at launch "
                            "were US$2,899.99 with the stand and $2,799.99 without, on sale "
                            "from January 6, 2026."
                        ),
                        expert=(
                            "Dell: 21:9, 4200R, 129 ppi, 400 nits, 2000:1, 99% DCI-P3, "
                            "8-bit plus FRC, 120 Hz VRR, ambient light sensor. IPS Black "
                            "(LG Display): roughly twice ordinary IPS contrast; "
                            "transmissive LCD. Dell's claims: world's first 52-inch 6K, up "
                            "to 60% less blue light than competitors. Reported launch: "
                            "US$2,899.99 with stand, $2,799.99 without, from January 6, "
                            "2026."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="single-backlight",
                name="One backlight, no local dimming listed",
                summary="Display power does not depend on how the panel is shared.",
                details=(
                    L(
                        standard=(
                            "Dell lists no local dimming zones. The twin therefore "
                            "treats the backlight as a single light, so the "
                            "display's draw (Dell's operating figure, 63.6 W) is "
                            "the same with one computer on the panel or four, and "
                            "a region with nothing to show is still lit from "
                            "behind. Compare DellAlienwareOLED39, where every "
                            "pixel is its own light."
                        ),
                        novice=(
                            "Some monitors can dim the light behind dark parts of the "
                            "picture, zone by zone. Dell lists no such zones for this one. "
                            "So the twin treats the light behind the screen as a single "
                            "light. That means the display uses the same amount of "
                            "electricity, Dell's figure of 63.6 watts in normal use, "
                            "whether one computer is on the screen or four. A rectangle "
                            "with nothing to show is still lit from behind. Compare the "
                            "DellAlienwareOLED39 twin, where every pixel is its own light."
                        ),
                        expert=(
                            "No local dimming zones listed, so the twin models one "
                            "backlight: display draw (Dell's 63.6 W operating) is the same "
                            "for one computer or four, and an empty region is still lit. "
                            "Compare DellAlienwareOLED39."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="single-cable",
        name="The one-cable connection",
        blurb=(
            L(
                standard=(
                    "The Thunderbolt 4 upstream port carries power, video and USB "
                    "together. It is what makes the monitor a dock, and there is "
                    "one of it."
                ),
                novice=(
                    "The Thunderbolt 4 socket carries power, the picture and USB "
                    "data all together on one cable. It is what lets the monitor do "
                    "the job of a docking station. The monitor has only one of "
                    "these sockets."
                ),
                expert=(
                    "Thunderbolt 4 upstream: power, video and USB on one cable. "
                    "What makes the monitor a dock; there is one."
                ),
            )
        ),
        limits="One port; up to 140 W; DisplayPort 1.4 Alt Mode; 40 Gb/s (Dell)",
        region_ids=["tb-in", "cable-a", "pc-a"],
        options=[
            CatalogOption(
                id="tb4-upstream",
                name="Thunderbolt 4 upstream, up to 140 W",
                summary="Charging, the picture, the hub and Ethernet on one cable.",
                details=(
                    L(
                        standard=(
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
                        novice=(
                            "Dell lists this socket as Thunderbolt 4, moving 40 gigabits "
                            "per second. It accepts a DisplayPort 1.4 picture over the same "
                            "cable and delivers up to 140 watts of power using a scheme "
                            "called Extended Power Range, or EPR. The 140 watts is 28 volts "
                            "at 5 amps, the first EPR step in the USB Power Delivery 3.1 "
                            "standard. To get it, both the laptop and the cable have to "
                            "support EPR. A laptop without it will settle for 100 watts or "
                            "less. How the two ends agree on the power is the subject of "
                            "the DellThunderboltDock twin. Some laptops, such as mobile "
                            "workstations, want more than 140 watts when working hard. Here "
                            "such a laptop will charge slowly, or will draw on its battery "
                            "to make up the difference. That dock supplies up to 300 watts "
                            "to Dell systems, and this monitor does not."
                        ),
                        expert=(
                            "Thunderbolt 4, 40 Gb/s, DisplayPort 1.4 Alt Mode, PD up to 140 "
                            "W EPR (28 V, 5 A, first EPR rung of USB PD 3.1). Needs an EPR "
                            "laptop and cable; otherwise 100 W or less. A laptop wanting "
                            "more under load charges slowly or draws on its battery; the "
                            "DellThunderboltDock twin's dock reaches 300 W for Dell "
                            "systems."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="full-panel-on-dp14",
                name="The full panel through a DisplayPort 1.4 link",
                summary="About 56.6 Gb/s of pixels into a 25.92 Gb/s link.",
                details=(
                    L(
                        standard=(
                            (
                                "6144 x 2560 at 120 Hz and 30 bits per pixel is about 56.6 Gb/s "
                                "before blanking. DisplayPort 1.4's fastest rate (HBR3: four "
                                "lanes of 8.1 Gb/s, 8b/10b coded) carries 25.92 Gb/s. So the "
                                "full panel needs Display Stream Compression (DSC), "
                                + term("DSC", "a visually lossless codec that is part of DisplayPort 1.4")
                                + ", at a ratio of at least 2.18 to 1, or a lower refresh rate or "
                                "colour depth. A computer without DSC support will be offered "
                                "less than the panel's best mode. Dell's per-input mode table "
                                "was not in the pages opened for this twin; the ratio is "
                                "arithmetic, not a Dell figure."
                            )
                        ),
                        novice=(
                            "Showing all 6144 by 2560 pixels 120 times a second, with 30 "
                            "bits of colour information for each pixel, means sending about "
                            "56.6 gigabits every second. A DisplayPort 1.4 link at its "
                            "fastest setting, called HBR3, carries 25.92. So the whole "
                            "screen does not fit as it is. There are three ways round that. "
                            "The picture can be squeezed with Display Stream Compression, "
                            "or DSC, a method that is part of DisplayPort 1.4 and is "
                            "designed so that the eye cannot see the difference. It has to "
                            "shrink the data to less than half, by a factor of at least "
                            "2.18. Or the screen can be refreshed fewer times a second. Or "
                            "it can show less colour detail. A computer that does not "
                            "support DSC will be offered something less than the screen's "
                            "best mode. Dell's table of which modes each socket supports "
                            "was not in the pages opened for this twin. The factor of 2.18 "
                            "is arithmetic and not a figure from Dell."
                        ),
                        expert=(
                            "6144 x 2560, 120 Hz, 30 bpp: about 56.6 Gb/s before blanking. "
                            "HBR3 (4 x 8.1 Gb/s, 8b/10b) carries 25.92 Gb/s. Full panel "
                            "therefore needs DSC at 2.18:1 or more, or lower refresh or "
                            "depth; no DSC, no best mode. Dell's per-input mode table was "
                            "not in the pages opened; the ratio is arithmetic."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="video-inputs",
        name="Video inputs for the other computers",
        blurb=(
            L(
                standard=(
                    "Two DisplayPort and two HDMI inputs. They carry pixels only, "
                    "so a computer here needs a second cable to be reached by the "
                    "keyboard."
                ),
                novice=(
                    "These are the sockets that take a picture from the other "
                    "computers: two of the DisplayPort kind and two of the HDMI "
                    "kind. They carry the picture and nothing else. So a computer "
                    "connected here needs a second cable before the keyboard can "
                    "reach it."
                ),
                expert=(
                    "Two DisplayPort, two HDMI. Pixels only; KVM needs a second "
                    "cable."
                ),
            )
        ),
        limits="2 x DisplayPort 1.4, 2 x HDMI 2.1 (Dell); five video inputs in all with the Thunderbolt port",
        region_ids=["dp-1", "dp-2", "hdmi-1", "video-b", "video-c", "video-d"],
        options=[
            CatalogOption(
                id="dp14-input",
                name="DisplayPort 1.4 input",
                summary="25.92 Gb/s of video; a quarter of the panel fits uncompressed.",
                details=(
                    L(
                        standard=(
                            "The usual input for a desktop's graphics card. A "
                            "quarter of the panel (3072 x 1280 at 120 Hz) is about "
                            "14.2 Gb/s and fits as it is. Half the panel (3072 x "
                            "2560) is about 28.3 Gb/s and needs slight compression "
                            "or 8-bit colour. The whole panel needs DSC."
                        ),
                        novice=(
                            "This is the socket a desktop computer's graphics card normally "
                            "connects to. A quarter of the screen, 3072 by 1280 pixels "
                            "shown 120 times a second, takes about 14.2 gigabits per second "
                            "and fits through the cable as it is. Half the screen, 3072 by "
                            "2560, takes about 28.3. That is slightly too much, so the "
                            "picture has to be squeezed a little or shown with less colour "
                            "detail (8-bit colour). The whole screen needs the picture "
                            "squeezed with Display Stream Compression."
                        ),
                        expert=(
                            "The usual desktop GPU input. Quarter panel (3072 x 1280, 120 "
                            "Hz): about 14.2 Gb/s, fits. Half (3072 x 2560): about 28.3 "
                            "Gb/s, slight compression or 8-bit colour. Full: DSC."
                        ),
                    )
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
            L(
                standard=(
                    "The second cable. Each computer that is not on Thunderbolt "
                    "needs one of these for the KVM switch to reach it."
                ),
                novice=(
                    "This is the second cable. Every computer that is not on the "
                    "Thunderbolt socket needs one of these so that the monitor's "
                    "keyboard switch can reach it."
                ),
                expert=(
                    "The second cable: one per non-Thunderbolt computer, for the "
                    "KVM."
                ),
            )
        ),
        limits="3 x USB-C upstream at 10 Gb/s, data (Dell); with Thunderbolt, four upstream paths",
        region_ids=["usbc-up-1", "usbc-up-2", "usbc-up-3", "usb-b", "usb-c", "usb-d"],
        options=[
            CatalogOption(
                id="usbc-upstream",
                name="USB-C upstream, 10 Gb/s",
                summary="A data path to one computer. No video, no charging.",
                details=(
                    L(
                        standard=(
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
                        novice=(
                            "Dell lists three USB-C sockets for connecting computers, each "
                            "moving 10 gigabits per second. Dell lists carrying a picture "
                            "and charging only for the Thunderbolt socket, so these three "
                            "carry data alone. In the monitor's menu, each of them is "
                            "paired with one of the picture sockets. That is how the "
                            "keyboard switch knows which computer a part of the screen "
                            "belongs to. Three of these plus the Thunderbolt socket make "
                            "four paths back to computers. The twin reads that as the "
                            "source of Dell's figure of up to four PCs. The monitor has "
                            "five sockets for pictures, so a fifth computer could show a "
                            "picture but could never have the keyboard."
                        ),
                        expert=(
                            "Three 10 Gb/s USB-C upstream ports; DP Alt Mode and PD only on "
                            "Thunderbolt. Each is paired with a video input in the menu so "
                            "the KVM maps regions to computers. Four upstream paths is the "
                            "twin's reading of Dell's up-to-four-PCs figure: five video "
                            "inputs, but a fifth computer would have no keyboard."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="partitioning",
        name="Sharing the panel",
        blurb=(
            L(
                standard=(
                    "Picture-by-picture cuts the panel into regions, one per "
                    "computer. The regions always add up to the panel."
                ),
                novice=(
                    "A mode called picture-by-picture cuts the screen into "
                    "rectangles, one for each computer. The rectangles always add "
                    "up to exactly the whole screen."
                ),
                expert=(
                    "PBP: one region per computer, always summing to the panel."
                ),
            )
        ),
        limits="Up to four computers (Dell); partition shapes are the twin's equal splits",
        region_ids=["scaler", *_PANEL],
        options=[
            CatalogOption(
                id="pbp-2",
                name="Picture-by-picture, two regions",
                summary="3072 x 2560 each: two 31-inch screens with no bezel between.",
                details=(
                    L(
                        standard=(
                            (
                                "Picture-by-picture (PBP) "
                                + term("picture-by-picture", "shows two or more inputs side by side, each drawn natively in its own rectangle")
                                + ". An equal two-way cut gives 3072 x 2560, 7,864,320 pixels and "
                                "a 31-inch diagonal each. The monitor tells each computer the "
                                "new shape, so nothing is stretched."
                            )
                        ),
                        novice=(
                            "Picture-by-picture, or PBP, shows two or more computers side "
                            "by side. Each one is drawn at its true size in its own "
                            "rectangle. Cutting the screen into two equal halves gives each "
                            "computer 3072 by 2560 pixels. That is 7,864,320 pixels, and "
                            "each half measures 31 inches from corner to corner. The "
                            "monitor tells each computer the new shape of its screen, so "
                            "nothing is stretched."
                        ),
                        expert=(
                            "PBP: inputs side by side, each drawn natively. An equal "
                            "two-way cut is 3072 x 2560, 7,864,320 pixels, a 31-inch "
                            "diagonal each. Each source is told the new shape, so nothing "
                            "is scaled."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="pbp-4",
                name="Picture-by-picture, four regions",
                summary="3072 x 1280 each: a quarter of the panel, about 26 inches.",
                details=(
                    L(
                        standard=(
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
                        novice=(
                            "This is the arrangement with four computers that Dell "
                            "advertises. Cutting the screen equally, two across and two "
                            "down, gives each computer 3,932,160 pixels. Each rectangle is "
                            "wide, 2.4 times as wide as it is tall, and about 26 inches "
                            "from corner to corner. That is fewer pixels than a laptop "
                            "screen of 2560 by 1600 has, spread over a larger area. It is "
                            "plenty for a text window, a chart or a dashboard, and tight "
                            "for a full desktop. The other even way to cut the screen is "
                            "into four equal columns of 1536 by 2560. Dell's own list of "
                            "shapes was not in the pages opened."
                        ),
                        expert=(
                            "Dell's advertised four-PC layout. Equal two by two: 3,932,160 "
                            "pixels each, 2.4:1, about 26 inches. Fewer pixels than a 2560 "
                            "x 1600 laptop panel on more area: fine for a terminal, chart "
                            "or dashboard, tight for a desktop. Four 1536 x 2560 columns is "
                            "the other even cut. Dell's list of shapes was not in the pages "
                            "opened."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="imst",
                name="Internal multi-stream transport (iMST)",
                summary="One computer, several 'monitors' on the one panel.",
                details=(
                    L(
                        standard=(
                            "Dell lists iMST: with it, a single computer on one "
                            "cable sees each partition as an individual monitor, "
                            "so windows snap and maximise inside a partition as "
                            "they would on separate screens. It is the "
                            "multi-monitor habit without the monitors, for one "
                            "PC. The trace does not use it; it is the same "
                            "partitioning seen from one computer's side."
                        ),
                        novice=(
                            "Dell lists a feature called iMST, internal multi-stream "
                            "transport. With it, one computer on one cable sees each part "
                            "of the screen as a separate monitor. Windows then snap into "
                            "place and fill a part of the screen, just as they would on "
                            "separate screens. It keeps the habit of working across several "
                            "monitors without the several monitors, for a single PC. The "
                            "playback does not use it. It is the same cutting-up of the "
                            "screen, seen from the side of one computer."
                        ),
                        expert=(
                            "iMST: one computer on one cable sees each partition as a "
                            "separate monitor, so windows snap and maximise per partition. "
                            "Multi-monitor behaviour for one PC. Not used in the trace; the "
                            "same partitioning from one computer's side."
                        ),
                    )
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
            L(
                standard=(
                    "One keyboard and mouse, pointed at one computer at a time. "
                    "It switches USB; it does not move video or power."
                ),
                novice=(
                    "One keyboard and one mouse, aimed at one computer at a time. "
                    "The switch moves USB connections. It does not move the picture "
                    "or the power."
                ),
                expert=(
                    "One keyboard and mouse, one computer at a time. Switches USB "
                    "only."
                ),
            )
        ),
        limits="Up to four PCs with one keyboard and mouse (Dell)",
        region_ids=["kvm", "peripherals"],
        options=[
            CatalogOption(
                id="kvm-4",
                name="Built-in KVM for up to four PCs",
                summary="The downstream ports follow whichever computer is in use.",
                details=(
                    L(
                        standard=(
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
                        novice=(
                            "KVM stands for keyboard, video, mouse. In this monitor the "
                            "video part is handled by showing the computers side by side. "
                            "The switch itself moves the USB devices: the keyboard, the "
                            "mouse and anything else plugged into the monitor's sockets for "
                            "devices. To the computers, a switch looks like a device being "
                            "unplugged from one and plugged into another. So a webcam in "
                            "the middle of a call, or a drive in the middle of copying "
                            "files, is cut off when the keyboard moves. The pages opened do "
                            "not cover how the user chooses which computer gets the "
                            "keyboard. It could be a menu, a key combination, or Dell's "
                            "Display and Peripheral Manager software."
                        ),
                        expert=(
                            "Video is done by PBP; the switch moves the USB devices on the "
                            "downstream ports. To the hosts it is an unplug and a plug-in, "
                            "so a webcam mid-call or a drive mid-copy is cut off. How the "
                            "owner is chosen (menu, hotkey, Dell Display and Peripheral "
                            "Manager) is not covered in the pages opened."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="downstream",
        name="Downstream ports",
        blurb=(
            L(
                standard=(
                    "Where the desk's devices plug in. They belong to the "
                    "computer the KVM switch points at."
                ),
                novice=(
                    "These are the sockets where the desk's devices are plugged in. "
                    "The devices belong to whichever computer the keyboard switch "
                    "is pointing at."
                ),
                expert=(
                    "Device ports; owned by the KVM's current computer."
                ),
            )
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
        blurb=L(
            standard=(
                "A 2.5 Gb Ethernet port behind the hub."
            ),
            novice=(
                "A socket for a wired network cable, running at 2.5 gigabits "
                "per second. Inside the monitor it is connected the same way as "
                "the USB devices."
            ),
            expert=(
                "2.5 GbE behind the hub."
            ),
        ),
        limits="One RJ45, 2.5 GbE (Dell)",
        region_ids=["ethernet"],
        options=[
            CatalogOption(
                id="gbe-25",
                name="2.5 Gb Ethernet",
                summary="A USB network adapter inside the monitor.",
                details=(
                    L(
                        standard=(
                            "The port is reached through the hub, so in the twin "
                            "it belongs to the computer that has the keyboard and "
                            "moves with it. Whether it can be pinned to one "
                            "computer is not stated in the pages opened. A "
                            "desktop that must stay on the wire should use its "
                            "own port."
                        ),
                        novice=(
                            "Inside the monitor, the network socket is connected in the "
                            "same way as the USB devices. So in the twin it belongs to "
                            "whichever computer has the keyboard, and it moves when the "
                            "keyboard moves. The pages opened do not say whether it can be "
                            "fixed to one computer. A desktop computer that has to stay on "
                            "the wired network should use its own network socket."
                        ),
                        expert=(
                            "Reached through the hub, so in the twin it follows the "
                            "keyboard. Pinning is not stated in the pages opened. A desktop "
                            "that must stay wired should use its own port."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb=(
            L(
                standard=(
                    "An internal supply feeds the display, one laptop and the "
                    "ports. Most of the nameplate is for what the monitor passes "
                    "on."
                ),
                novice=(
                    "A power supply inside the monitor feeds the screen, one laptop "
                    "and the sockets for devices. Most of the maximum power printed "
                    "on the monitor is for what it passes on to other things, and "
                    "not for the screen."
                ),
                expert=(
                    "Internal PSU for display, one laptop and ports; most of the "
                    "nameplate is pass-through."
                ),
            )
        ),
        limits="63.6 W operating, 430 W maximum, 0.5 W standby; 100-240 V AC (Dell)",
        region_ids=["psu", "backlight", "tb-in"],
        options=[
            CatalogOption(
                id="internal-psu",
                name="Internal power supply",
                summary="No brick on the desk for the monitor, and none for laptop A.",
                details=(
                    L(
                        standard=(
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
                        novice=(
                            "Dell's figures are 63.6 watts in normal use and 430 watts at "
                            "the most. The difference is made up of 140 watts for a laptop, "
                            "the USB sockets, two 9 watt speakers and the screen at full "
                            "brightness. The twin adds up the power in steady use to 239.64 "
                            "watts: 63.6 for the display, 130 for the laptop, 33 for the "
                            "sockets and 13.04 lost as heat. The amounts drawn and the 8% "
                            "loss are illustrative. The PhysicsDisplay app makes the same "
                            "point with a 90 watt laptop on a 27-inch monitor. The meter at "
                            "the wall jumps and the room hardly gets warmer. The power "
                            "passed on to the laptop is not power used by the display."
                        ),
                        expert=(
                            "Dell: 63.6 W operating, 430 W maximum; the gap is 140 W PD, "
                            "USB ports, two 9 W speakers, full brightness. Twin's steady "
                            "ledger: 239.64 W = 63.6 display + 130 laptop + 33 ports + "
                            "13.04 loss (draws and 8% loss illustrative). PhysicsDisplay's "
                            "point: delivered power is not display power."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="deleted",
        name="What is not on the desk",
        blurb=(
            L(
                standard=(
                    "The twin's hero counters. Each is something a conventional "
                    "desk for the same computers would hold."
                ),
                novice=(
                    "These are the big counters the twin shows. Each one counts "
                    "something that an ordinary desk for the same computers would "
                    "have on it, and this desk does not."
                ),
                expert=(
                    "The hero counters: what a conventional desk would hold."
                ),
            )
        ),
        limits="Counterfactual: one monitor and keyboard per computer, one dock per laptop",
        region_ids=[],
        options=[
            CatalogOption(
                id="no-dock",
                name="No dock",
                summary="Power, display, USB and network for one laptop come from the monitor.",
                details=(
                    L(
                        standard=(
                            "Every function a dock provides is a block inside the "
                            "monitor on the map, and nothing but a cable lies "
                            "between laptop A and the monitor. The count is "
                            "honest about its limit: there is one power-delivery "
                            "port, so a second laptop keeps its own charger. "
                            "DellThunderboltDock is the box this replaces, and it "
                            "does more of some things: up to 300 W for Dell "
                            "systems, Thunderbolt 5, remote management."
                        ),
                        novice=(
                            "A docking station is a box that gives a laptop power, a "
                            "screen, USB sockets and a network through one cable. On the "
                            "map, every one of those jobs is a block inside the monitor, "
                            "and nothing but a cable lies between laptop A and the monitor. "
                            "The count is honest about its limit. Only one socket delivers "
                            "power, so a second laptop keeps its own charger. The "
                            "DellThunderboltDock twin shows the box that this monitor "
                            "replaces. That box does more of some things: up to 300 watts "
                            "for Dell systems, the newer Thunderbolt 5, and management from "
                            "a distance."
                        ),
                        expert=(
                            "Every dock function is a block inside the monitor; only a "
                            "cable lies between laptop A and it. Limit: one PD port, so a "
                            "second laptop keeps its charger. DellThunderboltDock does more "
                            "of some things: up to 300 W for Dell systems, Thunderbolt 5, "
                            "remote management."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="no-extra-monitors",
                name="No second, third or fourth monitor",
                summary="Four regions of one panel in place of four panels.",
                details=(
                    L(
                        standard=(
                            "The regions have no bezels between them and can be "
                            "re-cut in the menu. They also come out of one fixed "
                            "pixel count, so four computers have a quarter each, "
                            "where four 27-inch 4K monitors would give each "
                            "computer 8.3 million pixels of its own."
                        ),
                        novice=(
                            "The rectangles have no frames between them, and they can be "
                            "cut differently from the monitor's menu. But they all come out "
                            "of one fixed number of pixels. So four computers get a quarter "
                            "of the screen each. Four separate 27-inch 4K monitors would "
                            "give each computer 8.3 million pixels of its own."
                        ),
                        expert=(
                            "No bezels, re-cuttable in the menu, but one fixed pixel count: "
                            "a quarter each, against 8.3 million pixels per computer on "
                            "four 27-inch 4K monitors."
                        ),
                    )
                ),
            ),
        ],
    ),
]
