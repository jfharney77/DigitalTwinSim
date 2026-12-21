"""Pure engine for the Dell UltraSharp 32 6K Monitor (U3224KB): a cable goes
in, then a chair moves back from the panel.

``simulate()`` returns the ten moments as plain data. No FastAPI, no IO, no
timers, no randomness; the frontend owns the playback clock.

Two ledgers, both arithmetic:

* **The link.** The picture is 6144 x 3456 at 60 Hz. Dell's user's guide gives
  its pixel clock (1378.75 MHz), so the uncompressed stream is that clock
  times three samples times the bits per colour: 41.36 Gb/s at 10 bits. A
  link either carries that or the picture is compressed (DSC). The guide's
  own table says which inputs compress; ``link_table()`` sets the arithmetic
  beside it and a test requires the two to agree.
* **The chair.** One pixel subtends ``2 atan(p / 2D)`` at the eye
  (``acuity.py``). The trace moves ``D`` from 300 to 900 mm and reports the
  angle for this panel and for two others Dell sells.

The viewer is in the chair from the first step, so ``resolvable_pixels`` is
geometry on every step and flips exactly once. The durations are illustrative.
"""

from __future__ import annotations

from twinkit.displaytiming import DP14_HBR3, Port

from . import acuity
from .catalog import FACTS, FIFTY_TWO, FOUR_K, ON_WATTS, PANEL_SOURCE, PANELS, THIS
from .leveling import L
from .models import ChairState, Distances, LinkRow, PanelRow, Scaling

DP_WIKI_URL = "https://en.wikipedia.org/wiki/DisplayPort"

WIDTH = int(FACTS["width_px"].value)
HEIGHT = int(FACTS["height_px"].value)
REFRESH_HZ = int(FACTS["refresh_hz"].value)
#: The user's guide's pixel clocks for the native picture, MHz.
CLOCK_60_MHZ = float(FACTS["clock_60_mhz"].value)
CLOCK_30_MHZ = float(FACTS["clock_30_mhz"].value)
CLOCK_MHZ = {60: CLOCK_60_MHZ, 30: CLOCK_30_MHZ}

STANDBY_W = float(FACTS["standby_watts"].value)
ON_W = float(FACTS["on_watts"].value)
MAX_W = float(FACTS["max_watts"].value)

#: DisplayPort 2.x link rates over four lanes, as payload after coding
#: (Wikipedia's DisplayPort article, read 2026-12-19).
DP20_UHBR10 = Port(
    id="dp20-uhbr10", label="DisplayPort 2.x (4 x UHBR10)", kind="dp",
    max_character_rate_hz=0.0, payload_bps=38.69e9, source=DP_WIKI_URL,
)
DP20_UHBR135 = Port(
    id="dp20-uhbr13.5", label="DisplayPort 2.x (4 x UHBR13.5)", kind="dp",
    max_character_rate_hz=0.0, payload_bps=52.22e9, source=DP_WIKI_URL,
)

#: What each input of the trace trains to. Thunderbolt carries DisplayPort 1.4
#: (Dell's page); Mini DisplayPort runs at UHBR13.5 (Dell's guide).
PORT_OF: dict[str, Port] = {"thunderbolt": DP14_HBR3, "mini-dp": DP20_UHBR135}

#: The chair's stops, mm from the panel.
NEAR_MM = 500
DESK_MM = 635   # 25 inches
BACK_MM = 760
SWEEP_MM = (300, 390, NEAR_MM, DESK_MM, BACK_MM, 900)


def stream_gbps(refresh_hz: int = REFRESH_HZ, bits_per_colour: int = 10) -> float:
    """The uncompressed picture on a DisplayPort link, Gb/s: the guide's pixel
    clock, three samples a pixel, this many bits a sample."""
    return CLOCK_MHZ[refresh_hz] * 1e6 * 3 * bits_per_colour / 1e9


def active_gbps(bits_per_colour: int) -> float:
    """The picture's pixels alone, with no blanking, Gb/s (DCI-272's figure)."""
    return WIDTH * HEIGHT * REFRESH_HZ * 3 * bits_per_colour / 1e9


def fits_uncompressed(port: Port, refresh_hz: int, bits_per_colour: int) -> bool:
    return stream_gbps(refresh_hz, bits_per_colour) * 1e9 <= port.payload_bps


def _link(lid: str, label: str, input_: str, port: Port, hz: int, bits: int,
          guide_says: str = "", guide_needs_dsc: bool | None = None) -> LinkRow:
    need = stream_gbps(hz, bits)
    return LinkRow(
        id=lid, label=label, input=input_, link_label=port.label,
        link_gbps=round(port.payload_bps / 1e9, 2), refresh_hz=hz, bits_per_colour=bits,
        stream_gbps=round(need, 2), use_pct=round(100 * need * 1e9 / port.payload_bps, 1),
        fits_uncompressed=fits_uncompressed(port, hz, bits),
        guide_says=guide_says, guide_needs_dsc=guide_needs_dsc,
    )


def link_table() -> list[LinkRow]:
    """Each connection: what the picture needs, what the link carries, and
    what Dell's user's guide lists for it."""
    return [
        _link("tb-60-10", "Thunderbolt 4, 60 Hz, 10 bits", "thunderbolt", DP14_HBR3, 60, 10,
              "6144 x 3456 at 60 Hz (DSC); 1.07 billion colors with DSC", True),
        _link("tb-60-8", "Thunderbolt 4, 60 Hz, 8 bits", "thunderbolt", DP14_HBR3, 60, 8),
        _link("usbc-30-10", "USB-C DisplayPort 1.4 without DSC, 30 Hz", "thunderbolt", DP14_HBR3, 30, 10,
              "USB-C (Alt Mode DP1.4): 6144 x 3456 @ 30Hz", False),
        _link("mdp-60-10", "Mini DisplayPort at UHBR13.5, 60 Hz, 10 bits", "mini-dp", DP20_UHBR135, 60, 10,
              "mDP 2.0 (DSC Disable), mDP to mDP (UHBR 13.5G): 6144 x 3456 @ 60 Hz", False),
        _link("mdp-hbr3-60-10", "Mini DisplayPort to DisplayPort cable at HBR3, 60 Hz", "mini-dp", DP14_HBR3, 60, 10,
              "mDP 2.0 (DSC Disable), mDP to DP (HBR3, 8.1G): 6144 x 3456 @ 30 Hz", True),
        _link("uhbr10-60-10", "What if the link ran at UHBR10, 60 Hz, 10 bits", "mini-dp", DP20_UHBR10, 60, 10),
    ]


def panel_table() -> list[PanelRow]:
    rows = []
    for p in PANELS:
        vanish = acuity.vanish_distance_mm(p.pitch_mm)
        rows.append(PanelRow(
            id=p.id, label=p.label, model=p.model, pitch_mm=p.pitch_mm, ppi=p.ppi,
            megapixels=round(p.megapixels, 2),
            vanish_mm=round(vanish, 1), vanish_in=round(vanish / acuity.MM_PER_INCH, 1),
            ppd_near=round(acuity.pixels_per_degree(p.pitch_mm, NEAR_MM), 1),
            ppd_desk=round(acuity.pixels_per_degree(p.pitch_mm, DESK_MM), 1),
            ppd_back=round(acuity.pixels_per_degree(p.pitch_mm, BACK_MM), 1),
            on_watts=ON_WATTS[p.id],
            watts_per_megapixel=round(ON_WATTS[p.id] / p.megapixels, 2),
            source=PANEL_SOURCE[p.id],
        ))
    return rows


def scaling() -> Scaling:
    return Scaling(
        logical_width=WIDTH // 2, logical_height=HEIGHT // 2, physical_per_logical=4,
        four_k_integer_width=FOUR_K.width_px // 2, four_k_integer_height=FOUR_K.height_px // 2,
        four_k_fractional_width=round(FOUR_K.width_px / 1.5), four_k_fractional_height=round(FOUR_K.height_px / 1.5),
        workspace_ratio=round((WIDTH // 2) * (HEIGHT // 2) / ((FOUR_K.width_px / 1.5) * (FOUR_K.height_px / 1.5)), 2),
        logical_ppd_desk=round(acuity.pixels_per_degree(2 * THIS.pitch_mm, DESK_MM), 1),
    )


def distances() -> Distances:
    return Distances(near_mm=NEAR_MM, desk_mm=DESK_MM, back_mm=BACK_MM, reference_ppd=acuity.REFERENCE_PPD)


_SLEEP = ["psu"]
_PC = ["pc", "gpu-out"]
_TB = _PC + ["cable-tb", "tb-in"]
_MDP = _PC + ["cable-mdp", "mdp-in"]
_PICTURE = ["psu", "edid", "scaler", "panel", "backlight"]
_SEEN = _MDP + _PICTURE + ["viewer"]


def _steps() -> list[dict]:
    return [
        dict(
            phase="standby", label="Monitor on mains, chair pulled in close",
            description=L(
                standard=(
                    "The monitor is in standby at 0.26 W (Dell). Its panel is "
                    "6144 x 3456 pixels, 0.1134 mm apart. A viewer sits 300 mm "
                    "from it, much closer than anyone works. Two questions "
                    "follow: can the cable carry that picture, and can the "
                    "eye see that many pixels?"
                ),
                novice=(
                    "The screen is plugged in and asleep, using a quarter of a "
                    "watt. It has about 21 million dots, each a little over a "
                    "tenth of a millimetre wide. Someone is sitting with their "
                    "eyes 300 mm from it, about a foot, which is closer than "
                    "anyone really works. This page asks two things. Can a "
                    "cable carry a picture with that many dots? And from a "
                    "normal seat, can an eye tell the dots apart at all?"
                ),
                plain=(
                    "The screen is asleep, using a quarter of a watt. It has "
                    "21 million dots, 0.1134 mm apart. A viewer sits 300 mm "
                    "away, closer than normal. Can the cable carry the "
                    "picture, and can the eye see the dots?"
                ),
                technical=(
                    "Standby, 0.26 W (Dell). 6144 x 3456, pitch 0.1134 mm, "
                    "223 ppi. Viewer at 300 mm, square-on. Two ledgers "
                    "follow: link payload against the stream, and angle per "
                    "pixel against one arc minute."
                ),
                expert="Standby 0.26 W. 6144 x 3456, 0.1134 mm. Viewer at 300 mm.",
            ),
            input="none", mm=300, watts=STANDBY_W, duration=1000, cost=1, lit=_SLEEP,
        ),
        dict(
            phase="link_thunderbolt", label="On Thunderbolt 4 the picture is compressed: it needs 41.36 Gb/s and the link carries 25.92",
            description=L(
                standard=(
                    "A laptop plugs in with the Thunderbolt 4 cable. The cable "
                    "carries the picture as DisplayPort 1.4, which holds 25.92 "
                    "Gb/s. The picture at 60 Hz and 10 bits per colour needs "
                    "41.36 Gb/s, and 33.09 even at 8 bits. So the laptop "
                    "compresses it (DSC) and the monitor unpacks it. Dell's "
                    "guide lists this input as 60 Hz with DSC, and 30 Hz "
                    "without."
                ),
                novice=(
                    "A laptop is plugged in with the Thunderbolt cable from "
                    "the box. That one cable also charges the laptop and "
                    "connects the screen's USB sockets. For the picture it "
                    "has room for 25.92 gigabits a second. The full picture, "
                    "60 times a second in a billion colours, needs 41.36. It "
                    "does not fit. So the laptop squeezes the picture before "
                    "sending it and the screen unpacks it. This squeezing is "
                    "called DSC, and it is designed so that you cannot see "
                    "it. Dell's guide says the same: with squeezing, 60 "
                    "pictures a second; without it, 30."
                ),
                plain=(
                    "A laptop plugs in by Thunderbolt. The cable has room for "
                    "25.92 gigabits of picture a second and the full picture "
                    "needs 41.36. The laptop compresses the picture to fit "
                    "and the screen unpacks it. Dell's guide says so too: 60 "
                    "a second with compression, 30 without."
                ),
                technical=(
                    "Thunderbolt 4 upstream, DP 1.4 alternate mode: 4 x HBR3, "
                    "25.92 Gb/s payload. 6144 x 3456 at 60 Hz, pixel clock "
                    "1378.75 MHz (guide): 41.36 Gb/s at 10 bpc, 159.6% of the "
                    "link; 33.09 Gb/s at 8 bpc, 127.7%. DSC required at "
                    "either depth, about 1.6:1 at 10 bpc. Guide: 60 Hz (DSC); "
                    "30 Hz on DP 1.4 without DSC."
                ),
                expert="HBR3 25.92 Gb/s; stream 41.36 (10 bpc), 33.09 (8 bpc). DSC.",
            ),
            input="thunderbolt", mm=300, watts=ON_W, duration=800, cost=4, lit=_TB + _PICTURE,
        ),
        dict(
            phase="link_mini_dp", label="On Mini DisplayPort at UHBR13.5 it is not: 41.36 of 52.22 Gb/s",
            description=L(
                standard=(
                    "The cable is swapped for the Mini DisplayPort cable. "
                    "Dell's guide says this input runs at UHBR13.5, which "
                    "carries 52.22 Gb/s. The same 41.36 Gb/s picture now takes "
                    "79.2% of the link, so it is sent uncompressed at 10 bits. "
                    "The guide lists 60 Hz here with DSC disabled. On a cable "
                    "that only reaches the older HBR3 rate it lists 30 Hz."
                ),
                novice=(
                    "Now the other cable from the box, Mini DisplayPort. "
                    "Dell's guide says this socket runs at a faster speed "
                    "that has room for 52.22 gigabits of picture a second. "
                    "The same picture that did not fit before now fills about "
                    "four fifths of the cable. Nothing has to be squeezed. "
                    "The catch is the cable: with one that only manages the "
                    "older speed, Dell lists 30 pictures a second."
                ),
                plain=(
                    "With the Mini DisplayPort cable the link has room for "
                    "52.22 gigabits a second, by Dell's guide. The 41.36 "
                    "gigabit picture fits in 79.2% of it, uncompressed. On an "
                    "older, slower cable Dell lists 30 pictures a second."
                ),
                technical=(
                    "Mini DP at 4 x UHBR13.5 (guide): 52.22 Gb/s payload after "
                    "128b/132b coding. 41.36 Gb/s is 79.2%: 60 Hz, 10 bpc, no "
                    "DSC, as the guide lists. At UHBR10 (38.69 Gb/s) it would "
                    "be 106.9% and would not fit. mDP to DP at HBR3 without "
                    "DSC: 30 Hz (guide)."
                ),
                expert="UHBR13.5 52.22 Gb/s: 41.36 is 79.2%. Uncompressed 10 bpc.",
            ),
            input="mini-dp", mm=300, watts=ON_W, duration=800, cost=4, lit=_MDP + _PICTURE,
        ),
        dict(
            phase="lean_in", label="At 300 mm a pixel is 1.30 arc minutes wide: the eye can separate them",
            description=L(
                standard=(
                    "Now the chair. At 300 mm one pixel subtends 1.30 arc "
                    "minutes, 46.2 pixels per degree. The usual line for 20/20 "
                    "vision is one arc minute, 60 pixels per degree. This "
                    "close, a 20/20 eye can still tell neighbouring pixels "
                    "apart."
                ),
                novice=(
                    "Now look at the person in the chair. What an eye can "
                    "make out depends on how big a thing looks, and that is "
                    "an angle. From 300 mm, one dot on this screen covers "
                    "1.30 sixtieths of a degree. An eye with normal 20/20 "
                    "sight can separate things about one sixtieth of a degree "
                    "apart. So from this close, single dots can still be "
                    "picked out. A sixtieth of a degree is called an arc "
                    "minute."
                ),
                plain=(
                    "From 300 mm one dot covers 1.30 arc minutes, which are "
                    "sixtieths of a degree. A 20/20 eye separates things about "
                    "one arc minute apart, so this close the dots can still "
                    "be told apart."
                ),
                technical=(
                    "D = 300 mm: theta = 2 atan(0.1134 / 600) = 1.2995 arc "
                    "minutes, 46.17 pixels per degree. Reference: 1 arc "
                    "minute, 60 ppd (20/20). Pixels resolvable."
                ),
                expert="300 mm: 1.30 arcmin, 46.2 ppd. Resolvable.",
            ),
            input="mini-dp", mm=300, watts=ON_W, duration=1500, cost=2, lit=_SEEN,
        ),
        dict(
            phase="pixels_vanish", label="At 390 mm a pixel is one arc minute: the pixels merge",
            description=L(
                standard=(
                    "The chair rolls back to 390 mm, 15.3 inches. One pixel is "
                    "now one arc minute wide, 60 pixels per degree, and a "
                    "20/20 eye stops separating them. Nothing on the panel "
                    "changed. Resolution is an angle, and the distance set it."
                ),
                novice=(
                    "The chair rolls back to 390 mm, a little over 15 inches. "
                    "Now one dot covers one arc minute, right at the limit of "
                    "20/20 sight. From here on, neighbouring dots blend into "
                    "one smooth picture. The screen did not change at all. "
                    "The same dots look smaller because the eye is farther "
                    "away. How sharp a screen is depends on where you sit."
                ),
                plain=(
                    "At 390 mm, about 15 inches, one dot covers one arc "
                    "minute, the limit of 20/20 sight. Past here the dots "
                    "merge. The screen is the same; only the distance changed."
                ),
                technical=(
                    "D* = p / tan(1') = 0.1134 / 0.000290888 = 389.8 mm (15.3 "
                    "in). At 390 mm: 0.9996 arc minutes, 60.0 ppd. No longer "
                    "resolvable to a 20/20 eye."
                ),
                expert="390 mm: 1.00 arcmin, 60 ppd. Threshold.",
            ),
            input="mini-dp", mm=390, watts=ON_W, duration=2000, cost=5, lit=_SEEN,
        ),
        dict(
            phase="arms_length", label="At 500 mm: 77.0 pixels per degree here, 48.1 on a 32-inch 4K panel",
            description=L(
                standard=(
                    "At 500 mm this panel shows 77.0 pixels per degree. A "
                    "32-inch 4K panel, 0.18159 mm a pixel, shows 48.1 from "
                    "the same chair, still under the line: its pixels can be "
                    "separated until 624 mm. Here the 6K panel shows detail "
                    "the 4K panel cannot."
                ),
                novice=(
                    "At 500 mm, about arm's length, this screen fits 77 dots "
                    "into each degree of view. A 4K screen of the same size "
                    "has bigger dots and fits 48.1. That is under the 60 a "
                    "20/20 eye can use, so on the 4K screen you could still "
                    "pick out dots from here. This is the distance where the "
                    "6K screen looks sharper."
                ),
                plain=(
                    "At 500 mm this screen fits 77.0 dots into a degree. A 4K "
                    "screen the same size fits 48.1, under the 60 the eye can "
                    "use, so its dots still show. Here the 6K screen is "
                    "visibly sharper."
                ),
                technical=(
                    "D = 500 mm: 0.7797 arc minutes, 76.95 ppd. U3225QE (0.18159 "
                    "mm): 1.2485 arc minutes, 48.06 ppd, D* = 624.3 mm. "
                    "U5226KW (0.19644 mm): 44.42 ppd, D* = 675.3 mm."
                ),
                expert="500 mm: 77.0 ppd; 4K 48.1; 52-inch 44.4.",
            ),
            input="mini-dp", mm=NEAR_MM, watts=ON_W, duration=1500, cost=2, lit=_SEEN,
        ),
        dict(
            phase="desk", label="At 635 mm the 4K panel passes the line too: 61.0 against 97.7",
            description=L(
                standard=(
                    "At 635 mm, a 25-inch desk distance, the 4K panel reaches "
                    "61.0 pixels per degree and its pixels merge as well. "
                    "This panel is at 97.7. Both are past what a 20/20 eye "
                    "separates, so from a normal desk the extra pixels are "
                    "not seen as pixels. The 52-inch panel, at 56.4, is "
                    "still under the line."
                ),
                novice=(
                    "At 635 mm, which is 25 inches and a common desk distance, "
                    "the 4K screen reaches 61 dots to the degree. Its dots "
                    "have now merged too. This screen is at 97.7. Both are "
                    "past what a 20/20 eye can separate. So from a normal "
                    "seat you cannot see the extra dots of 6K as dots. Dell's "
                    "big 52-inch screen, with larger dots still, is at 56.4 "
                    "and has not quite got there."
                ),
                plain=(
                    "At 635 mm, a 25-inch desk distance, the 4K screen reaches "
                    "61.0 dots to the degree and this one 97.7. Both are past "
                    "the eye's limit, so the extra dots of 6K are not seen as "
                    "dots. The 52-inch screen is at 56.4, just under."
                ),
                technical=(
                    "D = 635 mm: 0.6139 arc minutes, 97.73 ppd. U3225QE "
                    "0.9831 arc minutes, 61.03 ppd (past D* = 624.3 mm). "
                    "U5226KW 1.0635 arc minutes, 56.42 ppd."
                ),
                expert="635 mm: 97.7 ppd; 4K 61.0; 52-inch 56.4.",
            ),
            input="mini-dp", mm=DESK_MM, watts=ON_W, duration=2000, cost=4, lit=_SEEN,
        ),
        dict(
            phase="lean_back", label="At 760 mm all three are past the line",
            description=L(
                standard=(
                    "Leaning back to 760 mm, the 52-inch panel passes 60 "
                    "pixels per degree as well, at 67.5. This panel is at "
                    "117.0, nearly twice what the reference eye resolves, and "
                    "the 4K panel at 73.0."
                ),
                novice=(
                    "Lean back to 760 mm, about 30 inches. Now all three "
                    "screens are past the limit: this one at 117 dots to the "
                    "degree, the 4K screen at 73 and the 52-inch screen at "
                    "67.5. From here none of them shows its dots to a 20/20 "
                    "eye."
                ),
                plain=(
                    "At 760 mm all three screens are past the eye's limit: "
                    "117.0 dots to the degree here, 73.0 on the 4K screen "
                    "and 67.5 on the 52-inch."
                ),
                technical=(
                    "D = 760 mm: 0.5129 arc minutes, 116.97 ppd. U3225QE "
                    "73.05 ppd. U5226KW 67.52 ppd (past D* = 675.3 mm)."
                ),
                expert="760 mm: 117.0, 73.0, 67.5 ppd.",
            ),
            input="mini-dp", mm=BACK_MM, watts=ON_W, duration=1500, cost=2, lit=_SEEN,
        ),
        dict(
            phase="far", label="At 900 mm: 138.5 pixels per degree, more than twice the line",
            description=L(
                standard=(
                    "At 900 mm this panel is at 138.5 pixels per degree. One "
                    "arc minute is a convention for 20/20 vision. Many eyes "
                    "do better, and fine edges can show at higher densities, "
                    "so treat 60 as a reference line and not a verdict."
                ),
                novice=(
                    "At 900 mm, about three feet, this screen packs 138.5 "
                    "dots into each degree, more than twice what the 20/20 "
                    "rule says an eye can use. That rule is a rough guide. "
                    "Plenty of people see better than 20/20, and the eye is "
                    "good at noticing jagged edges. So the 60 line is a "
                    "reference point, and people will differ around it."
                ),
                plain=(
                    "At 900 mm this screen is at 138.5 dots to the degree, "
                    "over twice the 20/20 line. That line is a rough guide: "
                    "many eyes do better, and jagged edges show at higher "
                    "densities."
                ),
                technical=(
                    "D = 900 mm: 0.4332 arc minutes, 138.52 ppd. The 1 arc "
                    "minute criterion is the 6/6 reference; typical corrected "
                    "acuity is better, and vernier cues exceed it."
                ),
                expert="900 mm: 138.5 ppd. 60 ppd is a convention.",
            ),
            input="mini-dp", mm=900, watts=ON_W, duration=1500, cost=2, lit=_SEEN,
        ),
        dict(
            phase="scaling", label="Back at the desk: at 2x scaling, a 3072 x 1728 desktop with four pixels to the dot",
            description=L(
                standard=(
                    "Back at 635 mm. If the pixels cannot be seen, what does "
                    "6K buy? At 2x scaling the desktop is 3072 x 1728 and "
                    "every logical pixel is drawn from four physical ones. A "
                    "4K panel at 2x has 1920 x 1080; to get 2560 x 1440 it "
                    "must scale by 1.5, which is not a whole number. This "
                    "panel's desktop is 1.44 times that one, at whole-number "
                    "scaling. It draws 56.73 W doing it (Dell)."
                ),
                novice=(
                    "Back at the normal desk distance. If you cannot see the "
                    "extra dots, what are they for? Computers draw text and "
                    "buttons at double size on dense screens, so they are big "
                    "enough to read. On this screen that leaves a desktop of "
                    "3,072 by 1,728, and each dot of that desktop is made "
                    "from four real dots, which keeps letter edges clean. A "
                    "4K screen at double size has room for only 1,920 by "
                    "1,080. To get more room it has to scale by one and a "
                    "half, which never lines up exactly with the real dots. "
                    "So 6K gives more room and cleaner text at once."
                ),
                plain=(
                    "Back at the desk. At double-size drawing this screen "
                    "gives a 3,072 by 1,728 desktop, four real dots to each "
                    "desktop dot. A 4K screen at double size gives 1,920 by "
                    "1,080, or 2,560 by 1,440 at one-and-a-half times, which "
                    "does not line up with its dots. This desktop is 1.44 "
                    "times that one."
                ),
                technical=(
                    "2x: 3072 x 1728 logical, 2 x 2 physical per logical "
                    "pixel, 48.9 logical pixels per degree at 635 mm. 4K: "
                    "1920 x 1080 at 2x; 2560 x 1440 at 1.5x (non-integer). "
                    "Area ratio 1.44. On mode 56.73 W, 2.67 W per megapixel."
                ),
                expert="2x: 3072 x 1728, 1.44x a 1.5x-scaled 4K. 56.73 W.",
            ),
            input="mini-dp", mm=DESK_MM, watts=ON_W, duration=2000, cost=3, lit=_SEEN,
        ),
    ]


def simulate() -> list[ChairState]:
    """The cable and the chair as pure data."""
    states: list[ChairState] = []
    elapsed = 0
    for i, s in enumerate(_steps()):
        elapsed += s["duration"]
        port = PORT_OF.get(s["input"])
        need = stream_gbps(REFRESH_HZ, 10) if port else 0.0
        mm = s["mm"]
        states.append(
            ChairState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=list(s["lit"]),
                input=s["input"],
                link_gbps=round(port.payload_bps / 1e9, 2) if port else 0.0,
                stream_gbps=round(need, 2),
                stream_pct_of_link=round(100 * need * 1e9 / port.payload_bps, 1) if port else 0.0,
                compressed_on_this_input=(
                    "n/a" if not port else "no" if fits_uncompressed(port, REFRESH_HZ, 10) else "yes"
                ),
                refresh_hz=REFRESH_HZ if port else 0,
                bits_per_colour=10 if port else 0,
                viewer_distance_mm=mm,
                arcmin_per_pixel=round(acuity.arcmin_per_pixel(THIS.pitch_mm, mm), 4),
                pixels_per_degree=round(acuity.pixels_per_degree(THIS.pitch_mm, mm), 2),
                ppd_four_k=round(acuity.pixels_per_degree(FOUR_K.pitch_mm, mm), 2),
                ppd_fifty_two=round(acuity.pixels_per_degree(FIFTY_TWO.pitch_mm, mm), 2),
                resolvable_pixels=acuity.resolvable(THIS.pitch_mm, mm),
                resolvable_four_k=acuity.resolvable(FOUR_K.pitch_mm, mm),
                resolvable_fifty_two=acuity.resolvable(FIFTY_TWO.pitch_mm, mm),
                wall_watts=s["watts"],
                elapsed_ms=elapsed,
                cycle_cost=s["cost"],
            )
        )
    return states
