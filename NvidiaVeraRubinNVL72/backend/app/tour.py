"""The narrated tour of the Vera Rubin NVL72 compute tray — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats
that move a camera over one compute tray, peel it from what is outside the
tray (the rack's services and the network cables), to the modules, to the
manifold and midplane assembly the modules mate to, pin the assembly trace at
the moments that carry the story, and narrate each one. The frontend player
owns the clock; nothing here knows about time, IO or the web (AST-checked
in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``tray-without-cables``: with the tray in service,
the ledger reads 10 internal mates and no cable among them, while the same
ledger counted under the cabled design reads 10 cables and 10 hoses. Every claim the scripts
make is one the engine, the anatomy or ``tests/test_engine.py`` already
makes; the trace index named in each beat is the step whose description
says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  outside the tray: the rack's busbar, spine and manifold; the fabric
    1  the modules
    2  what the modules mate to and the chassis parts fixed beside it: the
       manifold and midplane assembly, its coolant run, the busbar clip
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
from .models import BACKBONE_KINDS, CHASSIS_KINDS, OUTSIDE_KINDS, TrayAnatomy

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
_SERVICED = "bay-left"


def layer_map(anatomy: TrayAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in OUTSIDE_KINDS:
            layers[region.id] = _OUTSIDE
        elif region.kind in BACKBONE_KINDS | CHASSIS_KINDS:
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
    modules = [
        r.id for r in anatomy.regions
        if r.in_tray and r.kind not in BACKBONE_KINDS | CHASSIS_KINDS
    ]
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
                    "This tour checks that by counting. The parts you "
                    "will see follow a drawing NVIDIA published in "
                    "October 2026. That drawing does not say which "
                    "network card goes in which bay, so that part is "
                    "this model's choice. You may also see this machine "
                    "called NVL144, the name NVIDIA used when it first "
                    "announced it."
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
                    "counts it, join by join. The part list is the "
                    "example fanless tray in the MGX 1.2 specification "
                    "NVIDIA contributed to the Open Compute Project: two "
                    "processor modules, one manifold and midplane "
                    "assembly, three front bays. That document does not "
                    "name Vera Rubin, and which cards sit in which bay "
                    "is the twin's choice. The rack was first announced "
                    "as Vera Rubin NVL144. At this point the kit is laid "
                    "out and nothing is seated."
                ),
                expert=(
                    "VR NVL72 compute tray, 1 of 18, top-down, on the "
                    "MGX 1.2 example layout. Rack services right, fabric "
                    "left. Claim under count: no internal cables. Bay "
                    "contents are the twin's. Kit laid out."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=30_000,
        ),
        TourStep(
            id="a-board-where-the-cables-were",
            title="A board where the cables were",
            script=L(
                novice=(
                    "The first part into the tray is this one. It sits "
                    "across the middle of the tray, in the strip where "
                    "an older tray had a row of fans. It holds a circuit "
                    "board called the midplane, with sockets facing both "
                    "ways. In an older tray, bundles of cable carried "
                    "signals from part to part. Here those paths are "
                    "thin copper lines inside this board. NVIDIA's chief "
                    "executive said the tray before this one had 43 "
                    "cables. The same part holds the pipework for "
                    "cooling liquid, so it does for liquid what the "
                    "board does for signals. The thin strip running to "
                    "the back of the tray is the pipe that will join "
                    "the cabinet's cooling."
                ),
                standard=(
                    "The manifold and midplane assembly goes in first. "
                    "NVIDIA's MGX 1.2 specification puts it where the "
                    "fans were and gives it two jobs: blind-mate IO "
                    "connectors that carry IO and management signals "
                    "between the modules, and blind-mate quick "
                    "disconnects that carry liquid to them. The routing "
                    "a cable harness would carry is copper inside its "
                    "board. NVIDIA says the Vera Rubin tray was "
                    "redesigned around a PCB midplane; Jensen Huang put "
                    "the Blackwell tray it replaces at 43 cables. The "
                    "strip running to the rear is the coolant run to "
                    "the couplings that will meet the rack. One part is "
                    "seated and no join exists yet."
                ),
                expert=(
                    "Manifold and midplane assembly seated (MGX 1.2, "
                    "section 5.5): IO connectors and MQD liquid "
                    "interfaces. Coolant run to the rear UQDs. Blackwell "
                    "tray: 43 cables (Huang). 0 mates."
                ),
            ),
            camera=frame("midplane", "manifold", pad=4.0),
            region_ids=["midplane", "manifold"],
            layer_reveal=_BACKBONE,
            trace_cursor=1,
            duration_ms=28_000,
            photo_id="gb200-tray-cables",
        ),
        TourStep(
            id="modules-slide-home",
            title="Every module slides home",
            script=L(
                novice=(
                    "Now the parts go in. From the back: two big "
                    "processor boards, each with two graphics "
                    "processors. From the front: three parts that fill "
                    "the three bays. In this model the two outer ones "
                    "hold four network cards each and the middle one "
                    "holds a card with its own processor. Each part "
                    "slides in until it meets the middle assembly and "
                    "makes two joints there, a plug for signals and a "
                    "self-sealing coupling for cooling liquid. Nobody "
                    "sees them meet, which is why this is called a "
                    "blind mate. Look at how the picture is drawn: "
                    "every part touches the middle assembly. There is "
                    "no gap for a cable or a hose to cross. That makes "
                    "ten joints and zero cables. NVIDIA says a tray "
                    "goes together this way in five minutes, where the "
                    "last one took nearly two hours. The model's own "
                    "clock says two minutes and forty-one minutes. "
                    "Those are its own sums and nobody measured them."
                ),
                standard=(
                    "Five modules follow: two Vera Rubin superchip "
                    "modules from the rear, and three front bay modules "
                    "that between them carry eight ConnectX-9 SuperNICs "
                    "and a BlueField-4 DPU. Each slides in until it "
                    "blind-mates to the assembly twice, once for IO and "
                    "management signals and once for liquid, because "
                    "the specification gives the front bays quick "
                    "disconnects too. In the drawing every module "
                    "touches the assembly, so there is nowhere for a "
                    "cable or a hose to run. The ledger closes at 10 "
                    "internal mates with no cable among them. NVIDIA's "
                    "claim is five minutes against nearly two hours for "
                    "the Blackwell tray. The model's 120 and 2,470 "
                    "seconds are neither: its constants are "
                    "illustrative and were not refitted when the part "
                    "list was rebuilt on the specification. Three bays "
                    "is the published layout; four, one and four cards "
                    "is the twin's split."
                ),
                expert=(
                    "5 modules, each with an IO and a liquid blind mate "
                    "to the assembly. 10 internal mates, 0 cables. 120 "
                    "s vs 2,470 s, illustrative and unfitted."
                ),
            ),
            camera=frame(*in_tray),
            region_ids=modules + ["midplane"],
            layer_reveal=_BACKBONE,
            trace_cursor=3,
            duration_ms=32_000,
        ),
        TourStep(
            id="proven-by-test",
            title="A joint nobody can see has to be tested",
            script=L(
                novice=(
                    "This is where the saved time partly goes. When a "
                    "person plugs in a cable they can see it and tug it. "
                    "These ten joints are hidden behind the parts that "
                    "made them, and five of them carry liquid. So the "
                    "finished tray goes on a test stand: every part "
                    "asked to answer, data sent across every link, the "
                    "cooling path checked for leaks. It is the slowest "
                    "step in the whole story. There is a second cost "
                    "too. If the middle assembly itself is faulty, the "
                    "whole tray is faulty, because everything plugs "
                    "into it. NVIDIA has not said how it tests these "
                    "trays, so the half hour here is a guess."
                ),
                standard=(
                    "This is the longest stage, and the honest cost of "
                    "the design. A blind mate cannot be inspected by "
                    "eye, so the tray is verified as a unit: every "
                    "module detected over the management signals, every "
                    "data link exercised, the coolant path "
                    "pressure-tested across its five quick disconnects. "
                    "The work left the assembler's hands and went into "
                    "tolerances and test. The assembly is also now a "
                    "single part every module depends on, for signals "
                    "and for cooling. NVIDIA has not published its test "
                    "procedure or its duration; the 30 minutes is "
                    "illustrative and sits outside any assembly figure."
                ),
                expert=(
                    "Max dwell: 10 blind mates, 5 liquid, verified by "
                    "test. The assembly is a single point of failure. "
                    "Procedure unpublished; 30 min illustrative."
                ),
            ),
            camera=frame(*in_tray),
            region_ids=in_tray,
            layer_reveal=_BACKBONE,
            trace_cursor=4,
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
                    "boards into the spine. The spine is how all 72 "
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
                    "mates in one motion: the busbar clip onto the "
                    "busbar, the coolant run onto the rack manifold, "
                    "and one NVLink mate per superchip module to the "
                    "spine. The twin counts these apart from the 10 "
                    "internal mates. The spine is where the rack's "
                    "cables went: NVIDIA builds it from four "
                    "preintegrated cartridges holding about 5,000 "
                    "copper cables. The rack is not cable-free and "
                    "NVIDIA does not say it is. NVIDIA's MGX 1.2 "
                    "specification describes the coolant and power "
                    "joins at this edge as blind mates. Two press "
                    "reports word them as external hoses or cables. "
                    "Either way they are outside the tray. How power "
                    "travels on from the clip to the modules is not "
                    "published, and the twin does not count it."
                ),
                expert=(
                    "Insert: 4 edge mates (busbar, coolant, 2 NVLink). "
                    "Spine: 4 cartridges, about 5,000 copper cables. "
                    "Edge joins blind-mate per MGX 1.2; press wording "
                    "differs; none internal. In-tray power path "
                    "uncounted."
                ),
            ),
            camera=frame(*(rear + rack_side)),
            region_ids=rear + rack_side,
            layer_reveal=_BACKBONE,
            trace_cursor=5,
            duration_ms=28_000,
            photo_id="gb200-nvl72-rack",
        ),
        TourStep(
            id="cables-on-the-outside",
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Inside this tray, five parts are joined to the middle "
                        "assembly with no cables and no hoses at all. Now picture the "
                        "same five parts joined the older way, with separate cables "
                        "and rubber hoses that people fit by hand. How many does the "
                        "twin count inside the tray then?"
                    ),
                    standard=(
                        "The engine can sum the same five modules' joins under the "
                        "older, cabled design. What does that sum give?"
                    ),
                    expert=(
                        "Same five modules, cabled design: internal count from the "
                        "engine?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "5 cables and no hoses, because each of the five parts would "
                            "need one cable to connect it"
                        ),
                        standard=(
                            "5 cables and no hoses: one cable for each of the five "
                            "modules"
                        ),
                        expert=(
                            "5 cables, 0 hoses; one per module"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "10 cables and 10 hoses, because each part needs a cable for "
                            "data, a cable for its health signal, and two hoses for the "
                            "cooling liquid"
                        ),
                        standard=(
                            "10 cables and 10 hoses: two signal media and a supply and "
                            "return hose per module"
                        ),
                        expert=(
                            "10 cables + 10 hoses"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "43 cables, because that is the number NVIDIA gives for the "
                            "tray it built before this one"
                        ),
                        standard=(
                            "43 cables: the same as NVIDIA's count for the Blackwell "
                            "tray"
                        ),
                        expert=(
                            "43; NVIDIA's Blackwell figure"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The tray has ten connections inside it. Each of the five "
                        "parts makes two to the middle assembly: one for signals and "
                        "one for cooling liquid. The number of cables among them is "
                        "zero. That zero is counted, not assumed. The engine adds up "
                        "the cables each connection needs under the midplane design, "
                        "and the same sum under the design with cables gives 10 "
                        "cables and 10 hoses for these parts. The 43 is NVIDIA's own "
                        "count for its earlier Blackwell tray, which is a different "
                        "tray, and it is much higher. This model's count is low on "
                        "purpose: it leaves out power wiring, which is not "
                        "published, and counts one data cable for a part that holds "
                        "four cards. Around this tray there are still four "
                        "connections to the rack, nine cables on its front face, and "
                        "a spine of about 5,000 cables."
                    ),
                    standard=(
                        "Ten internal mates are in place, an IO mate and a liquid "
                        "mate for each of five modules, and the number of cables "
                        "among them is zero. The zero is counted: the engine sums "
                        "the cables each join needs under the midplane design, and "
                        "the same sum under the cabled design gives 10 cables and 10 "
                        "hoses for these modules. That is a floor, with no power "
                        "wiring and one cable per medium per module. NVIDIA's own "
                        "count for the Blackwell tray is 43."
                    ),
                    expert=(
                        "Ten internal mates, zero cables, derived per join; the "
                        "cabled sum for the same modules is 10 cables and 10 hoses, a "
                        "floor. 43 is NVIDIA's Blackwell count."
                    ),
                ),
            ),
            title="Nine cables, on the outside",
            script=L(
                novice=(
                    "At the front, a person does plug in cables: one "
                    "for each of the eight network cards and one for "
                    "the processor card between them. That is four on "
                    "each outer bay and one in the middle. These "
                    "connect this cabinet to other cabinets, so they "
                    "have to exist. The model counts them on their own "
                    "counter, which reads nine. It would be easy to "
                    "hide that number and just show the zero. Showing "
                    "both is how you can tell what the zero means: no "
                    "cables inside the tray, not no cables anywhere."
                ),
                standard=(
                    "At the faceplate the scale-out network is plugged "
                    "in by hand: one cable per ConnectX-9 and one for "
                    "the BlueField-4, nine in this drawing, four on "
                    "each Type B bay and one on the Type C bay. They "
                    "are real cables and the twin counts them on a "
                    "counter that is not zero. They belong to the "
                    "rack's network and stay behind when a tray is "
                    "withdrawn. One cable per card is the drawing's "
                    "count, not a published port map."
                ),
                expert=(
                    "9 faceplate cables (8 SuperNIC, 1 DPU; 4 + 1 + 4), "
                    "external, counted separately. Drawing's count."
                ),
            ),
            camera=frame("fabric", *front, "midplane"),
            region_ids=front + ["fabric"],
            layer_reveal=_BACKBONE,
            trace_cursor=6,
            duration_ms=24_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="A tray without cables",
            script=L(
                novice=(
                    "The tray is working, and here is the count. Inside "
                    "the tray there are ten joints. The model went "
                    "through them one by one and asked: is this a "
                    "cable? The answer was no ten times, so the counter "
                    "reads zero. Then it asked a different question "
                    "about the same parts: what if each one were joined "
                    "the older way, with a separate cable for data and "
                    "for its health signal, and two hoses for its "
                    "cooling liquid? That count comes to 10 cables and "
                    "10 hoses. The zero is the result of a count, and "
                    "the same count can come out differently. NVIDIA "
                    "calls this tray cable-free, hose-free and fanless. "
                    "For the joints in NVIDIA's published drawing, the "
                    "first two hold in this model. One path is not in "
                    "that drawing's text and not in this count: how "
                    "electrical power reaches the parts inside the "
                    "tray."
                ),
                standard=(
                    "The tray is in service and the ledger is the "
                    "result. Ten internal mates are in place, five for "
                    "IO and five for liquid, all to the manifold and "
                    "midplane assembly, and the number of cables among "
                    "them is zero. The zero is counted: the engine sums "
                    "the cables each join needs under the midplane "
                    "design, and the same sum under the cabled design "
                    "gives 10 cables and 10 hoses for these modules. "
                    "NVIDIA's own count for the Blackwell tray is 43. "
                    "Around the tray are four rack mates, nine "
                    "faceplate cables and a spine of about 5,000. "
                    "NVIDIA's words for the tray are 'cable-free, "
                    "hose-free, and fanless'. On the part list of the "
                    "published MGX 1.2 example tray, the first two are "
                    "checked here for signals and for liquid. The "
                    "tray's internal power path is not described in "
                    "that specification's text, so for power the claim "
                    "stays NVIDIA's and is not counted."
                ),
                expert=(
                    "Serving. 10 internal mates (5 IO, 5 liquid), 0 "
                    "cables, 0 hoses, ledgered; cabled design 10 + 10 "
                    "hoses. Edge: 4 mates, 9 cables. NVIDIA's Blackwell "
                    "count: 43. Power path uncounted."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=in_tray,
            layer_reveal=_BACKBONE,
            trace_cursor=7,
            duration_ms=32_000,
        ),
        TourStep(
            id="one-module-out",
            title="One module out, two joints undone",
            script=L(
                novice=(
                    "Months later, in this made-up example, a network "
                    "card in the left bay fails. The card is one of "
                    "four inside the part that fills that bay, so the "
                    "whole part is swapped. A technician unplugs the "
                    "four cables on its front and pulls it straight "
                    "out. Two joints inside the tray come apart, the "
                    "signal plug and the liquid coupling, and only "
                    "those two, because the part shares them with "
                    "nothing else. The model gives this twenty seconds. "
                    "In the old-way version the same part has two "
                    "cables and two hoses inside the tray to undo, and "
                    "the model's clock for that reads a little over "
                    "eight minutes. NVIDIA has given no time for "
                    "swapping one part, so both numbers are this "
                    "model's own sums. There is a price here that the "
                    "wide bays set: three working cards come out with "
                    "the broken one."
                ),
                standard=(
                    "The service half is a scenario: a ConnectX-9 in "
                    "the left front bay fails after 90 days. The bay "
                    "module's four faceplate cables are unplugged and "
                    "the module is withdrawn, which breaks exactly two "
                    "internal joins, its IO mate and its liquid quick "
                    "disconnect. The ledger reads 8 mates. The pull "
                    "costs one seat time, 20 seconds; the cabled "
                    "counterfactual must also undo two cables and two "
                    "hoses and takes 490. NVIDIA claims faster "
                    "servicing along with faster assembly but publishes "
                    "no per-module time, so these are the twin's "
                    "arithmetic. NVIDIA does say the compute tray must "
                    "be taken offline during maintenance, so the trace "
                    "drains it first. That the tray stays racked for a "
                    "front bay swap, and that the bay is the unit "
                    "swapped, are the twin's reading. On the published "
                    "three-bay layout one failed card takes three good "
                    "ones out with it."
                ),
                expert=(
                    "bay-left pulled (scenario): 2 mates broken, 8 "
                    "remain, 20 s. Counterfactual 2 cables + 2 hoses, "
                    "490 s. Per-module times unpublished."
                ),
            ),
            camera=frame("fabric", _SERVICED, "midplane", pad=6.0),
            region_ids=[_SERVICED, "midplane", "fabric"],
            layer_reveal=_BACKBONE,
            trace_cursor=9,
            duration_ms=28_000,
        ),
        TourStep(
            id="back-in-service",
            title="Back in service",
            script=L(
                novice=(
                    "A new part slides in, the four cables go back, and "
                    "the tray returns to work. Forty seconds of "
                    "hands-on time in the model, against a little over "
                    "sixteen minutes the old way. From loose parts to "
                    "repair, the counter for cables inside the tray "
                    "never left zero. Keep the costs in mind as well. "
                    "The joints cannot be seen, so they must be tested, "
                    "and half of them carry liquid. The middle assembly "
                    "is one part that everything depends on. And the "
                    "cabinet around the tray still holds thousands of "
                    "cables. The work of wiring did not vanish. Most of "
                    "it moved into a circuit board and a factory test. One "
                    "more habit to watch: every pull wears the sockets a "
                    "little, and they belong to the middle assembly. By "
                    "this model's estimates, swapping failed parts hardly "
                    "matters, but pulling a bay every week just to check it "
                    "would use up the sockets' tested life in under four "
                    "years."
                ),
                standard=(
                    "The replacement is seated, the cables replugged, "
                    "and the tray returns to service: 10 mates again, "
                    "40 seconds of hands-on work against 980 for the "
                    "counterfactual, two joins disturbed against two "
                    "cables and two hoses. Internal cables in the tray "
                    "read zero on every step. The costs stay on the "
                    "page: blind mates are proven by test, the manifold "
                    "and midplane assembly is a single part the whole "
                    "tray depends on, and the rack around it is still "
                    "cabled. The wiring moved into a board and a test. Every "
                    "pull is also spent from a budget: the swapped slot is "
                    "at two mating cycles of an estimated 200. Failures "
                    "alone will not use that up, but reseating a bay every "
                    "week to troubleshoot would in under four years."
                ),
                expert=(
                    "Swap done: 40 s vs 980 s, 2 mates vs 2 cables + 2 "
                    "hoses. Internal cables 0 throughout. Costs: test, "
                    "assembly dependency, cabled rack, connector cycles (2 of "
                    "an estimated 200; weekly reseats spend it in 3.8 years)."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=10,
            duration_ms=36_000,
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
