"""The narrated tour of the PowerSwitch SN6600-LD rack — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats that
start on the whole rack, follow the coolant in before the power, drop into
one opened switch for the electrical half, and end on the whole picture. The
frontend player owns the clock; nothing here knows about time, IO or the web
(AST-checked in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``switch-joins-the-loop``: at line rate the rack's
26.4 kW all leaves through the cold-plate circuit and the two couplers, with
nothing to air and no fans. Every claim the scripts make is one the engine,
the anatomy or ``tests/test_engine.py`` already makes; the trace index named
in each beat is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``RackAnatomy`` is unchanged:

    0  the rack: busbar, controller, manifolds, eight switches, CDU, facility
    1  one switch, opened: cages, ASIC, management board, plate, couplers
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
from .models import RackAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "switch-joins-the-loop"

_RACK = 0
_INSIDE = 1

_INSIDE_KINDS = {"optics", "asic", "cpu", "coldplate", "coupling"}
_SWITCHES = [f"sw-{i}" for i in range(1, 9)]
_MANIFOLDS = ["manifold-supply", "manifold-return"]
_OPENED = ["cages", "asic", "mgmt-board", "coldplate", "uqd"]


def layer_map(anatomy: RackAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    return {
        r.id: (_INSIDE if r.kind in _INSIDE_KINDS else _RACK)
        for r in anatomy.regions
    }


def build_tour(anatomy: RackAnatomy) -> Tour:
    """The SN6600-LD tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    rack_frame = frame("busbar", "rack-controller", *_MANIFOLDS, "cdu", "facility")
    inside_frame = frame(*_OPENED)

    steps = [
        TourStep(
            id="a-rack-with-no-fans",
            title="A rack of switches with no fans in it",
            script=L(
                novice=(
                    "This is a rack of eight network switches, the boxes "
                    "that pass data between computers in an AI data "
                    "center. The eight long bars in the middle are the "
                    "switches. Along the bottom, one of them is drawn "
                    "opened up. Look for a fan and you will not find one. "
                    "These switches are cooled only by liquid, pumped in "
                    "from the pipe on the left and out through the pipe on "
                    "the right. They have no power supplies either; "
                    "electricity comes from the bar across the top. "
                    "Everything is dark and dry for now. The tour follows "
                    "the order in which it has to be started, and the "
                    "liquid goes first."
                ),
                standard=(
                    "Eight Dell PowerSwitch SN6600-LD in one rack, the "
                    "shape Dell calls PowerRack for networking. Each is a "
                    "2RU NVIDIA Spectrum-6 switch at 102.4 Tb/s. NVIDIA "
                    "lists no fan units and no power supplies for it: "
                    "coolant comes from the supply manifold on the left "
                    "and leaves by the return on the right, and power "
                    "arrives on the 48 V busbar across the top. One switch "
                    "is opened along the bottom. Dry and dark for now."
                ),
                expert=(
                    "8 x SN6600-LD: Spectrum-6, 2RU, fanless, PSU-less. "
                    "Manifolds L/R, 48 V busbar on top. Dry, dark."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_RACK,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="seated-not-cabled",
            title="Pushed in, and the plumbing connects itself",
            script=L(
                novice=(
                    "Each switch is slid into the rack and pushed home. "
                    "At the back, two couplers click into the rack's "
                    "pipes, one for cold liquid in and one for warm liquid "
                    "out. They seal themselves, so nobody attaches a "
                    "hose. A clip lands on the power bar at the same "
                    "time. The switches arrive from the factory with "
                    "nitrogen gas in their cooling passages, held at a "
                    "little pressure to prove nothing leaked on the "
                    "journey. That gas stays in for now. No liquid is "
                    "moving and the power bar is off."
                ),
                standard=(
                    "The switches are seated. Each has one cold and one "
                    "hot UQD8 coupler that blind-mate into the manifolds "
                    "as the chassis goes in, with no hoses, and a clip "
                    "that lands on the de-energized busbar. They ship "
                    "charged with nitrogen at 1 psi or more, and NVIDIA "
                    "says not to purge it before insertion. The rack is "
                    "now one circuit with eight parallel branches and no "
                    "liquid in it."
                ),
                expert=(
                    "UQD8 v2 blind-mate, 1 cold + 1 hot per switch; N2 "
                    "retained; busbar dead. Eight dry parallel branches."
                ),
            ),
            camera=rack_frame,
            region_ids=[*_SWITCHES, *_MANIFOLDS],
            layer_reveal=_RACK,
            trace_cursor=1,
            duration_ms=24_000,
        ),
        TourStep(
            id="flood-before-power",
            title="Flood the loop before anything is switched on",
            script=L(
                novice=(
                    "Now the liquid goes in. The pump unit at the bottom "
                    "left pushes a water and antifreeze mix up the cold "
                    "pipe and through all eight switches. The liquid "
                    "shoves the nitrogen out ahead of it, and a valve "
                    "lets the gas escape until nothing but liquid comes "
                    "through. This is the slowest part of starting the "
                    "rack, and the trace stays here longest. It matters "
                    "because a bubble of gas sitting over a hot chip "
                    "cools nothing, and there is no fan to help. The "
                    "maker's manual warns that powering on before the "
                    "system is fully flooded can cause serious damage."
                ),
                standard=(
                    "The CDU floods the loop with PG25, a 25% propylene "
                    "glycol mix. Coolant displaces the factory nitrogen "
                    "through the CDU's gas-release valve, which stays "
                    "open until only liquid flows. Each switch holds "
                    "340 ml. This is the twin's longest stage, and the "
                    "one NVIDIA attaches a warning to: failure to fully "
                    "flood the cooling system before powering on may "
                    "cause significant damage. An air-cooled switch has "
                    "no equivalent step. The busbar is still off."
                ),
                expert=(
                    "CDU fill, PG25 displaces N2 via gas-release valve. "
                    "Max dwell. Flood fully before power (NVIDIA). 0 W."
                ),
            ),
            camera=rack_frame,
            region_ids=["cdu", *_MANIFOLDS, *_SWITCHES],
            layer_reveal=_RACK,
            trace_cursor=2,
            duration_ms=30_000,
        ),
        TourStep(
            id="flow-is-the-gate",
            title="Flow is checked, and that is the permission",
            script=L(
                novice=(
                    "The pump comes up to working speed. Each switch "
                    "needs 5.7 litres a minute, so the rack needs 45.6. "
                    "Every joint is checked for drips. The small box at "
                    "the top right is the rack's controller, and it now "
                    "knows liquid is moving through every switch. Until "
                    "this moment nothing has used any electricity and no "
                    "network connection has been tried. Flow comes first "
                    "and everything else waits for it."
                ),
                standard=(
                    "Design flow: NVIDIA's 5.7 litres per minute per "
                    "switch, times eight, is 45.6, with facility water "
                    "now taking heat on the far side of the CDU. Every "
                    "connection is checked for leaks before power. The "
                    "rack controller holding the busbar until flow is "
                    "verified is this twin's reading of NVIDIA's "
                    "instruction; Dell has not published its sequence. "
                    "Watts and links are still zero."
                ),
                expert=(
                    "8 x 5.7 = 45.6 lpm verified, leak-checked. Busbar "
                    "gate (twin's interlock). 0 W, 0 links."
                ),
            ),
            camera=rack_frame,
            region_ids=["rack-controller", "cdu", "facility", *_MANIFOLDS, *_SWITCHES],
            layer_reveal=_RACK,
            trace_cursor=3,
            duration_ms=24_000,
        ),
        TourStep(
            id="power-arrives-on-a-bar",
            title="Power arrives on a bar, not a cord",
            script=L(
                novice=(
                    "Only now is the electricity turned on. The bar "
                    "across the top goes live at 48 volts and every "
                    "switch wakes its small built-in computer. The "
                    "switches have no power supplies of their own, which "
                    "saves space and heat inside them, and it also means "
                    "the rack decides when they get power. That is how "
                    "the rule 'liquid first' can be enforced. About 120 "
                    "watts per switch is in use, and all of that heat is "
                    "already leaving in the liquid."
                ),
                standard=(
                    "The 48 V busbar is energized. The SN6600-LD has no "
                    "power supply units; NVIDIA lists a 40 to 60 V DC "
                    "busbar input, so the rack, not the switch, decides "
                    "when it is live. Each BMC and management processor "
                    "starts, the ASIC stays in reset, and the first "
                    "960 W (illustrative) go straight into the liquid "
                    "column of the ledger."
                ),
                expert=(
                    "48 VDC busbar on. BMC/x86 up, ASIC in reset. 960 W, "
                    "all liquid."
                ),
            ),
            camera=rack_frame,
            region_ids=["busbar", "rack-controller", *_SWITCHES],
            layer_reveal=_RACK,
            trace_cursor=4,
            duration_ms=22_000,
        ),
        TourStep(
            id="inside-one-switch",
            title="Inside one switch: every hot part on the plate",
            script=L(
                novice=(
                    "Here is one switch opened up. From the left: the 64 "
                    "sockets on the front panel, the big switching chip, "
                    "and the small computer that runs the switch. Under "
                    "all three runs a strip. That is the cooling "
                    "circuit, metal plates with liquid running through "
                    "them, pressed against each hot part. It ends at the "
                    "two couplers on the right, cold in and warm out. "
                    "The switch's software has just started and woken "
                    "the big chip. Notice again what is missing: where "
                    "an ordinary switch has a row of fans at the back, "
                    "this one has two pipe fittings."
                ),
                standard=(
                    "One switch, opened. OSFP cages on the left, the "
                    "Spectrum-6 in the middle, the x86 management board "
                    "beside it, and under all three the cold-plate "
                    "circuit, ending at the UQD8 pair. NVIDIA publishes "
                    "the circuit's flow, pressure drop and volume but "
                    "not its layout, so the single strip is the twin's "
                    "drawing. The network OS has booted and programmed "
                    "the ASIC; ports are still down. About 6.1 kW across "
                    "the rack, a 2 degree rise."
                ),
                expert=(
                    "Cages, Spectrum-6, x86 board over one plate circuit "
                    "to UQD8 x2. NOS up, ports down. 6.1 kW, dT 2.0 C."
                ),
            ),
            camera=inside_frame,
            region_ids=["mgmt-board", "asic", "coldplate", "uqd"],
            layer_reveal=_INSIDE,
            trace_cursor=5,
            duration_ms=28_000,
        ),
        TourStep(
            id="links-come-last",
            title="Links come last",
            script=L(
                novice=(
                    "Now the front sockets light. Each holds a module "
                    "that turns electrical signals into light for the "
                    "fibre cables, and each uses around 26 watts. There "
                    "are 64 in every switch, and together they make more "
                    "heat than the main chip. In a normal switch each "
                    "module has metal fins and the fans blow across "
                    "them. Here the socket itself has a cooled plate "
                    "that rests on the module. The connections tune "
                    "themselves, and all 1,024 in the rack come up. They "
                    "are the last thing to start: liquid, then power, "
                    "then software, then links."
                ),
                standard=(
                    "The optics power up and 1,024 ports train. The "
                    "cages are NVIDIA's RHS type: a riding heat sink "
                    "that belongs to the cage and sits on the coolant "
                    "circuit, where the air-cooled SN6600 uses modules "
                    "with their own fins. The modules are the largest "
                    "heat source in the box, 64 at about 26 W "
                    "(illustrative). Links are the last arrival in the "
                    "sequence, and flow was the first. The rack is at "
                    "23.4 kW."
                ),
                expert=(
                    "RHS cages on the loop; optics on; 8 x 128 ports "
                    "train. 23.4 kW. Links last, flow first."
                ),
            ),
            camera=inside_frame,
            region_ids=["cages", "asic", "coldplate", "uqd"],
            layer_reveal=_INSIDE,
            trace_cursor=6,
            duration_ms=26_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Every connection is up and the rack of eight "
                        "switches is about to carry data at full speed. "
                        "All the electricity it uses turns into heat. How "
                        "much of that heat do you think ends up in the air "
                        "of the room?"
                    ),
                    standard=(
                        "The rack is about to run at line rate. How much "
                        "of its heat goes into the room's air?"
                    ),
                    expert=(
                        "At line rate, how much heat goes to air?"
                    ),
                ),
                choices=[
                    TourChoice(
                        text=L(
                            novice=(
                                "A modest share, perhaps a third. "
                                "Liquid-cooled equipment still has parts "
                                "with no cold plate, and their heat leaves "
                                "in air."
                            ),
                            standard=(
                                "A modest share: some parts always sit off "
                                "the cold plate and reject to air."
                            ),
                            expert=(
                                "Some: unplated parts reject to air."
                            ),
                        ),
                    ),
                    TourChoice(
                        correct=True,
                        text=L(
                            novice=(
                                "None of it. Every part that gets hot sits "
                                "on the cold plate, so all 26,400 watts "
                                "leave in the liquid."
                            ),
                            standard=(
                                "None: every heat source sits on the "
                                "plate, so all 26,400 W leaves in coolant."
                            ),
                            expert=(
                                "None: 0 W to air."
                            ),
                        ),
                    ),
                    TourChoice(
                        text=L(
                            novice=(
                                "Most of it. The liquid cools only the "
                                "switching chip, and the cable modules on "
                                "the front are cooled by the room."
                            ),
                            standard=(
                                "Most of it: only the ASIC is "
                                "liquid-cooled and the optics shed heat to "
                                "the room."
                            ),
                            expert=(
                                "Most: only the ASIC is plated."
                            ),
                        ),
                    ),
                ],
                explanation=L(
                    novice=(
                        "At full speed the rack uses 8 times 3.3 "
                        "kilowatts, the typical figure NVIDIA gives for "
                        "the most power-hungry cable modules. Every part "
                        "that gets hot, the cable sockets included, sits "
                        "on the cold plate. So the count closes exactly: "
                        "26,400 W electrical, 26,400 W to liquid, 0 W to "
                        "air, from a rack with 0 fans. The liquid leaves "
                        "8.7 degrees C warmer than it arrived. The price "
                        "is that the switch now depends on the liquid as a "
                        "GPU tray does: no flow, no switch."
                    ),
                    standard=(
                        "At line rate the rack draws 8 x 3.3 kW, NVIDIA's "
                        "typical figure with fully retimed optics. Every "
                        "heat source sits on the plate, so the ledger "
                        "closes exactly: 26,400 W electrical, 26,400 W to "
                        "liquid, 0 W to air, from a rack with 0 fans. At "
                        "45.6 litres a minute the coolant rises 8.7 "
                        "degrees C. The switch inherits a GPU tray's "
                        "dependency: no flow, no switch."
                    ),
                    expert=(
                        "8 x 3.3 kW, every source plated: 26,400 W "
                        "electrical, 26,400 W to liquid, 0 W to air, 0 "
                        "fans, 8.7 degrees C rise. No flow, no switch."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The switch joins the coolant loop",
            script=L(
                novice=(
                    "This is the idea the switch is built around. The "
                    "rack is carrying data at full speed, 819.2 terabits "
                    "a second, and using 26,400 watts. Every one of "
                    "those watts becomes heat, and every bit of that "
                    "heat goes into the liquid and out through the two "
                    "couplers. The counters say it plainly: 26,400 watts "
                    "in, 26,400 watts carried off by liquid, zero into "
                    "the room's air, zero fans. The liquid leaves about "
                    "9 degrees warmer than it came in. Eight of the "
                    "air-cooled version of this switch would need 40 "
                    "fans and half as much rack space again. The price "
                    "is that this network now depends on its pumps."
                ),
                standard=(
                    "The one idea. At line rate the rack carries "
                    "819.2 Tb/s and draws 8 x 3.3 kW, NVIDIA's typical "
                    "figure with fully retimed optics. Every heat source "
                    "sits on the plate, so the ledger closes exactly: "
                    "26,400 W electrical, 26,400 W to liquid, 0 W to "
                    "air, from a rack with 0 fans. At 45.6 litres a "
                    "minute the coolant rises 8.7 degrees C. Eight "
                    "air-cooled SN6600 would be 24U, 40 fans and 31.5 kW "
                    "into the room. The switch is cooled the way a GPU "
                    "tray is, and inherits the same dependency: no flow, "
                    "no switch."
                ),
                expert=(
                    "819.2 Tb/s; 26.4 kW in = 26.4 kW liquid; 0 air; 0 "
                    "fans; dT 8.7 C at 45.6 lpm. Air x8: 24U, 40 fans."
                ),
            ),
            camera=inside_frame,
            region_ids=_OPENED,
            layer_reveal=_INSIDE,
            trace_cursor=7,
            duration_ms=32_000,
        ),
        TourStep(
            id="one-more-branch",
            title="One more branch of the loop",
            script=L(
                novice=(
                    "Step back to the whole rack. To the building it now "
                    "looks like the racks of AI servers next to it: cold "
                    "liquid and electricity go in, warm liquid comes "
                    "out, and the room's air is not part of it. The "
                    "network row no longer needs its own cooling. Dell "
                    "announced this rack in May 2026 and said it would "
                    "be available that September; this tour cannot tell "
                    "you whether it has shipped. The numbers for one "
                    "switch come from NVIDIA, which makes it. How the "
                    "parts are laid out inside, and how much heat each "
                    "one makes, are this drawing's estimates."
                ),
                standard=(
                    "The whole rack again, steady. To the facility it is "
                    "one more branch of the loop that cools the GPU "
                    "racks, at about 26 kW. Dell announced PowerRack for "
                    "networking in May 2026 with stated availability "
                    "that September, which this twin has not confirmed. "
                    "Per-switch figures are NVIDIA's; the split of "
                    "watts between optics, ASIC and board, the plate "
                    "layout and the timings are illustrative. The "
                    "DellPowerRack, DellIR7000 and PhysicsCDU twins "
                    "cover the rack and the loop around this one."
                ),
                expert=(
                    "Steady: a 26 kW loop branch. Announced May 2026, "
                    "Sept 2026 stated, unconfirmed. Watt split and plate "
                    "layout illustrative."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["busbar", "facility", "cdu", *_MANIFOLDS, *_SWITCHES, *_OPENED],
            layer_reveal=_RACK,
            trace_cursor=8,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="sn6600-ld-tour",
        title="The switch joins the coolant loop",
        intro=L(
            novice=(
                "A guided walk through starting a rack of fanless network "
                "switches, narrated beat by beat. Sit back and watch, or "
                "pause and click anything to look closer; the tour waits "
                "for you."
            ),
            standard=(
                "A narrated walk through bringing up eight SN6600-LD: "
                "coolant, then power, then links. Watch it play, or pause "
                "and explore; Resume tour brings the camera back."
            ),
            expert="Narrated bring-up: flood, verify, power, train. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: RackAnatomy) -> TourResponse:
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
