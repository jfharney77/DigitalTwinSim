"""The Pro Max Tower T2 as a menu, ordered by what constrains what.

The power supply comes first because it bounds every later choice: the
processor and the graphics card have to fit under its rating together.
Supply, processor and card options carry the same ids and the same watt
figures the engine's ``fit()`` uses (``tests/test_catalog.py`` checks the
catalog and the engine agree), so the catalog's claims about what fits are
the engine's arithmetic, not separate prose. Categories map to anatomy
regions via ``region_ids``.
"""

from __future__ import annotations

from twinkit.glossary import term

from .engine import CPUS, GPUS, PSUS, REST_ALLOWANCE_W, fit
from .leveling import L
from .models import CatalogCategory, CatalogOption


def _sum(psu_id: str, cpu_id: str, gpu_id: str) -> str:
    """One build's peak sum as a sentence, computed by the engine."""
    row = fit(psu_id, cpu_id, gpu_id)
    verdict = (
        f"{row.headroom_watts} W inside the {row.psu_rating_watts:,} W rating"
        if row.fits
        else f"{row.over_budget_watts} W over the {row.psu_rating_watts:,} W rating"
    )
    return (
        f"{row.cpu_name} ({row.cpu_peak_watts} W) + {row.gpu_name} "
        f"({row.gpu_peak_watts} W) + {row.rest_watts} W for the rest = "
        f"{row.peak_dc_watts:,} W, {verdict}."
    )


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="power-supply",
        name="Power supply",
        blurb=L(
            novice=(
                "Start here. The power supply is the box that feeds every "
                "other part, and each option can deliver only so many "
                "watts. It is picked when the machine is ordered, and it "
                "quietly decides which processors and graphics cards the "
                "machine can run, now and later."
            ),
            standard=(
                "The first choice, because it bounds the rest. The rating is "
                "the continuous DC power available to the processor, the "
                "graphics card and everything else together, and it is fixed "
                "at purchase."
            ),
            expert="Rating bounds cpu + gpu + rest. Fixed at order.",
        ),
        limits=(
            "Dell's spec sheet and owner's manual list 360 W, 500 W and "
            "1,500 W, all 80 PLUS Platinum; the US configurator also lists "
            "750 W. Dell publishes no card-versus-supply table, so the sums "
            f"below are this twin's arithmetic, with {REST_ALLOWANCE_W} W "
            "allowed for everything but the processor and card."
        ),
        region_ids=["psu", "ac-inlet", "rail-12v"],
        options=[
            CatalogOption(
                id="psu-360",
                name=PSUS["psu-360"].name,
                summary="Enough for a 65 W-class processor and a card the slot can nearly feed by itself.",
                details=(
                    "The entry supply. Worked sums: "
                    + _sum("psu-360", "ultra5-245", "rtx-a1000") + " "
                    + _sum("psu-360", "ultra9-285", "rtx-pro-2000") + " "
                    + _sum("psu-360", "ultra9-285", "rtx-pro-4000") + " "
                    "And the big card is out of reach by a wide margin: "
                    + _sum("psu-360", "ultra9-285k", "rtx-pro-6000") + " "
                    "Dell's manual lists one 8-pin graphics connector on "
                    "this supply. A machine ordered with it is a capable "
                    "CPU workstation with modest graphics, and stays one "
                    "unless the supply is replaced."
                ),
            ),
            CatalogOption(
                id="psu-500",
                name=PSUS["psu-500"].name,
                summary="Room for a mid-range card beside a 65 W-class processor.",
                details=(
                    "Worked sums: "
                    + _sum("psu-500", "ultra9-285", "rtx-pro-4500") + " "
                    "The margin is thin, and it disappears with a K-series "
                    "processor held at 250 W: "
                    + _sum("psu-500", "ultra9-285k", "rtx-pro-4500") + " "
                    "Dell may permit builds this conservative sum rejects, "
                    "for instance by capping the processor in firmware on a "
                    "small supply; whether it does is not published. Dell's "
                    "manual lists one 8-pin graphics connector here too."
                ),
            ),
            CatalogOption(
                id="psu-750",
                name=PSUS["psu-750"].name,
                summary="Listed on Dell's US configurator; carries a 300 W card with the top processor.",
                details=(
                    "This option appears on Dell's US configurator and not "
                    "in the spec sheet or the owner's manual's power table, "
                    "so its connector and rail details are not published "
                    "where the twin could cite them. Worked sums: "
                    + _sum("psu-750", "ultra9-285k", "rtx-pro-5000") + " "
                    + _sum("psu-750", "ultra9-285k", "rtx-pro-6000")
                ),
            ),
            CatalogOption(
                id="psu-1500",
                name=PSUS["psu-1500"].name,
                summary="The only option whose rating exceeds the top processor plus the 600 W card.",
                details=(
                    "The supply in the trace. "
                    + _sum("psu-1500", "ultra9-285k", "rtx-pro-6000") + " "
                    "Dell's manual lists two 6-pin and two 8-pin graphics "
                    "connectors and a maximum input current of 13.5 A. The "
                    "cost of the headroom is light-load efficiency: at idle "
                    "this supply runs at about 6% of its rating, below the "
                    "20% point where 80 PLUS Platinum starts certifying "
                    "anything."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=(
            "One Intel Core Ultra 200S desktop processor. For the budget, "
            "the number that matters is the maximum turbo power, not the "
            "base power on the label."
        ),
        limits=(
            "Dell lists Core Ultra 5 225 through Core Ultra 9 285K. K parts "
            "are 125 W base; the others 65 W. Dell states 250 W with "
            "unlimited turbo duration for 125 W processors."
        ),
        region_ids=["cpu", "cpu-cooler"],
        options=[
            CatalogOption(
                id="ultra5-245",
                name=CPUS["ultra5-245"].name,
                summary="14 cores (6 performance, 8 efficient); 65 W base, 121 W maximum turbo.",
                details=(
                    "The light end of the range (Intel's figures). At "
                    "121 W of turbo power it leaves the most room for a "
                    "graphics card under a small supply."
                ),
            ),
            CatalogOption(
                id="ultra9-285",
                name=CPUS["ultra9-285"].name,
                summary="24 cores (8 performance, 16 efficient); 65 W base, 182 W maximum turbo.",
                details=L(
                    standard=(
                        "The same core count as the 285K with a lower power "
                        "limit (Intel's figures): 68 W less at full turbo, which "
                        "on a 360 W or 500 W supply is the difference between a "
                        "card fitting and not."
                    ),
                    novice=(
                        "This processor has the same number of cores, the separate "
                        "working units inside a processor, as the 285K: 24 of them. The "
                        "difference is that it is allowed to draw less power. By Intel's "
                        "figures it uses 68 watts less when running flat out. On a 360 W "
                        "or 500 W power supply, those 68 watts decide whether a given "
                        "graphics card fits within the supply's limit or not."
                    ),
                    expert=(
                        "285K core count at a lower limit (Intel): 68 W less at full "
                        "turbo, which on a 360 W or 500 W supply decides whether a card "
                        "fits."
                    ),
                ),
            ),
            CatalogOption(
                id="ultra9-285k",
                name=CPUS["ultra9-285k"].name,
                summary="24 cores; 125 W base, 250 W maximum turbo, held indefinitely on this tower per Dell.",
                details=L(
                    standard=(
                        "The processor in the trace. Intel rates it at 125 W "
                        "Processor Base Power and 250 W Maximum Turbo Power. "
                        "Many systems drop a processor back to base power after "
                        "a turbo window; Dell's spec sheet says this tower runs "
                        "a 125 W processor at 250 W with unlimited turbo "
                        "duration, so the budget counts 250 W as continuous. "
                        "Dell also claims the world's fastest single-threaded "
                        "performance for the tower; that is Dell's claim, shown "
                        "without substantiation on the product page."
                    ),
                    novice=(
                        "This is the processor used in the trace. Intel gives it two "
                        "power figures. Processor Base Power, 125 watts, is what it draws "
                        "in steady work. Maximum Turbo Power, 250 watts, is what it may "
                        "draw when it speeds itself up for a heavy job; that speed-up is "
                        "called turbo. Many computers let a processor run at turbo power "
                        "only for a short time and then drop it back to base power. "
                        "Dell's spec sheet says this tower lets a 125 W processor run at "
                        "250 W for as long as it likes. So the power budget has to count "
                        "250 W as a constant load and not a brief peak. Dell also claims "
                        "the tower has the world's fastest performance on tasks that use "
                        "a single core. That is Dell's claim, and its product page shows "
                        "no evidence for it."
                    ),
                    expert=(
                        "The trace's processor: 125 W PBP, 250 W MTP (Intel). Dell's spec "
                        "sheet gives this tower unlimited turbo duration at 250 W, so the "
                        "budget treats 250 W as continuous. The world's-fastest "
                        "single-thread claim is Dell's, unsubstantiated on the product "
                        "page."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="graphics",
        name="Graphics card",
        blurb=(
            "The largest and most variable term in the budget: Dell's "
            "options span 50 W to 600 W, a factor of twelve."
        ),
        limits=(
            "One PCIe Gen5 x16 slot. Maximum power figures are NVIDIA's. "
            "Dell also lists integrated graphics, AMD Radeon Pro cards and "
            "some dual-card builds, which this twin does not model."
        ),
        region_ids=["gpu", "pcie-slot", "gpu-cables"],
        options=[
            CatalogOption(
                id="rtx-a1000",
                name=GPUS["rtx-a1000"].name,
                summary="50 W: fed entirely by the slot.",
                details=(
                    "A slot can deliver 75 W, so this card needs no cable "
                    "from the supply and fits under any of them."
                ),
            ),
            CatalogOption(
                id="rtx-pro-2000",
                name=GPUS["rtx-pro-2000"].name,
                summary="70 W: still within what the slot delivers.",
                details=(
                    "The largest card that needs no auxiliary power by the "
                    "slot's 75 W rating. "
                    + _sum("psu-360", "ultra9-285", "rtx-pro-2000")
                ),
            ),
            CatalogOption(
                id="rtx-pro-4000",
                name=GPUS["rtx-pro-4000"].name,
                summary="145 W: past the slot, so it needs a cable and a bigger budget.",
                details=(
                    "NVIDIA lists 145 W (some third-party tables say 140 W). "
                    + _sum("psu-360", "ultra9-285", "rtx-pro-4000")
                ),
            ),
            CatalogOption(
                id="rtx-pro-4500",
                name=GPUS["rtx-pro-4500"].name,
                summary="200 W.",
                details=_sum("psu-500", "ultra9-285", "rtx-pro-4500"),
            ),
            CatalogOption(
                id="rtx-pro-5000",
                name=GPUS["rtx-pro-5000"].name,
                summary="300 W, in 48 GB and 72 GB versions.",
                details=_sum("psu-750", "ultra9-285k", "rtx-pro-5000"),
            ),
            CatalogOption(
                id="rtx-pro-6000",
                name=GPUS["rtx-pro-6000"].name,
                summary="600 W: more than the 360 W and 500 W supplies deliver in total.",
                details=(
                    "The card in the trace, with 96 GB of memory. Its 600 W "
                    "arrives through the slot and a 16-pin 12V-2x6 input. "
                    + _sum("psu-1500", "ultra9-285k", "rtx-pro-6000") + " "
                    "NVIDIA also makes a 300 W Max-Q version of this card; "
                    "Dell's page for this tower lists the 600 W Workstation "
                    "Edition. Reseller listings of GeForce RTX 5090 builds "
                    "could not be confirmed on Dell's own page and are left "
                    "out."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb="DDR5 in four slots. A small term in the power budget.",
        limits="Up to 128 GB; speed falls as slots fill (5600 MT/s with one or two modules, 4400 MT/s with four 32 GB).",
        region_ids=["ddr5"],
        options=[
            CatalogOption(
                id="ddr5-64",
                name="64 GB DDR5 (2 × 32 GB)",
                summary="Two modules, so the full 5600 MT/s.",
                details=(
                    "Two modules keep the memory at its fastest listed "
                    "speed. ECC (error-correcting) and non-ECC modules are "
                    "both offered."
                ),
            ),
            CatalogOption(
                id="ddr5-128",
                name="128 GB DDR5 (4 × 32 GB)",
                summary="The maximum, at 4400 MT/s.",
                details=L(
                    standard=(
                        "All four slots filled. Dell lists 4400 MT/s for this "
                        "population: capacity is bought with speed. For "
                        "comparison, the Pro Max with GB300 twin's machine has "
                        "748 GB of memory shared by CPU and GPU; this tower's "
                        "graphics card has its own memory, separate from these "
                        "modules."
                    ),
                    novice=(
                        "This is the most memory the tower takes: all four memory slots "
                        "filled with 32 GB modules. Dell lists a lower speed for this "
                        "arrangement, 4400 MT/s, against 5600 with one or two modules. So "
                        "you get more memory by giving up some memory speed. For "
                        "comparison, the machine in this repo's Pro Max with GB300 twin "
                        "has 748 GB of memory that its processor and its graphics chip "
                        "share. In this tower the graphics card has its own memory, which "
                        "is separate from these modules."
                    ),
                    expert=(
                        "All four slots, 4400 MT/s per Dell: capacity bought with speed. "
                        "Contrast the GB300 twin's 748 GB unified pool; here the graphics "
                        "card's memory is separate from these DIMMs."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Storage",
        blurb="M.2 NVMe drives for speed, SATA bays for bulk. A few watts each.",
        limits="Three M.2 slots (one PCIe Gen5, two Gen4), up to 4 TB each; 3.5-inch SATA bays.",
        region_ids=["nvme"],
        options=[
            CatalogOption(
                id="nvme-gen5",
                name="M.2 NVMe SSD, PCIe Gen5",
                summary="The fastest slot, for the system and working data.",
                details=(
                    "One of the three M.2 slots is PCIe Gen5. The job in "
                    "the trace begins by reading its scene from here."
                ),
            ),
            CatalogOption(
                id="sata-hdd",
                name="3.5-inch SATA hard drives",
                summary="Bulk capacity; Dell's spec sheet quotes up to 24 TB of hard-drive storage.",
                details=(
                    "Spinning drives for archives and project libraries. "
                    "Dell's spec sheet and product page describe the bay "
                    "count differently (three 3.5-inch bays plus an optical "
                    "bay, or four), so check the configurator."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="chassis",
        name="Chassis and expansion",
        blurb="A 32-litre tower with four PCIe slots, on Intel's W880 workstation chipset.",
        limits="387.0 × 187.7 × 438.0 mm; 8.17 kg minimum, 23 kg maximum.",
        region_ids=["board"],
        options=[
            CatalogOption(
                id="tower-fct2250",
                name="Pro Max Tower T2 (FCT2250)",
                summary="One Gen5 x16 slot for graphics, one Gen4 x4 and two Gen3 x4 slots.",
                details=L(
                    standard=(
                        "The line was Dell Precision until the January 2025 "
                        "rebrand to Dell Pro Max. In March 2026 Dell announced "
                        "Dell Pro Precision for new workstations; the Dell Pro "
                        "Precision 9 T2 is a different, Intel Xeon 6 machine, "
                        "and this Core Ultra tower is still sold as the Pro Max "
                        "Tower T2. PhysicsClient's brand map covers the "
                        "renames."
                    ),
                    novice=(
                        "The name of this product line has changed more than once. It was "
                        "called Dell Precision until January 2025, when Dell renamed it "
                        "Dell Pro Max. In March 2026 Dell announced the name Dell Pro "
                        "Precision for new workstations. The Dell Pro Precision 9 T2 is a "
                        "different machine, built on Intel's Xeon 6 processors. This "
                        "tower, with a Core Ultra processor, is still sold as the Pro Max "
                        "Tower T2. The brand map in this repo's PhysicsClient app lays "
                        "out the renames."
                    ),
                    expert=(
                        "Dell Precision until the January 2025 rebrand to Dell Pro Max; "
                        "Dell Pro Precision announced March 2026. The Pro Precision 9 T2 "
                        "is a different Xeon 6 machine; this Core Ultra tower remains the "
                        "Pro Max Tower T2. See PhysicsClient's brand map."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="software",
        name="Operating system",
        blurb="Windows 11 or Linux; independent software vendor certifications are the reason to buy a workstation.",
        limits="Certification lists are Dell's and each software vendor's to publish.",
        region_ids=["board"],
        options=[
            CatalogOption(
                id="windows-11",
                name="Windows 11 Pro",
                summary="The common choice for design and engineering applications.",
                details=L(
                    standard=(
                        "ISV (independent software vendor) certification means "
                        + term("ISV certification", "a named application has been tested on this hardware with specific drivers")
                        + "."
                    ),
                    novice=(
                        "Makers of professional design and engineering software test "
                        "their programs on particular computers. ISV stands for "
                        "independent software vendor, meaning the company that makes the "
                        "program. ISV certification means a named program has been tested "
                        "on this hardware with specific versions of the driver software "
                        "that runs the graphics card."
                    ),
                    expert=(
                        "ISV certification: a named application tested on this hardware "
                        "with specific drivers."
                    ),
                ),
            ),
            CatalogOption(
                id="ubuntu",
                name="Ubuntu Linux",
                summary="The common choice for AI development and rendering farms.",
                details=(
                    "The GPU twin in this repo models what a CUDA workload "
                    "does on a card once it has the power to run."
                ),
            ),
        ],
    ),
]
