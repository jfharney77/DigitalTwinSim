"""Catalog for the Alienware 39 5K OLED (AW3926QW) twin — backend data, not
frontend code. A monitor is one fixed product, so most categories describe a
part or a behaviour of it and the choices its owner makes, not a build-to-order
menu. Categories map onto the monitor map via ``region_ids`` so the UI can
light up where an entry lives. Copy is written for a technically skilled
reader new to OLED monitors; vocabulary (OLED, tandem, nit, APL, ABL, HDR,
VRR, KVM) is spelled out on first use. Figures are reported ones where
labelled; everything else is illustrative or the twin's reading."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

_ZONES = [f"px-r{r}c{c}" for r in range(1, 4) for c in range(1, 5)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="panel",
        name="Panel",
        blurb=(
            "A 39-inch OLED (organic light-emitting diode) panel from LG "
            "Display: 11,059,200 pixels, each its own light source, with "
            "no backlight behind them."
        ),
        limits="One panel; nothing here is a purchase option",
        region_ids=_ZONES,
        options=[
            CatalogOption(
                id="rgb-stripe-tandem",
                name="RGB-stripe tandem OLED",
                summary="The fitted panel: stacked emitters under red, green and blue stripes.",
                details=(
                    "Dell calls it an RGB-stripe tandem OLED. TFTCentral "
                    "identifies it as LG Display's 4th-generation tandem "
                    "WOLED: four emitting layers stacked in each pixel (the "
                    "tandem part, which lets each layer work less hard for "
                    "a given brightness), making white light that passes "
                    "through red, green and blue colour stripes. Earlier "
                    "panels of this family added a fourth, white subpixel "
                    "for brightness; this one drops it, which gives text "
                    "the same subpixel order an LCD has and costs some "
                    "brightness. The XPS 14 twin in this repository "
                    "offers a tandem OLED too, in a laptop, where the same "
                    "stacking is used to save battery. Some outlets "
                    "describe the panel "
                    "differently, and Dell's own material was not opened "
                    "for this twin."
                ),
            ),
            CatalogOption(
                id="rgwb-sibling",
                name="The RGWB sibling panel, for contrast",
                summary="Not in this monitor: the same size and resolution with a white subpixel.",
                details=(
                    "LG's own UltraGear 39GX950B uses a 39-inch 5K2K panel "
                    "with the white subpixel kept. Notebookcheck quotes it "
                    "at 335 nits SDR and 1,500 nits peak, against 300 and "
                    "1,300 here. The comparison shows what the white "
                    "subpixel buys (light) and what removing it buys "
                    "(cleaner text). It is listed here as a reference "
                    "point, not as an option on the AW3926QW."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="modes",
        name="Resolution and refresh modes",
        blurb=(
            "Two ways to feed the same grid of emitters: every pixel "
            "addressed 165 times a second, or a quarter as many addressed "
            "330 times a second."
        ),
        limits="The panel always has 5120 x 2160 emitters; a mode changes how they are addressed",
        region_ids=["scaler", "input"],
        options=[
            CatalogOption(
                id="mode-5k-165",
                name="5120 x 2160 at 165 Hz",
                summary="The native mode: one addressed pixel per emitter, about 143 pixels per inch.",
                details=(
                    "About 1.8 billion pixels a second, which is why the "
                    "DisplayPort input is the 80 Gbit/s kind. This is the "
                    "mode for single-player games, video and text."
                ),
            ),
            CatalogOption(
                id="mode-fhd-330",
                name="2560 x 1080 at up to 330 Hz (dual mode)",
                summary="A quarter of the pixels addressed, twice as often.",
                details=(
                    "For competitive games where frame rate matters more "
                    "than detail. The source sends 2,764,800 pixels per "
                    "frame and the pixel rate halves. All the emitters "
                    "still light; the twin reads the mode as each "
                    "addressed pixel driving a 2 x 2 block, which is the "
                    "twin's reading and not a published mechanism. The "
                    "light made, the power drawn and the wear booked "
                    "depend on the picture and are the same in either "
                    "mode. Electronics power may differ between modes; no "
                    "figure is published, and the twin holds it constant."
                ),
            ),
            CatalogOption(
                id="mode-esports-sizes",
                name="Emulated esports sizes",
                summary="A smaller picture in the middle of the panel, with the rest black.",
                details=(
                    "TFTCentral reports emulated 24.5-inch (1520 x 855 at "
                    "330 Hz) and 27-inch (1680 x 945 at 330 Hz) modes. On "
                    "an OLED the unused border is switched off, so it "
                    "costs no power and books no wear, and the used area "
                    "wears while the border does not. The twin does not "
                    "trace this mode."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="brightness",
        name="Brightness and the limiter",
        blurb=(
            "How bright a pixel may go depends on how much of the screen "
            "is bright at the same time."
        ),
        limits="Peak figures apply to small highlights, never to a full white screen",
        region_ids=["tcon"],
        options=[
            CatalogOption(
                id="hdr-peak",
                name="1,300 nits peak, small window",
                summary="The headline figure: reported at a 1.5% to 3% window.",
                details=(
                    "A nit is one candela per square metre, the unit of "
                    "how bright a surface looks. TFTCentral reports the "
                    "1,300-nit peak at 1.5% APL and PC Monitors at 3% APL. "
                    "APL, average picture level, is roughly how much of "
                    "the screen is lit. A torch, a muzzle flash or the sun "
                    "through a window can reach the peak; a snowfield "
                    "cannot."
                ),
            ),
            CatalogOption(
                id="sdr-typical",
                name="300 nits typical",
                summary="The reported everyday figure, read here as full-field white.",
                details=(
                    "Reported as the typical SDR (standard dynamic range) "
                    "brightness. The twin uses it as the level a full "
                    "white screen is held to. That is the twin's reading: "
                    "no full-screen white measurement was found."
                ),
            ),
            CatalogOption(
                id="abl",
                name="Automatic brightness limiter",
                summary="Lowers the ceiling for every pixel as the whole screen gets brighter.",
                details=(
                    "With every pixel a light source, total panel power "
                    "and heat grow with the amount of bright picture. The "
                    "automatic brightness limiter (ABL) holds them inside "
                    "a budget by capping per-pixel brightness as the "
                    "screen average rises. The twin's curve passes through "
                    "the two reported ends (1,300 nits up to a 3% window, "
                    "300 nits full-field); the three points between them "
                    "(800 at 10%, 550 at 25%, 400 at 50%) are "
                    "illustrative."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="hdr",
        name="HDR formats",
        blurb=(
            "HDR (high dynamic range) content tells the monitor how bright "
            "each highlight should be; the certifications say what the "
            "panel can do with that."
        ),
        limits="As reported; Dell's spec sheet was not opened",
        region_ids=["tcon"],
        options=[
            CatalogOption(
                id="true-black-500",
                name="VESA DisplayHDR True Black 500",
                summary="The OLED tier of VESA's HDR certification.",
                details=(
                    "True Black tiers are written for self-emitting "
                    "panels: they require very deep blacks, which an OLED "
                    "gets by switching pixels off, and the number is a "
                    "peak-brightness class. Reported by TFTCentral, PC "
                    "Monitors and Club386."
                ),
            ),
            CatalogOption(
                id="dolby-vision",
                name="Dolby Vision and HDR10",
                summary="Two HDR signal formats the monitor accepts, as reported.",
                details=(
                    "HDR10 carries one brightness description for a whole "
                    "title; Dolby Vision can vary it scene by scene. "
                    "Either way the limiter has the last word on what a "
                    "full-screen bright scene reaches."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="motion",
        name="Motion and sync",
        blurb=(
            "An OLED pixel changes state almost instantly, so motion "
            "clarity is set by refresh rate more than by the panel."
        ),
        limits="As reported",
        region_ids=["drivers"],
        options=[
            CatalogOption(
                id="response",
                name="0.03 ms grey-to-grey",
                summary="Dell's response-time figure, as reported.",
                details=(
                    "Grey-to-grey response is how long a pixel takes to "
                    "move between two brightness levels. An emitter "
                    "responds to its drive current directly, with no "
                    "liquid crystal to turn, so the figure is far below "
                    "one frame at either refresh rate."
                ),
            ),
            CatalogOption(
                id="vrr",
                name="Variable refresh rate",
                summary="FreeSync Premium Pro, G-Sync Compatible and VESA AdaptiveSync, as reported.",
                details=(
                    "Variable refresh rate (VRR) lets the monitor show "
                    "each frame when the graphics card finishes it. "
                    "TFTCentral also lists an OLED anti-flicker feature; "
                    "OLEDs can flicker slightly under VRR because "
                    "brightness shifts a little with frame time."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="care",
        name="Panel care",
        blurb=(
            "What the monitor does about wear: move the picture a little, "
            "keep count, and compensate when the screen is dark."
        ),
        limits="Feature names are as reported; timing and behaviour in the twin are its own reading",
        region_ids=["care", "tcon"],
        options=[
            CatalogOption(
                id="pixel-shift",
                name="Pixel shift",
                summary="Nudges the whole image by a few pixels now and then.",
                details=(
                    "A static edge that always falls on the same emitters "
                    "wears a sharp line into them. Shifting the image "
                    "spreads that edge over neighbouring pixels. It "
                    "softens outlines; it cannot stop a bright static "
                    "area from wearing faster than a dim moving one. "
                    "Listed for this monitor by TFTCentral."
                ),
            ),
            CatalogOption(
                id="pixel-refresh",
                name="Pixel refresh (compensation cycle)",
                summary="Measures drift with the screen dark and stores per-pixel corrections.",
                details=(
                    "Listed for this monitor by TFTCentral. In the twin "
                    "the cycle runs once, after standby, takes seven "
                    "minutes at 9 W, and resets the uncompensated spread "
                    "to zero while leaving the wear ledger untouched. The "
                    "trigger, the duration and the power are illustrative "
                    "and the twin's reading; Dell's documentation for this "
                    "model was not found."
                ),
            ),
            CatalogOption(
                id="ai-algorithm",
                name="Personalised algorithm",
                summary="Reported as AI-based prediction of pixel usage. Not modelled.",
                details=(
                    "TFTCentral describes an AI-based personalised "
                    "algorithm that predicts pixel usage to extend panel "
                    "life, and Club386 describes it as analysing viewing "
                    "patterns. Neither says what it changes on screen, so "
                    "the twin leaves it out and says so."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="wear",
        name="Wear and warranty",
        blurb=(
            "Each emitter ages with the light it has made. Uneven use "
            "makes uneven aging, and that is what burn-in is."
        ),
        limits="Wear rates and the wear budget in the twin are illustrative",
        region_ids=["px-r3c1"],
        options=[
            CatalogOption(
                id="burn-in-warranty",
                name="Three-year warranty including burn-in",
                summary="Reported by PCWorld, TFTCentral, Club386 and others.",
                details=(
                    "The warranty is the manufacturer pricing the risk "
                    "the wear ledger describes. The exact terms were not "
                    "read for this twin."
                ),
            ),
            CatalogOption(
                id="habits",
                name="Habits that spend the budget evenly",
                summary="Vary the content, hide static elements, lower brightness for desktop work.",
                details=(
                    "The ledger rewards anything that keeps one area from "
                    "leading: a hidden taskbar, a HUD with some "
                    "transparency, a dark theme, a lower SDR brightness. "
                    "It also rewards leaving the monitor plugged in and "
                    "in standby after use, because the compensation cycle "
                    "needs power and a dark screen."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="inputs",
        name="Video inputs",
        blurb="Three kinds of input, all on the rear, as reported.",
        limits="1x DisplayPort 2.1, 2x HDMI 2.1, 1x USB-C with DisplayPort video",
        region_ids=["input"],
        options=[
            CatalogOption(
                id="dp21",
                name="DisplayPort 2.1 UHBR20",
                summary="The 80 Gbit/s link: the input for 5K at 165 Hz from a PC.",
                details=(
                    "UHBR20 is DisplayPort 2.1's fastest link rate. "
                    "Reported by TFTCentral, Club386 and PC Monitors."
                ),
            ),
            CatalogOption(
                id="hdmi21",
                name="HDMI 2.1, two ports",
                summary="One with eARC for sending audio to a soundbar or receiver.",
                details=(
                    "PC Monitors reports a 120 Hz 4K signal is accepted "
                    "from consoles. The monitor has no speakers of its own "
                    "(Club386)."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="usb",
        name="USB, KVM and laptop charging",
        blurb=(
            "One cable can carry a laptop's video, charge it at up to "
            "90 W and connect it to the desk's keyboard and mouse."
        ),
        limits="USB-C 90 W + USB-C 15 W + two USB-A, as reported",
        region_ids=["hub"],
        options=[
            CatalogOption(
                id="usbc-90w",
                name="USB-C with 90 W power delivery",
                summary="Video in, data, and up to 90 W out to the laptop.",
                details=(
                    "Power sent to a laptop passes through the monitor's "
                    "supply and shows at the wall socket, but it is not "
                    "panel power. The twin's watts leave it out."
                ),
            ),
            CatalogOption(
                id="kvm",
                name="Built-in KVM switch",
                summary="One keyboard and mouse shared between two computers.",
                details=(
                    "KVM stands for keyboard, video, mouse. The monitor "
                    "switches its USB devices to whichever computer is on "
                    "screen (reported by PCWorld and Club386)."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb=(
            "With no backlight, the panel's draw is an electronics floor "
            "plus whatever light the picture needs."
        ),
        limits="No Dell power figures were found for this model; all watts are illustrative",
        region_ids=["psu"],
        options=[
            CatalogOption(
                id="internal-psu",
                name="Internal power supply",
                summary="No external brick (PC Monitors).",
                details=(
                    "The twin's model: about 24 W of electronics whenever "
                    "the panel is scanning, plus 0.5 W for every nit of "
                    "screen-average brightness, which puts a full white "
                    "screen at 300 nits at about 174 W and a black one at "
                    "24 W. An edge-lit LCD of this size would sit near one "
                    "figure regardless of the picture, because its "
                    "backlight does not know what is on screen; the "
                    "PhysicsDisplay app in this repository models that "
                    "case, and the mini-LED case in between, where the "
                    "backlight is the power story."
                ),
            ),
            CatalogOption(
                id="stay-plugged-in",
                name="Standby, not the wall switch",
                summary="The compensation cycle needs power after the screen goes dark.",
                details=(
                    "Cutting mains power at the end of every session "
                    "would leave the cycle no time to run. The twin's "
                    "standby draw of 0.5 W is illustrative."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="heat",
        name="Heat",
        blurb=(
            "Light-making power becomes heat in the panel, and heat speeds "
            "up wear, so how an OLED sheds heat matters."
        ),
        limits="Unpublished for this model",
        region_ids=[],
        options=[
            CatalogOption(
                id="heat-unpublished",
                name="Cooling method: not found",
                summary="No source opened for this twin says whether the AW3926QW has a fan, a graphite sheet or another heat spreader.",
                details=(
                    "Other OLED monitors use graphite film behind the "
                    "panel, a heatsink, or a small fan. Nothing read for "
                    "this twin states which the AW3926QW uses, so the map "
                    "draws no cooling part and the engine has no thermal "
                    "term. The limiter is the only heat control the twin "
                    "shows."
                ),
            ),
        ],
    ),
]
