"""Map of a Jetson Orin Nano Super Developer Kit and its power-mode table.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 60 coordinate space that the frontend renders as SVG.
Geometry is stylized — a mental model of what is a setting and what is a
part, not a board photo (project scope guardrail).

The drawing is built around one boundary: software on the left, hardware on
the right, with a gap between them. On the left is what the "Super" update
changed: JetPack (the system image), the power-mode table drawn as three
identical rows (15 W, 25 W, MAXN SUPER), and nvpmodel, the tool that applies
a row. On the right is what it did not change: the carrier board, and on it
the Jetson Orin Nano 8GB module with its six CPU cores, its GPU, and one
8 GB pool of memory that both of them use.

The geometry makes the twin's argument in space. The silicon is drawn once,
not once per mode. The three mode rows are the same size and sit in one
column, because a mode is a row of numbers, and choosing another row moves
nothing on the right. The memory spans the CPU and the GPU and is the only
region that does, because it is one pool; no mode makes it bigger.
"""

from __future__ import annotations

from .leveling import L
from .models import Photo, KitAnatomy, KitRegion, SourceLink, Stat

# Photographs of real parts, attached to the regions they illustrate. Local
# files under frontend/public/photos, fetched and locked by
# scripts/fetch_images.py (images.json, photos.lock.json); url, caption and
# credit are literals copied from the lock.
PHOTO_ORIN_NX_MODULE = Photo(
    url="/photos/orin-nx-module-1600.webp",
    caption=(
        "A Jetson Orin NX module in its edge socket on another maker's "
        "carrier board, at Computex 2025. It is the Orin Nano's sibling, not "
        "the Orin Nano itself: the same module format and the same Orin "
        "family of chips. Processor, graphics and memory are all on this one "
        "small board, which is why a power mode is a software setting."
    ),
    credit="4300streetcar · CC BY 4.0 · Wikimedia Commons",
)

ANATOMY = KitAnatomy(
    id="jetson-orin-nano-super-devkit",
    name="NVIDIA Jetson Orin Nano Super Developer Kit · 8 GB module on the reference carrier",
    vendor="NVIDIA",
    form_factor="Module on a carrier board, 103 x 90.5 x 34.77 mm with heatsink and feet (NVIDIA datasheet)",
    generation="Jetson Orin (Ampere-architecture GPU, Arm Cortex-A78AE CPU), JetPack 6.2",
    year=2024,
    width=100,
    height=60,
    overview=L(
        novice=(
            "The Jetson Orin Nano Super Developer Kit is a small computer "
            "for building things that run artificial-intelligence models "
            "on the spot: robots, cameras, gadgets. It is a circuit board "
            "about the size of a hand with a smaller board, the module, "
            "plugged into it. In December 2024 NVIDIA announced the Super "
            "version, and the odd thing about it is that nothing on the "
            "boards was new. The extra speed came from a software update, "
            "and people who already owned the older kit could install the "
            "same update. This map is drawn to show why that works. On the "
            "left is software: the system called JetPack, a short table of "
            "power modes, and a tool called nvpmodel that applies one row "
            "of the table. On the right is hardware: the processor cores, "
            "the graphics processor, the memory, the heatsink and fan, and "
            "the sockets. A power mode is an allowance of electricity, in "
            "watts, together with speed limits that keep the chip inside "
            "that allowance. The update added rows with a bigger allowance "
            "and higher limits. The chip could always run that fast; the "
            "old table never asked it to. One thing no mode changes is the "
            "memory. There are 8 gigabytes, shared by everything, and that "
            "decides which models fit at all."
        ),
        plain=(
            "The Jetson Orin Nano Super Developer Kit is a hand-sized "
            "computer for running AI models where the data is, not in a "
            "data centre. It is a module (the processor, graphics "
            "processor and memory on one small board) plugged into a "
            "carrier board that has the ports. The Super version, "
            "announced in December 2024, uses the same module and carrier "
            "as before; the speed-up is a software update that existing "
            "owners can install. The map separates the two. Software is on "
            "the left: JetPack, the power-mode table, and nvpmodel, the "
            "tool that applies a mode. Hardware is on the right. A power "
            "mode is a watt budget for the module plus the clock caps that "
            "keep it inside the budget. The update added a 25 W mode and "
            "an uncapped top mode, now called MAXN SUPER, with higher caps "
            "for the graphics processor and the memory. The 8 GB of memory is "
            "shared by the processor and the graphics processor, and no "
            "mode changes its size, so it still decides which models fit."
        ),
        standard=(
            "The Jetson Orin Nano Super Developer Kit is a Jetson Orin "
            "Nano 8GB module on NVIDIA's reference carrier board, and this "
            "map is drawn around the boundary the product is about: "
            "software on the left, hardware on the right. NVIDIA announced "
            "the kit in December 2024 at $249 and said the gain over its "
            "predecessor, up to 1.7 times in generative AI by NVIDIA's "
            "claim, came from software, so the earlier kit gets it from "
            "the same update. The mechanism is the power-mode table. A "
            "power mode is a row that the tool nvpmodel applies: a watt "
            "budget for the module, the number of CPU cores online, and "
            "maximum clock frequencies for the CPU, the GPU and the memory "
            "controller. The budget is the figure NVIDIA qualified the "
            "caps to keep; the caps are what the tool writes. Before the "
            "update the 8 GB module had a 15 W and a 7 W row. The update "
            "reached the kit on the day of the announcement as JetPack 6.1 "
            "(revision 1); JetPack 6.2 (January 2025) took it to production "
            "modules and is the release whose table is used here: 15 W, "
            "25 W, and MAXN SUPER, which has no budget. The 25 W row "
            "raises the GPU cap from 612 to 918 MHz and the memory clock "
            "from 2,133 to 3,199 MHz, and lowers the CPU cap from 1,497.6 "
            "to 1,344 MHz: the budget is spent where a model needs it. On "
            "the right, the silicon is drawn once. Six Arm Cortex-A78AE "
            "cores and an Ampere-architecture GPU share one 8 GB pool of "
            "LPDDR5, which no mode enlarges and which decides which models "
            "fit. The mode rows are NVIDIA's documentation, unchanged in "
            "the guide for Jetson Linux 39.2.2 (November 2026); the watts "
            "per component in this twin are illustrative. The kit's list "
            "price rose to $399 in July 2026 (CNX Software)."
        ),
        technical=(
            "Orin Nano 8GB module (6 x Cortex-A78AE, Ampere GPU with 1,024 "
            "CUDA cores and 32 tensor cores, 8 GB 128-bit LPDDR5 unified) "
            "on the reference carrier (DC jack, 4 x USB 3.2 Type-A, USB-C, "
            "DisplayPort, GbE, M.2 Key-M 2280 x4 and 2230 x2, M.2 Key-E, "
            "2 x CSI, 40-pin header). Super = the nvpmodel table of the "
            "jetson-orin-nano-devkit-super flash configuration (devkit: "
            "JetPack 6.1 rev. 1; documented from JetPack 6.2) "
            "for the same module: 15 W (id 0: 6 cores, CPU 1,497.6 MHz, "
            "GPU 612 MHz, EMC 2,133 MHz), 25 W (id 1, default: CPU 1,344, "
            "GPU 918, EMC 3,199), MAXN_SUPER (id 2, no budget: CPU 1,728, "
            "GPU 1,020, EMC 3,199; -1, uncapped, in NVIDIA's file). "
            "tpc_pg_mask 240 in all three rows. Original table: 15 W (1,510.4 / "
            "624.75 / 2,133) and 7 W (4 cores, 960 / 408 / 2,133). NVIDIA "
            "quotes 40 to 67 INT8 TOPS and 68 to 102 GB/s memory "
            "bandwidth. Unified memory is mode-invariant. Per-component "
            "watts here are illustrative."
        ),
        expert=(
            "Orin Nano 8GB on the reference carrier. Super = new nvpmodel "
            "table, same BOM: 15 W, 25 W (GPU 918 MHz, EMC 3,199 MHz, CPU "
            "1,344 MHz), MAXN_SUPER (1,020 / 3,199 / 1,728, unbudgeted). "
            "8 GB unified, mode-invariant."
        ),
    ),
    regions=[
        # ---- Software: what the Super update changed -----------------------
        KitRegion(
            id="jetpack", kind="os", label="JetPack 6.2", zone="software",
            x=3, y=4, w=24, h=8,
            description=(
                "NVIDIA's system software for Jetson: a Linux image (Jetson "
                "Linux), drivers, and libraries such as CUDA and TensorRT. "
                "The Super power-mode table reached the developer kit in "
                "JetPack 6.1 (revision 1) on the day of the announcement, "
                "December 17, 2024, with its top mode named MAXN. JetPack "
                "6.2, released in January 2025, took it to production "
                "modules and is the release this twin's table is read from. "
                "The table is the same in NVIDIA's guides for JetPack 6.2.3 "
                "and for Jetson Linux 39.2.2 (the JetPack 7.2 line, "
                "November 2026). The new rows exist only with the Super "
                "flashing configuration. NVIDIA says owners of an existing "
                "Jetson Orin Nano Developer Kit get the gain by upgrading "
                "the software."
            ),
        ),
        KitRegion(
            id="mode-15w", kind="mode", label="15 W mode", zone="software",
            x=3, y=16, w=24, h=7,
            description=(
                "Row 0 of the Super table: a 15 W module budget, six cores "
                "online, CPU capped at 1,497.6 MHz, GPU at 612 MHz, memory "
                "controller at 2,133 MHz (Jetson Linux Developer Guide). "
                "Close to the 15 W row the kit shipped with before the "
                "update (1,510.4 / 624.75 / 2,133 MHz). The trace boots "
                "into this row."
            ),
        ),
        KitRegion(
            id="mode-25w", kind="mode", label="25 W mode", zone="software",
            x=3, y=25, w=24, h=7,
            description=(
                "Row 1 of the Super table, and its default: a 25 W module "
                "budget, six cores online, CPU capped at 1,344 MHz, GPU at "
                "918 MHz, memory controller at 3,199 MHz. The GPU and "
                "memory caps go up and the CPU cap comes down; a row "
                "divides a budget, it does not raise everything. This row "
                "did not exist in the original table."
            ),
        ),
        KitRegion(
            id="mode-maxn", kind="mode", label="MAXN SUPER", zone="software",
            x=3, y=34, w=24, h=7,
            description=(
                "Row 2 of the Super table: no power budget, CPU up to "
                "1,728 MHz, GPU up to 1,020 MHz, memory controller at "
                "3,199 MHz. NVIDIA calls it uncapped and says the module "
                "is throttled to a lower frequency if its total power "
                "exceeds the thermal design budget, so it is not "
                "guaranteed to be the fastest mode in a warm enclosure. "
                "Its Developer Guide calls the mode experimental and "
                "advises against long heavy workloads in it. In NVIDIA's "
                "file the three caps are written as -1, meaning uncapped; "
                "the megahertz figures are the chip's maxima. That "
                "NVIDIA's published Super benchmarks were run in this row "
                "is this twin's reading; NVIDIA does not name the mode. "
                "The trace never selects this row, because a ledger "
                "against a budget needs a budget."
            ),
        ),
        KitRegion(
            id="nvpmodel", kind="governor", label="nvpmodel", zone="software",
            x=3, y=45, w=24, h=9,
            description=(
                "The tool that applies a row: sudo nvpmodel -m 1 selects "
                "the 25 W mode. It writes the caps into the kernel's "
                "frequency controls; the chosen mode is stored and "
                "survives a power cycle (NVIDIA). NVIDIA documents that a "
                "reboot is required when the new row needs a different "
                "GPU power-gating mask (tpc_pg_mask). In the file NVIDIA "
                "ships for this module the mask is 240 in the 15 W, 25 W "
                "and MAXN SUPER rows alike, so by that rule no switch "
                "among them needs one. Rows live in /etc/nvpmodel.conf, "
                "and custom rows can be added within the MAXN limits. A "
                "row in that file holds core switches and clock caps; the "
                "watt figure is the row's name and the budget NVIDIA's "
                "table lists for it."
            ),
        ),
        # ---- Hardware: the carrier's right-hand edge ---------------------------------
        KitRegion(
            id="dc-jack", kind="power", label="DC jack", zone="carrier",
            x=84, y=4, w=13, h=9,
            description=(
                "A 5.5 mm x 2.5 mm barrel jack, centre pin positive. "
                "NVIDIA's carrier board specification gives the input "
                "range as 9 to 20 V and says a 19 V supply is provided; a "
                "regulator on the carrier turns it into the 5 V the module "
                "runs on. The supply's 45 W rating is second-hand (owners "
                "on NVIDIA's forum report a label of 19 V, 2.37 A); NVIDIA "
                "does not print a wattage. It is larger than either "
                "mode's budget because the carrier, an SSD and USB devices "
                "draw from it too."
            ),
        ),
        KitRegion(
            id="ports", kind="io", label="USB · DP · Ethernet", zone="carrier",
            x=84, y=16, w=13, h=13,
            description=(
                "Four USB 3.2 Type-A ports (10 Gb/s), one USB Type-C port "
                "for data and recovery (no video), a DisplayPort output, "
                "and Gigabit Ethernet. What USB devices draw comes from "
                "the DC jack and is outside the module's mode budget."
            ),
        ),
        # ---- Hardware: the thermal solution -------------------------------
        KitRegion(
            id="cooling", kind="cooling", label="Heatsink and fan", zone="carrier",
            x=40, y=4, w=40, h=9,
            description=(
                "A heatsink with a fan, fixed over the module. "
                "The fan follows a profile (quiet by default, cool as the "
                "alternative) keyed to how far the chip is from its "
                "limit. A higher mode puts more heat into the same "
                "heatsink; NVIDIA tells designers to confirm their "
                "thermal solution before using the new modes."
            ),
        ),
        # ---- Hardware: the Jetson Orin Nano 8GB module --------------------
        KitRegion(
            id="cpu", kind="cpu", label="CPU · 6 x Cortex-A78AE", zone="module",
            photo=PHOTO_ORIN_NX_MODULE,
            x=40, y=16, w=18, h=11,
            description=(
                "Six Arm Cortex-A78AE cores with 1.5 MB of L2 and 4 MB of "
                "L3 cache. NVIDIA quotes the maximum frequency as 1.5 GHz "
                "before the update and 1.7 GHz after (MAXN SUPER, "
                "1,728 MHz). The 25 W row caps it at 1,344 MHz, below the "
                "15 W row's 1,497.6 MHz. The cores are the same ones in "
                "every row."
            ),
        ),
        KitRegion(
            id="gpu", kind="gpu", label="GPU · 1,024 CUDA cores", zone="module",
            x=60, y=16, w=20, h=11,
            description=(
                "An NVIDIA Ampere-architecture GPU with 1,024 CUDA cores "
                "and 32 tensor cores. Its clock cap is the number the "
                "Super table moves most: 612 MHz at 15 W, 918 MHz at 25 W, "
                "1,020 MHz in MAXN SUPER, against 624.75 MHz at most "
                "before the update. NVIDIA's 40 to 67 TOPS claim (INT8, "
                "sparse) comes with this higher clock. The per-step watts "
                "are illustrative."
            ),
        ),
        KitRegion(
            id="memory", kind="memory", label="8 GB LPDDR5 · one pool for CPU and GPU", zone="module",
            x=40, y=29, w=40, h=7,
            description=(
                "8 GB of 128-bit LPDDR5 soldered to the module and shared "
                "by the CPU and the GPU: there is no separate graphics "
                "memory. The Super table raises the memory controller "
                "clock from 2,133 to 3,199 MHz, which NVIDIA quotes as 68 "
                "to 102 GB/s of bandwidth. That is speed. The capacity is "
                "8 GB in every row, and with the system taking its share "
                "it decides which models fit at all."
            ),
        ),
        KitRegion(
            id="pmic", kind="regulator", label="Power management", zone="module",
            x=40, y=38, w=26, h=5,
            description=(
                "The module's power-management chip and voltage "
                "regulators, with a monitor on the module's input. They "
                "deliver whatever the silicon draws; the mode's budget is "
                "kept by capping clocks upstream, in software. Behind the "
                "caps is a hardware limit: with the Super configuration "
                "NVIDIA lists it as 25 W average on the module's input, "
                "and past it the module throttles the CPU and GPU clocks "
                "in hardware. The mode file does not move that limit, so "
                "the 15 W row's budget is held by its caps alone (the "
                "last step is this twin's reading of the file)."
            ),
        ),
        KitRegion(
            id="sd-card", kind="storage", label="microSD", zone="module",
            x=68, y=38, w=12, h=5,
            description=(
                "The developer-kit module carries a microSD slot, the "
                "default boot device. Production modules use other "
                "storage."
            ),
        ),
        # ---- Hardware: the rest of the carrier ----------------------------
        KitRegion(
            id="m2-nvme", kind="storage", label="M.2 NVMe slots", zone="carrier",
            x=40, y=47, w=26, h=8,
            description=(
                "Two M.2 Key-M slots for NVMe solid-state drives: a 2280 "
                "slot on four PCIe 3.0 lanes and a 2230 slot on two. A "
                "third M.2 slot (Key-E) holds the wireless card. Models "
                "load faster from NVMe than from microSD, and loading is "
                "the only time the drive matters to this trace."
            ),
        ),
        KitRegion(
            id="csi", kind="io", label="Camera connectors", zone="carrier",
            x=68, y=47, w=29, h=8,
            description=(
                "Two 22-pin MIPI CSI-2 camera connectors. Vision is what "
                "most Jetson kits are bought for; this trace runs a "
                "language model and leaves them unlit."
            ),
        ),
        KitRegion(
            id="header", kind="io", label="40-pin header", zone="carrier",
            x=84, y=31, w=13, h=12,
            description=(
                "A 40-pin expansion header carrying general-purpose pins "
                "and UART, SPI, I2C and I2S buses, for wiring the kit to "
                "motors and sensors."
            ),
        ),
    ],
    stats=[
        Stat(label="Announced", value="December 17, 2024, at $249 (down from $499); on sale through NVIDIA's partners"),
        Stat(label="List price now", value="$399 since July 2026, as reported by CNX Software (July 22, 2026); no successor kit found"),
        Stat(label="What the Super update is", value="A new power-mode table for the same module: JetPack 6.1 rev. 1 on the kit (December 17, 2024), JetPack 6.2 for production modules (January 16, 2025)"),
        Stat(label="Current software (November 2026)", value="Jetson Linux 39.2.2 (JetPack 7.2 line) and JetPack 6.2.3; the mode table for this module is unchanged in both guides"),
        Stat(label="Modes before the update", value="15 W and 7 W (Jetson Linux Developer Guide)"),
        Stat(label="Modes after the update", value="15 W, 25 W (default) and MAXN SUPER, which has no budget"),
        Stat(label="GPU clock cap", value="624.75 MHz before; 918 MHz at 25 W; 1,020 MHz in MAXN SUPER"),
        Stat(label="Memory clock cap", value="2,133 MHz before; 3,199 MHz at 25 W and in MAXN SUPER"),
        Stat(label="CPU clock cap", value="1,510.4 MHz before; 1,344 MHz at 25 W; 1,728 MHz in MAXN SUPER"),
        Stat(label="Memory", value="8 GB LPDDR5, shared by CPU and GPU, in every mode"),
        Stat(label="AI performance (NVIDIA's claim)", value="67 INT8 TOPS sparse, up from 40; up to 1.7x in generative AI"),
        Stat(label="Memory bandwidth (NVIDIA's claim)", value="102 GB/s, up from 68 GB/s"),
        Stat(label="Llama 3.2 3B (NVIDIA's benchmark)", value="27.7 tokens/s original, 43.1 tokens/s Super"),
        Stat(label="Software throttling trip point", value="99 C on every on-chip zone (Jetson Linux Developer Guide)"),
        Stat(label="Power input", value="9 to 20 V on the barrel jack; a 19 V supply is included (NVIDIA carrier board specification)"),
        Stat(label="Watts and temperatures in this twin", value="Illustrative; NVIDIA publishes the budgets, not the draw per component"),
    ],
    sources=[
        SourceLink(
            label="NVIDIA Technical Blog: JetPack 6.2 brings Super Mode to Jetson Orin Nano and Orin NX modules (January 16, 2025)",
            url="https://developer.nvidia.com/blog/nvidia-jetpack-6-2-brings-super-mode-to-nvidia-jetson-orin-nano-and-jetson-orin-nx-modules",
        ),
        SourceLink(
            label="NVIDIA Jetson Linux Developer Guide r36.4.3: platform power and performance, Jetson Orin Nano series (power-mode tables, thermal trip points, fan profiles)",
            url="https://docs.nvidia.com/jetson/archives/r36.4.3/DeveloperGuide/SD/PlatformPowerAndPerformance/JetsonOrinNanoSeriesJetsonOrinNxSeriesAndJetsonAgxOrinSeries.html",
        ),
        SourceLink(
            label="NVIDIA Jetson Linux Developer Guide r39.2.2 (November 2026): the same page in the current release; the Orin Nano 8GB mode table is unchanged",
            url="https://docs.nvidia.com/jetson/archives/r39.2.2/DeveloperGuide/SD/PlatformPowerAndPerformance/JetsonOrinNanoSeriesJetsonOrinNxSeriesAndJetsonAgxOrinSeries.html",
        ),
        SourceLink(
            label="NVIDIA: nvidia-l4t-nvpmodel 36.4.3 package, which holds nvpmodel_p3767_0003_super.conf (the rows nvpmodel reads, with their power-gating masks)",
            url="https://repo.download.nvidia.com/jetson/t234/pool/main/n/nvidia-l4t-nvpmodel/nvidia-l4t-nvpmodel_36.4.3-20250107174145_arm64.deb",
        ),
        SourceLink(
            label="NVIDIA Blog: NVIDIA Unveils Its Most Affordable Generative AI Supercomputer (December 17, 2024)",
            url="https://blogs.nvidia.com/blog/jetson-generative-ai-supercomputer/",
        ),
        SourceLink(
            label="NVIDIA: JetPack 6.1 page (revision 1 brought the boosted mode to the developer kit)",
            url="https://developer.nvidia.com/embedded/jetpack-sdk-61",
        ),
        SourceLink(
            label="NVIDIA: Jetson Orin Nano Developer Kit Carrier Board Specification SP-11324-001 v1.3 (December 2024)",
            url="https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_specification_sp.pdf",
        ),
        SourceLink(
            label="NVIDIA: Jetson Orin Nano Super Developer Kit datasheet (December 2024)",
            url="https://dam-cdn.nvd.orangelogic.com/AssetLink/2ug686w80406gxf6q8uv7r3l7265m2n8.pdf",
        ),
        SourceLink(
            label="NVIDIA: Jetson Linux archive (release list and dates)",
            url="https://developer.nvidia.com/embedded/jetson-linux-archive",
        ),
        SourceLink(
            label="CNX Software: NVIDIA increases the price of Jetson modules and devkits by up to 101% (July 22, 2026)",
            url="https://www.cnx-software.com/2026/07/22/nvidia-increases-the-price-of-jetson-modules-and-devkits-by-up-to-101/",
        ),
        SourceLink(
            label="NVIDIA: Jetson Orin Nano Super Developer Kit product page",
            url="https://www.nvidia.com/en-us/autonomous-machines/embedded-systems/jetson-orin/nano-super-developer-kit/",
        ),
        SourceLink(
            label="NVIDIA: Jetson Orin Nano Developer Kit user guide, hardware layout",
            url="https://docs.nvidia.com/jetson/orin-nano-devkit/user-guide/latest/hardware_layout.html",
        ),
        SourceLink(
            label="CNX Software: $249 NVIDIA Jetson Orin Nano Super Developer Kit (December 18, 2024)",
            url="https://www.cnx-software.com/2024/12/18/249-nvidia-jetson-orin-nano-super-developer-kit-targets-generative-ai-applications-at-the-edge/",
        ),
    ],
)

MODE_INTRO_TITLE = L(
    novice="One small computer, two allowances of electricity",
    plain="One model, two power modes, and nothing on the board changes",
    standard="A session across two power modes: the same silicon, a different budget",
    technical="nvpmodel 15 W to 25 W and back: module ledger against the mode budget, parts list against itself",
    expert="Power-mode ledger trace, 15 W / 25 W",
)

MODE_INTRO = L(
    novice=(
        "Follow a small AI computer, the Jetson Orin Nano Super Developer "
        "Kit, through one session. Its power mode is a setting: an "
        "allowance of electricity for the main chip, with speed limits "
        "that keep the chip inside it. The session starts in the 15-watt "
        "mode, loads a small language model into the kit's 8 gigabytes of "
        "memory, and has it write text. Then one typed command switches to "
        "the 25-watt mode, and the same model writes faster. Nobody opens "
        "the case. Two numbers to watch. Hardware changed counts parts "
        "added or removed since the start, and it stays at zero. Watts "
        "over the mode's budget also stays at zero, because the speed "
        "limits do their job. What does change is listed too: four "
        "settings, more heat, and fewer words for each unit of "
        "electricity. That last one is the price."
    ),
    plain=(
        "Follow a Jetson Orin Nano Super Developer Kit through one "
        "session. It boots in the 15 W power mode, loads a 3-billion-"
        "parameter language model into its 8 GB of shared memory, and "
        "generates text. One nvpmodel command then selects the 25 W mode, "
        "with no reboot, and the same model generates faster on the same "
        "parts. Ten minutes later the heatsink has reached a steady "
        "temperature, and a second command puts the 15 W mode back. Watch "
        "hardware changed and watts over the mode's budget stay at zero, "
        "and watch tokens per joule fall in the higher mode."
    ),
    standard=(
        "Follow a Jetson Orin Nano Super Developer Kit through one session "
        "across two power modes. A power mode is a row that nvpmodel "
        "applies: a watt budget for the module and the clock caps that "
        "keep it inside. The kit boots in the 15 W row, loads Llama 3.2 3B "
        "into its 8 GB of unified memory, and generates. One command "
        "selects the 25 W row, the row the Super update added, and the "
        "same weights generate faster. The engine keeps two ledgers. "
        "Hardware changed compares the parts list at each step with the "
        "parts list at the first, and reads zero. Watts over the mode's "
        "budget is the excess of the module's four-column power sum over "
        "the row's budget, and reads zero. Settings changed is the "
        "counter that moves. The mode rows, the 8 GB and the 99 C trip "
        "point are NVIDIA's documentation; the 15 W rate is NVIDIA's "
        "benchmark; the 25 W rate is an interpolation and every watt and "
        "temperature is illustrative."
    ),
    technical=(
        "Trace on the Orin Nano 8GB, Super nvpmodel table. Ledger per "
        "step: cpu + gpu + memory + soc = module; headroom = budget - "
        "module; wattsOverModeBudget = max(0, module - budget) = 0 "
        "throughout. hardwareChanged = |BOM(step) XOR BOM(0)| = 0; "
        "settingsChanged = 4 in the 25 W row (budget, CPU, GPU and EMC "
        "caps). Llama 3.2 3B INT4: 27.7 tok/s at 15 W (NVIDIA, original "
        "configuration), 39.2 tok/s at 25 W (interpolated on GPU clock to "
        "NVIDIA's 43.1 at MAXN SUPER). Memory ledger against 8 GB is "
        "mode-invariant. Watts and junction temperature illustrative."
    ),
    expert=(
        "15 W to 25 W to 15 W via nvpmodel. BOM delta 0, over-budget 0, "
        "four settings changed. 27.7 to 39.2 tok/s (latter interpolated); "
        "tok/J falls."
    ),
)
