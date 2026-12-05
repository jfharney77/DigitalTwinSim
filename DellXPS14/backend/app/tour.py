"""The narrated tour of the Dell XPS 14 (2026) — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera across the board-and-SoC map, peel it from the parts of
the laptop you could point at (battery, panel, memory, fans) to the SoC's
tiles and then to the cores themselves, pin the day trace at the moments
that carry the story, and narrate each one. The frontend player owns the
clock; nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``big-cores-sleep``: on the idle desktop the island
carries everything, and the P-cores, E-cores, ring and L3 are power-gated.
Every claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; each beat's ``trace_cursor`` is the
step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``LaptopAnatomy`` is unchanged:

    0  the laptop around the chip: battery, panel, memory, EC, fans
    1  the SoC's tiles and blocks: graphics tile, platform tile, NPU,
       media engines, memory-side cache
    2  the cores: P-cores, E-core clusters, the ring and L3, the island
"""

from __future__ import annotations

from twinkit.tour import (
    TourChoice,
    TourQuestion,
    CameraTarget,
    Tour,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import LaptopAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "big-cores-sleep"

_BOARD = 0
_TILES = 1
_CORES = 2

_PCORES = [f"pcore-{i}" for i in range(1, 5)]
_ECLUSTERS = ["ecluster-a", "ecluster-b"]


def layer_map(anatomy: LaptopAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"pcore", "ecore", "ring", "lpcore"}:
            layers[region.id] = _CORES
        elif region.tile != "board":
            layers[region.id] = _TILES
        else:
            layers[region.id] = _BOARD
    return layers


def build_tour(anatomy: LaptopAnatomy) -> Tour:
    """The XPS 14 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    compute_tile = frame(*_PCORES, *_ECLUSTERS, "ring-l3", "lp-island", "media")

    steps = [
        TourStep(
            id="laptop-from-above",
            title="A thin laptop and a fixed budget",
            script=L(
                novice=(
                    "This is the Dell XPS 14, the 2026 model Dell brought "
                    "back at the CES trade show. We are looking at a "
                    "simplified map of its insides. Along the top is the "
                    "processor, drawn as its separate pieces of silicon. "
                    "Along the bottom is the battery, which holds 70 "
                    "watt-hours of energy, enough to supply one watt for "
                    "seventy hours. The screen, the memory, the power "
                    "controller and the fans sit to the right. The whole "
                    "story of this tour is how that fixed amount of energy "
                    "gets spent over a day, and why most of the processor is "
                    "switched off for most of it. The lid is just opening."
                ),
                standard=(
                    "The Dell XPS 14 (2026), the XPS revival from CES 2026, "
                    "drawn as a map of where the watts go. The top band is "
                    "the Core Ultra Series 3 package, drawn as its tiles; "
                    "the bottom is the 70 Wh battery (Dell), with the "
                    "panel, the LPDDR5X, the embedded controller and the "
                    "fans to the right. The day that follows is spent "
                    "against that fixed budget, and runtime is simply "
                    "watt-hours divided by watts. The lid is opening."
                ),
                expert=(
                    "XPS 14 (2026), Panther Lake package on top, 70 Wh pack "
                    "below. Runtime = Wh / W. Lid opening."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_BOARD,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="boot-wakes-everything",
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Starting up is over. The laptop now sits on its desktop "
                        "while someone reads a page. The processor has four big, fast "
                        "cores, called P-cores. How many of those four do you think "
                        "stay awake to keep the idle desktop going?"
                    ),
                    standard=(
                        "Boot is over and the desktop is idle. How many of the four "
                        "P-cores stay awake to carry it?"
                    ),
                    expert=(
                        "Idle desktop after boot: P-cores awake?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "All four stay awake. They just run slowly so that they use "
                            "less power"
                        ),
                        standard=(
                            "All four stay awake, clocked down to save power"
                        ),
                        expert=(
                            "Four, at reduced clocks"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "One stays awake to look after the desktop, and the other "
                            "three are switched off"
                        ),
                        standard=(
                            "One stays awake to run the desktop while the other three are "
                            "gated"
                        ),
                        expert=(
                            "One; three gated"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "None of them. Four small low-power cores do all the work, "
                            "and the big cores are switched off completely"
                        ),
                        standard=(
                            "None: the four LP E-cores of the low-power island carry "
                            "everything and the P-cores are power-gated"
                        ),
                        expert=(
                            "Zero; LP E-core island only, P-cores gated"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The four big P-cores and the eight middle-sized E-cores "
                        "share a connection called the ring bus, along with 18 "
                        "megabytes of shared fast memory, the L3 cache. The four "
                        "small cores of the low-power island sit apart from them. "
                        "They are on the same chip but not on the ring, and they "
                        "reach memory another way, through the memory-side cache. So "
                        "on the idle desktop the island does everything. The P-cores, "
                        "the E-cores, the ring and the L3 have their power switched "
                        "off, which is called power gating. The count of P-cores "
                        "awake reads zero, and the processor chip falls to about 0.7 "
                        "watts, an illustrative figure."
                    ),
                    standard=(
                        "The low-power island's four LP E-cores sit on the same die "
                        "but off the ring, reaching memory through the memory-side "
                        "cache. So on the idle desktop the island carries everything "
                        "while the P-cores, the E-cores, the ring and the L3 are "
                        "power-gated, their rails switched off. P-cores awake reads "
                        "zero and the package falls to about 0.7 W (illustrative)."
                    ),
                    expert=(
                        "The island is off the ring, so P-cores, E-cores, ring and L3 "
                        "are power-gated at idle. P-cores awake: 0; package about "
                        "0.7 W (illustrative)."
                    ),
                ),
            ),
            title="Boot is a burst",
            script=L(
                novice=(
                    "We look inside the processor package. It is really "
                    "three chips working together: a compute tile on the "
                    "left with all the processor cores, a graphics tile, "
                    "and a platform tile that handles Wi-Fi, USB and "
                    "storage. Starting up is hard work done in a hurry, so "
                    "for about twenty seconds everything is awake and the "
                    "fans spin. The chip draws around thirty watts here, an "
                    "illustrative figure, and at that rate the battery "
                    "would last only about two hours. That is fine, because "
                    "it only lasts a moment."
                ),
                standard=(
                    "Inside the package there are three tiles: the compute "
                    "tile with every CPU core, the NPU and the media "
                    "engines; the Arc graphics tile; and the platform "
                    "controller tile for Wi-Fi, Thunderbolt and PCIe. Boot "
                    "and sign-in are a burst, so every cluster wakes and "
                    "the fans spin. The package runs around 30 W "
                    "(illustrative), which would empty the pack in about "
                    "two hours if it lasted. It lasts twenty seconds."
                ),
                expert=(
                    "Three tiles: compute, graphics, platform. Boot wakes "
                    "all clusters, ~30 W (illustrative), ~2 h at that draw."
                ),
            ),
            camera=frame(*_PCORES, "gpu-tile", "pct", "lp-island"),
            region_ids=[
                *_PCORES, *_ECLUSTERS, "ring-l3", "lp-island", "msc", "media",
                "gpu-tile", "pct",
            ],
            layer_reveal=_TILES,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The big cores sleep",
            script=L(
                novice=(
                    "Here is the idea this whole laptop is built around. "
                    "Look at the compute tile. Across the top are the four "
                    "big cores and the eight middle ones, all sitting on a "
                    "shared highway with a shared cache, the strip beneath "
                    "them. Below and apart from that highway sits the "
                    "low-power island: four small cores with their own "
                    "route to memory. On the idle desktop, the island does "
                    "everything, and the big cores, the middle cores, the "
                    "highway and its cache are switched fully off. Not "
                    "slowed down: off. The counter of big cores awake reads "
                    "zero. The chip now draws less than a watt, and the "
                    "battery would last about twenty hours at this rate."
                ),
                standard=(
                    "The twin's one idea. The four P-cores and the eight "
                    "E-cores sit on the ring bus with the 18 MB L3, the "
                    "strip beneath them. The low-power island's four LP "
                    "E-cores sit below and apart, on the same die but off "
                    "the ring, reaching memory through the memory-side "
                    "cache. So on the idle desktop the island carries "
                    "everything while the P-cores, the E-cores, the ring and "
                    "the L3 are power-gated, their rails switched off. "
                    "P-cores awake reads zero. The package falls to about "
                    "0.7 W, and runtime at this draw is about twenty hours "
                    "(illustrative)."
                ),
                expert=(
                    "LP island off-ring; idle runs there with P, E, ring "
                    "and L3 gated. pCoresAwake = 0, ~0.7 W package, ~21 h."
                ),
            ),
            camera=compute_tile,
            region_ids=["lp-island", "msc", "media"],
            layer_reveal=_CORES,
            trace_cursor=2,
            duration_ms=36_000,
        ),
        TourStep(
            id="call-on-the-island",
            title="A video call without a big core",
            script=L(
                novice=(
                    "A forty-five-minute video call begins. It sounds "
                    "demanding, but special-purpose parts do most of it. "
                    "The image processor cleans up the camera picture, the "
                    "video engine compresses and decompresses the video, "
                    "and the NPU, a section built for running small AI "
                    "models cheaply, blurs the background. The four small "
                    "island cores coordinate. The big cores stay off the "
                    "whole time. The chip draws under three watts, and "
                    "about ten hours of calls would fit in the battery."
                ),
                standard=(
                    "A 45-minute video call, still island work. The image "
                    "signal processor cleans up the webcam feed, the media "
                    "engine encodes and decodes, and NPU 5 (50 TOPS, per "
                    "Intel) runs the background blur and noise "
                    "suppression. All four LP E-cores coordinate; the "
                    "P-cores stay gated for the whole call. Package power "
                    "is about 2.8 W, under the twin's 5 W light-phase "
                    "ceiling, and about ten hours of calls fit in the pack "
                    "(illustrative)."
                ),
                expert=(
                    "Call: ISP + media + NPU 5 on the island, P-cores "
                    "gated. ~2.8 W package < 5 W ceiling; ~10 h."
                ),
            ),
            camera=frame("lp-island", "msc", "npu", "media", pad=3.0),
            region_ids=["lp-island", "msc", "npu", "media"],
            layer_reveal=_CORES,
            trace_cursor=3,
            duration_ms=28_000,
        ),
        TourStep(
            id="burst-wakes-the-big-cores",
            title="A compile wakes the big cores",
            script=L(
                novice=(
                    "Now a large program needs building, and that is more "
                    "than the small cores can manage. The work spreads to "
                    "the eight middle cores and then the four big ones, the "
                    "shared highway and cache switch back on, and the fans "
                    "spin up. For about half a minute the chip may run "
                    "above its long-term limit, around forty watts in this "
                    "illustrative day. At that rate the battery would be "
                    "empty in under an hour and a half. One minute of this "
                    "costs about as much as fourteen minutes of idle."
                ),
                standard=(
                    "A compile outgrows the island, so Thread Director "
                    "escalates it to the E-cores and then the P-cores; the "
                    "ring and the L3 wake with them, and the fans spin. For "
                    "its first stretch the package runs at PL2, the "
                    "short-term power limit, about 40 W here "
                    "(illustrative; Intel rates the X7 358H up to 80 W). "
                    "Runtime at this draw falls under an hour and a half, "
                    "and one minute costs what about fourteen minutes of "
                    "idle cost. This is the day's expensive stretch."
                ),
                expert=(
                    "Compile: LP → E → P, ring and L3 up, fans on. PL2 "
                    "~40 W (illustr.), < 1.5 h at this draw; 1 min ≈ 14 min "
                    "idle."
                ),
            ),
            camera=frame(*_PCORES, *_ECLUSTERS, "ring-l3"),
            region_ids=[*_PCORES, *_ECLUSTERS, "ring-l3"],
            layer_reveal=_CORES,
            trace_cursor=4,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-ledger",
            title="The ledger: watt-hours divided by watts",
            script=L(
                novice=(
                    "The chip's short-term allowance runs out and it "
                    "settles to twenty-five watts until the build is done. "
                    "Now look at the battery. Its charge falls by the power "
                    "drawn multiplied by the time it was drawn for, nothing "
                    "more mysterious than that, and the hours-left figure "
                    "is simply the charge left divided by the power right "
                    "now. Add up the burst: just over three minutes of "
                    "hard work took more energy than the whole half hour of "
                    "idle before it."
                ),
                standard=(
                    "PL2 fades to PL1, the sustained limit, at the 358H's "
                    "25 W base power (Intel), and the compile finishes. "
                    "Now the battery. Its charge falls by power multiplied "
                    "by time, step by step, and the runtime figure is the "
                    "charge left divided by the draw right now; the twin "
                    "shows both sums. Just over three minutes of burst took "
                    "more watt-hours than the entire half hour of idle."
                ),
                expert=(
                    "PL1 25 W. Wh drawn = ∫(package + platform) dt; runtime "
                    "= Wh / W. Burst > 30 min idle in Wh."
                ),
            ),
            camera=frame("battery", pad=2.0),
            region_ids=["battery"],
            layer_reveal=_CORES,
            trace_cursor=5,
            duration_ms=26_000,
        ),
        TourStep(
            id="back-to-the-island",
            title="Back to the island",
            script=L(
                novice=(
                    "The build is finished, so the big cores switch off "
                    "again and the fans stop. The evening is a streamed "
                    "film: the video engine decodes it and two of the small "
                    "cores keep the stream flowing. The battery would last "
                    "about eighteen hours at this rate. Dell says this "
                    "laptop can stream Netflix for up to 27 hours. That is "
                    "Dell's claim, measured on a model with a different "
                    "processor and a plain LCD screen."
                ),
                standard=(
                    "The burst is over and the big cores gate again: "
                    "P-cores, E-cores, ring, L3, fans. The evening is "
                    "streaming playback on the island, with the media "
                    "engine decoding and two LP E-cores feeding the stream, "
                    "at about 3.4 W and eighteen hours at this rate "
                    "(illustrative). Dell claims up to 27 hours of Netflix "
                    "streaming, tested on a Core Ultra 7 355 with the 2K "
                    "LCD; 70 Wh over 27 hours is about 2.6 W."
                ),
                expert=(
                    "Island playback ~3.4 W, ~18 h. Dell's 27 h claim "
                    "(355, LCD) ⇒ ~2.6 W."
                ),
            ),
            camera=compute_tile,
            region_ids=["lp-island", "msc", "media"],
            layer_reveal=_CORES,
            trace_cursor=6,
            duration_ms=28_000,
        ),
        TourStep(
            id="standby-overnight",
            title="Lid shut, still connected",
            script=L(
                novice=(
                    "The lid closes for the night. The screen goes dark and "
                    "nearly everything switches off, but the Wi-Fi stays "
                    "connected and one small core wakes now and then to "
                    "fetch mail. Windows calls this Modern Standby. Eight "
                    "hours of it cost only about one watt-hour. Over the "
                    "whole day, the big cores were awake for the start-up "
                    "and the build, under four minutes, and asleep for "
                    "everything else. That is where the battery life came "
                    "from."
                ),
                standard=(
                    "Lid shut: Modern Standby. The panel is off, the "
                    "platform tile keeps Wi-Fi associated, and one LP "
                    "E-core wakes now and then to sync. Eight hours cost "
                    "about 1.2 Wh (illustrative). Over the day the P-cores "
                    "were awake for the boot and the compile, under four "
                    "minutes, and gated for everything else. That is where "
                    "the battery life came from."
                ),
                expert=(
                    "Modern Standby ~0.15 W, ~1.2 Wh / 8 h. P-cores awake "
                    "< 4 min of the day."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_BOARD,
            trace_cursor=7,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="xps14-tour",
        title="A day inside an XPS 14",
        intro=L(
            novice=(
                "A guided walk through one day of this laptop on battery, "
                "narrated beat by beat. Sit back and watch, or pause and "
                "click anything to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through a day on battery. Watch it play, "
                "or pause and explore; Resume tour brings the camera back."
            ),
            expert="Narrated day on battery. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: LaptopAnatomy) -> TourResponse:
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
