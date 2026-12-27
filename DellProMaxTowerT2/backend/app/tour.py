"""The narrated tour of the Dell Pro Max Tower T2 — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: ten beats that
move a camera over the tower's power map, peel it from what you can reach
from outside (the wall inlet and the supply) through the distribution to the
parts that draw the power, pin the trace at the moments that carry the
story, and narrate each one. The frontend player owns the clock; nothing
here knows about time, IO or the web (AST-checked in ``tests/test_tour.py``,
the same rule as ``engine.py``).

The signature beat is ``the-budget-holds``: the processor and the graphics
card are at their limits together, the sum is under the supply's rating, and
the same sum against the smaller supplies is not. Every claim the scripts
make is one the engine, the anatomy or the tests already make; each beat's
``trace_cursor`` is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy:

    0  what you reach from outside: the wall inlet and the supply
    1  how power is handed out: the 12 V distribution, the slot, the cables
    2  what spends it: processor, cooler, memory, storage, board, card
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import TowerAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "the-budget-holds"

_OUTSIDE = 0
_DISTRIBUTION = 1
_CONSUMERS = 2


def layer_map(anatomy: TowerAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"wall", "supply"}:
            layers[region.id] = _OUTSIDE
        elif region.kind in {"rail", "slot", "aux"}:
            layers[region.id] = _DISTRIBUTION
        else:
            layers[region.id] = _CONSUMERS
    return layers


def build_tour(anatomy: TowerAnatomy) -> Tour:
    """The Pro Max Tower T2 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-tower-under-the-desk",
            title="A tower, drawn by where its power goes",
            script=L(
                novice=(
                    "This is the Dell Pro Max Tower T2, a workstation that "
                    "stands under a desk. Dell called this line Precision "
                    "until 2025. We are looking at a map, not a photograph, "
                    "and the map is drawn by where the electricity goes. "
                    "Along the bottom is the power supply, the box that "
                    "feeds everything. Above it is a band that hands the "
                    "power out, and above that are the parts that use it: "
                    "the processor on the left, the graphics card on the "
                    "right, the big one. The question for this tour is "
                    "simple. Can the supply give the parts what they ask "
                    "for, all at once? The machine is plugged in and off."
                ),
                standard=(
                    "The Dell Pro Max Tower T2, drawn as a power map rather "
                    "than a photograph. Along the bottom, the wall inlet "
                    "and the supply; above them one band, the 12 V "
                    "distribution; above that the consumers: a Core Ultra 9 "
                    "285K under its cooler, memory, storage and the board, "
                    "and an RTX PRO 6000 Blackwell drawn 2.4 times the "
                    "processor's area because it can draw 2.4 times the "
                    "power. The question: does the sum of what they draw "
                    "stay under the supply's rating? It is off."
                ),
                expert=(
                    "Tower T2 power map: inlet + PSU, 12 V band, consumers "
                    "above; CPU:GPU area 250:600. Off."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-supply-sets-the-ceiling",
            title="The supply sets the ceiling",
            script=L(
                novice=(
                    "The power button. The supply turns the wall's "
                    "electricity into the steady kind the parts use, and it "
                    "has a rating: the most it can deliver, hour after "
                    "hour. This one is rated 1,500 watts. Dell also sells "
                    "this tower with 360, 500 and 750 watt supplies. You "
                    "choose one when you order, and it stays. Notice the "
                    "wall inlet beside it: the wall always gives a little "
                    "more than the parts get, because the supply loses some "
                    "as heat on the way through."
                ),
                standard=(
                    "The supply's rails come up. Its rating, 1,500 W here, "
                    "is the continuous DC power it can deliver, and it is "
                    "the one number everything above has to fit under. "
                    "Dell's spec sheet lists 360 W, 500 W and 1,500 W "
                    "options, all 80 PLUS Platinum, and the US configurator "
                    "adds 750 W. The choice is made at purchase. The wall "
                    "draw is the DC load divided by the supply's "
                    "efficiency, so it is always the larger figure."
                ),
                expert=(
                    "Rails up. Rating 1500 W continuous DC; options "
                    "360/500/(750)/1500 W Platinum, fixed at order. wall = "
                    "dc / eta."
                ),
            ),
            camera=frame("psu", "ac-inlet", "rail-12v"),
            region_ids=["psu", "ac-inlet"],
            layer_reveal=_OUTSIDE,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="one-rail-under-everything",
            title="One budget under every part",
            script=L(
                novice=(
                    "The band above the supply is how the power is handed "
                    "out. It runs under every part, from the processor on "
                    "the left to the graphics card on the right, and it is "
                    "drawn as one piece on purpose. There is one budget, "
                    "not one for each part: a watt the graphics card takes "
                    "is a watt the processor cannot have. As the machine "
                    "starts and loads its operating system, the parts are "
                    "taking very little, about 140 watts between them."
                ),
                standard=(
                    "The 12 V distribution spans every consumer and nothing "
                    "else does. It is one band because the budget is one "
                    "number: the processor, the card and the rest draw on "
                    "the same rating. (The real supply splits 12 V into "
                    "several rails with their own limits; the twin models "
                    "the total.) Through POST and boot the sum is about "
                    "140 W, under a tenth of the rating."
                ),
                expert=(
                    "One 12 V band spans all consumers: one budget. Boot "
                    "~140 W DC, <10% load. Per-rail limits not modelled."
                ),
            ),
            camera=frame("rail-12v", "pcie-slot", "gpu-cables", "psu"),
            region_ids=["rail-12v"],
            layer_reveal=_DISTRIBUTION,
            trace_cursor=3,
            duration_ms=24_000,
        ),
        TourStep(
            id="idle-tells-you-nothing",
            title="Idle tells you nothing about the supply",
            script=L(
                novice=(
                    "Now the parts themselves. At the idle desktop the "
                    "whole machine uses about 85 watts. Any of Dell's four "
                    "supplies could give that many times over, so watching "
                    "an idle machine tells you nothing about which supply "
                    "it needs. It does show the price of a big one. "
                    "Supplies waste the least when they are moderately "
                    "busy, and this one is using under a sixteenth of its "
                    "strength, so about a fifth of what comes from the wall "
                    "is lost as heat before it reaches a single part."
                ),
                standard=(
                    "Idle: about 85 W DC (illustrative), under 6% of the "
                    "rating. All four supplies would carry it, so idle says "
                    "nothing about sizing. It does show what headroom "
                    "costs: at 6% load a 1,500 W supply is far below the "
                    "20% point where Platinum's certified efficiency "
                    "begins, about 79% in this model (illustrative), while "
                    "the 360 W supply at the same 85 W would be inside its "
                    "certified range."
                ),
                expert=(
                    "Idle ~85 W DC, <6% load, eta ~79% (illustrative, "
                    "uncertified region). Oversizing costs light-load "
                    "efficiency."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["cpu", "gpu", "ddr5", "board", "psu"],
            layer_reveal=_CONSUMERS,
            trace_cursor=4,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-processor-bursts-first",
            title="The processor goes to 250 W, and stays",
            script=L(
                novice=(
                    "A heavy job starts, and the processor goes first: it "
                    "has to load the scene and prepare it. It jumps to 250 "
                    "watts and its cooler speeds up. The number printed on "
                    "this processor is 125 watts, but that is the everyday "
                    "figure. Flat out it is allowed twice that, and Dell "
                    "says this tower lets it stay there for as long as the "
                    "work lasts. With everything else, the machine now "
                    "needs about 365 watts. That is already more than the "
                    "smallest supply can give, and the graphics card has "
                    "not started."
                ),
                standard=(
                    "The job starts on the processor. The 285K goes to "
                    "Intel's maximum turbo power, 250 W, twice its 125 W "
                    "base power, and Dell states this tower runs a 125 W "
                    "processor at 250 W with unlimited turbo duration "
                    "(Dell's claim). So the budget must hold 250 W, not "
                    "ride out a spike. DC load is about 365 W "
                    "(illustrative): over the 360 W supply's rating before "
                    "the card has drawn anything."
                ),
                expert=(
                    "CPU at 250 W MTP, held (Dell: unlimited tau). ~365 W "
                    "DC exceeds a 360 W rating with the GPU idle."
                ),
            ),
            camera=frame("cpu", "cpu-cooler", "ddr5", "nvme", "board"),
            region_ids=["cpu", "cpu-cooler", "nvme"],
            layer_reveal=_CONSUMERS,
            trace_cursor=5,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-card-has-its-own-cables",
            title="The card is fed twice",
            script=L(
                novice=(
                    "Now the graphics card takes over, and its power "
                    "climbs. Look beneath it. The card is fed in two ways. "
                    "The slot it is plugged into can give it 75 watts, "
                    "enough for a small card and nowhere near enough for "
                    "this one. Everything above that comes through "
                    "separate cables that run straight from the supply to "
                    "the card, and you can see them light up now. The card "
                    "is at about 380 watts and rising, and the whole "
                    "machine is at about 715."
                ),
                standard=(
                    "The card ramps. A x16 slot delivers at most 75 W, so "
                    "above that the auxiliary graphics cables carry the "
                    "difference, and they light on this step for the first "
                    "time. Dell's manual lists two 6-pin and two 8-pin "
                    "graphics connectors on the 1,500 W supply; how the "
                    "card's 16-pin input is cabled from them is not "
                    "published. Mid-ramp: about 380 W of card, 715 W in "
                    "total (illustrative), already over a 500 W rating."
                ),
                expert=(
                    "GPU ~380 W: slot 75 W max + aux cables. ~715 W DC, "
                    "48% load. Cabling to the 16-pin input unpublished."
                ),
            ),
            camera=frame("gpu", "pcie-slot", "gpu-cables", "rail-12v"),
            region_ids=["gpu", "pcie-slot", "gpu-cables"],
            layer_reveal=_CONSUMERS,
            trace_cursor=6,
            duration_ms=28_000,
            # Spec 29: asked after this beat is narrated; the signature beat that
            # follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The graphics card is still climbing towards its maximum of 600 "
                        "watts. The processor is already holding 250 watts, and the "
                        "twin allows 90 watts for everything else. The power supply can "
                        "deliver 1,500 watts. When the card reaches its maximum, how "
                        "much of the supply's power do you think will be left over?"
                    ),
                    standard=(
                        "The card is ramping to its 600 W maximum beside a processor "
                        "holding 250 W, with 90 W allowed for the rest. On the 1,500 W "
                        "supply, how much headroom is left at the peak?"
                    ),
                    expert=(
                        "Peak: 600 W card, 250 W CPU, 90 W rest on 1,500 W. Headroom?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "About 900 watts. Only the graphics card's 600 watts counts "
                            "against the supply, because the processor is fed by the "
                            "motherboard"
                        ),
                        standard=(
                            "900 W: only the card's 600 W counts against the supply's "
                            "rating"
                        ),
                        expert=(
                            "900 W; card only"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "About 685 watts. Once the card is working flat out, the "
                            "processor drops back from 250 watts to its normal 125"
                        ),
                        standard=(
                            "685 W: the processor falls back to its 125 W base power once "
                            "its turbo window ends"
                        ),
                        expert=(
                            "685 W; CPU back at 125 W PBP"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "560 watts. The processor, the card and everything else all "
                            "draw on the same supply at the same time, and they add up to "
                            "940 watts"
                        ),
                        standard=(
                            "560 W: processor, card and the rest are one sum of 940 W "
                            "against one rating"
                        ),
                        expert=(
                            "560 W; one 940 W sum"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "Both big parts are at their limits together: 250 watts of "
                        "processor, 600 watts of graphics card and an illustrative 90 "
                        "watts for the rest make 940 watts. Against a supply that can "
                        "deliver 1,500 watts, that leaves 560 watts spare and nothing "
                        "over the limit. The processor does not drop back, because Dell "
                        "says this tower lets it hold 250 watts for as long as it "
                        "likes. Every part draws on the one supply, so it is a single "
                        "sum. The same sum is 580 watts over the 360 W supply, 440 over "
                        "the 500 W and 190 over the 750 W."
                    ),
                    standard=(
                        "Both at their limits together: 250 W of processor, 600 W of "
                        "card and an illustrative 90 W for the rest make 940 W of DC "
                        "load. Against a 1,500 W rating that is 560 W of headroom and "
                        "zero watts over budget. The processor holds 250 W because Dell "
                        "gives this tower unlimited turbo duration. The same sum is 580 "
                        "W over the 360 W supply, 440 W over the 500 W and 190 W over "
                        "the 750 W."
                    ),
                    expert=(
                        "250 + 600 + 90 = 940 W against 1,500 W: 560 W headroom, zero "
                        "over. Turbo is unlimited, so 250 W holds. Same sum: 580, 440 "
                        "and 190 W over the 360, 500 and 750 W supplies."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The budget holds",
            script=L(
                novice=(
                    "This is the moment the supply was chosen for. The "
                    "graphics card reaches its full 600 watts while the "
                    "processor is still at 250. Add about 90 for everything "
                    "else and the machine needs 940 watts. The supply can "
                    "give 1,500, so 560 are left over and the over-budget "
                    "counter reads zero. Now try the other supplies Dell "
                    "sells with this tower. The 360 watt one falls short by "
                    "580: the card alone wants more than it can give. The "
                    "500 falls short by 440 and the 750 by 190. No setting "
                    "changes that. The supply on the order form decided "
                    "which cards this machine could ever run."
                ),
                standard=(
                    "The signature moment: both at their limits together. "
                    "250 W of processor, 600 W of card (NVIDIA's maximum "
                    "for the RTX PRO 6000 Blackwell Workstation Edition) "
                    "and an illustrative 90 W for the rest make 940 W of "
                    "DC load. Against a 1,500 W rating that is 560 W of "
                    "headroom and zero watts over budget. The same sum is "
                    "580 W over the 360 W supply, 440 W over the 500 W and "
                    "190 W over the 750 W. That is a subtraction on "
                    "published ratings, not a compatibility table, and it "
                    "is why the supply chosen at purchase bounds every "
                    "card the machine will ever run."
                ),
                expert=(
                    "Peak 250 + 600 + 90 = 940 W DC on 1500 W: headroom "
                    "560, over 0. Same sum on 360/500/750 W: -580/-440/-190."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["psu", "rail-12v", "cpu", "gpu", "gpu-cables"],
            layer_reveal=_CONSUMERS,
            trace_cursor=7,
            duration_ms=36_000,
        ),
        TourStep(
            id="hours-not-seconds",
            title="Hours, not seconds",
            script=L(
                novice=(
                    "Three hours later, nothing has eased off. The "
                    "processor is still at 250 watts, the card still at "
                    "600, the total still 940. A supply's rating is about "
                    "exactly this: what it can deliver without a rest. "
                    "Inside the supply about 90 watts have been turning "
                    "into heat the whole time, which the case fans carry "
                    "away along with everything else. The over-budget "
                    "counter has not moved."
                ),
                standard=(
                    "Three hours in, the ledger is the peak's ledger: "
                    "940 W. With Dell's unlimited turbo duration there is "
                    "no fall back to the processor's 125 W base power, so "
                    "the sum of maxima is the continuous load, and a "
                    "rating is a continuous figure. It is the longest "
                    "stage because it is the one that tests the rating. "
                    "The supply dissipates about 90 W itself throughout. "
                    "Headroom 560 W, over budget 0."
                ),
                expert=(
                    "940 W DC held for hours; no PL1 fallback (Dell). PSU "
                    "loss ~90 W. Headroom 560, over 0. Max dwell."
                ),
            ),
            camera=frame("psu", "rail-12v", "gpu", "cpu", "ac-inlet"),
            region_ids=["psu", "ac-inlet", "cpu", "gpu"],
            layer_reveal=_CONSUMERS,
            trace_cursor=8,
            duration_ms=26_000,
        ),
        # DCI-273. No trace cursor: the surge is a step of ?scenario=surge,
        # not of the default trace the tour plays, and no default step makes
        # this claim. The cursor stays on the sustained step, the stage the
        # surge happens in. Every figure is spikes.py's (tests/test_surge.py).
        TourStep(
            id="the-margin-has-a-time-axis",
            title="The margin has a time axis",
            script=L(
                novice=(
                    "A graphics card's power is not perfectly steady. As "
                    "its work changes it can ask for much more for a "
                    "moment. Suppose this card asks for 780 watts instead "
                    "of 600 for a fiftieth of a second. The machine then "
                    "draws 1,120 watts, still under the supply's 1,500. The "
                    "supply also has a safety cut-out that switches "
                    "everything off if it sees too much for too long. Dell "
                    "does not say where this one acts, so the twin guesses "
                    "1,800 watts, judged over about a thousandth of a "
                    "second. A very short spike barely registers; a longer "
                    "one counts almost in full. On a smaller supply, 500 "
                    "watts with a 200 watt card, the same guess says the "
                    "card may jump to 7.73 times its power for a tenth of a "
                    "thousandth of a second, but only 1.64 times for a "
                    "hundredth of a second."
                ),
                standard=(
                    "Card power is not flat. A surge of 1.3 times board "
                    "power for 20 ms takes this build to 1,120 W, still "
                    "under the rating. The supply's over-power protection, "
                    "which Dell does not publish, is modelled as a 1 ms "
                    "filter tripping at 1.2 times the rating, 1,800 W "
                    "(estimates). A 20 ms surge outlasts the filter and "
                    "counts in full; a 100 µs spike counts for a tenth. On "
                    "the 500 W build with the RTX PRO 4500 the card may "
                    "reach 7.73 times its power for 100 µs but only 1.64 "
                    "times for 10 ms. The surge scenario plays it."
                ),
                expert=(
                    "Surge 1.3x / 20 ms: 1,120 W, y < kR = 1,800 W (k 1.2, "
                    "tau 1 ms, est.). 500 W / PRO 4500: h* 7.73 at 0.1 ms, "
                    "1.64 at 10 ms. Long surges bind."
                ),
            ),
            camera=frame("psu", "rail-12v", "gpu", "gpu-cables"),
            region_ids=["psu", "gpu", "gpu-cables"],
            layer_reveal=_CONSUMERS,
            duration_ms=24_000,
        ),
        TourStep(
            id="decided-on-the-order-form",
            title="Decided on the order form",
            script=L(
                novice=(
                    "The job ends and the machine drops back to about 85 "
                    "watts. Through all of it the supply's limit never "
                    "changed, and the machine never asked for more than "
                    "the supply could give. That was not luck and it was "
                    "not managed while the job ran. It was settled when the "
                    "machine was ordered, by picking the one supply big "
                    "enough for this processor and this card together. A "
                    "buyer who wants a big card someday has to buy the "
                    "supply for it on day one."
                ),
                standard=(
                    "Back to idle draw. Across the trace the rating was "
                    "constant, the DC load was always CPU + GPU + rest, "
                    "headroom never fell below 560 W and over budget never "
                    "left zero. The zero was earned at purchase: only the "
                    "1,500 W supply's rating exceeds this build's sum. "
                    "Decide the largest card the tower will ever hold, and "
                    "order the supply for that card."
                ),
                expert=(
                    "Idle again. Min headroom 560 W, over 0 throughout. "
                    "Size the PSU to the largest card the chassis will "
                    "ever hold."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=9,
            duration_ms=24_000,
        ),
    ]

    return Tour(
        id="promax-tower-t2-tour",
        title="Inside a Pro Max Tower T2, as it spends its power budget",
        intro=L(
            novice=(
                "A guided walk through the tower as it starts up and runs a "
                "heavy job, counting the watts at every step. Sit back and "
                "watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through the tower's power budget, from the "
                "power button to hours of rendering. Watch it play, or "
                "pause and explore; Resume tour brings the camera back."
            ),
            expert="Narrated power-budget walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: TowerAnatomy) -> TourResponse:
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
