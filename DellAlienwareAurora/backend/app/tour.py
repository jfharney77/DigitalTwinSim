"""The narrated tour of the Alienware Aurora (ACT1250) — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: eight beats
that move a camera over the power map, peel it from what you can see from
outside (the openings and the cord) through the supply and the board to the
two parts that spend most of the budget, pin the trace at the moments that
carry the story, and narrate each one. The frontend player owns the clock;
nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``a-known-build-closes-the-budget``: processor and
card are at their published limits together, the supply's output adds up to
422 W, and 78 W of its 500 are unspent. Every figure the scripts speak is
one the engine computes; each beat's ``trace_cursor`` is the step whose
description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy:

    0  what you see from outside: the intake, the vents, the cord
    1  the supply and what it feeds first: board, regulators, memory, drive, cooler
    2  the two big spenders: processor and graphics card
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

from .engine import (
    BUILDS_WITHOUT_A_LISTED_SUPPLY,
    CPU_GAMING_W,
    CPU_MAX_TURBO_W,
    GPU_REQUIRED_SYSTEM_W,
    GPU_TGP_W,
    REST_W,
    budget,
    builds,
)
from .leveling import L
from .models import TowerAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "a-known-build-closes-the-budget"

_OUTSIDE = 0
_SUPPLY = 1
_SPENDERS = 2

_GAME = budget(CPU_GAMING_W, GPU_TGP_W, REST_W)
_BURST = budget(CPU_MAX_TURBO_W, 45, REST_W)
_BOTH = budget(CPU_MAX_TURBO_W, GPU_TGP_W, REST_W)
_MARGIN = GPU_REQUIRED_SYSTEM_W - _BOTH.dc_load_w
_BIG = next(b for b in builds() if b.id == "265f-5080")


def layer_map(anatomy: TowerAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"vent", "wall"}:
            layers[region.id] = _OUTSIDE
        elif region.kind in {"cpu", "gpu"}:
            layers[region.id] = _SPENDERS
        else:
            layers[region.id] = _SUPPLY
    return layers


def build_tour(anatomy: TowerAnatomy) -> Tour:
    """The Aurora tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-tower-drawn-by-its-watts",
            title="A tower, drawn by where its watts go",
            script=L(
                novice=(
                    "This is the Alienware Aurora, a gaming computer, seen "
                    "from the side with its front on the left. It is a map, "
                    "not a photograph, and it is drawn by where the "
                    "electricity goes. At the bottom is the power supply, "
                    "the box that shares electricity out to every part. It "
                    "can share out 500 watts at once and no more. The "
                    "question for this tour is whether 500 is enough. The "
                    "computer is switched off, so nothing is being spent."
                ),
                standard=(
                    "The Alienware Aurora desktop in side elevation, front "
                    "at the left, drawn as a power map. One 500 watt supply "
                    "at the bottom feeds everything above it: a Core Ultra "
                    "7 265F through the board's regulators, a GeForce RTX "
                    "5060 Ti, and the rest. The tour treats the 500 watts "
                    "as a budget and follows it. The supply is off, and all "
                    "500 watts are unspent."
                ),
                expert=(
                    "Aurora power map, side elevation, front left. One "
                    "500 W supply, 265F, RTX 5060 Ti. Off."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="one-supply-one-number",
            title="One supply, one number",
            script=L(
                novice=(
                    "Here is the power supply and the cord to the wall. "
                    "The supply is switched on now, but the computer is "
                    "still off, and only a tiny part of it is awake, "
                    "waiting for the power button. That takes about 2 "
                    "watts, by our estimate. The label says 500 watts and "
                    "Platinum. Platinum is a grade for how little a supply "
                    "wastes: at least 89 parts in every 100 it takes from "
                    "the wall must reach the computer."
                ),
                standard=(
                    "The supply and the cord. Dell lists it as 500 watts, "
                    "80 PLUS Platinum, and publishes nothing else about "
                    "it. Platinum certifies at least 90 percent efficiency "
                    "at a fifth of full load, 92 at half and 89 at full "
                    "load. In standby only the standby output is live, "
                    "about 2 watts by the twin's estimate, so 498 watts of "
                    "the budget are unspent."
                ),
                expert=(
                    "500 W Platinum (90/92/89% minimums). Standby ~2 W "
                    "(estimate); 498 W unspent."
                ),
            ),
            camera=frame("psu", "wall", pad=4.0),
            region_ids=["psu", "wall"],
            layer_reveal=_SUPPLY,
            trace_cursor=1,
            duration_ms=28_000,
        ),
        TourStep(
            id="what-nvidia-cannot-see",
            title="What NVIDIA cannot see",
            script=L(
                novice=(
                    "This is the graphics card, the part that draws the "
                    "game's pictures. The company that designs it, NVIDIA, "
                    "says on its website that a computer with this card "
                    "needs a 600 watt power supply. This computer has a "
                    "500 watt one. NVIDIA is not wrong, and neither is "
                    "Dell. NVIDIA has to give one number for every "
                    "computer the card might ever be put in, so it "
                    "imagines a hungry one. Dell knows exactly what else "
                    "is in this box."
                ),
                standard=(
                    "The graphics card, idling on the desktop. NVIDIA "
                    "lists it at 180 watts and gives a required system "
                    "power of 600 watts. That second figure is for a "
                    "system NVIDIA cannot see, and its footnote says it "
                    "is based on a PC with a Ryzen 9 9950X. Dell fits a "
                    "500 watt supply because it knows which processor "
                    "sits beside the card. The next beats add up what "
                    "that processor and this card can draw."
                ),
                expert=(
                    "RTX 5060 Ti: 180 W, NVIDIA asks for 600 W (generic, "
                    "9950X basis). Dell fits 500 W."
                ),
            ),
            camera=frame("gpu", "vent-side", "psu"),
            region_ids=["gpu"],
            layer_reveal=_SPENDERS,
            trace_cursor=3,
            duration_ms=30_000,
        ),
        TourStep(
            id="a-game-takes-two-thirds",
            title="A game takes two thirds",
            script=L(
                novice=(
                    "A game is running. The graphics card works as hard as "
                    "it is allowed to, which is 180 watts. The processor "
                    "has an easier time in a game, and with the small "
                    f"losses on the way it costs {_GAME.cpu_rail_w}. "
                    "Everything else, the fans and memory and lights, "
                    f"takes 40. That adds up to {_GAME.dc_load_w} watts, "
                    "about two thirds of what the supply can give. This "
                    "is how the computer spends most of its working life."
                ),
                standard=(
                    "A game. The card is at its 180 watt limit. The "
                    "processor is estimated at 90 watts, which is "
                    f"{_GAME.cpu_rail_w} at the supply. Everything else is "
                    "estimated at 40. The supply delivers "
                    f"{_GAME.dc_load_w} watts, {_GAME.load_percent:.0f} "
                    f"percent of its rating, with {_GAME.headroom_w} "
                    f"unspent. It draws about {_GAME.wall_w:.0f} watts "
                    f"from the wall and keeps about {_GAME.heat_w:.0f} as "
                    "its own heat."
                ),
                expert=(
                    f"Gaming: {_GAME.cpu_rail_w} + 180 + 40 = "
                    f"{_GAME.dc_load_w} W, {_GAME.load_percent:.0f}%. "
                    f"Wall ~{_GAME.wall_w:.0f} W."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["psu", "gpu", "cpu", "vrm"],
            layer_reveal=_SPENDERS,
            trace_cursor=4,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-regulators-take-a-tenth",
            title="The regulators take a tenth",
            script=L(
                novice=(
                    "The game loads a new level, and for a moment the "
                    "processor does all the work, at the most its maker "
                    "allows: 182 watts. But the supply cannot feed the "
                    "processor directly. Small converters on the main "
                    "board step the electricity down first, and they lose "
                    "about a tenth of it as heat, by our estimate. So the "
                    f"supply has to hand over {_BURST.cpu_rail_w} watts "
                    "for the processor to get 182."
                ),
                standard=(
                    "A level load. The processor runs at its maximum "
                    "turbo power, 182 watts. It is fed through the "
                    "board's regulators, a 12-phase design by Dell's "
                    "account, which the twin assumes are 90 percent "
                    f"efficient. The supply therefore delivers "
                    f"{_BURST.cpu_rail_w} watts for it, and "
                    f"{_BURST.vrm_loss_w} watts are heat on the board. "
                    "At its limit the processor costs this supply more "
                    "than the card does at its own."
                ),
                expert=(
                    f"CPU at 182 W: rail {_BURST.cpu_rail_w} W at an "
                    f"assumed 0.90, {_BURST.vrm_loss_w} W lost in the VRM."
                ),
            ),
            camera=frame("vrm", "cpu", "cooler", "board"),
            region_ids=["vrm", "cpu"],
            layer_reveal=_SPENDERS,
            trace_cursor=5,
            duration_ms=28_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "In a moment the processor and the graphics card "
                        "will both work as hard as they can at the same "
                        "time. NVIDIA says a computer with this card "
                        "needs a 600 watt supply, and this one has 500. "
                        "What do you think the sum will show?"
                    ),
                    standard=(
                        "Next the processor and the card run at their "
                        "published limits together. NVIDIA asks for "
                        "600 W; the supply is 500 W. What does the "
                        "budget show?"
                    ),
                    expert="Both at their limits on 500 W. Budget?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "The parts ask for about 600 watts, which is "
                            "more than the supply can give, so the "
                            "computer has to slow itself down"
                        ),
                        standard=(
                            "The load reaches about 600 W, over the "
                            "rating, and the machine has to throttle"
                        ),
                        expert="About 600 W; over budget",
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            f"The parts ask for about {_BOTH.dc_load_w} "
                            "watts, so the supply still has about "
                            f"{_BOTH.headroom_w} watts it is not using"
                        ),
                        standard=(
                            f"The load is about {_BOTH.dc_load_w} W, "
                            f"leaving about {_BOTH.headroom_w} W of the "
                            "500 W unspent"
                        ),
                        expert=f"About {_BOTH.dc_load_w} W; {_BOTH.headroom_w} W spare",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "The parts ask for exactly 500 watts, "
                            "because Dell chose the supply to match "
                            "them with nothing left over"
                        ),
                        standard=(
                            "The load is exactly 500 W: the supply was "
                            "sized to the build with no margin"
                        ),
                        expert="Exactly 500 W; no margin",
                    )),
                ],
                explanation=L(
                    novice=(
                        f"The processor costs the supply {_BOTH.cpu_rail_w} "
                        "watts, the card 180 and everything else 40. "
                        f"That makes {_BOTH.dc_load_w}, and 500 take away "
                        f"{_BOTH.dc_load_w} leaves {_BOTH.headroom_w}. "
                        "NVIDIA's 600 allows for a hungrier processor "
                        "than this one. Two of the numbers are our "
                        "estimates, so the answer is about right, not "
                        "exact."
                    ),
                    standard=(
                        f"{_BOTH.cpu_rail_w} W of processor rail, 180 W "
                        "of card and 40 W for the rest come to "
                        f"{_BOTH.dc_load_w} W, {_BOTH.headroom_w} W "
                        "inside the rating. NVIDIA's 600 W carries an "
                        "allowance for a system it cannot see. The "
                        "regulator efficiency and the 40 W are estimates."
                    ),
                    expert=(
                        f"{_BOTH.cpu_rail_w} + 180 + 40 = "
                        f"{_BOTH.dc_load_w} W; {_BOTH.headroom_w} W "
                        "spare. VRM and rest estimated."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="A known build closes the budget",
            script=L(
                novice=(
                    "Now both at once: the processor and the graphics "
                    "card flat out together. The processor costs the "
                    f"supply {_BOTH.cpu_rail_w} watts, the card 180, and "
                    "everything else 40. That comes to "
                    f"{_BOTH.dc_load_w} watts. The supply can give 500, "
                    f"so {_BOTH.headroom_w} watts are still unspent, and "
                    "the count of watts over the limit reads 0. NVIDIA "
                    "asked for 600 because it has to allow for any "
                    "computer. Dell knows this one, so it can do the sum. "
                    "Two of the numbers in it are our estimates."
                ),
                standard=(
                    "Both limits together. The processor rail is "
                    f"{_BOTH.cpu_rail_w} watts, the card 180, the rest "
                    f"40: {_BOTH.dc_load_w} watts, "
                    f"{_BOTH.load_percent:.0f} percent of the rating, "
                    f"with {_BOTH.headroom_w} watts unspent and 0 over. "
                    "The budget closes on the supply Dell fits. NVIDIA's "
                    f"600 watts would leave {_MARGIN} more: the "
                    "allowance a card maker needs for a processor it "
                    "cannot see. The regulator efficiency and the 40 "
                    "watts are estimates, and this is a sum of steady "
                    "watts only."
                ),
                expert=(
                    f"Both limits: {_BOTH.cpu_rail_w} + 180 + 40 = "
                    f"{_BOTH.dc_load_w} W of 500, {_BOTH.headroom_w} W "
                    f"spare, 0 over. NVIDIA's 600 leaves {_MARGIN} more."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["wall", "psu", "vrm", "cpu", "gpu", "board"],
            layer_reveal=_SPENDERS,
            trace_cursor=6,
            duration_ms=34_000,
        ),
        TourStep(
            id="what-the-supply-keeps",
            title="What the supply keeps for itself",
            script=L(
                novice=(
                    "A power supply is never perfect. Some of what it "
                    "takes from the wall turns into heat inside it and "
                    "never reaches the computer. With everything flat "
                    f"out, this one takes about {_BOTH.wall_w:.0f} watts "
                    f"from the wall to hand over {_BOTH.dc_load_w}, and "
                    f"the other {_BOTH.heat_w:.0f} or so warm the supply "
                    "itself. Those figures use the worst a supply of its "
                    "grade is allowed to do, so the real one wastes that "
                    "much or less."
                ),
                standard=(
                    f"At {_BOTH.load_percent:.0f} percent load the "
                    "Platinum minimum is "
                    f"{_BOTH.efficiency_percent:.1f} percent, so "
                    f"delivering {_BOTH.dc_load_w} watts takes about "
                    f"{_BOTH.wall_w:.0f} from the wall, and about "
                    f"{_BOTH.heat_w:.0f} watts stay in the supply as "
                    "heat. Those are the least a certified unit must "
                    "achieve, so a real one draws that or less. Dell's "
                    "cord is rated 13 amps at 125 volts, and this is "
                    "about 4."
                ),
                expert=(
                    f"Platinum minimum {_BOTH.efficiency_percent:.1f}%: "
                    f"wall ~{_BOTH.wall_w:.0f} W, supply heat "
                    f"~{_BOTH.heat_w:.0f} W. Upper bounds."
                ),
            ),
            camera=frame("psu", "wall", pad=4.0),
            region_ids=["psu", "wall"],
            layer_reveal=_SPENDERS,
            trace_cursor=6,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-builds-nobody-lists-a-supply-for",
            title="The builds nobody lists a supply for",
            script=L(
                novice=(
                    "Back at the desktop, with the case closed again. One "
                    "more thing. Dell sells this computer with bigger "
                    "graphics cards too. For "
                    f"{BUILDS_WITHOUT_A_LISTED_SUPPLY} of the six "
                    "versions on its page, Dell does not say which power "
                    "supply is inside. Do the same sum for the biggest "
                    f"card and it comes to about {_BIG.dc_load_watts} "
                    "watts, more than a 500 watt supply can give. So "
                    "those versions must have a bigger supply, and we "
                    "do not know which. We count them and do not guess."
                ),
                standard=(
                    "Idle again, and the case closed. Dell's page lists "
                    "six builds and shows a supply for the RTX 5060 Ti "
                    f"ones only. The other {BUILDS_WITHOUT_A_LISTED_SUPPLY}, "
                    "one with an RTX 5070 and three with an RTX 5080, "
                    "show none. The same budget puts the RTX 5080 with "
                    f"this processor at about {_BIG.dc_load_watts} "
                    "watts, so it cannot be on the 500 watt supply. The "
                    "twin counts those builds and does not model them."
                ),
                expert=(
                    f"{BUILDS_WITHOUT_A_LISTED_SUPPLY} of 6 builds list "
                    f"no supply. RTX 5080 budgets at ~{_BIG.dc_load_watts} W: "
                    "not the 500 W unit."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=7,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="alienware-aurora-tour",
        title="Inside an Aurora, following the watts",
        intro=L(
            novice=(
                "A guided walk through the computer from switched off to "
                "working as hard as it can, counting what each part takes "
                "from the power supply. Sit back and watch, or pause and "
                "click anything to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through the Aurora's power budget, from "
                "standby to processor and card at their limits. Watch it "
                "play, or pause and explore; Resume tour brings the "
                "camera back."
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
