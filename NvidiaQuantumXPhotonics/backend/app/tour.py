"""The narrated tour of NVIDIA's co-packaged-optics switch — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats that
start on the whole switch, follow one bit from the ASIC to the faceplate,
stop on the ledger, and then visit the two failures that price the design.
The frontend player owns the clock; nothing here knows about time, IO or the
web (AST-checked in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``transceiver-deleted``: light leaves through a passive
fibre connector, and the transceiver count is 0 where the pluggable build of
the same 144 ports has 72. Every claim the scripts make is one the engine,
the anatomy or ``tests/test_engine.py`` already makes; the trace index named
in each beat is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``SwitchAnatomy`` is unchanged:

    0  the chassis around the path: coolant, busbar, the other three
       packages, the far end
    1  the light path itself: ASIC, optical sub-assemblies, fibre, the
       faceplate connectors, the laser sources, and the two ghosts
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
from .models import SwitchAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "transceiver-deleted"

#: Photographs of real parts the tour may show. Each is a local file under
#: ``frontend/public/photos``, fetched and locked by ``scripts/fetch_images.py``
#: (``images.json``, ``photos.lock.json``). ``url``, ``caption`` and ``credit``
#: are literals copied from the lock; ``twinkit/tests/test_images.py`` fails if
#: they drift.
PHOTOS = [
    TourPhoto(
        id="quantum-x800-opened",
        url="/photos/quantum-x800-opened-1600.webp",
        caption=(
            "Not the co-packaged switch: an NVIDIA Quantum-X800 InfiniBand switch"
            " of the pluggable generation, opened at COMPUTEX 2024. Blue cable "
            "bundles carry the signals between the switch chips (under the square"
            " frames) and the transceiver cages at the faceplate on the left. "
            "Co-packaged optics shortens that electrical run to the width of a "
            "package."
        ),
        credit="极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons",
    ),
    TourPhoto(
        id="qsfp-opened",
        url="/photos/qsfp-opened-1600.webp",
        caption=(
            "A pluggable optical module with its shell off: a 40 Gb/s QSFP cable "
            "end, far slower than this switch's ports but the same idea. The gold"
            " edge contacts plug into a faceplate cage; the small board converts "
            "between electrical signals and light for the fibres. This is the "
            "part a co-packaged switch deletes."
        ),
        credit="Dragon Sully · CC0 · Wikimedia Commons",
    ),
    TourPhoto(
        id="mtp-connector",
        url="/photos/mtp-connector-1280.webp",
        caption=(
            "An MPO fibre connector (US Conec's MTP brand; this one holds 8 "
            "fibres, the switch's hold 12). With no transceiver cages, connectors"
            " of this kind are what the faceplate carries."
        ),
        credit="Kirnehkrib · CC BY-SA 3.0 · Wikimedia Commons",
    ),
]

#: The regions each photograph illustrates. A step may show a photo only
#: while it lights at least one of them (``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, list[str]] = {
    "quantum-x800-opened": ["asic", "ghost-trace"],
    "qsfp-opened": ["ghost-cages"],
    "mtp-connector": ["mpo"],
}

_CHASSIS = 0
_PATH = 1

_CHASSIS_KINDS = {"cooling", "power", "package", "farend"}
_OSAS = [f"osa-{i}" for i in range(1, 7)]
_FAILED_OSA = "osa-2"


def layer_map(anatomy: SwitchAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    return {
        r.id: (_CHASSIS if r.kind in _CHASSIS_KINDS else _PATH)
        for r in anatomy.regions
    }


def build_tour(anatomy: SwitchAnatomy) -> Tour:
    """The co-packaged-optics tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    real = [
        r.id for r in anatomy.regions if r.kind != "ghost"
    ]

    steps = [
        TourStep(
            id="a-faceplate-with-no-cages",
            title="A switch with nothing plugged into its front",
            script=L(
                novice=(
                    "This map is one network switch, opened and laid flat. "
                    "A switch passes data between the computers of an AI "
                    "data center. On the left is one of its four switch "
                    "chips. On the right is the front of the box, where "
                    "the cables go. On most switches that front is a wall "
                    "of sockets holding transceivers, small plug-in modules "
                    "that turn electrical signals into light. This switch "
                    "has none. The dashed shapes show the parts that were "
                    "taken away. The tour follows one bit of data from the "
                    "chip to the front, then counts the saving, then shows "
                    "what it costs when something breaks."
                ),
                standard=(
                    "One NVIDIA Quantum-X Photonics Q3450-LD, drawn as a "
                    "light path. Left to right: coolant and power, one of "
                    "four switch ASICs with six optical sub-assemblies on "
                    "its package, fibre inside the chassis, and the "
                    "faceplate with 144 fibre connectors and 18 laser "
                    "modules. The dashed regions are what a pluggable "
                    "switch has and this one does not: a long board trace "
                    "and 72 transceiver cages. The transceiver counter "
                    "reads 0 against 72 before anything is powered."
                ),
                expert=(
                    "Q3450-LD as a light path. Ghosts: board trace, 72 "
                    "cages. 0 pluggables vs 72. Dark."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_CHASSIS,
            trace_cursor=0,
            duration_ms=24_000,
        ),
        TourStep(
            id="light-from-the-front",
            title="The lasers stay at the faceplate",
            script=L(
                novice=(
                    "First, light. The lasers are not next to the chip. "
                    "They sit in eighteen modules on the front of the "
                    "switch, eight lasers in each, and their light runs "
                    "back inside along glass fibres. It is steady light "
                    "with no data on it yet, the raw material. There are "
                    "144 lasers for the whole switch, and each one serves "
                    "four data lanes. An ordinary switch has a laser for "
                    "every lane, hidden inside its transceivers: 576. "
                    "Lasers are kept at the front for two reasons. They "
                    "dislike heat, and they are the part most likely to "
                    "fail, so they are the part you want to reach."
                ),
                standard=(
                    "The external laser sources switch on: 18 modules at "
                    "the faceplate, eight continuous-wave lasers each, 144 "
                    "in all. Fibre carries their light, with no data on "
                    "it, back to the optical engines, two inputs per "
                    "engine. One laser lights four lanes of 200 Gb/s. A "
                    "pluggable build has a laser per lane in its modules, "
                    "576 by the twin's count, which reproduces NVIDIA's "
                    "four-times-fewer-lasers claim. The lasers are kept "
                    "off the hot package and within reach."
                ),
                expert=(
                    "ELS on: 18 x 8 = 144 CW lasers, 4 lanes each, 2 "
                    "inputs per engine. CF 576."
                ),
            ),
            camera=frame("els-bank", "laser-fiber", "asic", *_OSAS),
            region_ids=["els-bank", "laser-fiber", *_OSAS],
            layer_reveal=_PATH,
            trace_cursor=2,
            duration_ms=26_000,
        ),
        TourStep(
            id="half-an-inch-of-copper",
            title="Half an inch of copper where there were fourteen",
            script=L(
                novice=(
                    "Now the bit sets off from the switch chip, as a very "
                    "fast electrical pulse. Fast electrical signals fade "
                    "quickly in copper. In an ordinary switch this pulse "
                    "would have to cross more than a foot of circuit board "
                    "to reach the front. That is the long dashed bar on "
                    "the map, drawn to scale against the tiny gap between "
                    "the chip and the six small blocks touching it. Those "
                    "blocks do the converting to light, and they are under "
                    "half an inch from the chip. By NVIDIA's figures the "
                    "signal arrives about 63 times stronger than it would "
                    "at the end of the long run."
                ),
                standard=(
                    "The ASIC drives one lane at 200 Gb/s across the "
                    "package to an optical engine under half an inch away, "
                    "at about 4 dB of loss (NVIDIA). The dashed trace is "
                    "the 14 to 16 inches of board a pluggable switch needs "
                    "to reach a cage, at up to 22 dB. It is drawn about "
                    "thirty times longer than the gap between this ASIC "
                    "and its sub-assemblies, which is the real ratio. "
                    "Eighteen decibels is a factor of 63, and that "
                    "subtraction is NVIDIA's signal-integrity claim."
                ),
                expert=(
                    "<0.5 in at ~4 dB vs 14-16 in at ~22 dB (NVIDIA). "
                    "18 dB = 63x."
                ),
            ),
            camera=frame("asic", "ghost-trace", *_OSAS),
            region_ids=["asic", "ghost-trace", *_OSAS],
            layer_reveal=_PATH,
            trace_cursor=3,
            duration_ms=28_000,
            photo_id="quantum-x800-opened",
        ),
        TourStep(
            id="a-ring-not-a-dsp",
            title="A silicon ring puts the bit on the light",
            script=L(
                novice=(
                    "Inside one of those small blocks, the bit becomes "
                    "light. The block does not make light. It takes the "
                    "steady laser beam from the front and switches it "
                    "brighter and dimmer in time with the data, using a "
                    "ring of silicon too small to see. An ordinary "
                    "transceiver needs an extra chip to clean up the "
                    "electrical signal before it can do this, because the "
                    "signal arrives so faded. NVIDIA says that cleaning "
                    "chip uses more than half of a transceiver's 30 watts. "
                    "Here the signal arrives clean, so the chip is gone."
                ),
                standard=(
                    "Each optical engine holds eight micro-ring modulators, "
                    "one per lane: a ring of silicon waveguide that a "
                    "small voltage tunes on or off the laser's wavelength. "
                    "There is no DSP in the lane, because a signal that "
                    "lost 4 dB does not need rebuilding. NVIDIA says the "
                    "DSP is more than half of a 1.6 Tb/s pluggable "
                    "module's roughly 30 W. Three engines make one "
                    "sub-assembly, six sub-assemblies surround each ASIC, "
                    "and four ASICs make 72 engines."
                ),
                expert="8 MRMs per engine, 200G PAM4, no DSP. 72 engines.",
            ),
            camera=frame("asic", *_OSAS),
            region_ids=list(_OSAS),
            layer_reveal=_PATH,
            trace_cursor=4,
            duration_ms=24_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The data is now on the light, and each lane of it "
                        "carries 200 gigabits a second on a fibre of its own. "
                        "Next the light travels to the fibre connectors on the "
                        "front of the switch, where each connector is one port "
                        "of 800 gigabits a second. How do you expect the lanes "
                        "to be shared out among the connectors?"
                    ),
                    standard=(
                        "Each lane is 200 Gb/s on its own fibre, and each "
                        "engine modulates eight of them. At the faceplate one "
                        "MPO connector is one 800 Gb/s port. How are the lanes "
                        "grouped into connectors?"
                    ),
                    expert=(
                        "Eight 200G lanes per engine; one MPO per 800G port. "
                        "Lanes per connector?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Eight lanes in each direction to a connector. "
                            "Each optical engine handles eight lanes, so one "
                            "engine feeds exactly one connector."
                        ),
                        standard=(
                            "Eight lanes each way per connector: one engine "
                            "feeds one connector."
                        ),
                        expert=(
                            "Eight: one engine per MPO."
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "One lane to a connector. Every lane has its own "
                            "fibre, so every lane needs a connector of its "
                            "own, 576 of them."
                        ),
                        standard=(
                            "One lane per connector: each fibre ends in its "
                            "own connector, 576 in all."
                        ),
                        expert=(
                            "One: 576 connectors."
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "Four lanes in each direction to a connector, "
                            "because four times 200 is 800. That makes it four "
                            "lanes each way per port, and 576 lanes fill 144 "
                            "connectors."
                        ),
                        standard=(
                            "Four lanes each way per connector: 576 lanes make "
                            "144 ports."
                        ),
                        expert=(
                            "Four lanes each way; 576 lanes, 144 ports."
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The light leaves each engine on its own fibre and "
                        "runs inside the box to a connector that joins a "
                        "ribbon of fibres in one plug and has no electronics "
                        "in it. Four lanes each way make one port of 800 "
                        "gigabits a second, so 576 lanes make 144 ports. "
                        "Nothing at the faceplate converts anything. On the "
                        "switch with plug-in modules, the same ports are 72 "
                        "sockets with a two-port module in each, and the "
                        "conversion happens there. On this path the count of "
                        "such modules is 0."
                    ),
                    standard=(
                        "Modulated light leaves each engine on its own fibre "
                        "and reaches a passive MPO connector. Four lanes each "
                        "way make one 800 Gb/s port, and 576 lanes make 144. "
                        "Nothing at the faceplate converts anything. On the "
                        "Q3400-RA the same ports are 72 cages with a twin-port "
                        "module in each; the count here is 0, because this "
                        "path has no cage in it."
                    ),
                    expert=(
                        "Four lanes each way per MPO; 576 lanes, 144 ports. "
                        "Nothing at the faceplate converts anything: 0 cages "
                        "against 72 on the Q3400-RA."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The transceiver is deleted",
            script=L(
                novice=(
                    "This is the point of the whole machine. The bit is "
                    "light now, and it travels along a glass fibre to a "
                    "connector on the front of the switch. That connector "
                    "is only a precise holder for fibre ends. It has no "
                    "chip, no laser and no power, and the cable plugs "
                    "straight into it. On an ordinary switch a transceiver "
                    "would stand in this spot. The dashed box shows them: "
                    "72 for a switch of this size. This switch has none. "
                    "The counter reads 0 against 72, and it has read 0 at "
                    "every step, because the job a transceiver does was "
                    "finished back beside the chip."
                ),
                standard=(
                    "The pluggable transceiver is deleted. Modulated light "
                    "leaves each engine on its own fibre and reaches a "
                    "passive MPO connector: four lanes each way per "
                    "connector, 576 lanes, 144 ports. Nothing at the "
                    "faceplate converts anything. The same 144 ports on "
                    "the pluggable Q3400-RA are 72 cages with a twin-port "
                    "module in each, drawn dashed where they would stand. "
                    "The count here is 0, computed from the path and not "
                    "typed in: this path contains no cage."
                ),
                expert=(
                    "576 fibres to 144 passive MPO. Pluggables: 0, vs 72 "
                    "twin-port modules."
                ),
            ),
            camera=frame("data-fiber", "mpo", "ghost-cages", *_OSAS),
            region_ids=[*_OSAS, "data-fiber", "mpo", "ghost-cages"],
            layer_reveal=_PATH,
            trace_cursor=5,
            duration_ms=36_000,
            photo_id="qsfp-opened",
        ),
        TourStep(
            id="the-ledger",
            title="The ledger, and whose numbers they are",
            script=L(
                novice=(
                    "Time to add up. NVIDIA says a transceiver of this "
                    "kind often uses 30 watts and that its own design does "
                    "the job for as little as 9. This switch has 72 such "
                    "connections, so this twin multiplies: 2,160 watts "
                    "against 648. The multiplying is ours, the two "
                    "starting figures are NVIDIA's. A company called "
                    "Lambda, which runs these switches, reports a bigger "
                    "gap for the whole box: 3,950 watts against 7,000. "
                    "Our sum explains about half of that difference. "
                    "Nobody has published where the rest goes, so the "
                    "counters say exactly that and no more."
                ),
                standard=(
                    "The ledger. Optics power: 72 interfaces at NVIDIA's "
                    "9 W against 30 W, 648 W against 2,160 W, the twin's "
                    "multiplication. That ratio is 3.3; NVIDIA claims 3.5 "
                    "times and publishes no baseline. Whole switch, from "
                    "Lambda: 3.95 kW against 7.0 kW. The optics account "
                    "for 1,512 W of that 3,050 W, and the remaining "
                    "1,538 W is not itemised by any source. Lasers: 144 "
                    "against 576. Loss: 4 dB against 22 dB."
                ),
                expert=(
                    "648 W vs 2,160 W optics (twin on NVIDIA 9/30 W). "
                    "Lambda 3.95 vs 7.0 kW; 1,538 W not itemised."
                ),
            ),
            camera=frame("asic", "els-bank", "ghost-cages", *_OSAS),
            region_ids=["asic", *_OSAS, "els-bank", "ghost-cages"],
            layer_reveal=_PATH,
            trace_cursor=7,
            duration_ms=28_000,
        ),
        TourStep(
            id="a-laser-is-a-faceplate-job",
            title="A laser fails, and the fix is at the front",
            script=L(
                novice=(
                    "Now the price. Months later one of the eighteen laser "
                    "modules fails. On an ordinary switch a dead laser is "
                    "inside one transceiver and takes down two ports. "
                    "Here one module lights eight ports, so eight go dark "
                    "together. Sharing has a wider reach when it breaks. "
                    "The repair is still made at the front, while the "
                    "switch keeps running. It is not the quick swap a "
                    "transceiver was: NVIDIA's manual describes a pulling "
                    "tool and a careful cleaning of the fibre ends, and "
                    "tells owners to have NVIDIA's service people do it."
                ),
                standard=(
                    "An external laser source fails. NVIDIA's hardware "
                    "manual maps each of its eight lasers to one MPO "
                    "connector, so eight ports go dark, against two for a "
                    "failed pluggable module. NVIDIA calls the ELS a "
                    "field-replaceable unit, and it is replaced at the "
                    "faceplate with the switch powered. The manual's "
                    "procedure uses an extraction tool, inspects and "
                    "cleans the fibre connector, allows 30 minutes with "
                    "the slot empty, and sends owners to NVIDIA service "
                    "for the job. It describes no way for the other "
                    "lasers to cover, so the trace counts all eight."
                ),
                expert="ELS fault: 8 ports (CF 2). Faceplate FRU, NVIDIA-serviced.",
            ),
            camera=frame("els-bank", "laser-fiber", "mpo"),
            region_ids=["els-bank", "laser-fiber", "mpo"],
            layer_reveal=_PATH,
            trace_cursor=8,
            duration_ms=26_000,
            photo_id="mtp-connector",
        ),
        TourStep(
            id="the-engine-is-out-of-reach",
            title="The optical engine fails, and it is out of reach",
            script=L(
                novice=(
                    "This is the hard case, and the trace stays on it "
                    "longest. One of the small blocks beside the chip "
                    "fails, the part that turns electricity into light. "
                    "On an ordinary switch that part is inside a "
                    "transceiver, so you pull the transceiver and push in "
                    "a new one. Here it is deep inside a sealed, "
                    "liquid-cooled box with its fibres attached. Six ports "
                    "go dark. Nothing published says a technician can "
                    "change it in the data center, so this twin assumes "
                    "the switch must come out of service. That is our "
                    "assumption, clearly labelled. It is what was given up "
                    "when the transceiver was deleted."
                ),
                standard=(
                    "An optical sub-assembly fails: three engines, 24 "
                    "lanes, six ports. On a pluggable switch this fault is "
                    "one module and a faceplate swap. Here the part is on "
                    "the ASIC package, in a liquid-cooled chassis, with a "
                    "sealed fibre interface. NVIDIA says it is socketed "
                    "and APNIC's review says faulty ones are replaced at "
                    "manufacturing test; no source describes a field swap, "
                    "and NVIDIA's hardware manual covers replacing only "
                    "the laser modules and fans on this switch. "
                    "The twin models a chassis repair and labels that as "
                    "its own reading. On the Ethernet models the engines "
                    "are soldered. This is the longest stage."
                ),
                expert=(
                    "OSA fault: 6 ports (CF 2). No documented field swap; "
                    "chassis service assumed. Max dwell."
                ),
            ),
            camera=frame("asic", "data-fiber", "mpo", *_OSAS),
            region_ids=[_FAILED_OSA, "data-fiber", "mpo"],
            layer_reveal=_PATH,
            trace_cursor=9,
            duration_ms=30_000,
        ),
        TourStep(
            id="what-was-traded",
            title="What was traded",
            script=L(
                novice=(
                    "Back to the whole switch, repaired and running. All "
                    "144 ports carry data, with no transceivers, a quarter "
                    "of the lasers, and an electrical path under half an "
                    "inch long. What was given up is one kind of easy "
                    "repair. NVIDIA's bet is that removing 72 plug-in "
                    "modules removes far more failures than that costs, "
                    "and it claims ten times better resilience. That claim "
                    "is NVIDIA's own. The Ethernet versions of this "
                    "switch, called Spectrum-X Photonics, use the same "
                    "idea."
                ),
                standard=(
                    "Steady state: 144 ports, 0 pluggable transceivers, "
                    "144 lasers in 18 replaceable modules, about 4 dB per "
                    "lane. The design trades one faceplate repair for "
                    "fewer parts and less power. NVIDIA claims ten times "
                    "better resiliency and 3.5 times the power efficiency; "
                    "both are NVIDIA's. The Ethernet siblings, Spectrum-X "
                    "Photonics SN6810 and SN6800, apply the same idea, and "
                    "the server end of a link still has a transceiver."
                ),
                expert=(
                    "144 up, 0 pluggables. ELS FRU, OSA not. SN6810 / "
                    "SN6800: same idea on Ethernet."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=real,
            layer_reveal=_CHASSIS,
            trace_cursor=10,
            duration_ms=24_000,
        ),
    ]

    return Tour(
        id="cpo-switch-tour",
        title="The transceiver is deleted",
        intro=L(
            novice=(
                "A guided walk that follows one bit of data out of the "
                "switch, narrated beat by beat. Sit back and watch, or "
                "pause and click anything to look closer; the tour waits "
                "for you."
            ),
            standard=(
                "A narrated walk along one lane of a co-packaged-optics "
                "switch, from the ASIC to the faceplate and on to the two "
                "failures that price it. Watch it play, or pause and "
                "explore; Resume tour brings the camera back."
            ),
            expert="Narrated lane walk-through: CPO path, ledger, two faults. Pause to explore.",
        ),
        steps=steps,
        photos=PHOTOS,
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: SwitchAnatomy) -> TourResponse:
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
