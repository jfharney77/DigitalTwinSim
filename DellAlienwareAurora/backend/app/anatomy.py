"""Desktop-anatomy data: the Alienware Aurora (ACT1250), drawn as a power map.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. The drawing is a
stylized side elevation, front of the case at x = 0, arranged by where the
watts go. It is not a photograph of the chassis, and part positions are
schematic.

Only what a page read on 2026-12-19 states is drawn. Dell's page names the
front intake, the side array of hexagonal vents, the top exhaust, the air
cooler, a 12-phase regulator design, the Z890 chipset with three PCIe slots
and the 500 W Platinum supply, so those are regions. It gives no fan count
or sizes, so no fan is drawn. Geometry lessons pinned by tests: the supply
is the only region every power path starts from or ends at, the wall is
outside the case, and no region is a fan.
"""

from __future__ import annotations

from twinkit.flow import FlowPath

from .engine import (
    BUILDS_WITHOUT_A_LISTED_SUPPLY,
    CPU_BASE_W,
    CPU_MAX_TURBO_W,
    GPU_REQUIRED_SYSTEM_W,
    GPU_TGP_W,
    LISTED_BUILDS,
    PSU_RATED_W,
    REST_W,
    VRM_EFFICIENCY,
)
from .leveling import L
from .models import Photo, SourceLink, Stat, TowerAnatomy, TowerRegion

DELL_PAGE = "https://www.dell.com/en-us/shop/desktop-computers/alienware-aurora-gaming-desktop/spd/alienware-aurora-act1250-gaming-desktop"
NVIDIA_RTX_5060 = "https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5060-family/"
NVIDIA_RTX_5070 = "https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5070-family/"
NVIDIA_RTX_5080 = "https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5080/"
WIKIPEDIA_ARROW_LAKE = "https://en.wikipedia.org/wiki/Arrow_Lake_%28microprocessor%29"
INTEL_265F = "https://www.intel.com/content/www/us/en/products/sku/241068/intel-core-ultra-7-processor-265f-30m-cache-up-to-5-30-ghz/specifications.html"
EIGHTY_PLUS = "https://www.clearesult.com/80plus/80plus-psu-ratings-explained"

# Dell's dimensions, in millimetres, and the box they bound. The box is not
# Dell's volume figure: Dell publishes none for this chassis.
HEIGHT_MM, WIDTH_MM, DEPTH_MM = 418.0, 197.0, 458.4
BOUNDING_BOX_L = round(HEIGHT_MM * WIDTH_MM * DEPTH_MM / 1e6, 1)  # 37.7

TOWER_ILLO = Photo(
    url="/aurora-power-budget.svg",
    caption=(
        "A power budget, schematically: one supply rating divided among the "
        "processor's rail, the graphics card, everything else, and what is left."
    ),
    credit="Schematic illustration by this project — not a Dell, Intel or NVIDIA product image",
)

ANATOMY = TowerAnatomy(
    id="alienware-aurora-act1250",
    name="Alienware Aurora Gaming Desktop · 500 W build",
    vendor="Dell Technologies (Alienware)",
    form_factor=f"Mid tower, {HEIGHT_MM:.2f} × {WIDTH_MM:.2f} × {DEPTH_MM:.2f} mm, up to 15.37 kg",
    generation="ACT1250, Intel Core Ultra 200S processors on the Z890 chipset",
    year=2025,
    width=100,
    height=64,
    overview=L(
        novice=(
            "This is the Alienware Aurora, a gaming computer of ordinary "
            "desktop size, smaller and cheaper than Alienware's biggest "
            "tower. Every computer has a power supply, a metal box that "
            "takes electricity from the wall and shares it out among the "
            "parts. Each supply has a number on it, in watts, saying how "
            "much it can share out at once. This one says 500. Here is the "
            "puzzle. The company that designs this computer's graphics card "
            "says on its own website that the card needs a computer with a "
            "600 watt supply. Dell sells it with 500. The drawing shows the "
            "computer from the side, laid out by where the electricity "
            "goes, and the story adds up what each part can use. On our "
            "estimates the answer comes to 422 watts when the two hungriest "
            "parts are both working as hard as they can, so 500 is enough "
            "for this version. Dell also sells versions with bigger "
            "graphics cards and does not say which supply those have."
        ),
        plain=(
            "The Alienware Aurora (model ACT1250) is Dell's mid-size gaming "
            "desktop, below the Area-51 tower. The build drawn here has an "
            "Intel Core Ultra 7 265F processor, an NVIDIA GeForce RTX "
            "5060 Ti graphics card, an air cooler and a 500 W power supply. "
            "NVIDIA's page for that card lists a required system power of "
            "600 W. The twin treats the supply's rating as a budget and "
            "adds up the build: the processor at its published 182 W limit "
            "(more at the supply, because the board's regulators lose some), "
            "the card at its published 180 W, and an estimated 40 W for "
            "everything else. That comes to about 422 W, so the 500 W supply "
            "covers this build with about 78 W to spare. The same sum shows "
            "an RTX 5080 build needs about 602 W. Dell's page shows no "
            "supply for its RTX 5070 and 5080 builds."
        ),
        standard=(
            "The Alienware Aurora (ACT1250) is Dell's mid-size gaming "
            "desktop: a Z890 board, Core Ultra 7 265F or Core Ultra 9 285K, "
            "and a GeForce RTX 5060 Ti, 5070 or 5080. The build whose "
            "specifications Dell lists has the 265F, the RTX 5060 Ti 16 GB, "
            "an air cooler and a 500 W 80 PLUS Platinum supply. NVIDIA gives "
            "that card a required system power of 600 W, a figure for a "
            "system it cannot see. The twin's one idea is that a supply "
            "rating is a budget and a known build can close it: 182 W of "
            "processor through regulators assumed 90% efficient is a 202 W "
            "rail, plus 180 W of card, plus an estimated 40 W for the rest, "
            "is 422 W, 84% of the rating, with 78 W of headroom. Processor "
            "and card figures are published; the regulator efficiency and "
            "the 40 W are estimates and are labelled so wherever they "
            "appear. Dell's page shows no supply for four of its six listed "
            "builds, and the same budget puts the RTX 5080 ones over 500 W. "
            "The map is a side elevation, front at the left, drawn by where "
            "the watts go."
        ),
        technical=(
            "Alienware Aurora ACT1250, listed build: Core Ultra 7 265F "
            "(65 W base, 182 W maximum turbo), RTX 5060 Ti 16 GB (180 W "
            "total graphics power; NVIDIA required system power 600 W), air "
            "cooler, 500 W 80 PLUS Platinum. Budget at both limits: rail "
            "182 / 0.90 = 202 W, card 180 W, rest 40 W, DC load 422 W "
            "(84%), headroom 78 W; Platinum minimum 89.9% gives about 469 W "
            "at the wall and 47 W of supply heat. VRM efficiency and rest "
            "are estimates. Four of six listed builds show no supply; RTX "
            "5080 with the 265F budgets at 602 W."
        ),
        expert=(
            "ACT1250, 265F + RTX 5060 Ti on 500 W Platinum against NVIDIA's "
            "600 W. Budget at both limits 422 W (84%), 78 W spare; VRM 0.90 "
            "and 40 W rest are estimates. No supply listed for the 5070 and "
            "5080 builds; 5080 budgets at 602 W."
        ),
    ),
    photo=TOWER_ILLO,
    regions=[
        TowerRegion(
            id="intake-front", kind="vent", label="Front intake",
            x=2, y=8, w=6, h=44,
            description=(
                "The front of the case. Dell calls it the front stadium "
                "intake and says it, the side vents and the top exhaust give "
                "larger pathways for air than the previous design. Dell's "
                "page gives no fan count or size for this chassis, so the "
                "twin draws the opening and no fan."
            ),
        ),
        TowerRegion(
            id="vent-top", kind="vent", label="Top exhaust",
            x=24, y=2, w=50, h=5,
            description=(
                "The top surface, where Dell says heat is exhausted. With "
                "the optional liquid cooler Dell places a 240 mm heat "
                "exchanger in this chassis; the build drawn here has the air "
                "cooler, and the page does not say what sits under the top "
                "panel on that build."
            ),
        ),
        TowerRegion(
            id="vrm", kind="vrm", label="Regulators",
            x=24, y=11, w=12, h=10,
            description=(
                "The voltage regulators on the motherboard. They turn the "
                "supply's 12 V into the roughly 1 V the processor runs on. "
                "Dell says every Aurora has a 12-phase regulator design. No "
                "efficiency is published; the twin assumes "
                f"{VRM_EFFICIENCY:.0%}, so a processor drawing "
                f"{CPU_MAX_TURBO_W} W costs the supply about "
                f"{round(CPU_MAX_TURBO_W / VRM_EFFICIENCY)} W."
            ),
        ),
        TowerRegion(
            id="cpu", kind="cpu", label="Processor",
            x=38, y=11, w=13, h=10,
            description=(
                "An Intel Core Ultra 7 265F: 20 cores, 1.8 to 5.3 GHz by "
                f"Dell's listing. Its processor base power is {CPU_BASE_W} W "
                f"and its maximum turbo power {CPU_MAX_TURBO_W} W. Those two "
                "are Intel's figures as tabled on Wikipedia; Intel's own "
                "page refused the request on the day this was written."
            ),
        ),
        TowerRegion(
            id="cooler", kind="cooling", label="Air cooler",
            x=53, y=11, w=13, h=10,
            description=(
                "Dell lists this build's heatsink as an air cooler. The same "
                "page describes a 240 mm liquid cooler as an option, and "
                "its summary of customer reviews speaks of liquid-cooled "
                "operation. The twin draws the air cooler because that is "
                "what the listed build has. No cooler rating is published."
            ),
        ),
        TowerRegion(
            id="memory", kind="memory", label="Memory",
            x=68, y=11, w=10, h=10,
            description=(
                "Two DDR5 modules: 32 GB as two 16 GB modules at up to "
                "5200 MT/s on the build whose specifications Dell lists. "
                "The twin allows 8 W for the pair (estimate)."
            ),
        ),
        TowerRegion(
            id="board", kind="board", label="Z890 board and slots",
            x=24, y=23, w=54, h=6,
            description=(
                "The motherboard. Dell says it carries Intel's Z890 chipset "
                "and three PCIe slots. The twin allows 10 W for the board "
                "and chipset and 8 W for USB devices and lighting (both "
                "estimates)."
            ),
        ),
        TowerRegion(
            id="vent-side", kind="vent", label="Side vents",
            x=10, y=31, w=12, h=9,
            description=(
                "An array of hexagonal vents in the side panel. Dell says "
                "it lets air in passively to support the graphics card and "
                "quieter running."
            ),
        ),
        TowerRegion(
            id="gpu", kind="gpu", label="Graphics card",
            x=24, y=31, w=44, h=9,
            description=(
                "An NVIDIA GeForce RTX 5060 Ti with 16 GB of GDDR7. NVIDIA "
                f"lists its total graphics power as {GPU_TGP_W} W and a "
                f"required system power of {GPU_REQUIRED_SYSTEM_W} W, with a "
                "footnote that the minimum is based on a PC with a Ryzen 9 "
                "9950X and that requirements differ with configuration. It "
                "takes one 8-pin cable or a 300 W PCIe Gen 5 cable."
            ),
        ),
        TowerRegion(
            id="storage", kind="storage", label="SSD",
            x=70, y=31, w=8, h=9,
            description=(
                "A 1 TB M.2 solid-state drive (PCIe Gen 4, QLC flash) on the "
                "listed build. The twin allows 6 W for it (estimate)."
            ),
        ),
        TowerRegion(
            id="psu", kind="supply", label="500 W Platinum supply",
            x=24, y=45, w=34, h=13,
            description=(
                f"The power supply: {PSU_RATED_W} W, 80 PLUS Platinum, which "
                "Dell lists together with the clear side door. Platinum "
                "certifies at least 90% efficiency at 20% load, 92% at 50% "
                "and 89% at full load on a 115 V input. Its form factor, "
                "its connectors and its protection settings are not on the "
                "page and are not modelled. Dell's page shows no supply for "
                "the RTX 5070 and RTX 5080 builds."
            ),
        ),
        TowerRegion(
            id="wall", kind="wall", label="Cord and outlet",
            x=84, y=45, w=12, h=13,
            description=(
                "The power cord and the wall outlet. Dell lists a 2 m C13 "
                "cord rated 125 V, 13 A for the United States. At both "
                "limits the supply draws about 469 W from the wall on the "
                "twin's estimates, about 4 A at 115 V."
            ),
        ),
    ],
    stats=[
        Stat(label="Model", value="Alienware Aurora Gaming Desktop (ACT1250)"),
        Stat(label="Chassis", value=f"{HEIGHT_MM:.2f} × {WIDTH_MM:.2f} × {DEPTH_MM:.2f} mm, up to 15.37 kg (Dell)"),
        Stat(label="Bounding box", value=f"{BOUNDING_BOX_L} L, from Dell's three dimensions; not a Dell volume figure"),
        Stat(label="Against the Area-51", value="Up to 53% smaller by volume (Dell's claim)"),
        Stat(label="Processor (drawn)", value=f"Intel Core Ultra 7 265F, 20 cores; {CPU_BASE_W} W base, {CPU_MAX_TURBO_W} W maximum turbo (Intel's figures, read from Wikipedia)"),
        Stat(label="Graphics (drawn)", value=f"NVIDIA GeForce RTX 5060 Ti 16 GB; {GPU_TGP_W} W total graphics power (NVIDIA)"),
        Stat(label="NVIDIA's required system power", value=f"{GPU_REQUIRED_SYSTEM_W} W, based on a Ryzen 9 9950X system"),
        Stat(label="Power supply", value=f"{PSU_RATED_W} W 80 PLUS Platinum (Dell)"),
        Stat(label="Cooling", value="Air cooler on the listed build; 240 mm liquid cooler optional (Dell)"),
        Stat(label="Regulators", value=f"12-phase (Dell); efficiency assumed {VRM_EFFICIENCY:.0%} (estimate)"),
        Stat(label="Everything else", value=f"{REST_W} W (estimate)"),
        Stat(label="Dell's thermal claim", value="20% quieter on average and 7% lower temperatures than the Aurora R15 (Dell's claim)"),
        Stat(label="Builds with no supply listed", value=f"{BUILDS_WITHOUT_A_LISTED_SUPPLY} of {LISTED_BUILDS} on Dell's page, read 2026-12-19"),
        Stat(label="Not published", value="Fan count and sizes, cooler rating, supply form factor and protection settings"),
    ],
    sources=[
        SourceLink(
            label="Dell — Alienware Aurora Gaming Desktop (ACT1250) product page: builds, supply, cooler, dimensions, vents, 12-phase regulators",
            url=DELL_PAGE,
        ),
        SourceLink(
            label="NVIDIA — GeForce RTX 5060 family: 180 W total graphics power, 600 W required system power",
            url=NVIDIA_RTX_5060,
        ),
        SourceLink(
            label="NVIDIA — GeForce RTX 5070 family: RTX 5070 at 250 W, 650 W required system power",
            url=NVIDIA_RTX_5070,
        ),
        SourceLink(
            label="NVIDIA — GeForce RTX 5080: 360 W total graphics power, 850 W required system power",
            url=NVIDIA_RTX_5080,
        ),
        SourceLink(
            label="Wikipedia — Arrow Lake: Core Ultra 7 265F at 65 W and 182 W, Core Ultra 9 285K at 125 W and 250 W",
            url=WIKIPEDIA_ARROW_LAKE,
        ),
        SourceLink(
            label="Intel — Core Ultra 7 265F specifications (returned 403 on 2026-12-19; not read)",
            url=INTEL_265F,
        ),
        SourceLink(
            label="CLEAResult — 80 PLUS ratings: Platinum at 115 V is 90 / 92 / 89% at 20 / 50 / 100% load",
            url=EIGHTY_PLUS,
        ),
    ],
)

_R = {r.id: r for r in ANATOMY.regions}
_POWER = dict(kind="power", unit="W")
_PSU = _R["psu"]

ANATOMY = ANATOMY.model_copy(update={"flow_paths": [
    FlowPath(
        id="power-wall", label="From the wall", rate_field="wall_watts", **_POWER,
        points=[(_R["wall"].x, _PSU.y + 6.5), (_PSU.x + _PSU.w, _PSU.y + 6.5)],
    ),
    FlowPath(
        id="power-gpu", label="To the graphics card", rate_field="gpu_watts", **_POWER,
        points=[(_PSU.x + 17, _PSU.y), (_PSU.x + 17, _R["gpu"].y + _R["gpu"].h)],
    ),
    FlowPath(
        id="power-cpu-rail", label="To the processor's regulators", rate_field="cpu_rail_watts", **_POWER,
        points=[
            (_PSU.x, _PSU.y + 4), (_PSU.x - 1, _PSU.y + 4),
            (_PSU.x - 1, _R["vrm"].y + 5), (_R["vrm"].x, _R["vrm"].y + 5),
        ],
    ),
    FlowPath(
        id="power-cpu", label="To the processor", rate_field="cpu_package_watts", **_POWER,
        points=[(_R["vrm"].x + _R["vrm"].w, _R["vrm"].y + 5), (_R["cpu"].x, _R["cpu"].y + 5)],
    ),
    FlowPath(
        id="power-rest", label="To everything else", rate_field="rest_watts", **_POWER,
        points=[
            (_PSU.x + _PSU.w, _PSU.y + 2), (80, _PSU.y + 2),
            (80, _R["board"].y + 3), (_R["board"].x + _R["board"].w, _R["board"].y + 3),
        ],
    ),
]})

BUDGET_INTRO_TITLE = L(
    novice="A 500 watt allowance, and what a gaming computer spends of it",
    plain="A supply rating is a budget: this build spends 422 W of 500",
    standard="The power budget: a known build closes at 422 W of the supply's 500",
    technical="ACT1250 supply budget: standby, POST, idle, gaming, CPU burst, both limits",
    expert="Aurora 500 W budget trace",
)

BUDGET_INTRO = L(
    novice=(
        "A computer's power supply can hand out only so much electricity at "
        "once. This one can hand out 500 watts. The company that designs "
        "the graphics card in this computer says a computer with that card "
        "needs 600. Step through the story to see what each part really "
        "takes, from switched off to everything working as hard as it can, "
        "and watch how much of the 500 is left. Some of the numbers are "
        "published by the makers and some are our estimates, and the page "
        "says which."
    ),
    plain=(
        "The supply's 500 W rating is a budget. Each step adds up what the "
        "processor, the graphics card and everything else draw from it, and "
        "shows what is left. NVIDIA's page asks for a 600 W supply with "
        "this card; Dell fits 500 W. With the processor and card at their "
        "published limits the build draws about 422 W on the twin's "
        "estimates."
    ),
    standard=(
        "Eight steps from switched off to processor and card at their "
        "published limits together. On each one the supply's output is a "
        "closed budget: processor rail + graphics card + everything else + "
        "headroom = 500 W. NVIDIA asks for 600 W with this card because it "
        "cannot see the rest of the system; Dell can, and fits 500 W. The "
        "processor and card limits are published. The regulator efficiency "
        "(90%) and the 40 W for everything else are estimates, and the "
        "headroom moves with them."
    ),
    technical=(
        "DC budget per step: cpuRail + gpu + rest + headroom = 500 W, whole "
        "watts. cpuRail = round(package / 0.90). Wall = DC / Platinum "
        "minimum at that load. Published: 182 W, 180 W, 500 W, 600 W. "
        "Estimates: VRM efficiency, rest, every sub-limit step."
    ),
    expert=(
        "500 W budget, closed per step. Limits published; VRM 0.90 and 40 W "
        "rest estimated."
    ),
)
