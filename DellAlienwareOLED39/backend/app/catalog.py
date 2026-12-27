"""Catalog for the Alienware 39 5K OLED (AW3926QW) twin — backend data, not
frontend code. A monitor is one fixed product, so most categories describe a
part or a behaviour of it and the choices its owner makes, not a build-to-order
menu. Categories map onto the monitor map via ``region_ids`` so the UI can
light up where an entry lives. Copy is written for a technically skilled
reader new to OLED monitors; vocabulary (OLED, tandem, nit, APL, ABL, HDR,
VRR, KVM) is spelled out on first use. Figures are reported ones where
labelled; everything else is illustrative or the twin's reading."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_ZONES = [f"px-r{r}c{c}" for r in range(1, 4) for c in range(1, 5)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="panel",
        name="Panel",
        blurb=L(
            standard=(
                "A 39-inch OLED (organic light-emitting diode) panel from LG "
                "Display: 11,059,200 pixels, each its own light source, with "
                "no backlight behind them."
            ),
            novice=(
                "The screen itself. It is 39 inches across and made by LG "
                "Display. It is an OLED, short for organic light-emitting "
                "diode, which means each of its 11,059,200 pixels (the dots "
                "that make up the picture) is a tiny lamp of its own. Most "
                "flat screens have a sheet of lamps at the back called a "
                "backlight. This one has none."
            ),
            expert=(
                "39-inch LG Display OLED, 11,059,200 self-emissive pixels, no "
                "backlight."
            ),
        ),
        limits="One panel; nothing here is a purchase option",
        region_ids=_ZONES,
        options=[
            CatalogOption(
                id="rgb-stripe-tandem",
                name="RGB-stripe tandem OLED",
                summary="The fitted panel: stacked emitters under red, green and blue stripes.",
                details=L(
                    standard=(
                        "Dell calls it an RGB-stripe tandem OLED. TFTCentral "
                        "identifies it as LG Display's 4th-generation tandem "
                        "WOLED: "
                        + term("tandem OLED", "four emitting layers stacked in each pixel")
                        + " (the "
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
                    novice=(
                        "Dell's name for this panel is an RGB-stripe tandem OLED, and "
                        "each part of the name says something. Tandem means the "
                        "light-making layers are stacked: the review site TFTCentral "
                        "identifies the panel as LG Display's 4th-generation tandem "
                        "WOLED, with four layers in every pixel, so each layer can "
                        "work less hard to reach a given brightness. Together the "
                        "layers make white light, and red, green and blue colour "
                        "stripes in front of them turn it into the three colours a "
                        "picture is built from. That is the RGB-stripe part. Earlier "
                        "panels of this family had a fourth, plain white dot in each "
                        "pixel to add brightness. This one leaves it out. Text looks "
                        "cleaner as a result, because the dots sit in the same order "
                        "as on an ordinary LCD screen, and the panel gives up some "
                        "brightness in exchange. The XPS 14 laptop twin in this "
                        "repository offers a tandem OLED too, where the same stacking "
                        "is used to save battery. Some outlets describe this panel "
                        "differently, and Dell's own material was not opened for this "
                        "twin."
                    ),
                    expert=(
                        "Dell: RGB-stripe tandem OLED. TFTCentral: LG Display "
                        "4th-generation four-stack tandem WOLED, RGB stripes, no white "
                        "subpixel, so LCD subpixel order for text at some cost in "
                        "luminance. Tandem OLED also appears in the XPS 14 twin, there "
                        "for battery. Outlets differ on the description; Dell's own "
                        "material was not opened."
                    ),
                ),
            ),
            CatalogOption(
                id="rgwb-sibling",
                name="The RGWB sibling panel, for contrast",
                summary="Not in this monitor: the same size and resolution with a white subpixel.",
                details=L(
                    standard=(
                        "LG's own UltraGear 39GX950B uses a 39-inch 5K2K panel "
                        "with the white subpixel kept. Notebookcheck quotes it "
                        "at 335 nits SDR and 1,500 nits peak, against 300 and "
                        "1,300 here. The comparison shows what the white "
                        "subpixel buys (light) and what removing it buys "
                        "(cleaner text). It is listed here as a reference "
                        "point, not as an option on the AW3926QW."
                    ),
                    novice=(
                        "LG sells a monitor of its own, the UltraGear 39GX950B, with a "
                        "panel of the same size and resolution that keeps the extra "
                        "white dot in each pixel. Notebookcheck quotes it at 335 nits "
                        "for everyday content and 1,500 nits at peak, where this "
                        "monitor is quoted at 300 and 1,300. (A nit is the unit of how "
                        "bright a surface looks.) Putting the two side by side shows "
                        "the trade: the white dot adds light, and taking it out makes "
                        "text cleaner. It is here only for comparison. You cannot "
                        "order the AW3926QW with it."
                    ),
                    expert=(
                        "LG UltraGear 39GX950B: 39-inch 5K2K with the white subpixel "
                        "kept, 335 nits SDR and 1,500 peak (Notebookcheck) against 300 "
                        "and 1,300 here. White subpixel buys luminance; removing it "
                        "buys text clarity. Reference only, not an AW3926QW option."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="modes",
        name="Resolution and refresh modes",
        blurb=L(
            standard=(
                "Two ways to feed the same grid of emitters: every pixel "
                "addressed 165 times a second, or a quarter as many addressed "
                "330 times a second."
            ),
            novice=(
                "The screen always has the same grid of tiny lamps. A mode is "
                "a choice about how the computer talks to them. In one mode it "
                "sets every pixel separately, 165 times a second. In the other "
                "it sets a quarter as many, 330 times a second, which makes "
                "fast movement look clearer."
            ),
            expert=(
                "Same emitter grid, two addressing modes: all pixels at 165 "
                "Hz, or a quarter at 330 Hz."
            ),
        ),
        limits="The panel always has 5120 x 2160 emitters; a mode changes how they are addressed",
        region_ids=["scaler", "input"],
        options=[
            CatalogOption(
                id="mode-5k-165",
                name="5120 x 2160 at 165 Hz",
                summary="The native mode: one addressed pixel per emitter, about 143 pixels per inch.",
                details=L(
                    standard=(
                        "About 1.8 billion pixels a second, which is why the "
                        "DisplayPort input is the 80 Gbit/s kind. This is the "
                        "mode for single-player games, video and text."
                    ),
                    novice=(
                        "In this mode the computer sends a value for every one of the "
                        "11,059,200 pixels, 165 times each second. That comes to about "
                        "1.8 billion pixels a second. It is why the monitor's "
                        "DisplayPort socket is the fast kind, rated at 80 gigabits a "
                        "second. Use this mode when detail matters more than speed: "
                        "single-player games, video and text."
                    ),
                    expert=(
                        "About 1.8 billion pixels a second, hence the 80 Gbit/s "
                        "DisplayPort input. For single-player games, video and text."
                    ),
                ),
            ),
            CatalogOption(
                id="mode-fhd-330",
                name="2560 x 1080 at up to 330 Hz (dual mode)",
                summary="A quarter of the pixels addressed, twice as often.",
                details=L(
                    standard=(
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
                    novice=(
                        "This mode is for fast competitive games, where seeing a new "
                        "picture more often matters more than fine detail. The "
                        "computer sends 2,764,800 pixels for each picture, a quarter "
                        "of the full count, and sends pictures twice as often, so the "
                        "amount of data per second halves. Every lamp on the screen "
                        "still lights. The twin reads the mode as each pixel the "
                        "computer sends being shown by a square of four lamps, two by "
                        "two. That is the twin's own reading, and no mechanism has "
                        "been published. How much light the screen makes, how much "
                        "power it draws and how much it wears all depend on the "
                        "picture, so they are the same in either mode. The electronics "
                        "may use a different amount of power in the two modes. No "
                        "figure is published, and the twin keeps it constant."
                    ),
                    expert=(
                        "For competitive play. 2,764,800 addressed pixels per frame; "
                        "pixel rate halves. All emitters still light; the 2 x 2 block "
                        "mapping is the twin's reading, not a published mechanism. "
                        "Emission, power and wear follow the picture and are "
                        "mode-independent. Electronics power per mode is unpublished "
                        "and held constant."
                    ),
                ),
            ),
            CatalogOption(
                id="mode-esports-sizes",
                name="Emulated esports sizes",
                summary="A smaller picture in the middle of the panel, with the rest black.",
                details=L(
                    standard=(
                        "TFTCentral reports emulated 24.5-inch (1520 x 855 at "
                        "330 Hz) and 27-inch (1680 x 945 at 330 Hz) modes. On "
                        "an OLED the unused border is switched off, so it "
                        "costs no power and books no wear, and the used area "
                        "wears while the border does not. The twin does not "
                        "trace this mode."
                    ),
                    novice=(
                        "Some esports players want a smaller picture than a 39-inch "
                        "screen gives. TFTCentral reports that the monitor can show a "
                        "picture the size of a 24.5-inch screen (1520 x 855 at 330 Hz) "
                        "or a 27-inch screen (1680 x 945 at 330 Hz) in the middle of "
                        "the panel, with the rest left black. On this kind of screen a "
                        "black pixel is switched off, so the border uses no power and "
                        "does not wear. The part in use does wear, so over time the "
                        "middle ages and the border does not. The twin does not play "
                        "this mode in its trace."
                    ),
                    expert=(
                        "Emulated 24.5-inch (1520 x 855 at 330 Hz) and 27-inch (1680 x "
                        "945 at 330 Hz) modes per TFTCentral. Border pixels are off: "
                        "no power, no wear, so wear is confined to the used area. Not "
                        "traced."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="brightness",
        name="Brightness and the limiter",
        blurb=L(
            standard=(
                "How bright a pixel may go depends on how much of the screen "
                "is bright at the same time."
            ),
            novice=(
                "A small bright spot on a dark screen can be very bright. A "
                "whole screen of white cannot. The monitor decides how bright "
                "any pixel may go by looking at how much of the screen is "
                "bright at the same moment."
            ),
            expert=(
                "Per-pixel ceiling falls as average picture level rises."
            ),
        ),
        limits="Peak figures apply to small highlights, never to a full white screen",
        region_ids=["tcon"],
        options=[
            CatalogOption(
                id="hdr-peak",
                name="1,300 nits peak, small window",
                summary="The headline figure: reported at a 1.5% to 3% window.",
                details=L(
                    standard=(
                        "A nit is one candela per square metre, the unit of "
                        "how bright a surface looks. TFTCentral reports the "
                        "1,300-nit peak at 1.5% APL and PC Monitors at 3% APL. "
                        "APL, average picture level, is roughly how much of "
                        "the screen is lit. A torch, a muzzle flash or the sun "
                        "through a window can reach the peak; a snowfield "
                        "cannot."
                    ),
                    novice=(
                        "Brightness is measured in nits. One nit is one candela per "
                        "square metre, the standard unit of how bright a surface "
                        "looks. The 1,300-nit figure is the brightest this panel is "
                        "reported to go, and it was measured with only a small patch "
                        "of the screen lit: 1.5% of it according to TFTCentral, 3% "
                        "according to PC Monitors. Reviewers describe that patch size "
                        "as APL, average picture level, which is roughly how much of "
                        "the screen is lit. So a torch, a muzzle flash or the sun "
                        "through a window can reach the peak, because each is small. A "
                        "snowfield cannot, because it fills the screen."
                    ),
                    expert=(
                        "1,300 nits at 1.5% APL (TFTCentral) and 3% APL (PC Monitors). "
                        "A small-highlight figure, not a full-field one."
                    ),
                ),
            ),
            CatalogOption(
                id="sdr-typical",
                name="300 nits typical",
                summary="The reported everyday figure, read here as full-field white.",
                details=L(
                    standard=(
                        "Reported as the typical SDR (standard dynamic range) "
                        "brightness. The twin uses it as the level a full "
                        "white screen is held to. That is the twin's reading: "
                        "no full-screen white measurement was found."
                    ),
                    novice=(
                        "This is the brightness reported for everyday content such as "
                        "web pages and documents, known as SDR, standard dynamic "
                        "range. The twin uses it as the level a completely white "
                        "screen is held to. That is the twin's own reading. No "
                        "measurement of a full white screen on this monitor was found."
                    ),
                    expert=(
                        "Reported typical SDR luminance. The twin uses it as the "
                        "full-field white level; no full-field measurement was found."
                    ),
                ),
            ),
            CatalogOption(
                id="abl",
                name="Automatic brightness limiter",
                summary="Lowers the ceiling for every pixel as the whole screen gets brighter.",
                details=L(
                    standard=(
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
                    novice=(
                        "Because every pixel is a lamp, the more of the picture is "
                        "bright, the more power the panel draws and the hotter it "
                        "gets. The automatic brightness limiter, ABL for short, keeps "
                        "both inside a budget. As the average brightness of the whole "
                        "screen rises, it lowers the most any single pixel is allowed "
                        "to reach. The twin draws this as a curve. Its two ends are "
                        "reported figures: 1,300 nits when up to 3% of the screen is "
                        "lit, and 300 nits when all of it is. The three points in "
                        "between (800 nits at 10%, 550 at 25%, 400 at 50%) are "
                        "illustrative, chosen for the twin and not measured."
                    ),
                    expert=(
                        "ABL caps per-pixel luminance as screen average rises, holding "
                        "panel power and heat inside a budget. Curve ends are reported "
                        "(1,300 nits to a 3% window, 300 full-field); the interior "
                        "points (800 at 10%, 550 at 25%, 400 at 50%) are illustrative."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="hdr",
        name="HDR formats",
        blurb=L(
            standard=(
                "HDR (high dynamic range) content tells the monitor how bright "
                "each highlight should be; the certifications say what the "
                "panel can do with that."
            ),
            novice=(
                "HDR stands for high dynamic range. An HDR film or game "
                "carries extra information saying how bright each bright part "
                "of the picture should be, so highlights can stand out far "
                "above the rest. The certifications listed here are badges "
                "that say what this panel can do with such a picture."
            ),
            expert=(
                "HDR signal formats and the certification tier the panel "
                "carries."
            ),
        ),
        limits="As reported; Dell's spec sheet was not opened",
        region_ids=["tcon"],
        options=[
            CatalogOption(
                id="true-black-500",
                name="VESA DisplayHDR True Black 500",
                summary="The OLED tier of VESA's HDR certification.",
                details=L(
                    standard=(
                        "True Black tiers are written for self-emitting "
                        "panels: they require very deep blacks, which an OLED "
                        "gets by switching pixels off, and the number is a "
                        "peak-brightness class. Reported by TFTCentral, PC "
                        "Monitors and Club386."
                    ),
                    novice=(
                        "VESA certifies monitors for HDR in tiers. The True Black "
                        "tiers are written for screens whose pixels make their own "
                        "light. They demand very deep blacks, which an OLED achieves "
                        "by switching the pixel off, and the number in the name is a "
                        "class of peak brightness. TFTCentral, PC Monitors and Club386 "
                        "all report this monitor at the 500 tier."
                    ),
                    expert=(
                        "VESA's self-emissive tier: deep-black requirement met by "
                        "switching pixels off, peak-luminance class 500. Reported by "
                        "TFTCentral, PC Monitors and Club386."
                    ),
                ),
            ),
            CatalogOption(
                id="dolby-vision",
                name="Dolby Vision and HDR10",
                summary="Two HDR signal formats the monitor accepts, as reported.",
                details=L(
                    standard=(
                        "HDR10 carries one brightness description for a whole "
                        "title; Dolby Vision can vary it scene by scene. "
                        "Either way the limiter has the last word on what a "
                        "full-screen bright scene reaches."
                    ),
                    novice=(
                        "These are two ways an HDR film or game can describe its "
                        "brightness to the monitor. HDR10 gives one description for "
                        "the whole title. Dolby Vision can change the description from "
                        "scene to scene. Whichever arrives, the monitor's brightness "
                        "limiter still decides how bright a scene that fills the "
                        "screen with light is allowed to get."
                    ),
                    expert=(
                        "HDR10 describes brightness once per title, Dolby Vision per "
                        "scene. Either way ABL sets the full-field result."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="motion",
        name="Motion and sync",
        blurb=L(
            standard=(
                "An OLED pixel changes state almost instantly, so motion "
                "clarity is set by refresh rate more than by the panel."
            ),
            novice=(
                "On an LCD a pixel takes a moment to change. An OLED pixel "
                "changes almost at once. So how clear motion looks on this "
                "monitor depends mainly on how many pictures it shows each "
                "second, which is its refresh rate."
            ),
            expert=(
                "Near-instant pixel response; motion clarity is "
                "refresh-limited."
            ),
        ),
        limits="As reported",
        region_ids=["drivers"],
        options=[
            CatalogOption(
                id="response",
                name="0.03 ms grey-to-grey",
                summary="Dell's response-time figure, as reported.",
                details=L(
                    standard=(
                        "Grey-to-grey response is "
                        + term("grey-to-grey response", "how long a pixel takes to move between two brightness levels")
                        + ". An emitter "
                        "responds to its drive current directly, with no "
                        "liquid crystal to turn, so the figure is far below "
                        "one frame at either refresh rate."
                    ),
                    novice=(
                        "Response time says how long a pixel takes to change from one "
                        "brightness to another, and grey-to-grey is the usual way of "
                        "measuring it. In an LCD a liquid crystal has to turn to "
                        "change the pixel. Here the pixel is a lamp that follows the "
                        "electric current fed to it, with nothing to turn. Dell's "
                        "reported figure of 0.03 milliseconds is far shorter than the "
                        "time one picture stays on screen, whether the monitor is "
                        "showing 165 or 330 pictures a second."
                    ),
                    expert=(
                        "GtG far below one frame time at 165 or 330 Hz: emitters "
                        "follow drive current directly, with no liquid crystal to turn."
                    ),
                ),
            ),
            CatalogOption(
                id="vrr",
                name="Variable refresh rate",
                summary="FreeSync Premium Pro, G-Sync Compatible and VESA AdaptiveSync, as reported.",
                details=L(
                    standard=(
                        "Variable refresh rate (VRR) lets the monitor show "
                        "each frame when the graphics card finishes it. "
                        "TFTCentral also lists an OLED anti-flicker feature; "
                        "OLEDs can flicker slightly under VRR because "
                        "brightness shifts a little with frame time."
                    ),
                    novice=(
                        "A graphics card does not finish every picture in the same "
                        "amount of time. With variable refresh rate, VRR for short, "
                        "the monitor does not run to a fixed clock. It shows each "
                        "picture when the card has finished it. FreeSync Premium Pro, "
                        "G-Sync Compatible and VESA AdaptiveSync are three badges for "
                        "this ability. TFTCentral also lists an anti-flicker feature. "
                        "OLED screens can flicker slightly when VRR is on, because a "
                        "pixel's brightness shifts a little depending on how long each "
                        "picture is held."
                    ),
                    expert=(
                        "Frame shown when the GPU finishes it. TFTCentral also lists "
                        "an OLED anti-flicker feature, for the brightness shift with "
                        "frame time under VRR."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="care",
        name="Panel care",
        blurb=L(
            standard=(
                "What the monitor does about wear: move the picture a little, "
                "keep count, and compensate when the screen is dark."
            ),
            novice=(
                "The pixels on this screen wear with use, and the ones used "
                "hardest wear fastest. The monitor does three things about it. "
                "It moves the picture a little so that edges do not always "
                "land on the same pixels, it keeps count of how much each part "
                "has been used, and when the screen is dark it measures the "
                "pixels and corrects for the differences."
            ),
            expert=(
                "Wear mitigation: pixel shift, a usage count, and dark-screen "
                "compensation."
            ),
        ),
        limits="Feature names are as reported; timing and behaviour in the twin are its own reading",
        region_ids=["care", "tcon"],
        options=[
            CatalogOption(
                id="pixel-shift",
                name="Pixel shift",
                summary="Nudges the whole image by a few pixels now and then.",
                details=L(
                    standard=(
                        "A static edge that always falls on the same emitters "
                        "wears a sharp line into them. Shifting the image "
                        "spreads that edge over neighbouring pixels. It "
                        "softens outlines; it cannot stop a bright static "
                        "area from wearing faster than a dim moving one. "
                        "Listed for this monitor by TFTCentral."
                    ),
                    novice=(
                        "Picture a bright edge that sits in exactly the same place for "
                        "months. The pixels on one side of it wear and their "
                        "neighbours do not, and a sharp line is left. Pixel shift "
                        "moves the whole picture by a few pixels now and then, so the "
                        "wear at that edge is spread over the pixels beside it and the "
                        "line is blurred. That is all it can do. A bright area that "
                        "stays put will still wear faster than a dim, moving one. "
                        "TFTCentral lists the feature for this monitor."
                    ),
                    expert=(
                        "Spreads a static edge over neighbouring emitters, softening "
                        "outlines. It does not equalise a bright static area against a "
                        "dim moving one. Listed by TFTCentral."
                    ),
                ),
            ),
            CatalogOption(
                id="pixel-refresh",
                name="Pixel refresh (compensation cycle)",
                summary="Measures drift with the screen dark and stores per-pixel corrections.",
                details=L(
                    standard=(
                        "Listed for this monitor by TFTCentral. In the twin "
                        "the cycle runs once, after standby, takes seven "
                        "minutes at 9 W, and resets the uncompensated spread "
                        "to zero while leaving the wear ledger untouched. The "
                        "trigger, the duration and the power are illustrative "
                        "and the twin's reading; Dell's documentation for this "
                        "model was not found."
                    ),
                    novice=(
                        "TFTCentral lists this feature for the monitor. With the "
                        "screen dark, the monitor measures how far its pixels have "
                        "drifted apart and stores a correction for each one, so that "
                        "unevenly worn areas look even again. In the twin the cycle "
                        "runs once, after the monitor goes into standby. It takes "
                        "seven minutes, draws 9 W, and brings the uncorrected "
                        "difference between zones back to zero. It does not undo the "
                        "wear itself: the wear count stays where it was. When the "
                        "cycle starts, how long it takes and what it draws are "
                        "illustrative and the twin's own reading, because Dell's "
                        "documentation for this model was not found."
                    ),
                    expert=(
                        "Listed by TFTCentral. In the twin: one cycle after standby, "
                        "seven minutes at 9 W, uncompensated spread reset to zero, "
                        "wear ledger untouched. Trigger, duration and power are "
                        "illustrative; Dell's documentation was not found."
                    ),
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
        blurb=L(
            standard=(
                "Each emitter ages with the light it has made. Uneven use "
                "makes uneven aging, and that is what burn-in is."
            ),
            novice=(
                "Every pixel ages, and how much depends on how much light it "
                "has made. If some parts of the screen are used harder than "
                "others, they age faster and the screen ends up uneven. That "
                "unevenness is what people call burn-in."
            ),
            expert=(
                "Emitters age with emitted light; differential aging is "
                "burn-in."
            ),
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
                details=L(
                    standard=(
                        "The ledger rewards anything that keeps one area from "
                        "leading: a hidden taskbar, a HUD with some "
                        "transparency, a dark theme, a lower SDR brightness. "
                        "It also rewards leaving the monitor plugged in and "
                        "in standby after use, because the compensation cycle "
                        "needs power and a dark screen."
                    ),
                    novice=(
                        "The twin keeps a ledger, a running count of how much each "
                        "part of the screen has been used. Burn-in comes from one part "
                        "getting far ahead of the rest, so anything that stops that "
                        "helps: hiding the taskbar, making a game's on-screen display "
                        "partly see-through, using a dark theme, or turning the "
                        "brightness down for desktop work. It also helps to leave the "
                        "monitor plugged in and in standby when you finish, and not to "
                        "switch it off at the wall. The compensation cycle runs with "
                        "the screen dark, and it needs power to run."
                    ),
                    expert=(
                        "Anything that stops one area leading the ledger: hidden "
                        "taskbar, HUD transparency, dark theme, lower SDR brightness. "
                        "Leave it in standby on mains so the compensation cycle can "
                        "run."
                    ),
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
                details=L(
                    standard=(
                        "UHBR20 is DisplayPort 2.1's fastest link rate. "
                        "Reported by TFTCentral, Club386 and PC Monitors."
                    ),
                    novice=(
                        "DisplayPort is a video connection between a PC and a monitor, "
                        "and UHBR20 is the fastest speed that version 2.1 of it "
                        "offers: 80 gigabits a second. The full 5K picture at 165 Hz "
                        "from a PC comes in through this socket. Reported by "
                        "TFTCentral, Club386 and PC Monitors."
                    ),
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
                details=L(
                    standard=(
                        "Power sent to a laptop passes through the monitor's "
                        "supply and shows at the wall socket, but it is not "
                        "panel power. The twin's watts leave it out."
                    ),
                    novice=(
                        "When the monitor charges a laptop, that electricity comes "
                        "through the monitor's own power supply, so a meter at the "
                        "wall socket would count it. But it is the laptop using it, "
                        "not the screen. The twin's wattage figures are about the "
                        "panel, so they leave laptop charging out."
                    ),
                    expert=(
                        "Pass-through power shows at the wall but is not panel power; "
                        "the twin's watts exclude it."
                    ),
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
        blurb=L(
            standard=(
                "With no backlight, the panel's draw is an electronics floor "
                "plus whatever light the picture needs."
            ),
            novice=(
                "An LCD's backlight draws much the same power whatever the "
                "picture. This screen has no backlight, so its power has two "
                "parts: a steady amount for the electronics, which the twin "
                "calls the floor, and on top of that whatever the pixels need "
                "to make the light for the picture on screen at the moment."
            ),
            expert=(
                "No backlight: draw is electronics floor plus "
                "picture-dependent emission."
            ),
        ),
        limits="No Dell power figures were found for this model; all watts are illustrative",
        region_ids=["psu"],
        options=[
            CatalogOption(
                id="internal-psu",
                name="Internal power supply",
                summary="No external brick (PC Monitors).",
                details=L(
                    standard=(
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
                    novice=(
                        "The twin's model of the power draw is simple. The electronics "
                        "take about 24 W whenever the panel is running. On top of "
                        "that, the panel takes 0.5 W for every nit of brightness "
                        "averaged over the whole screen. A completely white screen at "
                        "300 nits therefore comes to about 174 W, and a black one to "
                        "24 W. An LCD monitor of this size that is lit from its edges "
                        "would draw nearly the same whatever the picture, because its "
                        "backlight does not know what is on screen. The PhysicsDisplay "
                        "app in this repository models that kind of screen, and the "
                        "mini-LED kind that sits in between, where the backlight is "
                        "where the power goes. All of these wattages are illustrative: "
                        "no Dell power figures were found for this model."
                    ),
                    expert=(
                        "Twin model: 24 W electronics floor while scanning plus 0.5 W "
                        "per screen-average nit, so 174 W full white at 300 nits and "
                        "24 W black. Edge-lit LCD draw is picture-independent; "
                        "PhysicsDisplay models that and the mini-LED case."
                    ),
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
                details=L(
                    standard=(
                        "Other OLED monitors use graphite film behind the "
                        "panel, a heatsink, or a small fan. Nothing read for "
                        "this twin states which the AW3926QW uses, so the map "
                        "draws no cooling part and the engine has no thermal "
                        "term. The limiter is the only heat control the twin "
                        "shows."
                    ),
                    novice=(
                        "Other OLED monitors spread or remove heat in one of three "
                        "ways: a thin film of graphite behind the panel, a metal "
                        "heatsink, or a small fan. Nothing read for this twin says "
                        "which of these the AW3926QW uses. So the map shows no cooling "
                        "part, and the simulation does not calculate temperature. The "
                        "only thing in the twin that controls heat is the brightness "
                        "limiter."
                    ),
                    expert=(
                        "Graphite film, heatsink or fan elsewhere; unstated for the "
                        "AW3926QW. No cooling region drawn, no thermal term in the "
                        "engine; ABL is the only heat control shown."
                    ),
                ),
            ),
        ],
    ),
]
