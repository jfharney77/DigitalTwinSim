"""The narrated tour of the PowerEdge XR8720t: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: seven beats
that move a camera across the sled, peel it from the faces a technician can
reach to the board under the lid and, last, the accelerator inside the
processor package, pin the cell-site trace at the moments that carry the
story, and narrate each one. The frontend player owns the clock; nothing
here knows about time, IO or the web (AST-checked in ``tests/test_tour.py``,
the same rule as ``engine.py``).

The signature beat is ``one-sled-one-cell-site``: the sectors are on air, the
whole sled is lit, and the three counters read 0 cards, 1 server, 0 unsynced
sectors. Every claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; the trace index named in each beat is
the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model:

    0  what you reach without opening the sled: the front face (timing
       connectors, ports, network cards, management) and the rear (fans,
       the DC feed)
    1  under the lid: the processor cores, the memory, the M.2 drives
    2  inside the processor package: the vRAN Boost accelerator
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
from .models import SledAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "one-sled-one-cell-site"

_OUTSIDE = 0
_LID_OFF = 1
_IN_THE_PACKAGE = 2

_DIMMS = ["dimm-a", "dimm-b"]
_PORTS = ["ports-embedded", "ocp-1", "ocp-2"]


def layer_map(anatomy: SledAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind == "accelerator":
            layers[region.id] = _IN_THE_PACKAGE
        elif region.kind in {"cores", "memory", "storage"}:
            layers[region.id] = _LID_OFF
        else:
            layers[region.id] = _OUTSIDE
    return layers


def build_tour(anatomy: SledAnatomy) -> Tour:
    """The XR8720t tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="a-sled-at-the-foot-of-a-mast",
            title="A sled at the foot of a mast",
            script=L(
                novice=(
                    "This is a Dell PowerEdge XR8720t, seen from above with "
                    "the front on the left. It is a server about half the "
                    "width of a rack and it lives in a cabinet at the foot "
                    "of a phone mast. Its job is the arithmetic behind "
                    "every call and download the mast carries, a job that "
                    "used to need a special box from the radio maker, or "
                    "more than one ordinary server. Dell announced it in "
                    "September 2025 and says one of these is enough for a "
                    "site. That is Dell's own claim. The power is off and "
                    "nothing is running."
                ),
                standard=(
                    "This is the Dell PowerEdge XR8720t, seen from above "
                    "with the front on the left: a half-width 2U sled for "
                    "the XR8000r chassis, built to be a Cloud RAN "
                    "distributed unit, the computer at a cell site that "
                    "runs the radio network's real-time processing. Dell "
                    "announced it on September 30, 2025 and calls it the "
                    "first single-server solution for Cloud RAN, by its "
                    "own analysis. DC is absent and nothing is running."
                ),
                expert=(
                    "XR8720t, half-width 2U XR8000r sled, top-down, front "
                    "left. Cloud RAN DU. No DC."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_OUTSIDE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="power-from-the-chassis",
            title="Power comes from the chassis",
            script=L(
                novice=(
                    "Power arrives at the back of the sled. There is no "
                    "power supply in it. The cabinet it slides into has "
                    "two, running on the 48-volt battery power that phone "
                    "sites use, and they are shared with whatever is in "
                    "the bay beside it. With power present, one small part "
                    "wakes at the front: the management controller, a tiny "
                    "computer that lets an engineer far away switch the "
                    "server on and watch it. It draws about as much as a "
                    "small lamp, an illustrative figure. Nobody needs to "
                    "be at the mast for the rest."
                ),
                standard=(
                    "The chassis is fed -48 V DC and its two shared "
                    "1,400 W supplies come up. The sled has no supply of "
                    "its own; standby power reaches it at the rear and "
                    "wakes iDRAC, the management controller, whose ports "
                    "are on the front face. It draws about 12 W "
                    "(illustrative). A cell site is unattended, so every "
                    "later step is automatic or driven through this "
                    "controller."
                ),
                expert=(
                    "-48 VDC, two shared 1,400 W chassis PSUs. iDRAC on "
                    "standby, ~12 W (illustrative). Host off."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["power-in", "mgmt"],
            layer_reveal=_LID_OFF,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="it-boots-like-a-server",
            title="It boots like a server",
            script=L(
                novice=(
                    "With the lid off we can see the one processor and the "
                    "memory on either side of it. The main computer is "
                    "switched on and begins by tuning its memory, sending "
                    "test patterns to each of the eight modules until they "
                    "come back clean. That takes a minute or two here, an "
                    "illustrative figure. In a big data-center server this "
                    "is the longest wait. Here a longer one is coming, "
                    "and it is the one ordinary servers never have."
                ),
                standard=(
                    "Under the lid: one Xeon 6 SoC between two banks of "
                    "four DDR5 slots. iDRAC powers the host on and the "
                    "processor trains its memory, about 90 seconds for "
                    "eight modules in this trace (illustrative), then "
                    "boots a real-time Linux and loads the distributed "
                    "unit software. A DU is a server first and boots like "
                    "one. The 72 cores are up and the software is waiting "
                    "for a clock."
                ),
                expert=(
                    "Xeon 6 SoC, 8 DDR5. POST and training ~90 s "
                    "(illustrative). 72 cores up; DU loaded, waiting on "
                    "sync."
                ),
            ),
            camera=frame("cores", *_DIMMS, "vran-boost"),
            region_ids=["cores", *_DIMMS],
            layer_reveal=_LID_OFF,
            trace_cursor=2,
            duration_ms=26_000,
        ),
        TourStep(
            id="frequency-first",
            title="Frequency first, then time",
            script=L(
                novice=(
                    "At the front, the clock sets itself in two stages, and "
                    "the order matters. First it matches its speed to a "
                    "steady beat carried on the network cables, called "
                    "SyncE. Only then does it set the time itself. Keeping "
                    "the speed right is most of the job. If the time "
                    "messages are lost later but the beat still arrives, "
                    "this twin's estimate is that the clock stays usable "
                    "for about two weeks. Lose both, and the crystal inside "
                    "decides: with the optional timing module, about "
                    "fourteen hours; with an ordinary crystal, about twenty "
                    "minutes. Those are illustrative estimates, played out "
                    "in the timing-loss scenarios."
                ),
                standard=(
                    "The lock starts with frequency. SyncE on the transport "
                    "ports gives the sled the network's frequency before PTP "
                    "gives it the time. The order is also the holdover "
                    "lesson: if PTP fails later and SyncE survives, the "
                    "sled keeps the network's frequency, its oscillator's "
                    "aging stops mattering, and the twin's closed form "
                    "gives about two weeks to the 1.5 us budget. If both "
                    "are lost the oscillator decides: about 13.7 hours on "
                    "the optional module's oven-controlled crystal, about "
                    "20 minutes on a plain one. Oscillator figures are "
                    "illustrative estimates; the timing-loss scenarios play "
                    "both."
                ),
                expert=(
                    "SyncE before PTP. Holdover to 1.5 us (estimates): "
                    "SyncE kept ~2 weeks; both lost, OCXO ~13.7 h, TCXO "
                    "~20 min (illustrative)."
                ),
            ),
            camera=frame("timing", *_PORTS, pad=3.0),
            region_ids=["timing", "ports-embedded"],
            layer_reveal=_LID_OFF,
            trace_cursor=4,
            duration_ms=26_000,
        ),
        TourStep(
            id="clock-before-carrier",
            title="The clock locks before anything transmits",
            script=L(
                novice=(
                    "Back at the front. Two of the network ports link the "
                    "sled to the phone company's network, and through them "
                    "it sets its clock. It trades messages with a master "
                    "clock, each one stamped by the port's own circuitry "
                    "at the instant it passes, and nudges its clock until "
                    "the error is a tiny fraction of a millionth of a "
                    "second. This is the longest wait of the start-up, "
                    "about five minutes here, an illustrative figure. "
                    "Masts that share a frequency take turns to talk and "
                    "to listen, so a mast with the wrong time talks over "
                    "its neighbours. No radio transmits until this is "
                    "done."
                ),
                standard=(
                    "The sled is a timing follower. On its transport ports "
                    "it first takes frequency from SyncE, then aligns "
                    "phase and time over PTP, exchanging messages with a "
                    "grandmaster that are time-stamped in hardware at the "
                    "port. Dell's release names PTP, PTM and SyncE on the "
                    "Intel E830 adapter. This is the longest stage in the "
                    "trace, about five minutes here (illustrative). The "
                    "timing-locked flag turns true at the end of it, and "
                    "sectors on air is still zero. That every carrier "
                    "waits for lock is standard practice and this twin's "
                    "reading, not a published Dell sequence."
                ),
                expert=(
                    "SyncE then PTP follower lock, hardware timestamps, "
                    "~300 s (illustrative): the longest stage. Locked; no "
                    "carrier yet."
                ),
            ),
            camera=frame("timing", *_PORTS, pad=3.0),
            region_ids=["timing", "ports-embedded"],
            layer_reveal=_LID_OFF,
            trace_cursor=5,
            duration_ms=34_000,
        ),
        TourStep(
            id="every-radio-on-one-face",
            title="Every radio lands on one face",
            script=L(
                novice=(
                    "Now the radios. Each radio on the mast has its own "
                    "optical fibre, and each fibre plugs into one of these "
                    "front ports. This example site has eighteen radios, a "
                    "number chosen for illustration, plus two links back "
                    "to the network: twenty ports in use out of "
                    "twenty-four. A server with half as many ports could "
                    "not hold them, and the site would need a second "
                    "server. Dell says this sled has double the ports of "
                    "the one before it."
                ),
                standard=(
                    "The fronthaul links to the radio units come up: 18 in "
                    "this illustrative site, 16 on the two OCP cards and 2 "
                    "on the embedded ports, beside 2 transport links. "
                    "Twenty ports are in use and the sled has 24. Dell's "
                    "blog says demanding sites need 16 to 24 ports and "
                    "that this sled has double its predecessor's; the "
                    "same site on 12 ports computes to two servers. The "
                    "sled passes its locked time to the radios over these "
                    "links."
                ),
                expert=(
                    "18 fronthaul + 2 transport on 24 SFP28 (demand "
                    "illustrative). 12 ports would need two sleds."
                ),
            ),
            camera=frame("timing", *_PORTS, pad=3.0),
            region_ids=[*_PORTS],
            layer_reveal=_LID_OFF,
            trace_cursor=6,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-accelerator-is-inside",
            title="The accelerator is inside the processor",
            script=L(
                novice=(
                    "We look inside the processor's outline. The "
                    "signal-processing software starts, and the hardest "
                    "part of its work is error correction: adding extra "
                    "bits so a phone can rebuild a message from a weak, "
                    "noisy signal. Ordinary cores do it slowly, so there "
                    "is a dedicated circuit for it, the block labelled "
                    "vRAN Boost. In earlier servers that circuit was a "
                    "separate card in a slot. Here it is part of the "
                    "processor, as it has been since the Intel generation "
                    "before this one. The count of accelerator cards is "
                    "zero, and this build has no slot for one."
                ),
                standard=(
                    "Layer 1, the physical-layer signal processing, starts "
                    "on the cores, and its heaviest piece, forward error "
                    "correction, goes to Intel vRAN Boost inside the "
                    "processor package. Earlier Cloud RAN servers carried "
                    "that accelerator on a PCIe card. The count of "
                    "accelerator cards is 0, taken from the fitted cards, "
                    "and this build has no PCIe slot. Intel integrated "
                    "the accelerator a generation earlier, so the sled "
                    "inherits that; what it adds is enough cores and "
                    "ports beside it. The radios are still silent."
                ),
                expert=(
                    "PHY up; FEC on integrated vRAN Boost. No card, no "
                    "slot. Integration predates this sled. Carriers off."
                ),
            ),
            camera=frame("cores", "vran-boost", *_DIMMS),
            region_ids=["cores", "vran-boost"],
            layer_reveal=_IN_THE_PACKAGE,
            trace_cursor=7,
            duration_ms=30_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "This example cell site needs 20 network ports and 54 "
                        "processor cores to run its three sectors, the three "
                        "directions its antennas point. Both figures are "
                        "illustrative. How many of these sleds do you think it "
                        "takes to put the site on air?"
                    ),
                    standard=(
                        "The illustrative site needs 20 ports and 54 cores for its "
                        "three sectors. How many sleds does it take to put them on "
                        "air?"
                    ),
                    expert=(
                        "Site demand 20 ports, 54 cores (illustrative): sleds "
                        "needed?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Two sleds. The links to the radios and the signal "
                            "processing are too much for one, so each gets a sled"
                        ),
                        standard=(
                            "Two sleds: the fronthaul ports and the layer-1 processing "
                            "need a sled each"
                        ),
                        expert=(
                            "Two: ports and L1 split"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "One sled, but only with the larger 72-core processor: 20 "
                            "ports fit in its 24, and 54 cores fit in 72"
                        ),
                        standard=(
                            "One sled, but only with the 72-core processor: 20 ports "
                            "fit in 24 and 54 cores in 72"
                        ),
                        expert=(
                            "One, 72-core part only: 20/24, 54/72"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "One sled, and it does not matter which processor is "
                            "fitted. The smaller 40-core one would do as well"
                        ),
                        standard=(
                            "One sled with either processor, the 40-core part included"
                        ),
                        expert=(
                            "One, either SKU"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "One sled runs the whole site. The twin works that out "
                        "from the numbers: the site's 20 ports fit in the sled's "
                        "24, and its 54 cores fit in the 72 of the larger "
                        "processor. With the 40-core processor the same sum comes "
                        "to two sleds. Keep the limits in mind. Dell publishes no "
                        "figure for sectors per sled, so the three sectors here "
                        "are illustrative, and the single-server claim is Dell's "
                        "own."
                    ),
                    standard=(
                        "Servers per site is 1, computed from the site's 20 ports "
                        "and 54 cores against the sled's 24 and 72. One sled is "
                        "enough for this site only with the 72-core part; on the "
                        "40-core option the same sum gives two. Dell publishes no "
                        "sectors-per-sled figure, so the three sectors are "
                        "illustrative, and the single-server claim is Dell's own."
                    ),
                    expert=(
                        "serversPerSite = 1: 20/24 ports, 54/72 cores. 40-core "
                        "part: 2 sleds. Sectors illustrative; single-server claim "
                        "is Dell's."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="One sled, one cell site",
            script=L(
                novice=(
                    "The lid goes back on and the mast goes live. Three "
                    "sectors are transmitting, about twelve minutes after "
                    "the power came on, an illustrative figure. Everything "
                    "that made that happen is in this one sled: the "
                    "processor, the error-correction circuit inside it, "
                    "the ports for every radio, and the clock. The "
                    "counters say so. Accelerator cards, zero. Servers at "
                    "this site, one, worked out from what the site needs "
                    "and what the sled holds. Sectors that transmitted "
                    "before the clock was right, zero. Two cautions. The "
                    "three sectors are an example, because Dell does not "
                    "publish a figure. And one sled is enough here only "
                    "with the largest processor."
                ),
                standard=(
                    "The carriers are enabled and three sectors are on "
                    "air, about twelve minutes after DC in this "
                    "illustrative timeline. One sled is the whole "
                    "distributed unit. Accelerator cards is 0. Servers "
                    "per site is 1, computed from 20 ports and 54 cores "
                    "of illustrative demand against the sled's 24 and "
                    "72. Unsynced sectors is 0 on every step. The claim "
                    "has edges: Dell publishes no sectors-per-sled "
                    "figure, the single-server claim is Dell's own, and "
                    "with the 40-core processor the same site computes "
                    "to two sleds."
                ),
                expert=(
                    "3 sectors on air (illustrative), ~t+720 s. Cards 0, "
                    "servers 1 (20/24 ports, 54/72 cores), unsynced 0. "
                    "40-core part: 2 sleds."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[r.id for r in anatomy.regions],
            layer_reveal=_OUTSIDE,
            trace_cursor=8,
            duration_ms=36_000,
        ),
    ]

    return Tour(
        id="xr8720t-tour",
        title="A cell site comes up on one sled",
        intro=L(
            novice=(
                "A guided walk through the sled as a phone mast is switched "
                "on, narrated beat by beat. Sit back and watch, or pause and "
                "click anything to look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through the sled while a cell site comes "
                "up on it. Watch it play, or pause and explore; Resume tour "
                "brings the camera back."
            ),
            expert="Narrated XR8720t DU bring-up. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: SledAnatomy) -> TourResponse:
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
