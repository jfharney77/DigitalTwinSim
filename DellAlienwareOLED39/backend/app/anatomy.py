"""Monitor map for the Alienware 39 5K OLED (AW3926QW), annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 64 coordinate space that the frontend renders as SVG.
Geometry is stylized: a mental model of where the light and the watts come
from, not a teardown (project scope guardrail).

The drawing makes the twin's argument in space. The panel fills the top of
the map as twelve identical pixel zones, three rows of four, tiling it with
no gaps: twelve samples of an array of 11,059,200 emitters. Nothing is drawn
behind or around them that makes light, because nothing does: there is no
backlight region and no ``backlight`` kind. Directly under the panel runs the
strip of row and column drivers, and below that the electronics in signal
order: inputs, scaler, timing controller, the panel-care logic beside it,
the USB hub and the power supply. The static HUD of the session lives in the
bottom-left zone, a corner, where a game puts one.
"""

from __future__ import annotations

from .leveling import L
from .models import MonitorAnatomy, PanelRegion, SourceLink, Stat

ROWS = 3
COLS = 4
PANEL_X, PANEL_Y = 4.0, 4.0
ZONE_W, ZONE_H = 23.0, 12.0

_ZONE_DESC = (
    "One twelfth of the pixel array: about 920,000 of the panel's 11,059,200 "
    "pixels. Every pixel here is its own emitter, a stack of organic "
    "light-emitting layers under red, green and blue stripes, driven by its "
    "own transistors. The zone is lit in the trace exactly when its pixels "
    "are emitting, its power is the light it makes and nothing else, and its "
    "wear counter adds the luminance it delivered times the hours it held "
    "it. Twelve zones is the twin's sampling; the real panel accounts for "
    "itself pixel by pixel."
)

_HUD_ZONE_DESC = (
    "The bottom-left twelfth of the pixel array, and the zone where the "
    "session's static HUD (heads-up display: health bar, mini-map) sits. It "
    "is built exactly like the other eleven. It differs only in what it is "
    "asked to show: a bright picture that does not move. In the trace it "
    "ends the session with roughly four times the wear of the least-worn "
    "zone, which is the burn-in mechanism shown as arithmetic."
)

_ROW_NAME = {1: "top", 2: "middle", 3: "bottom"}


def _zone(r: int, c: int) -> PanelRegion:
    rid = f"px-r{r}c{c}"
    hud = rid == "px-r3c1"
    return PanelRegion(
        id=rid,
        kind="pixels",
        label="Pixels · HUD corner" if hud else f"Pixels · {_ROW_NAME[r]} {c}",
        x=PANEL_X + ZONE_W * (c - 1),
        y=PANEL_Y + ZONE_H * (r - 1),
        w=ZONE_W,
        h=ZONE_H,
        description=_HUD_ZONE_DESC if hud else _ZONE_DESC,
    )


ANATOMY = MonitorAnatomy(
    id="aw3926qw",
    name="Alienware 39 5K OLED Gaming Monitor · AW3926QW",
    vendor="Dell Technologies (Alienware) · panel by LG Display",
    form_factor="39-inch 21:9 ultrawide, 1500R curve, glossy",
    generation="RGB-stripe tandem OLED (LG Display 4th-generation tandem WOLED)",
    year=2026,
    width=100,
    height=64,
    overview=L(
        novice=(
            "This is a large curved gaming monitor from Alienware, Dell's "
            "gaming brand: 39 inches across, shown at the Computex trade "
            "show in mid-2026 and on sale since late summer at $1,099.99 in "
            "the United States. Its screen is an OLED. In most flat "
            "screens a sheet of lamps at the back, the backlight, glows "
            "whenever the screen is on, and a layer in front blocks the "
            "light where the picture is dark. An OLED has no such sheet. "
            "Each of its eleven million pixels is a tiny lamp of its own, "
            "which is why the map above shows the screen as twelve zones of "
            "pixels with nothing behind them. Two things follow. A black "
            "pixel is simply off, so dark pictures cost almost nothing and "
            "bright ones cost a lot. And each lamp wears a little with the "
            "light it makes, so the monitor keeps track and spends time, "
            "with the screen dark, evening things out. The wattages and "
            "wear figures in this twin are illustrative; the resolution, "
            "refresh rates and brightness figures are the reported ones."
        ),
        plain=(
            "The Alienware 39 5K OLED (AW3926QW) is a 39-inch curved "
            "ultrawide monitor, unveiled at Computex 2026 and on sale in "
            "the US since late August 2026 at $1,099.99. It shows "
            "5120 x 2160 at 165 Hz, or 2560 x 1080 at up to 330 Hz in its "
            "dual mode. The panel is an OLED (organic light-emitting "
            "diode) from LG Display, so every one of its 11,059,200 pixels "
            "makes its own light and there is no backlight. Panel power "
            "therefore follows the picture: black costs nothing, a full "
            "white screen costs the most, and a brightness limiter keeps "
            "full white well below the 1,300-nit peak that small "
            "highlights reach. The same light that costs power also wears "
            "the pixel that made it, so the monitor counts usage, shifts "
            "the image slightly, and runs a compensation cycle when the "
            "screen is off. Watts and wear rates here are illustrative."
        ),
        standard=(
            "The Alienware 39 5K OLED Gaming Monitor (AW3926QW) is a "
            "39-inch, 1500R curved, 21:9 monitor unveiled at Computex 2026 "
            "and on sale since late August 2026 in the US at $1,099.99 "
            "(September in the UK and Europe). It shows 5120 x 2160 at "
            "165 Hz, with a dual mode of 2560 x 1080 at up to 330 Hz. Dell "
            "calls the panel an RGB-stripe tandem OLED; TFTCentral "
            "identifies it as LG Display's 4th-generation tandem WOLED, a "
            "four-stack emitter with red, green and blue stripes and no "
            "white subpixel. Tandem means the light-making layers are "
            "stacked, so each works less hard for a given brightness. The "
            "one idea of this twin is older than any of that: every pixel "
            "is its own light. There is no backlight, so the map shows "
            "twelve pixel zones with nothing behind them, panel power is "
            "an electronics floor plus a sum over lit pixels, and black "
            "costs nothing. Peak brightness of 1,300 nits is reported for "
            "a 1.5% to 3% window; a brightness limiter holds a full white "
            "screen far lower. The price is wear: an emitter ages with the "
            "light it has made, so the monitor keeps a ledger, shifts the "
            "image by a few pixels, and runs a compensation cycle with the "
            "screen dark. Dell covers burn-in under a three-year warranty. "
            "Watts, the limiter's shape and wear rates are illustrative."
        ),
        technical=(
            "AW3926QW: 39-inch 1500R 21:9, 5120 x 2160 at 165 Hz, dual "
            "mode 2560 x 1080 at 330 Hz, ~143 PPI, 0.03 ms GtG, DisplayHDR "
            "True Black 500, 99% DCI-P3 (reported). LG Display 4th-gen "
            "four-stack tandem WOLED with RGB-stripe subpixels, no white "
            "subpixel (TFTCentral). 1,300 nits peak at 1.5-3% APL, 300 "
            "nits typical SDR. Self-emissive: backlightWatts = 0 on every "
            "step; panel W = electronics floor + 0.5 W per average nit "
            "(illustrative). ABL as a fixed point on delivered average "
            "luminance; curve ends reported, interior illustrative. Wear "
            "ledger in nit-hours per zone, linear (illustrative), closing "
            "against emission energy. Compensation only on a dark panel. "
            "US $1,099.99, on sale since late August 2026."
        ),
        expert=(
            "39-inch 5K2K 165 Hz / FHD 330 Hz, LGD 4-stack tandem WOLED, "
            "RGB stripe. No BLU: P = floor + k x APL. 1,300 nits at "
            "1.5-3%, ABL to 300 full-field. Wear ledger closes against "
            "emission Wh. On sale, $1,099.99."
        ),
    ),
    regions=[
        *[_zone(r, c) for r in range(1, ROWS + 1) for c in range(1, COLS + 1)],
        PanelRegion(
            id="drivers", kind="drive", label="Row and column drivers",
            x=4, y=41, w=92, h=3,
            description=(
                "The driver chips bonded along the panel's edge. Row (gate) "
                "drivers select one line of pixels at a time; column "
                "(source) drivers set the current each pixel on that line "
                "will hold until the next frame. Because every pixel is "
                "driven individually, a dark pixel is given no current at "
                "all, which is the electrical form of black costing "
                "nothing. The strip is drawn spanning the full width of "
                "the panel because every column needs a channel. The same "
                "drivers carry the sensing during the compensation cycle."
            ),
        ),
        PanelRegion(
            id="input", kind="input", label="Video inputs",
            x=4, y=49, w=14, h=12,
            description=(
                "One DisplayPort 2.1 input at UHBR20, the 80 Gbit/s link "
                "rate, two HDMI 2.1 inputs (one with eARC), and a USB-C "
                "port that carries DisplayPort video (as reported by "
                "TFTCentral and Club386). 5120 x 2160 at 165 Hz with "
                "10-bit colour is about 1.8 billion pixels a second, which "
                "is why the DisplayPort link is the fast kind."
            ),
        ),
        PanelRegion(
            id="scaler", kind="scaler", label="Scaler",
            x=19.6, y=49, w=14, h=12,
            description=(
                "The scaler takes whatever the source sends and fits it to "
                "the panel's fixed grid of 5120 x 2160 emitters. In the "
                "dual mode the source sends 2560 x 1080 at up to 330 Hz. "
                "Both dimensions divide by exactly two, so the twin reads "
                "the mode as each incoming pixel being shown by a 2 x 2 "
                "block of emitters. That is the twin's reading; Dell has "
                "not published how the mode is implemented. The monitor "
                "also offers emulated 24.5-inch and 27-inch esports sizes "
                "(reported by TFTCentral), which light only part of the "
                "panel."
            ),
        ),
        PanelRegion(
            id="tcon", kind="tcon", label="Timing controller",
            x=35.2, y=49, w=14, h=12,
            description=(
                "The timing controller turns each frame into per-pixel "
                "drive values and clocks the drivers. In an OLED it also "
                "carries the automatic brightness limiter: it adds up how "
                "much light the frame would make and lowers the ceiling "
                "for every pixel as that total rises, so panel power and "
                "heat stay inside a budget. That is why 1,300 nits is "
                "available to a small highlight and not to a full white "
                "screen. Per-pixel compensation values are applied here "
                "too."
            ),
        ),
        PanelRegion(
            id="care", kind="care", label="Panel care",
            x=50.8, y=49, w=14, h=12,
            description=(
                "The panel-care logic, drawn beside the timing controller "
                "it works through. Coverage of this monitor lists pixel "
                "shift (nudging the whole image by a few pixels so static "
                "edges do not sit on the same emitters), pixel refresh (a "
                "compensation cycle that measures drift and stores "
                "corrections), and an AI-based personalised algorithm that "
                "predicts pixel usage. The twin models the first two and "
                "a wear ledger; when the cycle triggers and how long it "
                "takes are the twin's reading, and the algorithm is not "
                "modelled. Whether this model has a fan, a graphite sheet "
                "or another heat spreader was not found in anything Dell "
                "has published, so no cooling part is drawn."
            ),
        ),
        PanelRegion(
            id="hub", kind="hub", label="USB hub · KVM",
            x=66.4, y=49, w=14, h=12,
            description=(
                "The USB side of the monitor: a USB-C port with 90 W power "
                "delivery for a laptop, a second USB-C port at 15 W, two "
                "USB-A ports, and a built-in KVM switch (keyboard, video, "
                "mouse) that shares connected devices between two "
                "computers (as reported). Power passed through to a laptop "
                "is not panel power, and the twin's watts leave it out."
            ),
        ),
        PanelRegion(
            id="psu", kind="power", label="Power supply",
            x=82, y=49, w=14, h=12,
            description=(
                "The internal AC power supply (PC Monitors reports an "
                "internal converter and no external brick). It is the "
                "only part awake in soft-off and standby, and it has to "
                "stay plugged in for the compensation cycle to run after "
                "the screen goes dark. Dell's power figures for this model "
                "were not found; every wattage in the twin is "
                "illustrative."
            ),
        ),
    ],
    stats=[
        Stat(label="Status", value="On sale: US late August 2026, UK and Europe from 8 September 2026 (TFTCentral)"),
        Stat(label="Price", value="US $1,099.99 · UK £999 · Europe €1,149 (Dell listings, as reported)"),
        Stat(label="Panel", value="39-inch 21:9, 1500R curve, glossy; RGB-stripe tandem OLED from LG Display"),
        Stat(label="Native mode", value="5120 x 2160 at 165 Hz, about 143 PPI"),
        Stat(label="Dual mode", value="2560 x 1080 at up to 330 Hz"),
        Stat(label="Peak brightness (small highlight)", value="1,300 nits at a 1.5% to 3% window (reported)"),
        Stat(label="Typical SDR brightness", value="300 nits (reported)"),
        Stat(label="Response time", value="0.03 ms grey-to-grey (Dell's figure, as reported)"),
        Stat(label="HDR", value="DisplayHDR True Black 500, Dolby Vision, HDR10 (reported)"),
        Stat(label="Inputs", value="DisplayPort 2.1 UHBR20 · 2x HDMI 2.1 · USB-C with 90 W"),
        Stat(label="Burn-in cover", value="Three-year warranty including burn-in (reported)"),
        Stat(label="Backlight", value="None"),
        Stat(label="Power figures", value="Not found for this model; the twin's watts are illustrative"),
    ],
    sources=[
        SourceLink(
            label="TFTCentral — Dell release the Alienware AW3926QW (panel: LG Display 4th-gen four-stack tandem WOLED, RGB stripe; 1,300 nits at 1.5% APL; pixel refresh, pixel shift, AI algorithm; ports)",
            url="https://tftcentral.co.uk/news/dell-release-the-alienware-aw3926qw-with-a-glossy-39-ultrawide-woled-panel-and-rgb-stripe",
        ),
        SourceLink(
            label="TFTCentral — AW3926QW available to buy in the US, UK and Europe (US $1,099.99 from end of August 2026; £999 and €1,149 from 8 September)",
            url="https://tftcentral.co.uk/news/alienwares-aw3926qw-available-to-buy-now-in-us-uk-and-european-pricing-also-confirmed",
        ),
        SourceLink(
            label="Notebookcheck — AW3926QW launches globally (prices, 300 nits SDR, 1,300 nits HDR, 99% DCI-P3)",
            url="https://www.notebookcheck.net/Alienware-AW3926QW-39-inch-OLED-monitor-launches-globally-with-RGB-stripe-tandem-OLED-tech.1394385.0.html",
        ),
        SourceLink(
            label="PC Monitors — Dell Alienware AW3926QW (1,300 cd/m² at 3% APL, internal power converter, ports)",
            url="https://pcmonitors.info/dell/dell-alienware-aw3926qw-165hz-5k-oled-ultrawide/",
        ),
        SourceLink(
            label="PCWorld — Alienware's new 39-inch OLED monitor (Computex announcement, three-year burn-in warranty, launch regions)",
            url="https://www.pcworld.com/article/3151419/alienwares-new-39-inch-oled-monitor-is-a-glorious-ultrawide-monster.html",
        ),
        SourceLink(
            label="Club386 — Alienware reveals 39in 5K2K OLED monitor (ports, 143 PPI, personalised algorithm, True Black 500)",
            url="https://www.club386.com/?p=145425",
        ),
        SourceLink(
            label="Jon Peddie Research — Dell 39-inch HDR OLED review (October 2026: price, dual mode, peak applies to a small image area)",
            url="https://www.jonpeddie.com/reviews/dell-39-inch-hdr-oled-beauty/",
        ),
    ],
)


SESSION_INTRO_TITLE = L(
    novice="One evening of games on a screen where every pixel is a lamp",
    plain="A gaming session on an OLED, pixel zone by pixel zone",
    standard="A gaming session: every pixel is its own light",
    technical="AW3926QW session trace: emission, limiter, wear, compensation",
    expert="AW3926QW session trace",
)

SESSION_INTRO = L(
    novice=(
        "Follow this monitor through one evening. It starts switched off, "
        "shows a dark night scene, then a blinding white one, switches to "
        "its fast mode for a shooter, runs three hours of a game with a "
        "health bar stuck in one corner, and then goes dark and looks after "
        "itself. The screen has no lamp sheet behind it. Every pixel is its "
        "own lamp, so watch three things as you play: backlight watts, which "
        "stays at zero the whole time; the light-making power, which rises "
        "and falls with how bright the picture is; and the wear counters, "
        "which only climb for the parts of the screen that are lit, and "
        "climb fastest in the corner with the health bar."
    ),
    plain=(
        "Follow the AW3926QW through one session. The panel is an OLED, so "
        "there is no backlight and each pixel makes its own light. A dark "
        "scene costs a few watts of emission; a full white one costs about "
        "150 W and is dimmed by the brightness limiter; the 330 Hz mode "
        "changes how pixels are addressed and not how much light they make; "
        "a static HUD wears one zone faster than the rest; and with the "
        "screen dark the monitor runs a compensation cycle. Watch backlight "
        "watts read zero on every step, and the wear ledger grow only where "
        "the screen is lit. Watts and wear rates are illustrative."
    ),
    standard=(
        "Follow the AW3926QW through one gaming session. The panel is an "
        "OLED: no backlight, and each of its 11,059,200 pixels is its own "
        "emitter. So a dark scene needs about 12 W of light-making power "
        "and a full white one about 150 W, which the brightness limiter "
        "holds to 300 nits because the 1,300-nit peak is for small "
        "highlights. The 330 Hz mode addresses a quarter of the pixels "
        "twice as often and changes nothing about the light. A static HUD "
        "then wears one zone about four times as fast as the rest, and "
        "with the screen dark the compensation cycle runs. Watch backlight "
        "watts read zero on every step, emission follow the picture, and "
        "the wear ledger close against the energy emitted. Watts, the "
        "limiter's shape and wear rates are illustrative."
    ),
    technical=(
        "Session trace: soft-off, dark scene (APL ~2%, 1,300-nit "
        "highlight), full-field white under ABL (300 nits), FHD-330 dual "
        "mode, 3 h static HUD, standby, compensation. backlightWatts = 0 "
        "throughout; panel W = floor + 0.5 W per average nit; wear in "
        "nit-hours per zone, emission Wh = 0.5 x mean zone wear. "
        "Illustrative watts and rates."
    ),
    expert=(
        "Off, dark, white (ABL), FHD-330, static HUD, standby, compensation. "
        "No BLU; emission tracks APL; wear ledger closes."
    ),
)
