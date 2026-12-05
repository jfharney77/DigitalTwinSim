"""The narrated tour of the Vera Rubin NVL72 compute tray — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats
that move a camera over one compute tray, peel it from what is outside the
tray (the rack's services and the network cables), to the modules, to the
midplane and coolant rail the modules mate to, pin the assembly trace at
the moments that carry the story, and narrate each one. The frontend player
owns the clock; nothing here knows about time, IO or the web (AST-checked
in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``tray-without-cables``: with the tray in service,
the ledger reads 16 internal mates and no cable among them, while the same
ledger counted under the cabled design reads 38. Every claim the scripts
make is one the engine, the anatomy or ``tests/test_engine.py`` already
makes; the trace index named in each beat is the step whose description
says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  outside the tray: the rack's busbar, spine and manifold; the fabric
    1  the modules
    2  what the modules mate to: the midplane and the coolant rail
"""

from __future__ import annotations

from twinkit.tour import (
    TourChoice,
    TourQuestion,
    CameraTarget,
    Tour,
    TourPhoto,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import BACKBONE_KINDS, OUTSIDE_KINDS, TrayAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "tray-without-cables"

#: Photographs of real parts the tour may show. Each is a local file under
#: ``frontend/public/photos``, fetched and locked by ``scripts/fetch_images.py``
#: (``images.json``, ``photos.lock.json``). ``url``, ``caption`` and ``credit``
#: are literals copied from the lock; ``twinkit/tests/test_images.py`` fails if
#: they drift.
PHOTOS = [
    TourPhoto(
        id="gb200-tray-cables",
        url="/photos/gb200-tray-cables-1600.webp",
        caption=(
            "Not a Vera Rubin tray: a GB200 NVL72 compute tray, the generation "
            "before, opened at COMPUTEX 2024. Braided cable bundles run from the "
            "processor boards across the tray. Vera Rubin's midplane replaces "
            "runs like these with a printed circuit board."
        ),
        credit="极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons",
    ),
    TourPhoto(
        id="gb200-nvl72-rack",
        url="/photos/gb200-nvl72-rack-1280.webp",
        caption=(
            "Not a Vera Rubin rack: a GB200 NVL72 rack, the generation before, "
            "seen from the front. Compute trays sit above and below a block of "
            "NVLink switch trays; a Vera Rubin NVL72 tray slides into a rack of "
            "the same kind and meets its spine, coolant and busbar at the back."
        ),
        credit="Pokiiri · CC BY-SA 4.0 · Wikimedia Commons",
    ),
]

#: The regions each photograph illustrates. A step may show a photo only
#: while it lights at least one of them (``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, list[str]] = {
    "gb200-tray-cables": ["midplane"],
    "gb200-nvl72-rack": ["rack-spine", "rack-coolant", "rack-busbar"],
}

_OUTSIDE = 0
_MODULES = 1
_BACKBONE = 2

#: The module the service beats follow (``engine.SERVICED``).
_SERVICED = "nic-3"


def layer_map(anatomy: TrayAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in OUTSIDE_KINDS:
            layers[region.id] = _OUTSIDE
        elif region.kind in BACKBONE_KINDS:
            layers[region.id] = _BACKBONE
        else:
            layers[region.id] = _MODULES
    return layers


def build_tour(anatomy: TrayAnatomy) -> Tour:
    """The compute-tray tour, framed against ``anatomy``."""

    def ids(*kinds: str) -> list[str]:
        return [r.id for r in anatomy.regions if r.kind in kinds]

    def frame(*region_ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, region_ids, pad=pad)

    in_tray = [r.id for r in anatomy.regions if r.in_tray]
    modules = [r.id for r in anatomy.regions if r.in_tray and r.kind not in BACKBONE_KINDS]
    rack_side = ids("rackpower", "rackspine", "rackcoolant")
    front = ids("network", "dpu")
    rear = ids("compute", "power", "liquid")

    steps = [
        TourStep(
            id="one-tray-of-eighteen",
            title="One tray of eighteen",
            script=L(
                novice=(
                    "This is one shelf from a very large computer. NVIDIA "
                    "calls the computer Vera Rubin NVL72: a cabinet "
                    "holding 72 graphics processors, the chips that do "
                    "the arithmetic of artificial intelligence, on 18 "
                    "shelves called compute trays. We are looking down "
                    "into one tray. The outline in the middle is the "
                    "tray. To the right is the back of the cabinet, with "
                    "its power, its cooling pipes and its link cables. To "
                    "the left are the network cables at the front. NVIDIA "
                    "says the inside of this tray has no cables at all. "
                    "This tour checks that by counting. You may also see "
                    "this machine called NVL144, the name NVIDIA used "
                    "when it first announced it."
                ),
                standard=(
                    "This is one compute tray of the NVIDIA Vera Rubin "
                    "NVL72, seen from above with the front at the left. "
                    "The rack holds 72 Rubin GPUs in 18 of these trays. "
                    "The outline is the tray; the rack's busbar, coolant "
                    "manifold and NVLink spine are to its right, and the "
                    "scale-out network cables to its left. NVIDIA "
                    "describes the tray as cable-free, hose-free and "
                    "fanless. The tour takes the first of those and "
                    "counts it, join by join. The rack was first "
                    "announced as Vera Rubin NVL144. At this point the "
                    "kit is laid out and nothing is seated."
                ),
                expert=(
                    "VR NVL72 compute tray, 1 of 18, top-down. Tray "
                    "outline; rack services right, fabric left. Claim "
                    "under count: no internal cables. Kit laid out."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="a-board-where-the-cables-were",
            title="A board where the cables were",
            script=L(
                novice=(
                    "The first part into the tray is this one, the "
                    "midplane. It is a circuit board that stands across "
                    "the middle of the tray like a wall, with sockets on "
                    "both sides. In an older tray, bundles of cable "
                    "carried electricity and signals from part to part. "
                    "Here those paths are thin copper lines inside this "
                    "board. NVIDIA's chief executive said the tray "
                    "before this one had 43 cables. The strip next to "
                    "the midplane on the right is the cooling rail, "
                    "which does for cooling liquid what the midplane "
                    "does for electricity."
                ),
                standard=(
                    "The midplane goes in first. It is a printed circuit "
                    "board standing across the tray with connectors on "
                    "both faces, and the routing a cable harness would "
                    "carry is copper inside it. NVIDIA says the Vera "
                    "Rubin tray was redesigned around this board; Jensen "
                    "Huang put the Blackwell tray it replaces at 43 "
                    "cables. Behind it, between the two superchip "
                    "positions, is the coolant rail, the fluid "
                    "equivalent. One part is seated and no join exists "
                    "yet."
                ),
                expert=(
                    "PCB midplane seated: double-sided connectors, "
                    "harness routing in copper. Coolant rail behind. "
                    "Blackwell tray: 43 cables (Huang). 0 mates."
                ),
            ),
            camera=frame("midplane", "liquid-rail", pad=4.0),
            region_ids=["midplane", "liquid-rail"],
            layer_reveal=_BACKBONE,
            trace_cursor=1,
            duration_ms=26_000,
            photo_id="gb200-tray-cables",
        ),
        TourStep(
            id="modules-slide-home",
            title="Every module slides home",
            script=L(
                novice=(
                    "Now the parts go in. Behind the midplane: a power "
                    "board and two big processor modules, each with two "
                    "graphics processors. In front of it: eight network "
                    "cards and three smaller modules. Each one slides in "
                    "until its plug meets a socket on the midplane. "
                    "Nobody sees the plug go in, which is why this is "
                    "called a blind mate. Look at how the picture is "
                    "drawn: every part touches the midplane. There is no "
                    "gap for a cable to cross. That makes sixteen joints "
                    "and zero cables. NVIDIA says a tray goes together "
                    "this way in five minutes, where the last one took "
                    "nearly two hours. The model's clocks were set to "
                    "match those figures."
                ),
                standard=(
                    "Fourteen modules follow: the power entry board and "
                    "two Vera Rubin superchip modules behind the "
                    "midplane, eight ConnectX-9 SuperNICs, a BlueField-4 "
                    "DPU and two small modules in the front bays. Each "
                    "slides in until it blind-mates to the midplane, and "
                    "the two superchip modules also mate to the coolant "
                    "rail. In the drawing every module touches the "
                    "midplane, so there is nowhere for a cable to run. "
                    "The ledger closes at 16 internal mates with no "
                    "cable among them. NVIDIA's claim is five minutes "
                    "against nearly two hours for the Blackwell tray; "
                    "the model's 300 and 6,000 seconds are fitted to "
                    "NVIDIA's five minutes and to the roughly 100 "
                    "minutes reported at its January 2026 launch. The "
                    "eleven front modules are the drawing's; the "
                    "published MGX 1.2 example tray has three front "
                    "bays."
                ),
                expert=(
                    "14 modules blind-mate to the midplane; 2 also to "
                    "the rail. 16 internal mates, 0 cables. 300 s vs "
                    "6,000 s, fitted to NVIDIA's figures."
                ),
            ),
            camera=frame(*in_tray),
            region_ids=modules + ["midplane"],
            layer_reveal=_BACKBONE,
            trace_cursor=4,
            duration_ms=30_000,
        ),
        TourStep(
            id="proven-by-test",
            title="A joint nobody can see has to be tested",
            script=L(
                novice=(
                    "This is where the saved time partly goes. When a "
                    "person plugs in a cable they can see it and tug it. "
                    "These sixteen joints are hidden behind the parts "
                    "that made them. So the finished tray goes on a test "
                    "stand: power on, every part asked to answer, data "
                    "sent across every link, the cooling path checked "
                    "for leaks. It is the slowest step in the whole "
                    "story. There is a second cost too. If the midplane "
                    "itself is faulty, the whole tray is faulty, because "
                    "everything plugs into it. NVIDIA has not said how "
                    "it tests these trays, so the half hour here is a "
                    "guess."
                ),
                standard=(
                    "This is the longest stage, and the honest cost of "
                    "the design. A blind mate cannot be inspected by "
                    "eye, so the tray is verified as a unit: power "
                    "sequenced through the midplane, every module "
                    "detected, every data link exercised, the coolant "
                    "path pressure-tested. The work left the "
                    "assembler's hands and went into tolerances and "
                    "test. The midplane is also now a single part every "
                    "module depends on. NVIDIA has not published its "
                    "test procedure or its duration; the 30 minutes is "
                    "illustrative and sits outside the five."
                ),
                expert=(
                    "Max dwell: 16 blind mates verified by test. "
                    "Midplane is a single point of failure. Procedure "
                    "unpublished; 30 min illustrative."
                ),
            ),
            camera=frame(*in_tray),
            region_ids=in_tray,
            layer_reveal=_BACKBONE,
            trace_cursor=5,
            duration_ms=28_000,
        ),
        TourStep(
            id="meets-the-rack",
            title="The tray meets the rack, and the rack has cables",
            script=L(
                novice=(
                    "The tray slides into the cabinet and four more "
                    "joints make themselves at the back: one for power, "
                    "one for cooling liquid, and two that plug the big "
                    "modules into the spine. The spine is how all 72 "
                    "graphics processors in the cabinet talk to each "
                    "other. Here is something a slogan would leave out. "
                    "NVIDIA says the spine holds about 5,000 copper "
                    "cables. They come as four ready-made, pre-tested "
                    "blocks, so nobody plugs them in one by one. This "
                    "cabinet is full of cables. The claim is only that "
                    "none of them is inside the tray."
                ),
                standard=(
                    "Pushed into its slot, the tray makes four edge "
                    "mates in one motion: the busbar, the coolant "
                    "manifold, and one NVLink mate per superchip module "
                    "to the spine. The twin counts these apart from the "
                    "16 internal mates. The spine is where the rack's "
                    "cables went: NVIDIA builds it from four "
                    "preintegrated cartridges holding about 5,000 "
                    "copper cables. The rack is not cable-free and "
                    "NVIDIA does not say it is. NVIDIA's MGX 1.2 "
                    "specification describes the coolant and power "
                    "joins at this edge as blind mates. Two press "
                    "reports word them as external hoses or cables. "
                    "Either way they are outside the tray."
                ),
                expert=(
                    "Insert: 4 edge mates (busbar, coolant, 2 NVLink). "
                    "Spine: 4 cartridges, about 5,000 copper cables. "
                    "Edge joins blind-mate per MGX 1.2; press wording "
                    "differs; none internal."
                ),
            ),
            camera=frame(*(rear + rack_side)),
            region_ids=rear + rack_side,
            layer_reveal=_BACKBONE,
            trace_cursor=6,
            duration_ms=28_000,
            photo_id="gb200-nvl72-rack",
        ),
        TourStep(
            id="cables-on-the-outside",
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Inside this tray, fourteen modules are joined by a circuit "
                        "board, with no cables at all. Now picture the same fourteen "
                        "modules joined the older way, with separate cables that "
                        "people plug in by hand. How many cables do you think the "
                        "twin counts inside the tray then?"
                    ),
                    standard=(
                        "The engine can sum the same fourteen modules' joins under "
                        "the older, cabled design. How many internal cables does that "
                        "sum give?"
                    ),
                    expert=(
                        "Same fourteen modules, cabled design: internal cable count "
                        "from the engine?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "14 cables, because each of the fourteen modules would need "
                            "one cable to connect it"
                        ),
                        standard=(
                            "14: one cable for each of the fourteen modules"
                        ),
                        expert=(
                            "14; one per module"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "38 cables, because one module needs several separate cables, "
                            "along with 4 hoses for the cooling liquid"
                        ),
                        standard=(
                            "38 cables, and 4 hoses, because a module needs more than one "
                            "cable"
                        ),
                        expert=(
                            "38 cables + 4 hoses"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "43 cables, because that is the number NVIDIA gives for the "
                            "tray it built before this one"
                        ),
                        standard=(
                            "43: the same as NVIDIA's count for the Blackwell tray"
                        ),
                        expert=(
                            "43; NVIDIA's Blackwell figure"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The tray has sixteen connections inside it: fourteen to the "
                        "circuit board in the middle, the midplane, and two to the "
                        "coolant rail. The number of cables among them is zero. That "
                        "zero is counted, not assumed. The engine adds up the cables "
                        "each connection needs under the midplane design, and the "
                        "same sum under the design with cables gives 38 cables and 4 "
                        "hoses for these modules. The 43 is NVIDIA's own count for "
                        "its earlier Blackwell tray, which is a different tray. "
                        "Around this tray there are still four connections to the "
                        "rack, nine cables on its front face, and a spine of about "
                        "5,000 cables."
                    ),
                    standard=(
                        "Sixteen internal mates are in place, fourteen to the "
                        "midplane and two to the coolant rail, and the number of "
                        "cables among them is zero. The zero is counted: the engine "
                        "sums the cables each join needs under the midplane design, "
                        "and the same sum under the cabled design gives 38 cables and "
                        "4 hoses for these modules. NVIDIA's own count for the "
                        "Blackwell tray is 43."
                    ),
                    expert=(
                        "Sixteen internal mates, zero cables, derived per join; the "
                        "cabled sum for the same modules is 38 cables and 4 hoses. 43 "
                        "is NVIDIA's Blackwell count."
                    ),
                ),
            ),
            title="Nine cables, on the outside",
            script=L(
                novice=(
                    "At the front, a person does plug in cables: one "
                    "into each of the eight network cards and one into "
                    "the processor card beside them. These connect this "
                    "cabinet to other cabinets, so they have to exist. "
                    "The model counts them on their own counter, which "
                    "reads nine. It would be easy to hide that number "
                    "and just show the zero. Showing both is how you "
                    "can tell what the zero means: no cables inside the "
                    "tray, not no cables anywhere."
                ),
                standard=(
                    "At the faceplate the scale-out network is plugged "
                    "in by hand: one cable per ConnectX-9 and one for "
                    "the BlueField-4, nine in this drawing. They are "
                    "real cables and the twin counts them on a counter "
                    "that is not zero. They belong to the rack's "
                    "network and stay behind when a tray is withdrawn. "
                    "One cable per module is the drawing's count, not a "
                    "published port map."
                ),
                expert=(
                    "9 faceplate cables (8 SuperNIC, 1 DPU), external, "
                    "counted separately. Drawing's count."
                ),
            ),
            camera=frame("fabric", *front, "midplane"),
            region_ids=front + ["fabric"],
            layer_reveal=_BACKBONE,
            trace_cursor=7,
            duration_ms=24_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="A tray without cables",
            script=L(
                novice=(
                    "The tray is working, and here is the count. Inside "
                    "the tray there are sixteen joints. The model went "
                    "through them one by one and asked: is this a "
                    "cable? The answer was no sixteen times, so the "
                    "counter reads zero. Then it asked a different "
                    "question about the same parts: what if each one "
                    "were wired the older way, with a separate cable "
                    "for power, for data and for its health signal? "
                    "That count comes to 38 cables and 4 hoses. The "
                    "zero is the result of a count, and the same count "
                    "can come out differently. NVIDIA calls this tray "
                    "cable-free, hose-free and fanless. For the inside "
                    "of the tray in this model, the first of those "
                    "holds."
                ),
                standard=(
                    "The tray is in service and the ledger is the "
                    "result. Sixteen internal mates are in place, "
                    "fourteen to the midplane and two to the coolant "
                    "rail, and the number of cables among them is zero. "
                    "The zero is counted: the engine sums the cables "
                    "each join needs under the midplane design, and the "
                    "same sum under the cabled design gives 38 cables "
                    "and 4 hoses for these modules. NVIDIA's own count "
                    "for the Blackwell tray is 43. Around the tray are "
                    "four rack mates, nine faceplate cables and a spine "
                    "of about 5,000. NVIDIA's words for the tray are "
                    "'cable-free, hose-free, and fanless'; this is the "
                    "first of the three, checked."
                ),
                expert=(
                    "Serving. 16 internal mates, 0 cables, ledgered; "
                    "cabled design 38 + 4 hoses. Edge: 4 mates, 9 "
                    "cables. NVIDIA's Blackwell count: 43."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=in_tray,
            layer_reveal=_BACKBONE,
            trace_cursor=8,
            duration_ms=30_000,
        ),
        TourStep(
            id="one-module-out",
            title="One module out, one joint undone",
            script=L(
                novice=(
                    "Months later, in this made-up example, the third "
                    "network card fails. A technician unplugs the one "
                    "cable on its front and pulls the card straight "
                    "out. One joint inside the tray comes apart, and "
                    "only one, because the card shares its plug with "
                    "nothing else. The model gives this twenty seconds. "
                    "In the old-way version the same card has three "
                    "cables inside the tray to find and unplug, and the "
                    "model's clock for that reads more than seven "
                    "minutes. NVIDIA has given no time for swapping one "
                    "module, so both numbers are this model's own sums. "
                    "In NVIDIA's published design the front has three "
                    "wide bays, so a real repair may pull a bigger part "
                    "than one card."
                ),
                standard=(
                    "The service half is a scenario: the third "
                    "ConnectX-9 fails after 90 days. Its faceplate "
                    "cable is unplugged and the module is withdrawn, "
                    "which breaks exactly one internal join. The ledger "
                    "reads 15 mates. The pull costs one seat time, 20 "
                    "seconds; the cabled counterfactual must also undo "
                    "three cables and takes 440. NVIDIA claims faster "
                    "servicing along with faster assembly but publishes "
                    "no per-module time, so these are the twin's "
                    "arithmetic. NVIDIA does say the compute tray must "
                    "be taken offline during maintenance, so the trace "
                    "drains it first. That the tray stays racked for a "
                    "front-bay swap, and that one card is a module on "
                    "its own, are the twin's reading; the published "
                    "example tray has three wide front bays."
                ),
                expert=(
                    "nic-3 pulled (scenario): 1 mate broken, 15 remain, "
                    "20 s. Counterfactual 3 cables, 440 s. Per-module "
                    "times unpublished."
                ),
            ),
            camera=frame("fabric", _SERVICED, "midplane", pad=6.0),
            region_ids=[_SERVICED, "midplane", "fabric"],
            layer_reveal=_BACKBONE,
            trace_cursor=10,
            duration_ms=26_000,
        ),
        TourStep(
            id="back-in-service",
            title="Back in service",
            script=L(
                novice=(
                    "A new card slides in, the cable goes back, and the "
                    "tray returns to work. Forty seconds of hands-on "
                    "time in the model, against nearly fifteen minutes "
                    "the old way. From loose parts to repair, the "
                    "counter for cables inside the tray never left "
                    "zero. Keep the costs in mind as well. The joints "
                    "cannot be seen, so they must be tested. The "
                    "midplane is one board that everything depends on. "
                    "And the cabinet around the tray still holds "
                    "thousands of cables. The work of wiring did not "
                    "vanish. Most of it moved into a circuit board and "
                    "a factory test."
                ),
                standard=(
                    "The replacement is seated, the cable replugged, "
                    "and the tray returns to service: 16 mates again, "
                    "40 seconds of hands-on work against 880 for the "
                    "counterfactual, one join disturbed against three "
                    "cables. Internal cables in the tray read zero on "
                    "every step. The costs stay on the page: blind "
                    "mates are proven by test, the midplane is a single "
                    "part the whole tray depends on, and the rack "
                    "around it is still cabled. The wiring moved into a "
                    "board and a test."
                ),
                expert=(
                    "Swap done: 40 s vs 880 s, 1 mate vs 3 cables. "
                    "Internal cables 0 throughout. Costs: test, "
                    "midplane dependency, cabled rack."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=11,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="vera-rubin-tray-tour",
        title="A compute tray with no cables inside",
        intro=L(
            novice=(
                "A guided walk through how one shelf of NVIDIA's Vera "
                "Rubin computer is put together and repaired, narrated "
                "step by step. Sit back and watch, or pause and click "
                "anything to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through the assembly and service of "
                "one Vera Rubin NVL72 compute tray. Watch it play, or "
                "pause and explore; Resume tour brings the camera back."
            ),
            expert="Narrated tray assembly and service. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=PHOTOS,
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: TrayAnatomy) -> TourResponse:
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
