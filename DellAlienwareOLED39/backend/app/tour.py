"""The narrated tour of the Alienware 39 5K OLED (AW3926QW) — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: seven beats
that move a camera across the monitor map, peel it from the electronics you
could point at on the back (inputs, hub, supply) to the panel's own control
(timing controller, panel care, drivers) and then to the pixels themselves,
pin the session trace at the moments that carry the story, and narrate each
one. The frontend player owns the clock; nothing here knows about time, IO
or the web (AST-checked in ``tests/test_tour.py``, the same rule as
``engine.py``).

The signature beat is ``every-pixel-its-own-light``: on the dark scene the
black zones are off, drawing nothing and wearing nothing, and backlight
watts reads zero because there is no backlight. Every claim the scripts make
is one the engine, the anatomy or ``tests/test_engine.py`` already makes;
each beat's ``trace_cursor`` is the step whose description says the same
thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``MonitorAnatomy`` is unchanged:

    0  the electronics on the back: inputs, scaler, USB hub, power supply
    1  the panel's control: timing controller, panel care, drivers
    2  the pixels
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourPhoto,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import MonitorAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "every-pixel-its-own-light"

_BACK = 0
_CONTROL = 1
_PIXELS = 2

_ZONES = [f"px-r{r}c{c}" for r in range(1, 4) for c in range(1, 5)]
_LIT_IN_THE_DARK_SCENE = [z for z in _ZONES if not z.startswith("px-r1")]
_HUD_ZONE = "px-r3c1"


def layer_map(anatomy: MonitorAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind == "pixels":
            layers[region.id] = _PIXELS
        elif region.kind in {"drive", "tcon", "care"}:
            layers[region.id] = _CONTROL
        else:
            layers[region.id] = _BACK
    return layers


#: What each tour photo shows, as region ids: a step may show a photo only
#: while it lights at least one of them (checked in ``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {
    "oled-subpixels": ("px-r1c1", "px-r1c2", "px-r1c3", "px-r1c4", "px-r2c1", "px-r2c2", "px-r2c3", "px-r2c4", "px-r3c1", "px-r3c2", "px-r3c3", "px-r3c4"),
}


def _photos() -> list[TourPhoto]:
    """Licensed photographs, locked in ``photos.lock.json``; the strings are
    literals copied from ``scripts/fetch_images.py --show`` (docs/IMAGE_PIPELINE.md)."""
    return [
        TourPhoto(
            id="oled-subpixels",
            url="/photos/oled-subpixels-1600.webp",
            caption="A generic example, not this monitor: the subpixels of an LG C1 television, a WOLED panel like the one this twin models, photographed close up. Each dot is its own light source, and the dark patches are pixels that are simply switched off.",
            credit="TECH EDU · CC BY-SA 4.0 · Wikimedia Commons",
        ),
    ]


def build_tour(anatomy: MonitorAnatomy) -> Tour:
    """The AW3926QW tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    panel = frame(*_ZONES)

    steps = [
        TourStep(
            id="monitor-from-the-front",
            title="A screen with nothing behind it",
            script=L(
                novice=(
                    "This is the Alienware 39 5K OLED, a large curved gaming "
                    "monitor that Dell showed in mid-2026 and now sells. We "
                    "are looking at a simplified map of it. The big area "
                    "across the top is the screen, drawn as twelve zones of "
                    "pixels. Under it is a thin strip of driver chips, and "
                    "along the bottom are the electronics: the video inputs, "
                    "the chips that prepare the picture, the USB ports and "
                    "the power supply. Notice what is missing. Most flat "
                    "screens have a sheet of lamps behind the picture, "
                    "called a backlight. This one has none, because every "
                    "pixel is a tiny lamp of its own. The monitor is "
                    "switched off, and the wear counters are all at zero."
                ),
                standard=(
                    "The Alienware 39 5K OLED (AW3926QW), unveiled at "
                    "Computex 2026 and on sale since late August, drawn as "
                    "a map of where the light and the watts come from. The "
                    "panel fills the top as twelve pixel zones, twelve "
                    "samples of 11,059,200 emitters. Under it run the row "
                    "and column drivers, and below those the electronics: "
                    "inputs, scaler, timing controller, panel care, USB hub "
                    "and power supply. No backlight is drawn because there "
                    "is none. The monitor is soft-off and the wear ledger "
                    "is empty."
                ),
                expert=(
                    "AW3926QW: 12 pixel zones over drivers and electronics. "
                    "No backlight unit. Soft-off, wear ledger empty."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_BACK,
            trace_cursor=0,
            duration_ms=28_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The first picture will be a night scene in a game: black "
                        "sky across the top four zones of the screen, dim rock "
                        "below, and one small bright torch. How much power do you "
                        "think the four black zones will use to make their part of "
                        "the picture?"
                    ),
                    standard=(
                        "A night scene comes next: the top row of zones pure "
                        "black, dim rock below, one small torch. How much "
                        "light-making power do the four black zones draw?"
                    ),
                    expert=(
                        "Dark scene, top row black: emission power of the four "
                        "black zones?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "A little. Black parts of a picture are turned down low, "
                            "but the zones still need some power to stay ready"
                        ),
                        standard=(
                            "A reduced share: black is dimmed, but the zones stay "
                            "powered"
                        ),
                        expert=(
                            "Reduced but non-zero"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "None at all. A black pixel on this screen is a lamp that "
                            "is switched off, and it uses nothing"
                        ),
                        standard=(
                            "Exactly nothing: black pixels are switched off"
                        ),
                        expert=(
                            "Zero: off pixels"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "The same as every other zone. A screen uses the same "
                            "power whatever picture is on it"
                        ),
                        standard=(
                            "The same as the lit zones, because a panel draws the same "
                            "whatever it shows"
                        ),
                        expert=(
                            "Same as lit zones; picture-independent"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "Every pixel on this screen is its own lamp, and the "
                        "pixels in the four black zones are switched off. So those "
                        "zones use no power, and they are not wearing out either. "
                        "Only the lit zones cost anything: about twelve watts of "
                        "light-making power for the whole scene, an illustrative "
                        "figure. A screen with a backlight is different. It would "
                        "run its backlight for this dark scene just as hard as for "
                        "a white page."
                    ),
                    standard=(
                        "Black costs nothing here. "
                        "Emission is summed zone by zone, so the four black zones "
                        "contribute exactly nothing: no power and no wear. The "
                        "whole scene needs about 12 W of light-making power "
                        "(illustrative), and backlight watts reads zero. An "
                        "edge-lit LCD showing this scene would run its backlight "
                        "at the same power as for a white page."
                    ),
                    expert=(
                        "Emission sums over zones: black zones 0 W, 0 wear. About "
                        "12 W for the scene (illustr.), backlightWatts = 0. An "
                        "edge-lit LCD saves nothing here."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            photo_id="oled-subpixels",
            title="Every pixel is its own light",
            script=L(
                novice=(
                    "Here is the idea this monitor is built on. A game "
                    "starts with a night scene: black sky across the top, "
                    "dim rock below, and one small, very bright torch. Look "
                    "at the screen. The four zones of sky are not lit at "
                    "all. Their pixels are switched off, so they use no "
                    "power and they are not wearing out. Only the lit zones "
                    "cost anything, and together they need about twelve "
                    "watts of light-making power, an illustrative figure "
                    "and less than the monitor's electronics use. The "
                    "counter called backlight watts reads zero, because "
                    "there is no backlight. And the torch, covering just "
                    "one and a half percent of the screen, reaches the "
                    "panel's full brightness of 1,300 nits."
                ),
                standard=(
                    "The twin's one idea. A night scene: the top row of "
                    "zones is pure black, the rest is dim rock at 8 nits, "
                    "and one torch covers 1.5% of the screen at 1,300 "
                    "nits. Emission is summed zone by zone, so the four "
                    "black zones contribute exactly nothing: no power and "
                    "no wear. The whole picture needs about 12 W of "
                    "light-making power (illustrative) over a 24 W "
                    "electronics floor, and backlight watts reads zero, as "
                    "it does on every step. The torch reaches the full "
                    "peak because it is small; that figure is reported for "
                    "a 1.5% to 3% window."
                ),
                expert=(
                    "Dark scene: black zones 0 W, 0 wear. 12.4 W emission "
                    "at 24.7 nits (illustr.). backlightWatts = 0. 1.5% "
                    "highlight at 1,300 nits."
                ),
            ),
            camera=panel,
            region_ids=_LIT_IN_THE_DARK_SCENE,
            layer_reveal=_PIXELS,
            trace_cursor=1,
            duration_ms=38_000,
        ),
        TourStep(
            id="the-limiter-dims-white",
            title="A full white screen is not allowed its peak",
            script=L(
                novice=(
                    "Now the game asks every pixel on the screen for that "
                    "same 1,300 nits: a blinding whiteout. The monitor "
                    "does not give it. With eleven million lamps all "
                    "asked for full power at once, the panel would draw "
                    "and heat far more than it is built for. A circuit in "
                    "the timing controller, the chip lit below the screen, "
                    "acts as an automatic brightness limiter and holds the "
                    "whole screen to 300 nits. Light-making power still "
                    "jumps from twelve watts to about 150, both "
                    "illustrative figures. So the 1,300 on the box is for "
                    "small highlights only, and the power the screen draws "
                    "follows the picture."
                ),
                standard=(
                    "A whiteout: every pixel is asked for 1,300 nits. The "
                    "automatic brightness limiter (ABL), part of the timing "
                    "controller, lowers the ceiling for every pixel as the "
                    "whole screen gets brighter, and for a full white "
                    "field it settles at 300 nits. Every zone delivers 300. "
                    "Light-making power is about 150 W (illustrative), "
                    "twelve times the dark scene's, on the same panel. The "
                    "1,300-nit peak applies to small highlights only; the "
                    "limiter's two ends are reported figures and the shape "
                    "between them is illustrative."
                ),
                expert=(
                    "Full-field 1,300 requested, ABL holds 300. 150 W "
                    "emission (illustr.), 12x the dark scene."
                ),
            ),
            camera=frame(*_ZONES, "tcon"),
            region_ids=[*_ZONES, "tcon"],
            layer_reveal=_PIXELS,
            trace_cursor=2,
            duration_ms=30_000,
        ),
        TourStep(
            id="a-quarter-of-the-pixels-twice-as-often",
            title="The 330 Hz mode changes the addressing, not the light",
            script=L(
                novice=(
                    "For a fast shooter the player switches to the "
                    "monitor's second mode. The computer now sends a "
                    "quarter as many picture points, 2560 by 1080, but "
                    "sends them 330 times a second where it sent 165, so "
                    "motion looks smoother. The scaler, lit at the bottom, "
                    "fits that smaller picture to the screen. The screen "
                    "itself has not changed: all eleven million lamps are "
                    "still lit, and this twin reads the mode as each "
                    "incoming point being shown by a square of four lamps. "
                    "Dell has not published how it is done. Because the "
                    "light comes from the lamps and not from the signal, "
                    "the power and the wear depend on the picture exactly "
                    "as before."
                ),
                standard=(
                    "The dual mode: 2560 x 1080 at up to 330 Hz. The source "
                    "addresses 2,764,800 pixels per frame, a quarter as "
                    "many, twice as often, so the pixel rate halves. The "
                    "panel still lights all 11,059,200 emitters; the twin "
                    "reads the mode as each addressed pixel driving a "
                    "2 x 2 block, which is its own reading, since Dell has "
                    "not published the mechanism. Emission and wear are "
                    "computed from the picture alone, so this 99-nit scene "
                    "makes about 50 W of light (illustrative) in either "
                    "mode."
                ),
                expert=(
                    "FHD-330: 1/4 addressed pixels, 2x rate, 4 emitters "
                    "per pixel (twin's reading). Emission independent of "
                    "mode."
                ),
            ),
            camera=frame("px-r3c1", "px-r3c4", "drivers", "input", "scaler", "tcon"),
            region_ids=["input", "scaler", "tcon", "drivers"],
            layer_reveal=_PIXELS,
            trace_cursor=3,
            duration_ms=28_000,
        ),
        TourStep(
            id="a-static-hud-wears-one-corner",
            title="A static HUD wears one corner faster",
            script=L(
                novice=(
                    "Now three hours of an open-world game. The scenery "
                    "moves constantly, but the health bar and mini-map in "
                    "the bottom-left corner stay put, and they are bright. "
                    "This is the price of every pixel being its own lamp: "
                    "a lamp wears a little with the light it makes. Over "
                    "this stretch the corner zone makes about four times "
                    "as much light as each of the others, so its wear "
                    "counter pulls well ahead. Nothing looks wrong "
                    "tonight. If the same corner leads every night, its "
                    "pixels end up dimmer than their neighbours and the "
                    "outline shows through other pictures. That is "
                    "burn-in. The wear rates here are illustrative."
                ),
                standard=(
                    "Three hours at 5K with a static HUD holding the "
                    "bottom-left zone at 250 nits over a moving 60-nit "
                    "scene. An emitter ages with the light it has made, so "
                    "the wear ledger counts nit-hours per zone: 750 for "
                    "the HUD zone in this stretch, 180 for each of the "
                    "others. The HUD zone takes the lead, about 860 "
                    "against roughly 240. Repeated nightly, that gap is "
                    "burn-in: uneven wear and nothing more exotic. Pixel "
                    "shifting softens static edges and cannot move the "
                    "HUD out of its zone. The wear model is linear and "
                    "illustrative."
                ),
                expert=(
                    "Static 250-nit HUD, 3 h: +750 nit-h vs +180. HUD zone "
                    "leads, spread ~628. Differential aging (illustr.)."
                ),
            ),
            camera=frame("px-r2c1", "px-r2c2", "px-r3c1", "px-r3c2"),
            region_ids=[_HUD_ZONE],
            layer_reveal=_PIXELS,
            trace_cursor=4,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-same-panel-at-work",
            title="The same panel at work",
            script=L(
                novice=(
                    "Leave the game for a moment and picture an office day on "
                    "this monitor. The map still shows the game, because "
                    "this is a side calculation. A light theme fills most of "
                    "the screen with a white page, and every white pixel is a "
                    "lamp that is on. A dark theme leaves most of them nearly "
                    "off. With the page at 200 nits, the twin puts the "
                    "monitor at about 110 watts for the light theme and 41 "
                    "for the dark one, and the light theme uses up the wear "
                    "budget about five times faster. The pictures are "
                    "assumed and the rates are illustrative."
                ),
                standard=(
                    "The map still shows the game; this is a side "
                    "calculation with the same model. An office page at 200 "
                    "nits, 85 percent white, draws about 110 watts. The "
                    "mirrored dark theme draws about 41, and the light theme "
                    "makes about five times the nit-hours. Ask the white "
                    "page for 400 nits and the limiter holds it near 321. "
                    "The pictures are assumed and the rates illustrative."
                ),
                expert=(
                    "Off-trace: office picture, 200 nits, 85/15. Light ~110 W, "
                    "dark ~41 W, ~5x nit-hours. Light at 400 asked: ~321 "
                    "(illustr.)."
                ),
            ),
            camera=panel,
            region_ids=_ZONES,
            layer_reveal=_PIXELS,
            trace_cursor=4,
            duration_ms=30_000,
        ),
        TourStep(
            id="compensation-in-the-dark",
            title="The panel looks after itself, in the dark",
            script=L(
                novice=(
                    "The player has gone and the screen is dark. Now the "
                    "monitor does its housekeeping. For several minutes "
                    "the panel-care logic and the timing controller, lit "
                    "here with the driver strip, measure how the pixels "
                    "have drifted and store a small correction for each "
                    "one, so the worn corner is driven a little harder "
                    "next time and the picture looks even. Two honest "
                    "limits. The correction hides the difference; it does "
                    "not give the pixels their life back, and the wear "
                    "counters do not go down. And it only runs with the "
                    "screen dark and the monitor plugged in. This is the "
                    "longest stop of the session, because it is the real "
                    "cost of a screen made of lamps. The seven minutes and "
                    "the trigger are this twin's reading, not Dell's "
                    "published figures."
                ),
                standard=(
                    "The honest cost of self-emission. With the panel "
                    "dark, the compensation cycle runs (pixel refresh, in "
                    "coverage of this monitor): the timing controller "
                    "senses each pixel's drift through the drivers and "
                    "stores a correction. The uncompensated spread falls "
                    "from about 630 nit-hours to zero. The wear ledger "
                    "does not move, because compensation hides uneven "
                    "aging and does not reverse it. The cycle needs a dark "
                    "screen and mains power, so it runs here and at no "
                    "earlier step, and it holds the session's longest "
                    "dwell. Seven minutes at 9 W is illustrative; the "
                    "trigger and duration are the twin's reading."
                ),
                expert=(
                    "Pixel refresh on a dark panel: spread -> 0, wear "
                    "unchanged. ~9 W x 7 min (illustr.). Max dwell."
                ),
            ),
            camera=frame("tcon", "care", "drivers", pad=3.0),
            region_ids=["tcon", "care", "drivers"],
            layer_reveal=_PIXELS,
            trace_cursor=6,
            duration_ms=34_000,
        ),
        TourStep(
            id="the-ledger-closes",
            title="Light is paid for twice",
            script=L(
                novice=(
                    "Step back and look at the whole evening. The backlight "
                    "counter never left zero. The light-making power went "
                    "from nothing, to twelve watts for the night scene, to "
                    "150 for the whiteout, and back to nothing, following "
                    "the picture each time. And the wear counters add up "
                    "to the same light the power meter paid for: every bit "
                    "of light a pixel made was paid for once in "
                    "electricity and once in wear. A screen with a "
                    "backlight spends its power whatever the picture "
                    "shows and wears evenly. This one spends only where "
                    "the picture is bright, and wears only there too."
                ),
                standard=(
                    "The session in one view. Backlight watts was zero on "
                    "every step. Emission followed the picture: 0 W off, "
                    "about 12 W for the dark scene, 150 W for the white "
                    "one. And the two ledgers agree: the energy turned "
                    "into light equals the twin's watts-per-nit constant "
                    "times the mean zone wear, because both count the same "
                    "light. An LCD pays for its backlight whatever the "
                    "picture shows (the PhysicsDisplay app in this "
                    "repository models that case); an OLED pays per pixel, "
                    "in watts now and in wear later."
                ),
                expert=(
                    "backlightWatts = 0 throughout; emission tracks APL; "
                    "emission Wh = k x mean zone wear. Paid in watts and "
                    "in wear."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_BACK,
            trace_cursor=6,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="aw3926qw-tour",
        title="A gaming session inside an OLED monitor",
        intro=L(
            novice=(
                "A guided walk through one evening of games on this "
                "monitor, narrated beat by beat. Sit back and watch, or "
                "pause and click anything to look closer; the tour waits "
                "for you."
            ),
            standard=(
                "A narrated walk through one gaming session. Watch it play, "
                "or pause and explore; Resume tour brings the camera back."
            ),
            expert="Narrated session. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: MonitorAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
