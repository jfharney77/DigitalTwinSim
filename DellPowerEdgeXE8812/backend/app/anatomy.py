"""Rack-anatomy data: a PowerEdge XE8812 rack (NVIDIA Vera Rubin NVL4), annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized: favor a correct mental model over exact rack millimetres (project
scope guardrail).

The view is a front elevation of one rack, drawn as a cooling circuit. The
power shelves and rack management run across the top; a supply manifold
runs down the left edge and a return manifold down the right; between them,
four NVL4 boards (of the 36 a 144-GPU rack holds) each sit on their own
cold-plate branch that runs from manifold to manifold; the coolant plant
sits at the bottom. Two geometry lessons, both pinned by tests. First, what
is missing: there is no fan and no air path anywhere in the drawing, and
every heat-producing block sits directly on a cold-plate branch, because
there is nowhere else for its heat to go. Second, what is small: each
board's NVLink strip spans exactly its own four GPUs and nothing else. The
scale-up domain is four GPUs wide, and everything past it leaves through the
SuperNICs at the right of the row.

Board composition (four Rubin GPUs and two Vera CPUs per NVL4 board) is
NVIDIA's platform definition as reported by NVIDIA partners; Dell's release
gives the rack total (up to 144 GPUs). How many boards share a tray is not
published, so the drawing shows boards, not trays.
"""

from __future__ import annotations

from .leveling import L
from .models import RackAnatomy, RackRegion, SourceLink, Stat

#: How many of the rack's 36 NVL4 boards the drawing shows (144 GPUs / 4).
BOARDS = ["b1", "b2", "b3", "b4"]
BOARDS_PER_RACK = 36
GPUS_PER_BOARD = 4

_ROW_Y0 = 9.0
_ROW_PITCH = 16.5

_GPU_DESC = (
    "One NVIDIA Rubin GPU, one of four on this NVL4 board. NVIDIA quotes up "
    "to 288 GB of HBM4 (high-bandwidth memory stacked on the package) per "
    "Rubin GPU. A copper cold plate sits directly on the package and coolant "
    "runs through it; there is no heatsink fin and no fan anywhere near it. "
    "Every watt it dissipates goes into the cold-plate branch below it."
)

_CPU_DESC = (
    "The board's two NVIDIA Vera CPUs, drawn as one block. NVIDIA specifies "
    "Vera at 88 custom Olympus cores, so two per board is the 176 cores Dell "
    "quotes (up from 144 on the prior generation, whose Grace CPUs had 72). "
    "The CPUs reach the GPUs over NVLink-C2C, a coherent chip-to-chip link "
    "NVIDIA quotes at 1.8 TB/s. Dell states the CPUs are direct "
    "liquid-cooled, like the GPUs."
)

_NVLINK_DESC = (
    "The board's NVLink: the whole scale-up domain, and it is four GPUs "
    "wide. Inside it, the four Rubin GPUs share memory at NVLink speed. It "
    "stops at the board's edge on purpose. HPC codes (simulation, "
    "multiphysics, genomics) mostly decompose across many nodes and talk "
    "over MPI, so a four-GPU domain plus a fast fabric fits them better than "
    "a 72-GPU domain would. NVIDIA has not published the board's link "
    "topology; the strip is drawn under the GPUs it joins."
)

_NIC_DESC = (
    "The board's ConnectX-9 SuperNICs (network cards that do RDMA, remote "
    "direct memory access, without involving the host CPU), the only way "
    "off the board. NVIDIA names ConnectX-9 for the Vera Rubin NVL4 "
    "platform and quotes 1.6 Tb/s of network bandwidth per Rubin GPU for "
    "the Rubin platform; the NIC count per NVL4 board is not published. At "
    "NERSC's Doudna these ports join an NVIDIA Quantum-X800 InfiniBand "
    "fabric (the QuantumX800 twin). No fan: the NICs sit on the same "
    "cold-plate branch as the GPUs."
)

_SENSOR_DESC = (
    "Leak and flow sensing for this branch. In a rack with no fans the "
    "branch is the only cooling path its board has, so bring-up does not "
    "power a board until its branch has been checked: no drips at the quick "
    "disconnects, pressure holding, flow at the rate the cold plates need. "
    "Dell has not published the XE8812's sensor layout; the per-branch "
    "check drawn here is this twin's model of commissioning."
)

_BRANCH_DESC = (
    "The cold-plate branch: a coolant path that leaves the supply manifold "
    "on the left, runs under every hot part on the board (the four GPUs, "
    "the two CPUs, the SuperNICs), and returns to the return manifold on "
    "the right. This is the heat path for the whole board. There is no "
    "second one: no fan, no air stream, no heatsink fins. If the branch "
    "stops, the board has no cooling left, which is why flow comes first "
    "and every branch is checked before any board draws a watt."
)


def _row_y(board: str) -> float:
    return _ROW_Y0 + _ROW_PITCH * BOARDS.index(board)


def _board(board: str) -> list[RackRegion]:
    n = BOARDS.index(board) + 1
    y0 = _row_y(board)
    regions = [
        RackRegion(
            id=f"cpu-{board}", kind="cpu", label="2× Vera CPU",
            x=8, y=y0, w=12, h=10, description=_CPU_DESC,
        ),
    ]
    for g in range(1, GPUS_PER_BOARD + 1):
        regions.append(
            RackRegion(
                id=f"gpu{g}-{board}", kind="gpu", label=f"Rubin {g}",
                x=22 + 9.5 * (g - 1), y=y0, w=8.5, h=10,
                description=_GPU_DESC,
            )
        )
    regions += [
        RackRegion(
            id=f"nvlink-{board}", kind="nvlink", label="NVLink",
            x=22, y=y0 + 10.3, w=37, h=1.5, description=_NVLINK_DESC,
        ),
        RackRegion(
            id=f"nic-{board}", kind="network", label="SuperNICs",
            x=61, y=y0, w=14, h=10, description=_NIC_DESC,
        ),
        RackRegion(
            id=f"sensor-{board}", kind="sensor", label="Leak · flow",
            x=77, y=y0, w=15, h=10, description=_SENSOR_DESC,
        ),
        RackRegion(
            id=f"branch-{board}", kind="coldplate",
            label=f"Cold-plate branch · board {n} of {BOARDS_PER_RACK}",
            x=8, y=y0 + 12, w=84, h=3.5, description=_BRANCH_DESC,
        ),
    ]
    return regions


def board_regions(board: str) -> list[str]:
    """Every region id belonging to one board, in drawing order."""
    return [r.id for r in _board(board)]


_BOTTOM = _ROW_Y0 + _ROW_PITCH * len(BOARDS)  # 75.0

ANATOMY = RackAnatomy(
    id="xe8812",
    name="PowerEdge XE8812 · Vera Rubin NVL4 rack",
    vendor="Dell Technologies + NVIDIA",
    form_factor="Fanless, 100% direct liquid-cooled; up to 144 GPUs per rack (PowerRack 9100, ORv3-style)",
    generation="Dell AI Factory with NVIDIA (Vera Rubin NVL4); announced June 22, 2026, availability early 2027",
    year=2026,
    width=100,
    height=86,
    overview=L(
        novice=(
            "This is a rack of computers built for science: weather and "
            "climate models, simulations of molecules and materials, "
            "genetics. What makes it unusual is something it does not have. "
            "Almost every computer you have ever met has a fan somewhere, "
            "blowing air across hot chips. This one has none. Every chip that "
            "gets hot has a metal plate pressed onto it with liquid flowing "
            "through, and the liquid carries all of the heat away, much like "
            "a car engine's radiator hose. The picture shows the rack as that "
            "plumbing: cool liquid comes down the left side, runs under each "
            "board full of chips, and goes back up the right side, warmer. "
            "The second unusual thing is how small each group of chips is. "
            "Each board joins four graphics processors (the chips that do "
            "the heavy arithmetic) with its own very fast private wiring, and "
            "that wiring stops at four. To work together beyond four, the "
            "boards use a network instead, which suits scientific programs "
            "that are written to be split across many computers. Dell "
            "announced it in June 2026 and says it will be available in "
            "early 2027, so this is a model of a machine that is not "
            "shipping yet."
        ),
        plain=(
            "The XE8812 is Dell's fanless rack for high-performance "
            "computing and AI, built on NVIDIA's Vera Rubin NVL4 boards: "
            "four Rubin GPUs and two Vera CPUs per board, up to 144 GPUs "
            "(36 boards) per rack, and more than 300 kW of rack power. There "
            "are no fans. Every chip that makes heat carries a cold plate, a "
            "metal block with coolant running through it, and the coolant "
            "carries all of the heat to the rack's coolant plant and on to "
            "the building's water. The drawing is the rack as that circuit: "
            "supply down the left, one cold-plate branch under each board, "
            "return up the right. Each board's NVLink, NVIDIA's fast "
            "GPU-to-GPU link, joins only its own four GPUs; anything wider "
            "goes over the network, which is how most scientific codes "
            "already work. Announced June 2026, available early 2027 "
            "according to Dell: not shipping yet."
        ),
        standard=(
            "The PowerEdge XE8812 is Dell's fanless, 100% direct "
            "liquid-cooled platform for HPC (high-performance computing) and "
            "AI, built on NVIDIA Vera Rubin NVL4: four Rubin GPUs and two "
            "Vera CPUs per board, up to 144 GPUs per rack in Dell's "
            "PowerRack 9100, with more than 300 kW of rack power supported "
            "(Dell's figures). Dell announced it on June 22, 2026 and says "
            "it will be globally available in early 2027; NERSC's Doudna "
            "supercomputer at Lawrence Berkeley National Laboratory is being "
            "built on it. The drawing is the rack as a cooling circuit, "
            "because that is what is distinctive: supply manifold down the "
            "left, a cold-plate branch under each board, return manifold up "
            "the right, and the coolant plant at the bottom. There is no fan "
            "anywhere and no air path, so every watt the electronics "
            "dissipate leaves in liquid: heat into the coolant equals the "
            "electrical load, exactly, the IR7000 twin's balance with its "
            "air term deleted. The second lesson is size. Each board's "
            "NVLink domain is four GPUs wide, and past it the SuperNICs "
            "carry the traffic, a deliberate contrast with the XE9712's "
            "72-GPU domain: HPC codes decompose across nodes, so this "
            "platform spends its budget on density and fabric rather than on "
            "one giant domain."
        ),
        technical=(
            "Fanless, 100% DLC HPC/AI rack: NVIDIA Vera Rubin NVL4 boards (4× "
            "Rubin, up to 288 GB HBM4 each; 2× 88-core Vera, NVLink-C2C "
            "1.8 TB/s), 144 GPUs / 36 boards per PowerRack 9100 (ORv3-style), "
            ">300 kW rack power, ConnectX-9 scale-out (Quantum-X800 "
            "InfiniBand at Doudna). Announced 2026-06-22, GA early 2027 (Dell). "
            "Phase order off, fill, verify, power, boot, gpuinit, fuse, "
            "fabric, load, steady. Asserted: airWatts == 0 and "
            "liquidWatts == itWatts on every step with no tolerance; flow "
            "precedes the first watt; per-branch verification holds the max "
            "dwell; gpusInDomain in {0, 4}, atomic, never above 4. Geometry "
            "pinned: no fan or air region; every heat block sits on a "
            "cold-plate branch spanning manifold to manifold."
        ),
        expert=(
            "Vera Rubin NVL4 rack, 144 GPUs, >300 kW, fanless 100% DLC. "
            "airWatts = 0, liquid = IT exactly. NVL4 domain, ceiling 4; "
            "scale-out on ConnectX-9. Announced, GA early 2027."
        ),
    ),
    regions=[
        RackRegion(
            id="power-shelves", kind="power", label="Power shelves + busbar",
            x=8, y=1, w=56, h=6,
            description=(
                "The rack's power shelves and DC busbar, feeding the compute "
                "trays. Dell states the XE8812 rack supports more than 300 kW, "
                "roughly what 250 homes draw at once and several times an "
                "air-cooled rack's ceiling. The heat ledger in this twin "
                "counts the load the busbar delivers to the trays; how the "
                "power shelves' own conversion losses are cooled is not "
                "published, so they sit outside the ledger and the drawing "
                "says so rather than guessing."
            ),
        ),
        RackRegion(
            id="rack-mgmt", kind="management", label="Rack management",
            x=66, y=1, w=26, h=6,
            description=(
                "Rack management: the controller that talks to every tray's "
                "iDRAC (the integrated Dell Remote Access Controller, a small "
                "always-on computer on each tray; this repo has a whole twin "
                "about it) and to the coolant plant. It wakes on standby "
                "power, watches every flow and leak sensor, and decides when "
                "a board may power on. In a fanless rack the policy is simple "
                "and strict: no verified flow on a branch, no power to its "
                "board. The trays' own iDRACs sit on the trays, on the same "
                "cold plates as everything else there."
            ),
        ),
        RackRegion(
            id="supply-manifold", kind="manifold", label="Supply manifold",
            x=1, y=_ROW_Y0, w=5, h=_BOTTOM - _ROW_Y0,
            description=(
                "The supply manifold: cool coolant from the CDU runs up the "
                "left edge of the rack and feeds every cold-plate branch in "
                "parallel through dry-break quick disconnects (couplings "
                "that seal both sides when a tray is pulled, so no coolant "
                "escapes). Parallel feed means every board gets coolant at "
                "the same supply temperature; no board drinks another's "
                "warm water."
            ),
        ),
        RackRegion(
            id="return-manifold", kind="manifold", label="Return manifold",
            x=94, y=_ROW_Y0, w=5, h=_BOTTOM - _ROW_Y0,
            description=(
                "The return manifold: warm coolant from every branch collects "
                "here and runs back to the CDU. Everything the rack's "
                "electronics dissipate is in this pipe. Measure the flow and "
                "the temperature rise here and you have measured the rack's "
                "entire heat output, because nothing left by any other route."
            ),
        ),
        *[r for b in BOARDS for r in _board(b)],
        RackRegion(
            id="cdu", kind="cdu", label="Coolant distribution (CDU)",
            x=8, y=_BOTTOM + 1.5, w=50, h=8,
            description=(
                "The coolant distribution unit: pumps that push the rack's "
                "coolant around the loop and a liquid-to-liquid heat "
                "exchanger that hands the heat to facility water without the "
                "two ever mixing. Dell has not published whether the XE8812 "
                "rack uses an in-rack or an in-row CDU; it is drawn here as "
                "the rack's plant. Pumps start before anything else in the "
                "rack, because flow is the precondition for every watt "
                "(the IR7000 and PhysicsCDU twins are this machine's story)."
            ),
        ),
        RackRegion(
            id="facility-water", kind="facility", label="Facility water",
            x=60, y=_BOTTOM + 1.5, w=32, h=8,
            description=(
                "The building's water loop, where the heat finally leaves. "
                "Direct liquid cooling can run with warm facility water, so "
                "the building can often reject this heat with dry coolers "
                "instead of chillers, and some sites reuse it. Without fans "
                "there is no hot aisle to condition either: the room air "
                "barely knows the rack is running."
            ),
        ),
    ],
    stats=[
        Stat(label="GPUs per rack", value="Up to 144 NVIDIA Rubin GPUs (Dell)"),
        Stat(label="NVL4 board", value="4× Rubin GPU + 2× Vera CPU per board (NVIDIA platform; per NVIDIA partners)"),
        Stat(label="Boards per rack", value="36 (arithmetic: 144 GPUs ÷ 4); boards per tray not published"),
        Stat(label="CPU cores", value="176 per board, up from 144 on the prior generation (Dell); 2× 88-core Vera"),
        Stat(label="GPU memory", value="Up to 288 GB HBM4 per Rubin GPU (NVIDIA)"),
        Stat(label="Rack power", value="More than 300 kW supported (Dell)"),
        Stat(label="Cooling", value="Fanless, 100% direct liquid-cooled CPUs and GPUs (Dell)"),
        Stat(label="Rack", value="Dell PowerRack 9100, ORv3-style (Dell)"),
        Stat(label="Scale-out", value="ConnectX-9 SuperNICs; Quantum-X800 InfiniBand at Doudna"),
        Stat(label="Status", value="Announced June 22, 2026; globally available early 2027 (Dell)"),
    ],
    photo=None,
    sources=[
        SourceLink(
            label="Dell press release — The Dell AI Factory with NVIDIA Advances Supercomputing-Class Infrastructure (June 22, 2026)",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2026~06~the-dell-ai-factory-with-nvidia-advances-supercomputing-class-infrastructure-powering-the-next-generation-of-hpc-and-ai.htm",
        ),
        SourceLink(
            label="StorageReview — Dell PowerEdge XE8812 brings NVIDIA Vera Rubin NVL4 to HPC, up to 144 GPUs per rack",
            url="https://www.storagereview.com/news/dell-poweredge-xe8812-brings-nvidia-vera-rubin-nvl4-to-hpc-up-to-144-gpus-per-rack",
        ),
        SourceLink(
            label="Network World — Dell PowerEdge XE8812 coverage",
            url="https://www.networkworld.com/article/4188045",
        ),
        SourceLink(
            label="NVIDIA newsroom — NVIDIA Vera Rubin delivers world-class supercomputers for science (June 22, 2026)",
            url="https://nvidianews.nvidia.com/news/nvidia-vera-rubin-delivers-world-class-supercomputers-for-science",
        ),
        SourceLink(
            label="NVIDIA technical blog — Inside the NVIDIA Vera Rubin platform (Vera 88 cores, Rubin 288 GB HBM4, NVLink-C2C, ConnectX-9)",
            url="https://developer.nvidia.com/blog/inside-the-nvidia-rubin-platform-six-new-chips-one-ai-supercomputer/",
        ),
        SourceLink(
            label="Supermicro — Vera Rubin NVL4 scalable unit (288 nodes, 1,152 Rubin GPUs, 576 Vera CPUs: 4 GPUs + 2 CPUs per node)",
            url="https://ir.supermicro.com/news/news-details/2026/Supermicro-Delivers-NVIDIA-Vera-Rubin-NVL4-End-to-End-DCBBS-Blueprint-with-Native-FP64-Performance-for-Converged-HPC-and-AI-Infrastructure/default.aspx",
        ),
    ],
)


# The Power-on page's landing prose. It lives here, beside the anatomy
# overview, so the first paragraph a reader meets is leveled by the same
# mechanism as everything else; the frontend renders whatever it is sent.
POWERON_INTRO_TITLE = L(
    novice="What happens when a rack with no fans is switched on",
    plain="Bringing up a fanless, liquid-cooled rack",
    standard="What happens when a fanless NVL4 rack comes up",
    technical="XE8812 bring-up: liquid first, then silicon, then the fabric",
    expert="XE8812 bring-up trace",
)

POWERON_INTRO = L(
    novice=(
        "A rack with no fans has to start in an unusual order. In an "
        "ordinary computer you switch on and the fans spin up alongside the "
        "chips. Here the only way to carry heat away is liquid, so the "
        "liquid comes first: the pipes fill, the pumps start, and every "
        "branch is checked for leaks and flow before a single chip is "
        "allowed to draw power. Only then do the processors start, the "
        "graphics processors wake, and each board's four of them join into "
        "one small group. Then the network connects the boards to each "
        "other, a job starts, and the rack reaches full power. Watch the "
        "two heat counters as you play: the heat carried by liquid always "
        "equals the power going in, and the heat carried by air is zero on "
        "every single step, because nothing in here can move air."
    ),
    plain=(
        "In a rack with no fans, cooling is not something that spins up "
        "alongside the chips; it is a precondition. So the loop fills and "
        "the pumps start first, every cold-plate branch is checked for leaks "
        "and flow, and only then does power reach the boards: CPUs boot, "
        "GPUs wake, each board's NVLink joins its four GPUs into one small "
        "domain, the network cards join the fabric, and a job ramps the rack "
        "toward full load. Watch the heat counters: liquid heat equals the "
        "electrical load on every step, and air heat is zero on every step."
    ),
    standard=(
        "In a fanless rack, cooling is a precondition, not a phase. The loop "
        "fills and the pumps start before anything is powered; every "
        "cold-plate branch is checked for leaks and flow, the longest stage "
        "in the trace; and only then does the busbar feed the boards. The "
        "Vera CPUs boot, the Rubin GPUs wake, each board's NVLink fuses its "
        "four GPUs into one NVL4 domain (and stops there), the SuperNICs "
        "join the scale-out fabric, and a job ramps the rack toward full "
        "load. Two counters carry the idea on every step: the heat into "
        "liquid equals the electrical load exactly, and the heat into air is "
        "zero. Wattages, flows and timings are illustrative."
    ),
    technical=(
        "Fanless bring-up: fill, per-branch leak/flow verify (max dwell), "
        "busbar, Vera boot, Rubin init with HBM4 training, NVL4 fuse "
        "(gpusInDomain 0 to 4 atomically, 36 domains per rack), ConnectX-9 "
        "fabric, load to ~300 kW (illustrative). liquidWatts == itWatts "
        "and airWatts == 0 on every step; flow precedes the first watt."
    ),
    expert=(
        "Liquid, verify, power, boot, gpuinit, NVL4 fuse, fabric, load. "
        "liquid = IT exactly, air = 0, every step."
    ),
)


# --- Flow paths (future_enhancements/11) -----------------------------------
# Where the coolant travels on this drawing, for the moving markers on the
# power-on page: out of the CDU, up the supply manifold, across each board's
# cold-plate branch, down the return manifold and back. The geometry follows
# the regions above (the drawing is stylized, and so are these lines); the
# rate is never stated here: it is the trace's ``flow_lpm``. Every line
# shares one label because it is one loop: the legend gives the rack's flow
# once and no line claims a share of it. Lines run beside the region labels,
# never across them: along the manifolds' inner edges and in the gap under
# each branch.
from twinkit.flow import FlowPath  # noqa: E402

_R = {r.id: r for r in ANATOMY.regions}
_SUPPLY_X = _R["supply-manifold"].x + _R["supply-manifold"].w - 0.7
_RETURN_X = _R["return-manifold"].x + 0.7
_TOP_Y = _R["supply-manifold"].y + 1
_GAP_Y = (_R["supply-manifold"].y + _R["supply-manifold"].h + _R["cdu"].y) / 2
_CDU_Y = _R["cdu"].y + 0.8
_LOOP = dict(kind="coolant", label="Rack coolant loop", rate_field="flow_lpm", unit="L/min")

ANATOMY = ANATOMY.model_copy(update={"flow_paths": [
    FlowPath(
        id="supply", **_LOOP,
        points=[
            (_R["cdu"].x + 2, _CDU_Y),
            (_R["cdu"].x + 2, _GAP_Y),
            (_SUPPLY_X, _GAP_Y),
            (_SUPPLY_X, _TOP_Y),
        ],
    ),
    *[
        FlowPath(
            id=f"under-{r.id}", **_LOOP,
            points=[
                (_R["supply-manifold"].x + _R["supply-manifold"].w, r.y + r.h + 0.5),
                (_R["return-manifold"].x, r.y + r.h + 0.5),
            ],
        )
        for r in ANATOMY.regions if r.kind == "coldplate"
    ],
    FlowPath(
        id="return", **_LOOP,
        points=[
            (_RETURN_X, _TOP_Y),
            (_RETURN_X, _GAP_Y),
            (_R["cdu"].x + _R["cdu"].w - 2, _GAP_Y),
            (_R["cdu"].x + _R["cdu"].w - 2, _CDU_Y),
        ],
    ),
]})
