"""Pure engine for the Alienware 27 4K QD-OLED (AW2725Q) twin.

``simulate()`` is one pan across the glass that speeds up from standing still
to 600 mm a second over one illustrative minute, watched on two monitors at
once: the AW2725Q (3840 x 2160 at 240 Hz) and its sibling the AW2725D
(2560 x 1440 at 280 Hz). No FastAPI, no IO, no timers, no randomness; the
frontend owns the playback clock.

A step authors only a speed. Everything else is computed with ``detail``:
the movement per frame, the finest detail on each panel, what sets it, and
which panel is finer. That last call is made twice, once from
``max(pitch, speed / refresh)`` and once from the crossover speed alone, and
``wrong_calls`` counts the steps on which the two disagree. It is the hero
counter and it reads 0.

The pixel pitches, resolutions and refresh rates are Dell's (``profiles``).
The model of blur (an eye that follows the object across a frame that is
held) is this twin's, as are the speeds chosen and the duration of each step.
The link table's pixel clock is Dell's for the AW2725D and an estimate for
the AW2725Q, whose guide was not read; each row says which.
"""

from __future__ import annotations

from . import detail, link
from .leveling import L
from .models import LinkRow, PanelRow, PanState
from .profiles import AW2725D, AW2725Q, FACTS

Q, D = AW2725Q, AW2725D

#: The speeds the trace visits, derived from Dell's figures, mm a second.
Q_THRESHOLD = detail.threshold_speed_mm_s(Q)          # 36.72
D_THRESHOLD = detail.threshold_speed_mm_s(D)          # 64.176
CROSSOVER = detail.crossover_speed_mm_s(Q, D)         # 55.008
ONE_WIDTH = Q.width_mm                                # 587.52 mm, so mm/s too
END_SPEED = 600.0

STILL_RATIO = D.pitch_mm / Q.pitch_mm                 # 1.498
FAST_BLUR_RATIO = detail.fast_blur_ratio(Q, D)        # 280 / 240
PIXEL_RATIO = detail.active_pixels_per_s(Q) / detail.active_pixels_per_s(D)

#: Dell's own pixel clock for the AW2725D's 280 Hz mode (its guide, a mirror).
D_GUIDE_CLOCK_MHZ = float(FACTS["d_clock_mhz"].value)

_PICTURE = ["gpu", "cable-dp", "dp-in", "receiver", "backplane", "blue-layer", "qd-layer", "film", "psu"]
_NAME = {"a": Q.id, "b": D.id, "tie": "tie"}


def panel_rows() -> list[PanelRow]:
    """Both monitors: Dell's figures and what follows from them."""
    return [
        PanelRow(
            id=p.id, model=p.model, name=p.name, width_px=p.width_px, height_px=p.height_px,
            hz=p.hz, pitch_mm=p.pitch_mm, ppi=p.ppi,
            width_mm=round(p.width_mm, 2),
            arcminute_mm=round(detail.arcminute_distance_mm(p), 1),
            threshold_mm_s=round(detail.threshold_speed_mm_s(p), 3),
            motion_at_one_width_mm=round(detail.motion_mm_per_frame(p.width_mm, p.hz), 3),
            pixels_per_s=detail.active_pixels_per_s(p),
            operating_w=p.operating_w, max_w=p.max_w, price_usd=p.price_usd, url=p.url,
        )
        for p in (Q, D)
    ]


#: The pixel clocks the link table is worked under: (panel, basis, label,
#: whether it is an estimate, MHz).
def clocks() -> list[tuple[str, str, str, bool, float]]:
    return [
        (Q.id, "rb2", "Estimate: reduced blanking, 80-pixel blank", True,
         link.cvt_rb(Q.width_px, Q.height_px, Q.hz, link.H_BLANK_RB2)),
        (Q.id, "rb1", "Estimate: reduced blanking, 160-pixel blank", True,
         link.cvt_rb(Q.width_px, Q.height_px, Q.hz, link.H_BLANK_RB1)),
        (D.id, "guide", "Dell's guide (a retailer's copy)", False, D_GUIDE_CLOCK_MHZ),
        (D.id, "rb2", "Estimate: reduced blanking, 80-pixel blank", True,
         link.cvt_rb(D.width_px, D.height_px, D.hz, link.H_BLANK_RB2)),
    ]


_DELL_SAYS = {
    (Q.id, "dp14"): "Dell lists DSC on this port",
    (Q.id, "hdmi21"): "Dell lists FRL, HDR and VRR, and does not say how 240 Hz is carried",
    (D.id, "dp14"): "Dell lists DSC on this port, and its guide offers the DSC setting on this input only",
    (D.id, "hdmi21"): "Dell lists 280 Hz at 10 bit over FRL",
}


def link_rows() -> list[LinkRow]:
    """Each mode's full-colour stream against each port, uncompressed and at
    DSC's largest ratio. Arithmetic; what Dell says is beside it."""
    rows = []
    for panel, basis, label, estimate, clock in clocks():
        for r in link.fit_table(clock):
            rows.append(LinkRow(
                id=f"{panel}-{basis}-{r['port']}-{r['bits_per_colour']}",
                panel=panel, clock_basis=basis, clock_label=label, clock_is_estimate=estimate,
                clock_mhz=round(clock, 2),
                port=r["port"], port_label=link.PORT_LABEL[r["port"]],
                bits_per_colour=r["bits_per_colour"],
                gbps=round(r["gbps"], 2), capacity_gbps=r["capacity_gbps"],
                share=round(r["share"], 3), fits=r["fits"],
                max_bits_per_pixel=round(link.max_bits_per_pixel(clock, r["port"]), 1),
                gbps_at_dsc_max=round(r["gbps_at_dsc_max"], 2), fits_with_dsc=r["fits_with_dsc"],
                dell_says=_DELL_SAYS[(panel, r["port"])],
            ))
    return rows


def _steps() -> list[dict]:
    return [
        dict(
            phase="still", speed=0.0, duration=6000,
            label="Standing still: the 4K panel's pixel is two thirds the size",
            description=L(
                standard=(
                    "Nothing on screen is moving. Each panel shows detail down to one pixel: 0.153 mm "
                    "on the AW2725Q and 0.2292 mm on the AW2725D (Dell). The 4K panel is 1.5 times "
                    "finer. It also asks the graphics card for 1,990,656,000 pixels a second against "
                    "1,032,192,000, which is 1.93 times as many."
                ),
                novice=(
                    "The picture is not moving. Both screens are the same size, but one is cut into "
                    "smaller dots. On the 4K screen a dot is 0.153 millimetres across. On the other "
                    "screen it is 0.2292 millimetres. Smaller dots show finer detail, so the 4K screen "
                    "shows detail one and a half times finer. There is a price: the computer has to "
                    "work out almost twice as many dots every second for the 4K screen, 1.99 billion "
                    "against 1.03 billion."
                ),
                plain=(
                    "With the picture still, each screen shows detail as small as one of its pixels: "
                    "0.153 mm on the 4K screen and 0.2292 mm on the other. The 4K screen is 1.5 times "
                    "finer. The computer has to fill 1.93 times as many pixels a second to drive it."
                ),
                technical=(
                    "Static image. Detail is pitch-limited on both: 0.153 mm (166 PPI) against "
                    "0.2292 mm (111 PPI), a ratio of 0.668. Source load is 3840 x 2160 x 240 = "
                    "1,990,656,000 px/s against 2560 x 1440 x 280 = 1,032,192,000 px/s, 1.93 to 1."
                ),
                expert="0 mm/s: 0.153 vs 0.2292 mm, pitch-limited. 1.99 vs 1.03 Gpx/s.",
            ),
        ),
        dict(
            phase="slow", speed=20.0, duration=6000,
            label="A slow pan at 20 mm/s: nothing changes yet",
            description=L(
                standard=(
                    "An object crosses the glass at 20 mm a second, about one screen width in half a "
                    "minute. In one frame it moves 0.083 mm on the 4K panel and 0.071 mm on the QHD "
                    "panel, less than a pixel on either. Both still show their pixels, and the 4K "
                    "panel is still 1.5 times finer."
                ),
                novice=(
                    "Now something drifts slowly across the screen, at 20 millimetres a second. It "
                    "would take about half a minute to cross. A screen does not show motion smoothly: "
                    "it shows a still picture, holds it, then shows the next one. The 4K screen shows "
                    "240 pictures a second and the other shows 280. Between one picture and the next "
                    "the object moves less than the width of one dot on either screen, so the motion "
                    "costs nothing. The 4K screen still shows detail one and a half times finer."
                ),
                plain=(
                    "Something moves across the screen at 20 mm a second. Each screen holds a frame, "
                    "then shows the next. In the time one frame is held the object moves 0.083 mm on "
                    "the 4K screen and 0.071 mm on the other, which is less than one pixel on both. "
                    "Detail is still set by the pixels, and the 4K screen is still 1.5 times finer."
                ),
                technical=(
                    "20 mm/s. Per-frame displacement is 20 / 240 = 0.083 mm and 20 / 280 = 0.071 mm, "
                    "under the pitch on both panels, so hold-time blur is below one pixel and detail "
                    "stays pitch-limited at 0.153 and 0.2292 mm."
                ),
                expert="20 mm/s: 0.083 and 0.071 mm a frame, sub-pixel on both. Still 0.153 vs 0.2292 mm.",
            ),
        ),
        dict(
            phase="slow", speed=Q_THRESHOLD, duration=6000,
            label="36.7 mm/s: the 4K panel's movement per frame reaches one pixel",
            description=L(
                standard=(
                    "At 36.7 mm a second the object moves exactly one 4K pixel, 0.153 mm, in each "
                    "frame: pixel pitch times refresh rate, 0.153 x 240. Above this speed the "
                    "AW2725Q's detail is set by movement, not by its pixels. The AW2725D's threshold "
                    "is higher, 64.2 mm a second, because its pixel is larger and its frames are "
                    "shorter."
                ),
                novice=(
                    "Speed the object up to 36.7 millimetres a second. Now, in the time the 4K screen "
                    "holds one picture, the object moves exactly one dot. This is the last speed at "
                    "which the 4K screen's small dots are the limit. Go any faster and the object "
                    "smears across more than one dot before the next picture arrives, and the smear, "
                    "not the dot, decides how much detail you can see. The other screen has bigger "
                    "dots and shows pictures more often, so it does not reach this point until 64.2 "
                    "millimetres a second."
                ),
                plain=(
                    "At 36.7 mm a second the object moves exactly one 4K pixel during each frame. "
                    "Faster than this, the 4K screen's detail is set by how far things move in a "
                    "frame, not by its pixels. The other screen reaches the same point later, at 64.2 "
                    "mm a second, because its pixels are bigger and its frames shorter."
                ),
                technical=(
                    "36.72 mm/s = 0.153 mm x 240 Hz: the AW2725Q's per-frame displacement equals its "
                    "pitch. Above it the panel is motion-limited. The AW2725D's threshold is "
                    "0.2292 mm x 280 Hz = 64.18 mm/s."
                ),
                expert="36.72 mm/s = pitch x Hz for the 4K panel. QHD threshold 64.18 mm/s.",
            ),
        ),
        dict(
            phase="crossover", speed=45.0, duration=6000,
            label="45 mm/s: the 4K panel is losing its lead",
            description=L(
                standard=(
                    "At 45 mm a second the 4K panel smears the object across 0.188 mm a frame, more "
                    "than its 0.153 mm pixel. The QHD panel moves it 0.161 mm, still inside its "
                    "0.2292 mm pixel. The 4K panel is ahead, 0.188 mm against 0.229 mm, but by 1.22 "
                    "times now and not 1.5."
                ),
                novice=(
                    "At 45 millimetres a second the object moves 0.188 millimetres while the 4K "
                    "screen holds one picture. That is more than one of its dots, so its extra-small "
                    "dots are no longer what limits the detail. On the other screen the object moves "
                    "0.161 millimetres, which still fits inside one of its bigger dots. The 4K screen "
                    "still shows finer detail, 0.188 against 0.229 millimetres, but its lead has "
                    "shrunk from one and a half times to about one and a fifth."
                ),
                plain=(
                    "At 45 mm a second the object moves 0.188 mm per frame on the 4K screen, more "
                    "than one of its pixels. On the other screen it moves 0.161 mm, less than one "
                    "pixel. The 4K screen is still finer, 0.188 mm against 0.229 mm, but only 1.22 "
                    "times finer now."
                ),
                technical=(
                    "45 mm/s. AW2725Q: 45 / 240 = 0.1875 mm, motion-limited. AW2725D: 45 / 280 = "
                    "0.161 mm, under its 0.2292 mm pitch, pitch-limited. Detail 0.1875 against "
                    "0.2292 mm; the 4K advantage has fallen from 1.50 to 1.22."
                ),
                expert="45 mm/s: 4K motion-limited at 0.1875 mm; QHD pitch-limited at 0.2292 mm. Lead 1.22.",
            ),
        ),
        dict(
            phase="crossover", speed=CROSSOVER, duration=8000,
            label="55 mm/s: the two panels show the same detail",
            description=L(
                standard=(
                    "At 55.0 mm a second the 4K panel's movement per frame equals the QHD panel's "
                    "pixel: 0.2292 mm on both. This is the crossover, 0.2292 x 240, a speed that "
                    "takes about 11 seconds to cross the screen. Below it the panel with more pixels "
                    "shows more detail. Above it the panel with more frames does. The rule and the "
                    "arithmetic agree on every step so far: 0 wrong calls."
                ),
                novice=(
                    "At 55 millimetres a second something worth noticing happens. In the time the 4K "
                    "screen holds one picture, the object moves 0.2292 millimetres, which is exactly "
                    "the size of one dot on the other screen. Both screens now show the same finest "
                    "detail. An object at this speed takes about 11 seconds to cross the screen, so "
                    "it is not fast. Slower than this, the screen with more dots wins. Faster than "
                    "this, the screen that shows more pictures a second wins. The page checks that "
                    "simple rule against the full sum at every step, and so far it has been wrong 0 "
                    "times."
                ),
                plain=(
                    "At 55.0 mm a second the two screens tie. The object moves 0.2292 mm per frame on "
                    "the 4K screen, which is the size of one pixel on the other. Something at this "
                    "speed takes about 11 seconds to cross the screen. Below this speed, more pixels "
                    "win. Above it, more frames win. That rule has matched the arithmetic on every "
                    "step: 0 wrong calls."
                ),
                technical=(
                    "Crossover: v / 240 = 0.2292 mm at v = 55.008 mm/s, 0.094 screen widths a second. "
                    "Both panels resolve 0.2292 mm, the AW2725Q motion-limited and the AW2725D "
                    "pitch-limited. The winner from max(pitch, v / Hz) equals the winner from the "
                    "crossover rule on every step: wrongCalls = 0."
                ),
                expert="55.008 mm/s = 0.2292 x 240: tie at 0.2292 mm. 0 wrong calls.",
            ),
        ),
        dict(
            phase="crossover", speed=60.0, duration=6000,
            label="60 mm/s: the QHD panel now shows more",
            description=L(
                standard=(
                    "At 60 mm a second the 4K panel smears the object across 0.250 mm a frame. The "
                    "QHD panel moves it 0.214 mm, still under its 0.2292 mm pixel, so it shows "
                    "0.229 mm. The panel with fewer pixels is now the finer of the two, by 1.09 times."
                ),
                novice=(
                    "Just a little faster, at 60 millimetres a second, the order flips. On the 4K "
                    "screen the object now smears across 0.250 millimetres before the next picture "
                    "arrives. On the other screen it moves 0.214 millimetres, which still fits inside "
                    "one of its dots, so that screen shows detail down to its dot size of 0.229 "
                    "millimetres. The screen with fewer, bigger dots is now showing the finer detail, "
                    "because it shows its pictures more often."
                ),
                plain=(
                    "At 60 mm a second the object moves 0.250 mm per frame on the 4K screen and "
                    "0.214 mm on the other. The other screen still shows detail down to its 0.229 mm "
                    "pixel. It is now the finer of the two, by 1.09 times, although it has fewer "
                    "pixels."
                ),
                technical=(
                    "60 mm/s. AW2725Q: 60 / 240 = 0.250 mm, motion-limited. AW2725D: 60 / 280 = "
                    "0.214 mm, under pitch, so 0.2292 mm. The QHD panel leads by 0.250 / 0.2292 = 1.09."
                ),
                expert="60 mm/s: 0.250 mm (4K) vs 0.2292 mm (QHD). QHD ahead 1.09.",
            ),
        ),
        dict(
            phase="fast", speed=D_THRESHOLD, duration=6000,
            label="64.2 mm/s: both panels are limited by movement",
            description=L(
                standard=(
                    "At 64.2 mm a second the object moves one QHD pixel a frame, 0.2292 x 280. From "
                    "here up neither panel's pixels matter: each shows speed divided by refresh rate. "
                    "The 4K panel shows 0.267 mm and the QHD panel 0.229 mm, a ratio of 280 to 240. "
                    "The 4K panel is about 17% blurrier at this speed and every speed above it."
                ),
                novice=(
                    "At 64.2 millimetres a second the other screen reaches its own limit: the object "
                    "now moves exactly one of its dots per picture. From here on, the size of the "
                    "dots does not matter on either screen. All that counts is how many pictures a "
                    "second each one shows, and the 4K screen shows 240 where the other shows 280. So "
                    "the 4K screen smears a moving object about 17 percent more, at this speed and at "
                    "any faster speed."
                ),
                plain=(
                    "At 64.2 mm a second the object moves one pixel per frame on the second screen "
                    "too. Above this speed pixels do not matter on either screen, only frames a "
                    "second. The 4K screen shows 240 and the other 280, so the 4K screen is about 17% "
                    "blurrier from here up."
                ),
                technical=(
                    "64.18 mm/s = 0.2292 mm x 280 Hz: the AW2725D becomes motion-limited. Both panels "
                    "now resolve v / Hz, 0.267 and 0.229 mm, and the ratio is fixed at 280 / 240 = "
                    "1.167 for all higher speeds."
                ),
                expert="64.18 mm/s: both motion-limited. Ratio 280/240 = 1.167 from here.",
            ),
        ),
        dict(
            phase="whip", speed=ONE_WIDTH, duration=8000,
            label="One screen width a second: 2.45 mm against 2.10 mm",
            description=L(
                standard=(
                    "A fast pan: the object crosses the 587.5 mm screen in one second. It moves "
                    "2.448 mm a frame on the 4K panel, 16 of its pixels, and 2.098 mm on the QHD "
                    "panel, about 9 of its. Neither panel's pixel count shows at this speed. The "
                    "0.03 ms pixel response Dell quotes adds 0.018 mm, which this model leaves out."
                ),
                novice=(
                    "Now a fast sweep: the object crosses the whole screen, 587.5 millimetres, in one "
                    "second. On the 4K screen it moves 2.448 millimetres between one picture and the "
                    "next. That is 16 of its dots, so its fine dots are wasted on anything moving "
                    "this fast. On the other screen the object moves 2.098 millimetres, about 9 dots. "
                    "Both are blurred, and the 4K screen a little more. Dell says a dot on either "
                    "screen changes colour in 0.03 thousandths of a second. In that time the object "
                    "moves only 0.018 millimetres, so this page ignores it."
                ),
                plain=(
                    "The object now crosses the 587.5 mm screen in one second. It moves 2.448 mm per "
                    "frame on the 4K screen, which is 16 pixels, and 2.098 mm on the other, about 9 "
                    "pixels. Pixel count makes no difference at this speed. The time a pixel takes to "
                    "change, 0.03 ms by Dell, would add 0.018 mm and is left out."
                ),
                technical=(
                    "587.52 mm/s, one AW2725Q screen width a second. Per-frame displacement 2.448 mm "
                    "(16.0 px) against 2.098 mm (9.2 px); ratio 1.167. Grey-to-grey at 0.03 ms "
                    "contributes 0.018 mm, 0.12 of a 4K pixel, and is not included."
                ),
                expert="587.52 mm/s: 2.448 vs 2.098 mm a frame. GtG 0.018 mm, excluded.",
            ),
        ),
        dict(
            phase="whip", speed=END_SPEED, duration=8000,
            label="600 mm/s, the end of the pan: 0 wrong calls",
            description=L(
                standard=(
                    "At 600 mm a second the 4K panel shows 2.50 mm and the QHD panel 2.14 mm. Across "
                    "the whole pan the 4K panel was finer below 55.0 mm a second, the two tied there, "
                    "and the QHD panel was finer above. The crossover rule named the same panel as "
                    "the arithmetic on every step: 0 wrong calls. The graphics card's bill never "
                    "changed: 1.93 times the pixels a second for the 4K panel at any speed."
                ),
                novice=(
                    "The sweep ends at 600 millimetres a second. The 4K screen shows detail down to "
                    "2.50 millimetres and the other down to 2.14. Looking back over the whole run: "
                    "when things moved slowly, the 4K screen showed finer detail. At 55 millimetres a "
                    "second the two were level. Faster than that, the other screen was finer. The "
                    "simple rule called every step correctly, with 0 wrong calls. One thing did not "
                    "change at any speed: the computer has to produce almost twice as many dots every "
                    "second for the 4K screen."
                ),
                plain=(
                    "At 600 mm a second the 4K screen shows 2.50 mm and the other 2.14 mm. Over the "
                    "whole pan the 4K screen was finer below 55.0 mm a second and the other was finer "
                    "above it. The rule matched the arithmetic every time: 0 wrong calls. The "
                    "computer's workload stayed the same throughout, 1.93 times the pixels a second "
                    "for the 4K screen."
                ),
                technical=(
                    "600 mm/s: 2.500 against 2.143 mm, ratio 1.167. Over the trace the AW2725Q wins "
                    "below 55.008 mm/s, ties at it and loses above; wrongCalls ends at 0. Source load "
                    "is speed-independent: 1,990,656,000 against 1,032,192,000 px/s."
                ),
                expert="600 mm/s: 2.500 vs 2.143 mm. 0 wrong calls. 1.93x px/s throughout.",
            ),
        ),
    ]


def _lit(winner: str) -> list[str]:
    strips = {"aw2725q": ["strip-q"], "aw2725d": ["strip-d"], "tie": ["strip-q", "strip-d"]}[winner]
    return _PICTURE + strips


def simulate() -> list[PanState]:
    """The pan as pure data."""
    states: list[PanState] = []
    elapsed = 0
    wrong = 0
    for i, s in enumerate(_steps()):
        elapsed += s["duration"]
        v = s["speed"]
        q_detail = detail.finest_detail_mm(Q, v)
        d_detail = detail.finest_detail_mm(D, v)
        winner = _NAME[detail.winner(Q, D, v)]
        rule = _NAME[detail.rule_winner(Q, D, v)]
        wrong += winner != rule
        states.append(
            PanState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=_lit(winner),
                speed_mm_s=round(v, 3),
                screen_widths_per_s=round(v / ONE_WIDTH, 4),
                q_motion_mm=round(detail.motion_mm_per_frame(v, Q.hz), 4),
                d_motion_mm=round(detail.motion_mm_per_frame(v, D.hz), 4),
                q_detail_mm=round(q_detail, 4),
                d_detail_mm=round(d_detail, 4),
                q_limit=detail.limit(Q, v),
                d_limit=detail.limit(D, v),
                detail_ratio=round(q_detail / d_detail, 4),
                winner=winner,
                rule_winner=rule,
                detail_winner_matches_rule=winner == rule,
                wrong_calls=wrong,
                gtg_smear_mm=round(detail.gtg_smear_mm(Q, v), 4),
                q_pixels_per_s=detail.active_pixels_per_s(Q),
                d_pixels_per_s=detail.active_pixels_per_s(D),
                elapsed_ms=elapsed,
                cycle_cost=1,
            )
        )
    return states


__all__ = [
    "simulate", "panel_rows", "link_rows", "clocks",
    "Q_THRESHOLD", "D_THRESHOLD", "CROSSOVER", "ONE_WIDTH",
    "STILL_RATIO", "FAST_BLUR_RATIO", "PIXEL_RATIO",
]
