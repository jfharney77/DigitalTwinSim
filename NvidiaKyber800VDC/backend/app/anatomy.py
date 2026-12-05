"""Power-path anatomy: NVIDIA's 800 V DC architecture, grid to GPU, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized: favor a correct mental model over a single-line diagram an
electrician would sign (project scope guardrail).

The view reads left to right, the way the megawatt travels. Three zones:
the facility (medium-voltage AC in, the one rectifier, DC protection), the
row (the 800 V busway with energy storage hanging on it), and the rack (a
two-conductor feed, a thin busbar, the 64:1 step-down, the regulator, the
GPUs). The drawing is the native end state NVIDIA describes; the 2026
step, an 800 V power rack beside the compute rack in an AC building, puts
the rectifier in the row instead of at the perimeter. Per NVIDIA's 2026
white paper the compute rack at that step still carries an 800 V to 54 V
DC/DC shelf and a 54 V busbar, which is not the native rack drawn here.

Three geometry lessons, all pinned by tests/test_anatomy.py. First, where
the AC ends: the only AC-to-DC block is in the facility zone, and nothing
of that kind is in the rack. Second, what is missing: the 54 V design's
power shelves and its busbar are drawn dashed, as ghosts, in the rack where
they would have been, and they are never on the power path. Third,
proportion: the ghost busbar is drawn 800/54 times as wide as the real one,
because at the same current density that is the ratio of the copper.
"""

from __future__ import annotations

from .leveling import L
from .models import Photo, PathAnatomy, PathRegion, SourceLink, Stat

# Photographs of real parts, attached to the regions they illustrate. Local
# files under frontend/public/photos, fetched and locked by
# scripts/fetch_images.py (images.json, photos.lock.json); url, caption and
# credit are literals copied from the lock.
PHOTO_GB200_NVL72_RACK = Photo(
    url="/photos/gb200-nvl72-rack-1280.webp",
    caption=(
        "Not a Kyber rack, which is announced and not in service: a GB200 "
        "NVL72 rack as built today. The four dark rows of fan-faced modules "
        "near the top are power shelves, the AC-to-DC stage that 800 V DC "
        "distribution moves out of the rack."
    ),
    credit="Pokiiri · CC BY-SA 4.0 · Wikimedia Commons",
)

BUS_VOLTS = 800
CF_BUS_VOLTS = 54

#: Drawn width of the 800 V busbar; the ghost is this times 800/54.
_BUSBAR_W = 0.6
_GHOST_BUSBAR_W = 8.9

ANATOMY = PathAnatomy(
    id="nvidia-800vdc-kyber",
    name="NVIDIA 800 VDC power architecture · Kyber rack",
    vendor="NVIDIA",
    form_factor="Facility-to-rack 800 V DC distribution, megawatt-class rack",
    generation="Announced for Kyber (Rubin Ultra); not in volume service",
    year=2027,
    width=100,
    height=60,
    overview=L(
        novice=(
            "This is a drawing of how electricity would reach the chips in "
            "a very large AI computer, in a design NVIDIA has announced but "
            "that is not yet in ordinary use. Read it left to right. On the "
            "left, power arrives from the electricity grid as alternating "
            "current, the kind in a wall socket, at a high voltage. One big "
            "piece of equipment turns it into direct current, the kind a "
            "battery gives, at 800 volts. That direct current runs along a "
            "bar over the row of racks and into the rack on the right, "
            "where small converters right next to the chips bring it down "
            "to the low voltage chips use. The reason for 800 volts is "
            "simple arithmetic. Power is voltage times current. Today's "
            "racks move power around inside themselves at about 54 volts, "
            "and to carry a million watts at 54 volts you need about 18,500 "
            "amps, which takes copper bars as heavy as two or three people. "
            "At 800 volts the same million watts needs 1,250 amps and a "
            "thin bar. The dashed shapes in the rack show what the 54 volt "
            "design would have needed there: a thick bar and shelves of "
            "power supplies. They are drawn so you can see what is gone. "
            "NVIDIA planned this for a rack called Kyber in 2027; press "
            "reports in July 2026 said Kyber had slipped to 2028."
        ),
        plain=(
            "The drawing follows one megawatt from the grid to a GPU in "
            "NVIDIA's 800 volt direct-current design, left to right. "
            "Alternating current arrives at medium voltage, one rectifier "
            "at the edge of the building turns it into 800 V DC, a busway "
            "(an enclosed conductor bar) carries it over the row, and it "
            "enters the rack on two conductors. Inside the rack there is no "
            "power supply shelf: a thin busbar carries 800 V to converters "
            "beside the chips, which step it down 64 to 1 to about 12 V. "
            "The point is current. Today's racks distribute at about 54 V, "
            "where a megawatt is roughly 18,500 A; at 800 V it is 1,250 A. "
            "The dashed blocks are the 54 V design's parts, drawn where "
            "they would sit: the power shelves and a busbar about fifteen "
            "times wider. The architecture is announced, not in volume "
            "service. NVIDIA tied it to the Kyber rack in 2027, and July "
            "2026 reports put Kyber in 2028."
        ),
        standard=(
            "The map follows one megawatt from the grid to a GPU in "
            "NVIDIA's 800 V DC architecture, left to right through three "
            "zones. In the facility, medium-voltage AC (NVIDIA's example is "
            "13.8 kV) is rectified once to 800 V DC, and DC protection "
            "checks insulation and precharges the bus. In the row, an 800 V "
            "busway carries it, with energy storage attached directly to "
            "the bus. In the rack, a two-conductor feed lands on a busbar, "
            "a 64:1 DC/DC stage beside the load steps 800 V down to about "
            "12 V, and a voltage regulator at the chip finishes the job. "
            "There is no AC-to-DC conversion in the rack. The reason is "
            "I = P/V: today's racks distribute at about 54 V, where one "
            "megawatt is about 18,500 A on the busbar; at 800 V it is "
            "1,250 A. The two dashed blocks are the 54 V counterfactual, "
            "drawn where it would put them: power shelves in the rack, and "
            "a busbar 800/54 times as wide as the real one. NVIDIA "
            "announced the architecture in May 2025 for the Kyber rack and "
            "dated full-scale production to 2027; a first step, an 800 V "
            "power rack beside the compute rack in an AC building, was "
            "expected from the second half of 2026, and press reports in "
            "July 2026 put Kyber itself in 2028. Stage efficiencies, "
            "current density and timings here are illustrative."
        ),
        technical=(
            "Grid-to-GPU map of NVIDIA's 800 VDC architecture in three "
            "zones: facility (MV AC, e.g. 13.8 kV, one rectifier or "
            "solid-state transformer, insulation monitoring and precharge), "
            "row (800 V busway, DC-coupled storage), rack (two-conductor "
            "feed, 800 V busbar, 64:1 DC/DC to ~12 V, point-of-load VRM). "
            "No in-rack AC/DC. 1 MW is 1,250 A at 800 V against ~18,519 A "
            "at 54 V; the dashed blocks are the 54 V power shelves and a "
            "busbar drawn 800/54 wider. Announced May 2025 for Kyber; "
            "NVIDIA dated volume to 2027, the power-rack step to 2H 2026, "
            "and reports put Kyber in 2028. Efficiencies and current "
            "density illustrative."
        ),
        expert=(
            "MV AC, one rectifier, 800 V busway with DC-coupled storage, "
            "two-conductor rack feed, 64:1 to ~12 V at the load. No in-rack "
            "AC/DC. 1 MW: 1,250 A vs ~18.5 kA at 54 V. Dashed: the 54 V "
            "shelves and busbar. Announced; Kyber 2027 per NVIDIA, 2028 "
            "per reports."
        ),
    ),
    regions=[
        PathRegion(
            id="grid", kind="grid", zone="facility", label="Grid · MV AC",
            x=3, y=22, w=10, h=14,
            description=(
                "The utility feed: alternating current at medium voltage. "
                "The example in NVIDIA's May 2025 post is 13.8 kV, a common "
                "distribution voltage in North America; its white papers "
                "use 35 kV and 34.5 kV, and the Open Compute Project's "
                "solid-state transformer specification defines both a 13.8 "
                "kV and a 34.5 kV input. This is the last place on the "
                "map where the power is AC. In today's data centres AC "
                "continues from here through a transformer, an "
                "uninterruptible power supply and the row, all the way to "
                "power supplies inside each rack."
            ),
        ),
        PathRegion(
            id="rectifier", kind="acdc", zone="facility",
            label="AC → 800 V DC",
            x=16, y=20, w=11, h=18,
            description=(
                "The one AC-to-DC conversion on the path, and it is in the "
                "facility, not the rack. NVIDIA describes converting 13.8 "
                "kV AC to 800 V DC at the data-centre perimeter with "
                "industrial-grade rectifiers, and says it is studying both "
                "conventional transformer-plus-rectifier designs and "
                "solid-state transformers (SSTs: power electronics that do "
                "the transformer's job at high frequency in a smaller "
                "box). The 98.5% efficiency this twin uses is illustrative, set "
                "at the figure NVIDIA's white paper gives for "
                "medium-voltage rectifiers and SSTs (98.5% or better); the "
                "OCP SST specification v0.3 asks for at least 98%. In "
                "the 2026 hybrid step this block is an 800 V power rack "
                "standing in the row of an ordinary AC building."
            ),
        ),
        PathRegion(
            id="protection", kind="protection", zone="facility",
            label="DC protection",
            x=29, y=23, w=6, h=12,
            description=(
                "Insulation monitoring, precharge and fault interruption "
                "for the 800 V bus. Alternating current passes through "
                "zero a hundred or more times a second, which helps a "
                "breaker put out the arc when it opens. Direct current "
                "never does, so opening an 800 V DC circuit under fault "
                "takes devices built for it. NVIDIA calls fault detection an area that still needs "
                "innovation. Its 2026 white paper recommends insulation "
                "monitoring devices on the facility bus and residual "
                "current monitoring at each rack tap, and expects "
                "moulded-case circuit breakers at first and solid-state "
                "circuit breakers later. NVIDIA has published no bus "
                "bring-up procedure. The sequence in the trace (insulation "
                "healthy, then precharge, then close) follows the outline "
                "in the Open Compute Project's LVDC white paper, version "
                "1.1.0 (September 2026); its durations are this twin's own."
            ),
        ),
        PathRegion(
            id="busway", kind="busway", zone="row", label="800 V DC busway",
            x=37, y=27, w=22, h=4,
            description=(
                "The row's conductor: an enclosed bar, usually overhead, "
                "that racks tap. NVIDIA's claims for this stretch compare "
                "it with a 415 V AC busway, not with 54 V: 85% more power through the same conductor size, and 45% "
                "less copper. NVIDIA's white paper tabulates the change "
                "differently, as 157% more power through a fixed wire "
                "gauge. NVIDIA's August 2026 post describes a row power "
                "center with an overhead 800 V busway for up to 2 MW per "
                "row, expected in 2027; the white paper says as soon as the "
                "third quarter."
            ),
        ),
        PathRegion(
            id="storage", kind="storage", zone="row", label="Energy storage",
            x=42, y=38, w=12, h=10,
            description=(
                "Energy storage attached directly to the DC bus. A "
                "training job swings a rack between roughly 30% and 100% "
                "of full power in well under a second (the range in NVIDIA's white paper), and the grid should "
                "not see that. The white paper layers the answer by "
                "timescale: electrolytic capacitors near the rack for the "
                "first tenth of a second, a mix of technologies out to "
                "about ten seconds, batteries beyond, with the large "
                "battery systems at the utility connection. This map draws "
                "one storage block on the row bus. Because the bus is already DC, storage needs no "
                "inverter to join it, which is why there is no "
                "double-conversion UPS on this path."
            ),
        ),
        PathRegion(
            id="rack-feed", kind="feed", zone="rack", label="Feed",
            x=62, y=27, w=4.5, h=4,
            description=(
                "The rack's connection: NVIDIA describes two-conductor 800 V feeds: a positive and "
                "a return, with a protective earth beside them. Everything to the right of this block is the "
                "compute rack. No alternating current crosses it."
            ),
        ),
        PathRegion(
            id="rack-busbar", kind="busbar", zone="rack", label="800 V busbar",
            x=67.5, y=8, w=_BUSBAR_W, h=44,
            description=(
                "The busbar that carries power up the rack to every "
                "compute blade, at 800 V. At one megawatt it carries 1,250 "
                "A. It is drawn as thin as it is on purpose: at the "
                "illustrative current density this twin uses, each "
                "conductor is about 417 square millimetres, roughly the "
                "cross-section of a thumb, and the pair weighs about 15 "
                "kg over an illustrative two metres."
            ),
        ),
        PathRegion(
            id="ghost-busbar", kind="ghost", zone="rack",
            label="54 V busbar · not here",
            x=70, y=8, w=_GHOST_BUSBAR_W, h=44,
            description=(
                "Not part of this design: the busbar the same megawatt "
                "would need at 54 V, drawn to scale beside the real one. "
                "At 54 V a megawatt is about 18,519 A. At the same current "
                "density that takes 800/54, about 14.8, times the copper "
                "cross-section. NVIDIA's figure is up to 200 kg of copper "
                "busbar for a 1 MW rack at 54 V; this twin's arithmetic, "
                "at an illustrative 3 A per square millimetre over two "
                "metres, gives about 221 kg."
            ),
        ),
        PathRegion(
            id="dcdc", kind="dcdc", zone="rack",
            label="64:1 DC/DC",
            x=80.5, y=8, w=17, h=9,
            description=(
                "The last big step down, placed beside the load. NVIDIA's white paper describes a 64-to-1 converter (an LLC "
                "resonant design, a kind that switches with very low loss "
                "at a fixed ratio) taking 800 V to 12 V in one stage, and "
                "claims it is one point more efficient, in 26% less area, "
                "than stepping down through 50 V on the way. SemiAnalysis "
                "reported in May 2026 that Kyber's on-blade module converts "
                "to about 50 V instead; this map follows NVIDIA's papers. The ratio is the reason the high-current run is "
                "short: the amps only become large here, centimetres from "
                "the chips."
            ),
        ),
        PathRegion(
            id="vrm", kind="vrm", zone="rack", label="Regulator at the chip",
            x=80.5, y=19, w=17, h=6,
            description=(
                "The voltage regulator at the chip, which turns about 12 "
                "V into the sub-1 V supply a GPU core runs on. This stage "
                "is the same in the 54 V design. It is on the map so the "
                "ledger runs all the way to the silicon."
            ),
        ),
        PathRegion(
            id="gpu", kind="load", zone="rack", label="GPUs",
            x=80.5, y=27, w=17, h=12,
            description=(
                "The load: the rack's GPUs. NVIDIA showed Kyber at GTC "
                "2025 as the rack for Rubin Ultra, and its May 2025 post "
                "describes an 800 V sidecar powering 576 Rubin Ultra GPUs "
                "in a single Kyber rack. At GTC 2026 Kyber was shown as NVL144, and press reports "
                "describe 144 Rubin Ultra packages per rack at about 600 "
                "kW. NVIDIA's 2026 white paper speaks of native 800 V racks "
                "approaching 1 MW. This twin does not "
                "model the compute; to the power path it is one megawatt "
                "of load, the round figure NVIDIA's own copper example "
                "uses."
            ),
        ),
        PathRegion(
            id="ghost-shelf", kind="ghost", zone="rack",
            photo=PHOTO_GB200_NVL72_RACK,
            label="Power shelves: not here",
            x=80.5, y=43, w=17, h=9,
            description=(
                "Not part of this design: the shelves of power supplies "
                "that convert AC to 54 V DC inside today's racks. NVIDIA "
                "says its current NVL72 racks use up to eight power "
                "shelves, and that at megawatt scale the shelves for a "
                "Kyber-class rack would take up to 64 U of rack space, "
                "leaving no room for compute. Moving the conversion out of "
                "the rack frees that space and takes the supplies' heat "
                "and fans with it."
            ),
        ),
    ],
    power_path=[
        "grid", "rectifier", "protection", "busway", "rack-feed",
        "rack-busbar", "dcdc", "vrm", "gpu",
    ],
    stats=[
        Stat(label="Distribution voltage", value="800 V DC, facility to rack (NVIDIA)"),
        Stat(label="Grid input", value="13.8 kV AC in NVIDIA's example"),
        Stat(label="Today's rack bus", value="54 V DC from in-rack power shelves (NVIDIA)"),
        Stat(label="1 MW on the busbar", value="1,250 A at 800 V; about 18,519 A at 54 V (arithmetic: I = P/V)"),
        Stat(label="54 V copper", value="Up to 200 kg of busbar per 1 MW rack (NVIDIA's claim)"),
        Stat(label="Busway vs 415 V AC", value="85% more power per conductor, 45% less copper (NVIDIA's claims)"),
        Stat(label="End-to-end efficiency", value="Up to 5% better than 54 V systems (NVIDIA's claim)"),
        Stat(label="Step-down at the load", value="64:1 to 12 V (NVIDIA's white paper)"),
        Stat(label="Stage efficiencies here", value="Illustrative; chosen by this twin, not measured"),
        Stat(label="Status", value="Announced May 2025; Kyber 2027 per NVIDIA, 2028 per July 2026 reports"),
    ],
    photo=None,
    sources=[
        SourceLink(
            label="NVIDIA white paper: 800 VDC Architecture for Next-Generation AI Infrastructure (Huntington and Tu, October 2025)",
            url="https://dam-cdn.nvd.orangelogic.com/AssetLink/qq0vy0u48xfr0c81i2m1781pwea64n8v.pdf",
        ),
        SourceLink(
            label="NVIDIA white paper: 800 VDC Architecture, Industry Alignment and Execution (Huntington and Tu, 2026; linked from NVIDIA's August 11, 2026 post)",
            url="https://dam-cdn.nvd.orangelogic.com/AssetLink/7rj0u54stc41tk6s57dbs2p0qdte5874.pdf",
        ),
        SourceLink(
            label="Open Compute Project white paper: Data Center Facility, Low Voltage Direct Current Power Distribution, version 1.0 (March 30, 2026)",
            url="https://www.opencompute.org/documents/dcf-power-distribution-lvdc-white-paper-version-1-0-final-pdf/",
        ),
        SourceLink(
            label="Open Compute Project white paper: Low Voltage Direct Current Power Distribution, version 1.1.0 (September 2, 2026)",
            url="https://www.opencompute.org/documents/dcf-power-distribution-lvdc-white-paper-version-1-1-0-pdf",
        ),
        SourceLink(
            label="Open Compute Project: Solid State Transformer (SST) Specification, revision 0.3.0, by Google, Microsoft and NVIDIA (effective June 22, 2026)",
            url="https://www.opencompute.org/documents/ocp-sst-design-specification-v0-3-final-pdf",
        ),
        SourceLink(
            label="Open Compute Project: Powering the next era of AI, how Google, Microsoft and NVIDIA are standardizing the transition to LVDC (August 2026)",
            url="https://www.opencompute.org/news/powering-the-next-era-of-ai-how-google-microsoft-and-nvidia-are-standardizing-and-accelerating-the-industry-transition-to-lvdc/",
        ),
        SourceLink(
            label="NVIDIA technical blog: Building the 800 VDC ecosystem for efficient, scalable AI factories (October 13, 2025)",
            url="https://developer.nvidia.com/blog/building-the-800-vdc-ecosystem-for-efficient-scalable-ai-factories",
        ),
        SourceLink(
            label="Tom's Hardware: Nvidia's Kyber rack for Rubin Ultra reportedly delayed to 2028, quoting SemiAnalysis and NVIDIA's reply (July 6, 2026)",
            url="https://www.tomshardware.com/pc-components/gpus/nvidias-kyber-rack-for-rubin-ultra-slips-to-2028",
        ),
        SourceLink(
            label="SemiAnalysis: Inside the 800VDC revolution, part 1 (May 26, 2026; public portion)",
            url="https://newsletter.semianalysis.com/p/inside-the-800vdc-revolution-part",
        ),
        SourceLink(
            label="NVIDIA technical blog: NVIDIA 800 VDC architecture will power the next generation of AI factories (May 20, 2025, updated July 31)",
            url="https://developer.nvidia.com/blog/nvidia-800-v-hvdc-architecture-will-power-the-next-generation-of-ai-factories/",
        ),
        SourceLink(
            label="NVIDIA blog: Why scaling AI compute performance requires a new power architecture (August 11, 2026)",
            url="https://blogs.nvidia.com/blog/800-vdc-power-architecture-ai-factory/",
        ),
        SourceLink(
            label="TrendForce: NVIDIA's 800 V power rack, optional for Vera Rubin, shipments expected 3Q26 (June 25, 2026)",
            url="https://www.trendforce.com/presscenter/news/20260625-13121.html",
        ),
        SourceLink(
            label="Converge Digest: The megawatt shift, NVIDIA's 800 VDC strategy (November 1, 2025)",
            url="https://convergedigest.com/the-megawatt-shift-nvidias-800-vdc-strategy/",
        ),
        SourceLink(
            label="Xenospectrum: NVIDIA's 800 VDC transition, reporting NVIDIA's white paper (August 17, 2026)",
            url="https://xenospectrum.com/en/nvidia-800vdc-ai-factory-transition/",
        ),
        SourceLink(
            label="Spheron: Kyber rack reported delayed to 2028, summarising SemiAnalysis and CNBC (October 2026)",
            url="https://www.spheron.network/blog/nvidia-kyber-rack-delayed-to-2028-what-it-means-for-rubin-ul/",
        ),
    ],
)


# The landing page's prose. It lives here, beside the anatomy overview, so
# the first paragraph a reader meets is leveled by the same mechanism as
# everything else; the frontend renders whatever it is sent.
PATH_INTRO_TITLE = L(
    novice="How a million watts reaches the chips, and why the voltage matters",
    plain="One megawatt from the grid to a GPU at 800 volts",
    standard="One megawatt's path from the grid to a GPU at 800 V DC",
    technical="800 VDC power path: grid to point of load, with a 54 V counterfactual",
    expert="800 VDC power-path trace",
)

PATH_INTRO = L(
    novice=(
        "Follow the electricity for one very large AI rack as each part of "
        "its path is switched on, from the grid on the left to the chips "
        "on the right. This is a design NVIDIA has announced, not one in "
        "everyday use yet. The idea is to send the power at 800 volts "
        "instead of 54. Power is voltage times current, so for the same "
        "power, a higher voltage means far less current, and less current "
        "means much thinner copper. Watch two numbers as you play: the "
        "amps on the rack's copper bar in this design, and the amps the "
        "same power would need at 54 volts. Also watch the count of "
        "AC-to-DC conversions inside the rack. It is zero the whole way "
        "through, because that job has moved out to the building."
    ),
    plain=(
        "The trace energises the path one stage at a time: grid, one "
        "rectifier, a protection check, the row busway, the rack, the "
        "step-down beside the chips, and then a full megawatt of load. "
        "Beside every number is the same megawatt in today's 54 V design. "
        "Watch the busbar current (1,250 A against about 18,519 A), the "
        "copper that current needs, and the count of AC-to-DC conversions "
        "inside the rack, which is zero on every step. The architecture is "
        "announced, not in volume service, and the stage efficiencies are "
        "illustrative."
    ),
    standard=(
        "The trace energises the path a stage at a time: medium-voltage AC "
        "at the perimeter, one rectification to 800 V DC, an insulation "
        "check and precharge (the longest stage, and the honest cost of "
        "high-voltage DC), the row busway with storage on it, the rack's "
        "two-conductor feed, the 64:1 step-down beside the load, and then "
        "one megawatt. Every step also carries the 54 V counterfactual: "
        "the same busbar power through today's path. Three things to "
        "watch. Busbar current is power over voltage, 1,250 A against "
        "about 18,519 A. AC-to-DC conversions inside the rack is counted "
        "from the stage table and is 0 here and 1 in the counterfactual. "
        "And the ledger closes exactly: grid power equals delivered power "
        "plus the sum of every stage's loss. NVIDIA's efficiency and "
        "copper figures are quoted as NVIDIA's claims; the stage "
        "efficiencies in the ledger are illustrative, and the architecture "
        "is announced, not shipping in volume."
    ),
    technical=(
        "Energisation trace: MV AC, rectify to 800 VDC, insulation check "
        "and precharge (max dwell), busway with DC-coupled storage, rack "
        "feed, 64:1 to ~12 V, then 1 MW on the busbar. Each state carries "
        "the 54 V counterfactual at the same busbar power. busbarAmps = "
        "P/V (1,250 vs ~18,519 A); inRackAcDcConversions is counted from "
        "the stage table (0 vs 1); grid == delivered + sum(loss) exactly "
        "in both ledgers. Stage efficiencies illustrative; NVIDIA's "
        "figures labelled as claims. Announced, not in volume."
    ),
    expert=(
        "MV AC, one rectifier, precharge, busway, feed, 64:1, 1 MW. "
        "1,250 A vs ~18.5 kA. In-rack AC/DC 0 vs 1. Ledgers close "
        "exactly. Illustrative efficiencies; announced product."
    ),
)


# --- Flow paths (future_enhancements/11) -----------------------------------
# The megawatt's route, for the moving markers on the power-path page. The
# lines run block to block along ``power_path`` above, edge to edge, the way
# the map already draws its connectors. The rates are never stated here:
# they are the trace's ``grid_watts``, ``busbar_amps`` and
# ``delivered_watts``. The dashed 54 V parts carry no path: nothing flows in
# a design that is not here.
from twinkit.flow import FlowPath  # noqa: E402

_R = {r.id: r for r in ANATOMY.regions}


def _hop(a, b) -> list[tuple[float, float]]:
    """Where a line leaves block ``a`` and enters block ``b``."""
    y_lo, y_hi = max(a.y, b.y), min(a.y + a.h, b.y + b.h)
    if y_lo <= y_hi and a.x + a.w <= b.x:
        y = (y_lo + y_hi) / 2
        return [(a.x + a.w, y), (b.x, y)]
    x_lo, x_hi = max(a.x, b.x), min(a.x + a.w, b.x + b.w)
    if x_lo <= x_hi:
        x = (x_lo + x_hi) / 2
        return [(x, a.y + a.h), (x, b.y)] if a.y < b.y else [(x, a.y), (x, b.y + b.h)]
    return [(a.x + a.w / 2, a.y + a.h / 2), (b.x + b.w / 2, b.y + b.h / 2)]


def _route(ids: list[str]) -> list[tuple[float, float]]:
    """Centre of the first block, each hop, centre of the last block."""
    blocks = [_R[i] for i in ids]
    first, last = blocks[0], blocks[-1]
    points = [(first.x + first.w / 2, first.y + first.h / 2)]
    for a, b in zip(blocks, blocks[1:]):
        points += _hop(a, b)
    points.append((last.x + last.w / 2, last.y + last.h / 2))
    # Blocks that touch give the same point twice; a path has no such step.
    return [p for i, p in enumerate(points) if i == 0 or p != points[i - 1]]


def _down_the_edge(ids: list[str], inset: float = 0.8) -> list[tuple[float, float]]:
    """From the first block's centre out to just inside the blocks' shared
    right edge, then straight down to the last block's centre line. The
    regulator's label fills its block's width on its centre line, so a
    route through the centres would run the markers over it; the edge is
    clear of every label in the column."""
    blocks = [_R[i] for i in ids]
    first, last = blocks[0], blocks[-1]
    edge = min(b.x + b.w for b in blocks) - inset
    y0, y1 = first.y + first.h / 2, last.y + last.h / 2
    return [(first.x + first.w / 2, y0), (edge, y0), (edge, y1)]


_PATH = ANATOMY.power_path
_FEED, _DCDC = _PATH.index("rack-feed"), _PATH.index("dcdc")

ANATOMY = ANATOMY.model_copy(update={"flow_paths": [
    FlowPath(
        id="grid-to-rack", kind="power", label="Grid to the rack feed",
        rate_field="grid_watts", unit="W", points=_route(_PATH[: _FEED + 1]),
    ),
    FlowPath(
        id="rack-busbar", kind="power", label="Rack busbar at 800 V",
        rate_field="busbar_amps", unit="A", points=_route(_PATH[_FEED : _DCDC + 1]),
    ),
    FlowPath(
        id="to-the-gpus", kind="power", label="Delivered to the GPUs",
        rate_field="delivered_watts", unit="W", points=_down_the_edge(_PATH[_DCDC:]),
    ),
]})
