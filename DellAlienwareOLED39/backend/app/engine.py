"""Pure session engine for the Alienware 39 5K OLED (AW3926QW).

``simulate()`` returns the deterministic trace of one gaming session: the
monitor soft-off, a dark scene, a full-field white scene, the 330 Hz mode, a
long stretch with a static HUD, standby, and the compensation cycle. Same
purity rule as every twin in this repo: no FastAPI, no IO, no timers, no
randomness. The frontend owns the playback clock.

The arithmetic is genuine even though the watts and wear rates are
illustrative. Every step names what each of twelve pixel zones is asked to
show. ``drive()`` runs that picture through the brightness limiter, sums the
light-making power zone by zone, and the wear ledger adds each zone's
delivered luminance times the hours it was held. ``tests/test_engine.py``
recomputes all of it.

The one idea is ``backlight_watts``: zero on every step, because an OLED has
no backlight. Each pixel is its own light, so panel power is the electronics
floor plus a sum over lit pixels and a black frame costs only the floor. The
price is paid in the same currency: the light a pixel emits is also what
wears it, so the wear ledger and the emission energy are one number counted
twice. The unique longest dwell is the compensation cycle, the time the
monitor spends dark looking after its own pixels.
"""

from __future__ import annotations

from . import aging
from .leveling import L
from .models import SessionState

# --- the panel, as sourced --------------------------------------------------

#: Physical pixel grid (Dell, via every outlet that covered the launch).
PHYSICAL_WIDTH = 5120
PHYSICAL_HEIGHT = 2160
PHYSICAL_PIXELS = PHYSICAL_WIDTH * PHYSICAL_HEIGHT

#: Peak luminance in nits. Reported at 1.5% APL (TFTCentral) and at 3% APL
#: (PC Monitors): a small highlight, not a full screen.
PEAK_NITS = 1300.0

#: Typical SDR luminance, 300 nits (reported). The twin treats this as the
#: full-field white figure; that reading is the twin's own.
FULL_FIELD_NITS = 300.0

#: The scan-out modes: (addressed width, addressed height, refresh in Hz).
MODES: dict[str, tuple[int, int, int]] = {
    "off": (0, 0, 0),
    "5k-165": (5120, 2160, 165),
    "fhd-330": (2560, 1080, 330),
}

# --- the twin's own numbers (illustrative) -----------------------------------

#: Light-making watts per nit of screen-average luminance. Illustrative:
#: it puts a full-field 300-nit white at 150 W of emission.
WATTS_PER_AVERAGE_NIT = 0.5

#: Scaler, timing controller, drivers and supply losses with the panel
#: scanning. Illustrative. Excludes USB-C power passed to a laptop.
ELECTRONICS_ON_W = 24.0
#: Soft-off, standby, and the compensation cycle. All illustrative.
OFF_W = 0.3
STANDBY_W = 0.5
COMPENSATION_W = 9.0

#: The brightness limiter, as (screen-average nits delivered, ceiling for any
#: pixel). The two ends are anchored on reported figures: 1,300 nits holds up
#: to a 3% white window (3% x 1300 = 39 average nits), and a full white
#: screen sits at 300. The three points between are illustrative.
LIMITER_CURVE: list[tuple[float, float]] = [
    (39.0, 1300.0),
    (80.0, 800.0),
    (137.5, 550.0),
    (200.0, 400.0),
    (300.0, 300.0),
]

#: The same curve read as white-window size -> ceiling, for the UI.
LIMITER_WINDOWS: list[tuple[float, float, str]] = [
    (1.5, 1300.0, "reported (TFTCentral)"),
    (3.0, 1300.0, "reported (PC Monitors)"),
    (10.0, 800.0, "illustrative"),
    (25.0, 550.0, "illustrative"),
    (50.0, 400.0, "illustrative"),
    (100.0, 300.0, "reported as typical SDR; read here as full-field"),
]

#: Light a zone may emit before the twin calls it worn, in nit-hours.
#: Illustrative: 10,000 hours at 300 nits. Not a Dell or LG Display figure.
WEAR_BUDGET_NIT_HOURS = 3_000_000.0

#: Panel temperature per phase, for the aging model's Arrhenius factor
#: (DCI-143). Estimates: the twin has no thermal field. A dark phase books
#: no stress whatever its temperature.
PHASE_PANEL_C: dict[str, float] = {
    "off": 25.0, "dark": 35.0, "bright": 45.0, "fast": 40.0, "hud": 40.0,
    "standby": 30.0, "compensate": 30.0,
}
#: Daily hours assumed when a step's luminance is turned into years.
AGING_HOURS_PER_DAY = 4.0

# --- the map ------------------------------------------------------------------

ROWS = 3
COLS = 4
ZONES = [f"px-r{r}c{c}" for r in range(1, ROWS + 1) for c in range(1, COLS + 1)]
TOP_ROW = [f"px-r1c{c}" for c in range(1, COLS + 1)]
#: Where the static HUD sits: the bottom-left zone.
HUD_ZONE = "px-r3c1"
#: Where the dark scene's one bright highlight sits.
TORCH_ZONE = "px-r2c3"

#: Phases in which the panel is asked to show a picture.
LIT_PHASES = ("dark", "bright", "fast", "hud")
#: Phases in which the panel is dark.
DARK_PANEL_PHASES = ("off", "standby", "compensate")

#: A picture: for each zone, a list of (fraction of the zone, requested nits).
Content = dict[str, list[tuple[float, float]]]


def uniform(nits: float) -> Content:
    """Every zone asked for the same luminance."""
    return {z: [(1.0, nits)] for z in ZONES}


def black() -> Content:
    return uniform(0.0)


def white_window(fraction: float, nits: float = PEAK_NITS) -> Content:
    """A white window covering ``fraction`` of the screen on black, spread
    evenly over the zones (where it sits does not matter to the limiter)."""
    return {z: [(fraction, nits), (1.0 - fraction, 0.0)] for z in ZONES}


def ceiling_for(average_nits: float) -> float:
    """The limiter: the brightest any pixel may go when the screen is
    delivering ``average_nits`` on average. Piecewise linear."""
    pts = LIMITER_CURVE
    if average_nits <= pts[0][0]:
        return pts[0][1]
    for (a0, c0), (a1, c1) in zip(pts, pts[1:]):
        if average_nits <= a1:
            return c0 + (c1 - c0) * (average_nits - a0) / (a1 - a0)
    return pts[-1][1]


def _zone_average(patches: list[tuple[float, float]], ceiling: float) -> float:
    return sum(frac * min(nits, ceiling) for frac, nits in patches)


def _screen_average(content: Content, ceiling: float) -> float:
    return sum(_zone_average(content[z], ceiling) for z in ZONES) / len(ZONES)


def limit(content: Content) -> float:
    """The ceiling the limiter settles on for a picture: the value ``c`` at
    which ``c == ceiling_for(average of the picture clipped at c)``. Found
    by bisection, which is deterministic and needs no clock."""
    if ceiling_for(_screen_average(content, PEAK_NITS)) >= PEAK_NITS:
        return PEAK_NITS
    lo, hi = FULL_FIELD_NITS, PEAK_NITS
    for _ in range(60):
        mid = (lo + hi) / 2
        if ceiling_for(_screen_average(content, mid)) >= mid:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def drive(content: Content, mode: str = "5k-165") -> dict:
    """Run one picture through the panel. Returns what was asked for, what
    the limiter allowed, each zone's delivered luminance, and the power.

    ``mode`` changes how many pixels are addressed and how often. It does
    not appear anywhere in the luminance or emission arithmetic: the same
    picture makes the same light in either mode.
    """
    width, height, hz = MODES[mode]
    addressed = width * height
    ceiling = limit(content)
    zone_nits = {z: _zone_average(content[z], ceiling) for z in ZONES}
    average = sum(zone_nits.values()) / len(ZONES)
    requested_average = _screen_average(content, float("inf"))
    requested_peak = max(n for z in ZONES for _, n in content[z])
    peak = min(requested_peak, ceiling)
    # Emission is summed zone by zone: each zone is 1/12 of the screen and
    # pays for the light it makes and nothing else.
    emission = sum(WATTS_PER_AVERAGE_NIT * n / len(ZONES) for n in zone_nits.values())
    return dict(
        mode=mode,
        refresh_hz=hz,
        addressed_pixels=addressed,
        emitters_per_addressed_pixel=(PHYSICAL_PIXELS // addressed) if addressed else 0,
        pixel_rate_mpps=addressed * hz / 1e6,
        requested_average_nits=requested_average,
        average_nits=average,
        requested_peak_nits=requested_peak,
        peak_nits=peak,
        limiter_ceiling_nits=ceiling,
        limiter_active=requested_peak > ceiling,
        zone_nits=zone_nits,
        emission_watts=emission,
    )


def peak_available(window_fraction: float) -> float:
    """The luminance a white window of this size actually reaches."""
    return drive(white_window(window_fraction))["peak_nits"]


# --- the session's pictures ---------------------------------------------------

def _dark_scene() -> Content:
    """A night scene: the top row is pure black sky, the rest is dim rock at
    8 nits, and one torch covers 18% of one zone (1.5% of the screen) at the
    full 1,300 nits."""
    content = uniform(8.0)
    for z in TOP_ROW:
        content[z] = [(1.0, 0.0)]
    content[TORCH_ZONE] = [(0.18, PEAK_NITS), (0.82, 8.0)]
    return content


def _white_scene() -> Content:
    """A whiteout: every pixel asked for the full 1,300 nits."""
    return uniform(PEAK_NITS)


def _arena_scene() -> Content:
    """A competitive shooter: 90 nits on average, a 200-nit HUD."""
    content = uniform(90.0)
    content[HUD_ZONE] = [(1.0, 200.0)]
    return content


def _hud_scene() -> Content:
    """A long open-world stretch: the picture averages 60 nits and moves
    constantly, and a static HUD holds its zone at 250."""
    content = uniform(60.0)
    content[HUD_ZONE] = [(1.0, 250.0)]
    return content


_SCALING = ["input", "scaler", "tcon", "drivers"]


def _steps() -> list[dict]:
    """The session as a list of stretches, before the ledgers are run."""
    return [
        dict(
            phase="off",
            label="Soft-off — nothing behind the glass is lit",
            description=L(
                novice=(
                    "The monitor is plugged in and switched off. Start with "
                    "what is not here. Most flat screens are a sandwich: a "
                    "sheet of lamps at the back, called the backlight, that "
                    "glows whenever the screen is on, and in front of it a "
                    "layer of tiny shutters that block the light where the "
                    "picture should be dark. This monitor has no lamp sheet. "
                    "Its screen is an OLED, which means each of its eleven "
                    "million pixels is a tiny lamp of its own. The counter "
                    "called backlight watts reads zero now, and it will read "
                    "zero for the whole session, because there is no "
                    "backlight to draw them. The monitor uses a fraction of "
                    "a watt to listen for its power button."
                ),
                plain=(
                    "Plugged in, soft-off. An LCD monitor has a backlight "
                    "behind the picture that stays lit whenever the screen "
                    "is on; the liquid crystal in front only blocks it. "
                    "This panel is an OLED (organic light-emitting diode): "
                    "each of its 11,059,200 pixels makes its own light, and "
                    "nothing sits behind them. So backlight watts reads "
                    "zero here and on every step after. The monitor draws "
                    "about 0.3 W (illustrative) waiting for the power "
                    "button, and no pixel has emitted anything yet, so the "
                    "wear ledger is empty."
                ),
                standard=(
                    "The monitor is plugged in and soft-off. An LCD has a "
                    "backlight behind the picture, lit whenever the screen "
                    "is on, and the liquid crystal in front can only block "
                    "it. This panel is an OLED (organic light-emitting "
                    "diode): each of its 5120 x 2160 = 11,059,200 pixels is "
                    "its own emitter, and there is nothing behind them to "
                    "light. That is why backlight watts reads zero here and "
                    "will read zero on every step. The supply draws about "
                    "0.3 W (illustrative) to watch the power button. No "
                    "pixel has emitted light, so the wear ledger, which "
                    "counts the light each zone of the screen has made, is "
                    "empty in all twelve zones."
                ),
                technical=(
                    "Soft-off. Self-emissive panel: 11,059,200 emitters, no "
                    "backlight unit, backlightWatts = 0 by construction and "
                    "on every step. ~0.3 W housekeeping (illustrative). "
                    "Wear ledger (nit-hours per zone) empty; no emission "
                    "energy booked."
                ),
                expert=(
                    "Soft-off, ~0.3 W (illustr.). No BLU: backlightWatts = "
                    "0 always. Wear ledger empty."
                ),
            ),
            content=black(), mode="off", electronics=OFF_W,
            extra=["psu"], shift=False, compensating=False,
            duration=60, cost=1,
        ),
        dict(
            phase="dark",
            label="A dark scene — black costs nothing",
            description=L(
                novice=(
                    "A game starts on a night scene. The top third of the "
                    "screen is black sky, the rest is dim rock, and one "
                    "small torch burns very brightly. Look at the map: the "
                    "four sky zones are not lit at all. Their pixels are "
                    "switched off, so they use no power and they are not "
                    "wearing. The whole picture needs only about twelve "
                    "watts of light-making power, less than the monitor's "
                    "own electronics use. The torch covers one and a half "
                    "percent of the screen, and because it is so small it "
                    "is allowed to reach the panel's full brightness of "
                    "1,300 nits (a nit is the unit of how bright a surface "
                    "looks; a phone screen indoors is a few hundred). A "
                    "screen with a backlight would be burning its lamps "
                    "behind all that black sky anyway."
                ),
                plain=(
                    "A night scene: the top row of zones is pure black sky, "
                    "the rest is dim rock at 8 nits, and one torch covers "
                    "1.5% of the screen at the panel's full 1,300 nits. The "
                    "black zones emit nothing, so they draw nothing and "
                    "book no wear. Light-making power for the whole picture "
                    "is about 12 W (illustrative), half of what the "
                    "electronics draw. The torch reaches 1,300 nits because "
                    "it is small: the reported peak figure is for a 1.5% to "
                    "3% window, and that is what this is. An LCD's "
                    "backlight would be lit behind the black sky."
                ),
                standard=(
                    "A night scene, and the twin's one idea. The top row of "
                    "zones is pure black sky, the other eight are dim rock "
                    "at 8 nits, and one torch covers 1.5% of the screen at "
                    "the panel's full 1,300 nits. Emission is summed zone by "
                    "zone, so the four black zones contribute exactly "
                    "nothing: no power, and no wear. The whole picture "
                    "averages under 25 nits and needs about 12 W of "
                    "light-making power (illustrative) on top of a 24 W "
                    "electronics floor. The torch gets its full 1,300 nits "
                    "because it is small; that peak is reported for a 1.5% "
                    "to 3% window, not for a full screen. An edge-lit LCD "
                    "showing this scene would run its backlight at the "
                    "same power as for a white page."
                ),
                technical=(
                    "Dark scene: 4 zones at 0 nits, 7 at 8 nits, one zone "
                    "with a 1.5%-of-screen highlight at 1,300 nits. Average "
                    "24.7 nits, emission 12.4 W (0.5 W per average nit, "
                    "illustrative) + 24 W electronics. Black zones: zero "
                    "emission, zero wear. Limiter ceiling 1,300, inactive. "
                    "backlightWatts = 0."
                ),
                expert=(
                    "APL ~2%: 24.7 nits avg, 12.4 W emission (illustr.). "
                    "Black zones book 0 W and 0 wear. 1.5% highlight at "
                    "1,300 nits, limiter idle."
                ),
            ),
            content=_dark_scene(), mode="5k-165", electronics=ELECTRONICS_ON_W,
            extra=[*_SCALING, "care", "psu"], shift=True, compensating=False,
            duration=1200, cost=2,
        ),
        dict(
            phase="bright",
            label="A full white screen — the limiter dims it",
            description=L(
                novice=(
                    "Now the opposite: a blinding whiteout, where the game "
                    "asks every pixel on the screen for the full 1,300 "
                    "nits. The panel does not give it. With every pixel a "
                    "lamp, a fully white screen at full brightness would "
                    "need far more power, and make far more heat, than the "
                    "panel is built for. So a circuit called the automatic "
                    "brightness limiter steps in and holds the whole screen "
                    "to 300 nits. The picture is still white, just not as "
                    "bright as the torch was. This is the honest reading of "
                    "the number on the box: 1,300 nits is for a small "
                    "highlight, never for a full screen. Light-making power "
                    "jumps from twelve watts to about 150, because power "
                    "follows the picture."
                ),
                plain=(
                    "A whiteout: every pixel is asked for 1,300 nits. The "
                    "automatic brightness limiter (ABL) will not allow it. "
                    "It watches how much light the whole screen is making "
                    "and lowers the ceiling for every pixel as that total "
                    "rises, to keep panel power and heat inside their "
                    "budget. For a full white screen the ceiling is 300 "
                    "nits, so that is what every zone delivers. Emission "
                    "rises to about 150 W (illustrative), twelve times the "
                    "dark scene, with the same panel at the same settings. "
                    "The 1,300-nit figure applies to small highlights only."
                ),
                standard=(
                    "A whiteout: the game asks every pixel for 1,300 nits. "
                    "The automatic brightness limiter (ABL) refuses. It "
                    "tracks the light the whole screen is making and lowers "
                    "the ceiling for any one pixel as that total rises, "
                    "which holds panel power and heat inside a budget. For "
                    "a full white field the ceiling comes down to 300 nits, "
                    "so every zone delivers 300, less than a quarter of "
                    "what was asked. Light-making power is about 150 W "
                    "(illustrative), twelve times the dark scene's, on the "
                    "same panel at the same settings: power follows the "
                    "picture. The two ends of the limiter curve are "
                    "reported figures (1,300 nits at a 1.5% to 3% window, "
                    "300 nits typical); the shape between them is "
                    "illustrative."
                ),
                technical=(
                    "Full-field request at 1,300 nits. ABL fixed point: "
                    "ceiling = f(delivered average) settles at 300 nits; "
                    "all 12 zones deliver 300. Emission 150 W + 24 W "
                    "electronics (illustrative). limiterActive = true. "
                    "Curve ends reported (1,300 at 1.5-3% APL; 300 typical "
                    "SDR, read as full-field), interior illustrative."
                ),
                expert=(
                    "100% APL at 1,300 requested: ABL holds 300 nits. "
                    "150 W emission (illustr.), 12x the dark scene. Peak "
                    "is a small-window figure."
                ),
            ),
            content=_white_scene(), mode="5k-165", electronics=ELECTRONICS_ON_W,
            extra=[*_SCALING, "care", "psu"], shift=True, compensating=False,
            duration=120, cost=3,
        ),
        dict(
            phase="fast",
            label="The 330 Hz mode — a quarter of the pixels, twice as often",
            description=L(
                novice=(
                    "For a fast competitive shooter the player switches the "
                    "monitor to its second mode. Normally the computer "
                    "sends 5120 by 2160 picture points 165 times a second. "
                    "In this mode it sends 2560 by 1080, a quarter as many, "
                    "330 times a second, so motion looks smoother. What "
                    "changes is how the picture is delivered. What does not "
                    "change is the screen: all eleven million little lamps "
                    "are still there and still lit, and the twin reads the "
                    "mode as each incoming picture point being shown by a "
                    "square of four lamps (Dell has not published how it is "
                    "done). So the light, the power and the wear still "
                    "depend only on what the picture shows, exactly as "
                    "before."
                ),
                plain=(
                    "The player switches to the dual mode for a shooter: "
                    "2560 x 1080 at 330 Hz in place of 5120 x 2160 at "
                    "165 Hz. The source now addresses a quarter of the "
                    "pixels per frame and sends frames twice as often, so "
                    "the pixel rate halves. The panel still has 11,059,200 "
                    "emitters and all of them still light; the twin reads "
                    "the mode as each addressed pixel driving a 2 x 2 "
                    "block (Dell has not published the mechanism). "
                    "Luminance, emission and wear are computed from the "
                    "picture exactly as at 5K: about 50 W of emission for "
                    "this 99-nit scene, in either mode."
                ),
                standard=(
                    "The player switches to the monitor's dual mode: "
                    "2560 x 1080 at up to 330 Hz, in place of 5120 x 2160 "
                    "at 165 Hz. What changes: the source addresses "
                    "2,764,800 pixels per frame, a quarter as many, and "
                    "sends frames twice as often, so the pixel rate halves "
                    "from about 1,825 to about 912 million pixels a second. "
                    "What does not: the panel still has 11,059,200 emitters "
                    "and every one still lights. Both dimensions divide by "
                    "exactly two, so the twin reads the mode as each "
                    "addressed pixel driving a 2 x 2 block of emitters; "
                    "that is the twin's reading, and Dell has not "
                    "published the mechanism. Luminance, emission and wear "
                    "are computed from the picture and nothing else, so "
                    "this 99-nit arena scene makes about 50 W of light "
                    "(illustrative) in either mode. The HUD in the "
                    "bottom-left zone is already the brightest thing on "
                    "screen."
                ),
                technical=(
                    "Dual mode: 2560 x 1080 at 330 Hz. Addressed pixels "
                    "11,059,200 -> 2,764,800; pixel rate 1,824.8 -> 912.4 "
                    "Mpx/s; emitters per addressed pixel 1 -> 4 (2 x 2, the "
                    "twin's reading; mechanism unpublished). Emission is a "
                    "function of delivered luminance only: 99.2 nits avg, "
                    "49.6 W (illustrative), identical at 165 Hz. HUD zone "
                    "200 nits, others 90."
                ),
                expert=(
                    "FHD-330: 1/4 the addressed pixels, 2x the rate, "
                    "4 emitters per pixel (twin's reading). Emission "
                    "unchanged by mode: 49.6 W at 99 nits (illustr.)."
                ),
            ),
            content=_arena_scene(), mode="fhd-330", electronics=ELECTRONICS_ON_W,
            extra=[*_SCALING, "care", "psu"], shift=True, compensating=False,
            duration=1800, cost=2,
        ),
        dict(
            phase="hud",
            label="A static HUD — one zone wears faster than the rest",
            description=L(
                novice=(
                    "Back at full resolution, the player settles into three "
                    "hours of an open-world game. The scenery moves all the "
                    "time, but the health bar and mini-map in the "
                    "bottom-left corner never move, and they are bright. "
                    "Here is the price of every pixel being its own lamp: "
                    "a lamp wears out a little with the light it makes, and "
                    "these lamps have made about four times as much light "
                    "as their neighbours. Nothing looks wrong tonight. But "
                    "if the same corner leads by the same margin night "
                    "after night, those pixels end up dimmer than the rest, "
                    "and the outline of the health bar shows through other "
                    "pictures. That is burn-in. The wear counters show the "
                    "corner zone pulling ahead; they do not show damage, "
                    "and the wear rates are illustrative. Meanwhile the "
                    "monitor nudges the whole picture by a few pixels every "
                    "so often, called pixel shifting, to soften the edges "
                    "of whatever is static."
                ),
                plain=(
                    "Three hours of an open-world game at 5K. The scene "
                    "averages 60 nits and moves constantly; the HUD "
                    "(heads-up display: health bar, mini-map) holds the "
                    "bottom-left zone at 250 nits and never moves. An OLED "
                    "pixel loses a little efficiency with the light it has "
                    "emitted, so the wear ledger counts nit-hours per zone. "
                    "After this stretch the HUD zone has booked about 860 "
                    "nit-hours against roughly 240 for the others: the "
                    "burn-in mechanism, which is uneven wear and nothing "
                    "more exotic. Pixel shifting moves the image a few "
                    "pixels now and then to blur the edges of static "
                    "elements; it cannot move a HUD out of its zone. Wear "
                    "rates are illustrative."
                ),
                standard=(
                    "Back at 5K for three hours of an open-world game, and "
                    "the price of the one idea. The scene averages 60 nits "
                    "and moves constantly; the HUD (heads-up display: "
                    "health bar, mini-map) holds the bottom-left zone at "
                    "250 nits and never moves. An OLED emitter loses a "
                    "little efficiency with the light it has made, so the "
                    "twin's wear ledger counts nit-hours per zone, and "
                    "only for zones that were lit. This stretch books 750 "
                    "nit-hours on the HUD zone and 180 on each of the "
                    "others, and the HUD zone takes the lead with about "
                    "860 against roughly 240. That gap, repeated night "
                    "after night, is burn-in: uneven wear, visible once "
                    "the worn pixels are dimmer than their neighbours. "
                    "Pixel shifting, which coverage of this monitor lists "
                    "among its panel-care features, nudges the image by a "
                    "few pixels to soften static edges; it cannot move a "
                    "HUD out of its zone. The wear model is linear in "
                    "luminance and illustrative; real emitters age faster "
                    "than linearly when driven hard."
                ),
                technical=(
                    "5K, 3 h. Scene 60 nits avg, static HUD zone at 250 "
                    "nits; 75.8 nits screen average, 37.9 W emission "
                    "(illustrative). Wear ledger: +750 nit-h on the HUD "
                    "zone, +180 elsewhere; totals ~863 vs ~235-315, spread "
                    "~628 nit-h. Lead passes to the HUD zone here. Pixel "
                    "shift active (listed for this model); zone-level wear "
                    "unaffected. Linear wear model, illustrative."
                ),
                expert=(
                    "3 h, static 250-nit HUD over a 60-nit scene. HUD zone "
                    "~863 nit-h vs ~240; spread ~628. Differential aging "
                    "is the burn-in mechanism. Linear model, illustr."
                ),
            ),
            content=_hud_scene(), mode="5k-165", electronics=ELECTRONICS_ON_W,
            extra=[*_SCALING, "care", "psu"], shift=True, compensating=False,
            duration=10_800, cost=3,
        ),
        dict(
            phase="standby",
            label="Standby — the screen goes dark",
            description=L(
                novice=(
                    "The player walks away and the screen goes dark. Every "
                    "pixel is off, so the light-making power is zero again "
                    "and no zone is wearing. The monitor draws about half a "
                    "watt. The wear already booked does not go away: the "
                    "corner zone is still about 630 nit-hours ahead of the "
                    "least-worn zone. The monitor has been keeping count, "
                    "and it now waits for a quiet moment with the screen "
                    "dark to do something about that gap."
                ),
                plain=(
                    "The session ends and the monitor drops into standby: "
                    "panel dark, about 0.5 W (illustrative). No pixel "
                    "emits, so nothing wears and the ledger holds still. "
                    "The gap between the most-worn and least-worn zones, "
                    "about 630 nit-hours, is still there and still "
                    "uncompensated. The panel-care logic waits for the "
                    "screen to be dark before it acts on it."
                ),
                standard=(
                    "The session ends and the monitor drops into standby: "
                    "panel dark, about 0.5 W (illustrative). No pixel "
                    "emits, so emission is zero and the wear ledger holds "
                    "still. What it holds is the session's bill: the HUD "
                    "zone leads the least-worn zone by about 630 "
                    "nit-hours, and none of that difference has been "
                    "compensated yet. The panel-care logic has been "
                    "counting all along, and it needs a dark screen for "
                    "what comes next, so it waits."
                ),
                technical=(
                    "Standby: panel dark, ~0.5 W (illustrative). Emission "
                    "0, wear ledger frozen. Uncompensated spread ~628 "
                    "nit-h carried forward. Compensation pending; it "
                    "requires a dark panel."
                ),
                expert=(
                    "Standby ~0.5 W (illustr.). Ledger frozen, ~628 nit-h "
                    "spread pending compensation."
                ),
            ),
            content=black(), mode="off", electronics=STANDBY_W,
            extra=["psu"], shift=False, compensating=False,
            duration=300, cost=1,
        ),
        dict(
            phase="compensate",
            label="Compensation cycle — the panel looks after itself, in the dark",
            description=L(
                novice=(
                    "With the screen dark, the monitor runs its "
                    "compensation cycle, which coverage of this monitor "
                    "calls pixel refresh. For several minutes the "
                    "electronics measure how the pixels have drifted and "
                    "work out a small correction for each one, so that "
                    "worn pixels are driven a little harder next time and "
                    "the picture looks even again. This is why the corner "
                    "does not show after one evening. Two honest limits. "
                    "First, the correction hides the difference; it does "
                    "not give the worn pixels their life back, and the wear "
                    "counters do not go down. Second, it only works while "
                    "nothing is on screen, which is why a monitor like "
                    "this should be left plugged in when you finish. This "
                    "is the longest stop in the session because it is the "
                    "real cost of the idea: a screen made of eleven million "
                    "lamps has to spend time looking after them. The seven "
                    "minutes and nine watts are illustrative, and the "
                    "trigger is the twin's reading; Dell's schedule for "
                    "this model was not found."
                ),
                plain=(
                    "The compensation cycle (pixel refresh in the monitor's "
                    "menus, per coverage) runs with the panel dark. The "
                    "timing controller measures how each pixel's drive "
                    "circuit has drifted and stores a correction, so "
                    "uneven wear is hidden at the next power-on. The "
                    "uncompensated spread returns to zero. The wear ledger "
                    "does not: compensation hides differential aging, it "
                    "does not undo it, and the HUD zone has still spent "
                    "more of its budget than the others. The cycle needs a "
                    "dark screen and mains power, so it runs here and "
                    "nowhere earlier. It is the longest dwell in the "
                    "session because it is the cost of self-emission. "
                    "Seven minutes at 9 W is illustrative, and the trigger "
                    "is the twin's reading."
                ),
                standard=(
                    "The honest cost of every pixel being its own light. "
                    "With the panel dark, the compensation cycle runs "
                    "(coverage of this monitor lists pixel refresh among "
                    "its panel-care features). The timing controller "
                    "measures how each pixel's drive circuit has drifted "
                    "and stores a per-pixel correction, so the uneven wear "
                    "booked tonight is hidden the next time the screen "
                    "lights: the uncompensated spread falls from about 630 "
                    "nit-hours to zero. The wear ledger itself does not "
                    "move. Compensation hides differential aging by "
                    "driving worn pixels harder; it does not refund the "
                    "light they have emitted, and the HUD zone has still "
                    "spent more of its budget than any other. The cycle "
                    "needs a dark screen and mains power, which is why it "
                    "runs here and at no earlier step, and why this is the "
                    "session's longest dwell. Seven minutes at 9 W is "
                    "illustrative; when the cycle triggers and how long it "
                    "takes on the AW3926QW are the twin's reading, because "
                    "Dell's documentation for this model was not found. "
                    "Coverage also describes an AI-based algorithm that "
                    "predicts pixel usage; the twin does not model it."
                ),
                technical=(
                    "Compensation (pixel refresh) on a dark panel: TFT "
                    "drift sensed per pixel, correction stored. "
                    "uncompensatedSpread ~628 -> 0; zoneWear unchanged "
                    "(aging is masked, not reversed). Emission 0, ~9 W "
                    "electronics for 7 min (illustrative). Runs only with "
                    "all zones at 0 nits; trigger and duration are the "
                    "twin's reading, not documented for the AW3926QW. Max "
                    "cycleCost."
                ),
                expert=(
                    "Pixel refresh, panel dark, ~9 W x 7 min (illustr.). "
                    "Spread -> 0, wear unchanged: masked, not reversed. "
                    "Max dwell."
                ),
            ),
            content=black(), mode="off", electronics=COMPENSATION_W,
            extra=["care", "tcon", "drivers", "psu"], shift=False, compensating=True,
            duration=420, cost=6,
        ),
    ]


def _zone_panel_c(zone: str, phase: str) -> float:
    extra = aging.DEFAULT.bottom_row_extra_c if zone.startswith(f"px-r{ROWS}") else 0.0
    return PHASE_PANEL_C[phase] + extra


def _years_to_limit(
    ages: dict, lead: str | None, zone_nits: dict[str, float], phase: str
) -> float | None:
    """Years until the lead zone's compensation headroom runs out, if it is
    held at this step's luminance AGING_HOURS_PER_DAY a day."""
    if lead is None or zone_nits[lead] <= 0:
        return None
    hours = aging.remaining_life_hours(
        ages[lead].damage, zone_nits[lead], _zone_panel_c(lead, phase)
    )
    return round(hours / (AGING_HOURS_PER_DAY * 365), 2)


def simulate() -> list[SessionState]:
    """The session as pure data, with the wear and energy ledgers run."""
    states: list[SessionState] = []
    wear = {z: 0.0 for z in ZONES}
    # Each zone's wear at the last compensation cycle.
    compensated = dict(wear)
    cycles = 0
    emission_wh = 0.0
    wall_wh = 0.0
    elapsed = 0
    tau = aging.tau_ref()
    ages = {z: aging.zone_age(0.0) for z in ZONES}
    for i, s in enumerate(_steps()):
        d = drive(s["content"], s["mode"])
        hours = s["duration"] / 3600.0
        for z in ZONES:
            # A zone wears by the light it emitted; a dark zone adds zero.
            wear[z] += d["zone_nits"][z] * hours
        for z in ZONES:
            ages[z] = aging.step(
                ages[z], d["zone_nits"][z], hours, _zone_panel_c(z, s["phase"]), tau=tau
            )
        if s["compensating"]:
            compensated = dict(wear)
            cycles += 1
        pending = [wear[z] - compensated[z] for z in ZONES]
        spread = max(pending) - min(pending)
        backlight = 0.0
        panel = d["emission_watts"] + s["electronics"] + backlight
        emission_wh += d["emission_watts"] * hours
        wall_wh += panel * hours
        top = max(wear.values())
        lead = max(ZONES, key=lambda z: wear[z]) if top > 0 else None
        lit = [z for z in ZONES if d["zone_nits"][z] > 0]
        states.append(
            SessionState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=[*lit, *s["extra"]],
                mode=d["mode"],
                refresh_hz=d["refresh_hz"],
                addressed_pixels=d["addressed_pixels"],
                emitters_per_addressed_pixel=d["emitters_per_addressed_pixel"],
                pixel_rate_mpps=round(d["pixel_rate_mpps"], 1),
                backlight_watts=backlight,
                emission_watts=round(d["emission_watts"], 3),
                electronics_watts=s["electronics"],
                panel_watts=round(panel, 3),
                requested_average_nits=round(d["requested_average_nits"], 2),
                average_nits=round(d["average_nits"], 2),
                requested_peak_nits=round(d["requested_peak_nits"], 1),
                peak_nits=round(d["peak_nits"], 1),
                limiter_ceiling_nits=round(d["limiter_ceiling_nits"], 1),
                limiter_active=d["limiter_active"],
                zone_nits={z: round(d["zone_nits"][z], 2) for z in ZONES},
                zone_wear={z: round(wear[z], 3) for z in ZONES},
                lead_zone=lead,
                uncompensated_spread=round(spread, 3),
                pixel_shift_active=s["shift"],
                compensation_running=s["compensating"],
                compensation_cycles=cycles,
                # Sparse: only zones that have emitted (3 significant figures).
                zone_damage={
                    z: float(f"{ages[z].damage:.3g}") for z in ZONES if ages[z].damage > 0
                },
                zone_headroom_left={z: round(ages[z].headroom_left, 3) for z in ZONES},
                # Sparse: only zones whose compensation has run out.
                zone_deficit={
                    z: round(ages[z].deficit, 6) for z in ZONES if ages[z].deficit > 0
                },
                visible_burn_in=any(
                    ages[z].deficit >= aging.DEFAULT.visible_deficit for z in ZONES
                ),
                years_to_limit=_years_to_limit(ages, lead, d["zone_nits"], s["phase"]),
                emission_wh=round(emission_wh, 4),
                wall_wh=round(wall_wh, 4),
                elapsed_seconds=elapsed,
                duration_seconds=s["duration"],
                cycle_cost=s["cost"],
            )
        )
        elapsed += s["duration"]
    return states
