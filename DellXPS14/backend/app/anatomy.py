"""Board-and-SoC map for the Dell XPS 14 (2026), annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 64 coordinate space that the frontend renders as SVG.
Geometry is stylized — a mental model of where the watts go, not a board
layout (project scope guardrail).

The top band is the Core Ultra Series 3 package, drawn as its three tiles:
the compute tile (left), the Arc graphics tile and the platform controller
tile (right). Inside the compute tile the drawing makes the twin's argument
in space: the four P-cores and two E-core clusters sit on the ring bus and
its shared L3, and the low-power island of four LP E-cores sits *below and
apart from* the ring, beside the memory-side cache, the NPU and the media
engines. It is on the same die — the drawing does not pretend otherwise —
but it is not on the ring, which is why the ring and the L3 can be switched
off while it runs. The lower band is the rest of the laptop: the 70 Wh
battery, the panel, the embedded controller and the fans. The LPDDR5X sits
on the board beside the package, not on it (unlike Lunar Lake).
"""

from __future__ import annotations

from .leveling import L
from .models import BoardRegion, LaptopAnatomy, SourceLink, Stat

_PCORE_DESC = (
    "One of the four Cougar Cove P-cores (performance cores), the big cores. "
    "Each clocks up to 4.8 GHz on the Core Ultra X7 358H (Intel) and is the "
    "fastest single thread in the machine, and the most expensive to keep "
    "awake. They sit on the ring bus with the E-cores and the 18 MB L3. In "
    "this twin they are awake in exactly two places, the boot and the "
    "compile burst, and power-gated everywhere else."
)

_ECLUSTER_DESC = (
    "A cluster of four Darkmont E-cores (efficient cores), up to 3.5 GHz on "
    "the X7 358H (Intel). The 358H has two such clusters, eight E-cores in "
    "all; the Core Ultra 7 355 and Ultra 5 325 have none. E-cores share the "
    "ring and the L3 with the P-cores, so waking them wakes the ring too. "
    "Thread Director sends work here when it outgrows the low-power island, "
    "and to the P-cores when it outgrows these."
)


def _pcore(i: int) -> BoardRegion:
    return BoardRegion(
        id=f"pcore-{i}", kind="pcore", label=f"P-core {i}", tile="compute",
        x=4 + 7 * (i - 1), y=4, w=6, h=10, description=_PCORE_DESC,
    )


ANATOMY = LaptopAnatomy(
    id="xps14-2026",
    name="Dell XPS 14 (2026) · Core Ultra Series 3",
    vendor="Dell Technologies + Intel",
    form_factor="14-inch clamshell laptop, 14.6 mm, about 1.36 kg (Dell)",
    generation="Intel Core Ultra Series 3 (Panther Lake), Intel 18A compute tile",
    year=2026,
    width=100,
    height=64,
    overview=L(
        novice=(
            "This is a thin 14-inch laptop, the Dell XPS 14 that Dell "
            "brought back at the CES trade show in January 2026. Its "
            "processor is really several groups of processor cores under "
            "one lid. Four big, fast cores do the heavy lifting. Eight "
            "middle-sized cores help when there is a lot to do. And four "
            "small, frugal cores sit in their own corner of the chip, called "
            "the low-power island. Most of a normal day, such as reading, a "
            "video call or a film, is light work, and the small cores can "
            "carry it alone while the big ones are switched fully off. The "
            "big cores wake only for a short burst of hard work, such as "
            "building a program or exporting a video, and then go back to "
            "sleep. That is where the long battery life comes from. Dell "
            "says the laptop can stream Netflix for up to 27 hours; that is "
            "Dell's claim, measured on its own test setup."
        ),
        plain=(
            "The XPS 14 (2026) is Dell's revived XPS, announced at CES 2026, "
            "running an Intel Core Ultra Series 3 chip (code name Panther "
            "Lake). The top configuration, the Core Ultra X7 358H, has "
            "sixteen cores in three kinds: four P-cores for speed, eight "
            "E-cores for throughput, and four LP E-cores in a low-power "
            "island. The island is on the same piece of silicon but is not "
            "on the ring bus the big cores share, so the ring, the big "
            "cores and their cache can all be powered down while the island "
            "runs the desktop, a call or a video. The big cores wake only "
            "for bursts. With a 70 Wh battery, a draw of a few watts is the "
            "difference between an afternoon and two working days; Dell "
            "claims up to 27 hours of Netflix streaming on its test "
            "configuration."
        ),
        standard=(
            "The Dell XPS 14 (2026) is the XPS revival Dell announced at "
            "CES 2026: a 14.6 mm, roughly 1.36 kg laptop on Intel Core "
            "Ultra Series 3 (Panther Lake), with LPDDR5X memory, an FHD+ "
            "LCD or 2.8K tandem OLED panel, and a 70 Wh battery. The chip's "
            "compute tile carries three kinds of core. On the Core Ultra X7 "
            "358H: four Cougar Cove P-cores and eight Darkmont E-cores on a "
            "ring bus with 18 MB of shared L3, and four Darkmont LP E-cores "
            "in a low-power island that is not on the ring. That placement "
            "is the design. Because the island reaches memory without the "
            "ring, the ring, the L3, the P-cores and the E-cores can all be "
            "power-gated while the island carries idle, a video call or "
            "streaming playback, and Intel's Thread Director places new "
            "work on the island first. The big cores wake for a burst and "
            "go back to sleep. The drawing puts the island below and apart "
            "from the ring for that reason. Dell claims up to 27 hours of "
            "Netflix streaming (tested on a Core Ultra 7 355 with the 2K "
            "LCD); the twin's watts are illustrative."
        ),
        technical=(
            "XPS 14 (2026), Panther Lake-H. X7 358H: 4P (Cougar Cove, 4.8 "
            "GHz) + 8E (Darkmont, 3.5 GHz) on the ring with 18 MB L3; 4 LP "
            "E (Darkmont, 3.3 GHz) off the ring with their own L2, reaching "
            "DRAM through the memory-side cache. 25 W base, 80 W max turbo, "
            "15 W minimum assured (Intel ARK); NPU 5 at 50 TOPS; Arc B390, "
            "12 Xe3 cores. LPDDR5X up to 9600 MT/s, 70 Wh 3-cell. Asserted: "
            "pCoresAwake is 0 in every light phase and nonzero only in boot "
            "and burst; the ring is lit only when a ring core is; the "
            "battery ledger closes against the integral of package plus "
            "platform watts; light-phase package power stays under 5 W "
            "(illustrative ceiling)."
        ),
        expert=(
            "PTL-H X7 358H: 4P+8E on ring/18 MB L3, 4 LPE off-ring. 25/80 W "
            "PBP/MTP. Island carries light phases with ring gated; P-cores "
            "wake for bursts only. 70 Wh ledger closes."
        ),
    ),
    regions=[
        *[_pcore(i) for i in range(1, 5)],
        BoardRegion(
            id="ecluster-a", kind="ecore", label="E-cores A", tile="compute",
            x=32, y=4, w=11, h=10, description=_ECLUSTER_DESC,
        ),
        BoardRegion(
            id="ecluster-b", kind="ecore", label="E-cores B", tile="compute",
            x=44, y=4, w=11, h=10, description=_ECLUSTER_DESC,
        ),
        BoardRegion(
            id="ring-l3", kind="ring", label="Ring bus + 18 MB L3",
            tile="compute", x=4, y=15, w=51, h=4,
            description=(
                "The ring bus and the shared L3 cache that the P-cores and "
                "E-cores sit on: 18 MB on the X7 358H (Intel). It is drawn "
                "spanning every big core and touching none of the island, "
                "because the LP E-cores are not connected to it. That is "
                "what lets the ring and the L3 be powered down while the "
                "island carries light work: nothing the island needs lives "
                "on them. In the trace this strip lights only when a P-core "
                "or E-core is awake."
            ),
        ),
        BoardRegion(
            id="lp-island", kind="lpcore", label="Low-power island",
            tile="compute", x=4, y=23, w=14, h=9,
            description=(
                "The low-power island: four Darkmont LP E-cores (up to "
                "3.3 GHz on the 358H) sharing their own L2 cache, on the "
                "compute tile but off the ring. They reach memory through "
                "the memory-side cache beside them. Thread Director lands "
                "new work here first and escalates to the E-cores and then "
                "the P-cores only when the work outgrows the island. In this "
                "twin the island carries the desktop, the video call, the "
                "streaming playback and the overnight standby wake-ups, "
                "which is to say most of the day."
            ),
        ),
        BoardRegion(
            id="msc", kind="cache", label="Memory-side cache", tile="compute",
            x=20, y=23, w=12, h=9,
            description=(
                "An 8 MB memory-side cache on the compute tile, in front of "
                "the memory controller. It caches traffic for everything "
                "that reads memory (the island, the big cores, the NPU, the "
                "GPU, the media and display engines), so a light workload "
                "can often be served without waking the DRAM as often. It "
                "is how the island gets a cache without the ring's L3."
            ),
        ),
        BoardRegion(
            id="npu", kind="npu", label="NPU 5", tile="compute",
            x=34, y=23, w=10, h=9,
            description=(
                "The neural processing unit, NPU 5, rated at 50 TOPS INT8 "
                "(Intel). It is a block built for the multiply-and-add "
                "arithmetic of small neural networks. In the video-call "
                "step it runs the camera effects (background blur, framing, "
                "noise suppression), so that work never wakes a P-core or "
                "the graphics tile."
            ),
        ),
        BoardRegion(
            id="media", kind="media", label="Media · ISP",
            tile="compute", x=46, y=23, w=9, h=9,
            description=(
                "The fixed-function engines: video decode and encode, the "
                "display engine that scans frames out to the panel, and the "
                "image signal processor that turns the webcam's raw sensor "
                "data into a picture. Fixed-function hardware does one job "
                "at a fraction of the energy a general-purpose core would "
                "spend, which is why a film plays on the island without the "
                "cores doing the decoding."
            ),
        ),
        BoardRegion(
            id="gpu-tile", kind="gpu", label="Arc graphics", tile="gpu",
            x=63, y=4, w=14, h=13,
            description=(
                "The graphics tile: Intel Arc B390 with 12 Xe3 cores on the "
                "X7 358H, or Intel Graphics with 4 Xe3 cores on the Core "
                "Ultra 7 355 and Ultra 5 325 (Intel). It is a separate tile "
                "from the compute tile. The twin lights it only at boot; a "
                "desktop, a call and a film do not need it, because the "
                "display and media engines live on the compute tile."
            ),
        ),
        BoardRegion(
            id="pct", kind="io", label="Platform I/O",
            tile="platform", x=63, y=23, w=14, h=9,
            description=(
                "The platform controller tile: the I/O. Wi-Fi 7, Bluetooth, "
                "Thunderbolt 4 (the XPS 14 has three Thunderbolt 4 USB-C "
                "ports, per Dell), PCIe to the SSD. It stays partly awake "
                "through Modern Standby, because a laptop that keeps its "
                "Wi-Fi association overnight can fetch mail and updates "
                "while the lid is shut."
            ),
        ),
        BoardRegion(
            id="lpddr5x", kind="memory", label="LPDDR5X", x=81, y=4, w=17, h=28,
            description=(
                "Soldered LPDDR5X memory on the board beside the package: "
                "16 GB at 7467 MT/s in the base configuration, 32 or 64 GB "
                "at up to 9600 MT/s above it (Dell, via Windows Central). "
                "Unlike Lunar Lake, Panther Lake does not put the memory on "
                "the package, so it is drawn outside the tiles. LPDDR is "
                "the low-power memory family: it can drop into self-refresh "
                "between accesses, which matters a great deal during idle "
                "and standby."
            ),
        ),
        BoardRegion(
            id="battery", kind="battery", label="Battery · 70 Wh", x=2, y=38,
            w=58, h=24,
            description=(
                "The 70 Wh, 3-cell lithium-ion pack (Dell's spec page; some "
                "reviews print 69 Wh). A watt-hour is one watt for one hour, "
                "so runtime is simple division: 70 Wh at 3.5 W lasts 20 "
                "hours, and at 50 W it lasts 1.4 hours. The pack is the "
                "largest thing in the drawing because it is the fixed "
                "budget the whole day is spent against; the cores decide "
                "how fast it is spent."
            ),
        ),
        BoardRegion(
            id="panel", kind="display", label="Panel · LCD or tandem OLED",
            x=63, y=37, w=35, h=8,
            description=(
                "The screen, drawn as a strip because it lives in the lid: "
                "a 14-inch FHD+ (1920 x 1200) LCD at up to 500 nits with a "
                "1 to 120 Hz variable refresh rate, or a 2.8K tandem OLED "
                "(Dell). Tandem OLED stacks two emitting layers so each "
                "works less hard for the same brightness. At light loads "
                "the panel, not the processor, is often the largest single "
                "consumer, which is why the twin's platform watts outweigh "
                "the package watts in every light phase."
            ),
        ),
        BoardRegion(
            id="ec", kind="power", label="EC + regulators", x=63, y=48, w=16,
            h=14,
            description=(
                "The embedded controller (a small always-on microcontroller "
                "that watches the lid, the keyboard, the battery and the "
                "fans) and the voltage regulators that feed each power "
                "domain of the SoC. Separate rails are what make power "
                "gating possible: a cluster whose rail is off draws nothing "
                "at all, not merely less."
            ),
        ),
        BoardRegion(
            id="fan-a", kind="cooling", label="Fan A", x=81, y=48, w=8, h=14,
            description=(
                "One of the two fans (count illustrative). In this twin "
                "they spin only in the boot and the compile burst, the two "
                "stretches where the package runs at tens of watts. On the "
                "island the heat is small enough to leave the chassis "
                "passively."
            ),
        ),
        BoardRegion(
            id="fan-b", kind="cooling", label="Fan B", x=90, y=48, w=8, h=14,
            description=(
                "The second fan. Fans are part of the platform watts: a "
                "burst costs the fan energy on top of the core energy, one "
                "more reason the island's share of the day is where the "
                "battery life is."
            ),
        ),
    ],
    stats=[
        Stat(label="Processor (top config)", value="Core Ultra X7 358H: 4P + 8E + 4 LP E, 16 threads"),
        Stat(label="Other processors", value="Core Ultra 7 355 / Ultra 5 325: 4P + 4 LP E"),
        Stat(label="Processor power (358H)", value="25 W base · 80 W max turbo · 15 W min assured (Intel)"),
        Stat(label="NPU", value="NPU 5, 50 TOPS INT8 (Intel)"),
        Stat(label="Graphics", value="Arc B390, 12 Xe3 cores (358H) · 4 Xe3 cores (355/325)"),
        Stat(label="Memory", value="LPDDR5X, 16 GB at 7467 MT/s; 32/64 GB at 9600 MT/s"),
        Stat(label="Displays", value="14\" FHD+ LCD 1–120 Hz, 500 nits · 2.8K tandem OLED"),
        Stat(label="Battery", value="70 Wh, 3-cell (Dell)"),
        Stat(label="Battery life (Dell's claim)", value="Up to 27 h Netflix streaming; 40+ h local video"),
        Stat(label="Weight · thickness", value="about 1.36 kg · 14.6 mm (Dell)"),
        Stat(label="Announced", value="CES, January 2026"),
    ],
    sources=[
        SourceLink(
            label="Dell newsroom — Dell Technologies at CES 2026: XPS returns (27 h Netflix / 40+ h local video claims and test conditions)",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2026~1~dell-technologies-at-ces-2026.htm",
        ),
        SourceLink(
            label="Dell — XPS 14 (DA14260) product and tech specs page (70 Wh 3-cell, displays, ports, weight)",
            url="https://www.dell.com/en-us/shop/dell-laptops/xps-14-laptop-2026/spd/xps-da14260-laptop",
        ),
        SourceLink(
            label="Intel ARK — Core Ultra X7 358H (4P + 8E + 4 LP E, 25/80 W, NPU 50 TOPS, Arc B390 12 Xe)",
            url="https://www.intel.com/content/www/us/en/products/sku/245527/intel-core-ultra-x7-processor-358h-18m-cache-up-to-4-80-ghz/specifications.html",
        ),
        SourceLink(
            label="Intel ARK — Core Ultra 7 355 (4P + 4 LP E, 4 Xe cores)",
            url="https://www.intel.com/content/www/us/en/products/sku/245722/intel-core-ultra-7-processor-355-12m-cache-up-to-4-70-ghz/specifications.html",
        ),
        SourceLink(
            label="Chips and Cheese — Panther Lake's reveal at ITT 2025 (tiles, LP E-cores on the compute tile)",
            url="https://chipsandcheese.com/p/panther-lakes-reveal-at-itt-2025",
        ),
        SourceLink(
            label="HWCooling — Panther Lake details (LP E-cores off the ring; ring and L3 can power down)",
            url="https://www.hwcooling.net/en/intel-core-300-cpus-unveiled-details-and-features-of-panther-lake/",
        ),
        SourceLink(
            label="PCWorld — Panther Lake deep dive (Thread Director: LP E-cores first, then E, then P)",
            url="https://www.pcworld.com/article/2928765/panther-lake-unveiled-a-deep-dive-into-intels-next-gen-laptop-cpu.html",
        ),
        SourceLink(
            label="TechPowerUp — Panther Lake-H die annotated",
            url="https://www.techpowerup.com/347141/intel-core-ultra-series-3-panther-lake-h-die-annotated",
        ),
        SourceLink(
            label="Windows Central — XPS 14 vs XPS 16 (2026): memory speeds, prices",
            url="https://www.windowscentral.com/hardware/laptops/dell-xps-14-vs-xps-16-2026",
        ),
        SourceLink(
            label="Notebookcheck — Dell XPS 14 2026 review (X7 358H)",
            url="https://www.notebookcheck.net/Dell-XPS-14-2026-review-Fully-reborn-with-Intel-Panther-Lake-X7.1218670.0.html",
        ),
        SourceLink(
            label="Tom's Guide — Dell XPS 14 (2026) review",
            url="https://tomsguide.com/computing/laptops/dell-xps-14-2026-review",
        ),
        SourceLink(
            label="TweakTown — XPS 14 lasts 43 hours in a web-browsing test (1 Hz VRR, 150 nits)",
            url="https://www.tweaktown.com/news/110827/dell-xps-14-battery-lasts-43-hours-during-web-browsing-test-thanks-to-vrr/index.html",
        ),
    ],
)


DAY_INTRO_TITLE = L(
    novice="A day on one battery charge, and where the watts go",
    plain="One laptop day on battery, core cluster by core cluster",
    standard="A day on battery: the big cores sleep",
    technical="XPS 14 day trace: island, burst, island, standby",
    expert="XPS 14 day trace",
)

DAY_INTRO = L(
    novice=(
        "Open the lid and follow this laptop through a working day on one "
        "charge. Starting up is a short sprint for every part of the chip. "
        "Then comes the long, quiet part of the day, the desktop, a video "
        "call, a film, and all of it runs on four small cores in their own "
        "corner of the chip while the big, fast cores are switched fully "
        "off. The big cores wake only once, for a short burst of hard work, "
        "and the fans spin with them. Watch two numbers as you play: the "
        "count of big cores awake, which sits at zero for nearly the whole "
        "day, and the hours of battery left at the current rate, which is "
        "simply the charge left divided by the power being drawn."
    ),
    plain=(
        "Follow the XPS 14 through a day on battery. The boot is a short "
        "burst on every core. Then the desktop, a video call and a film all "
        "run on the low-power island, four LP E-cores that sit apart from "
        "the ring bus, while the P-cores and E-cores are power-gated. The "
        "P-cores wake once, for a compile, and the fans spin with them. "
        "Watch the P-cores-awake counter sit at zero through every light "
        "step, and the runtime figure, which is battery watt-hours divided "
        "by the watts drawn right now."
    ),
    standard=(
        "Follow the XPS 14 through a day on one charge. The boot is a short "
        "burst on every cluster. Then the desktop, a video call and a film "
        "all run on the low-power island, the four LP E-cores that sit off "
        "the ring bus, while the P-cores, the E-cores, the ring and the L3 "
        "stay power-gated. The P-cores wake once, for a compile at PL2, "
        "fade to base power, and go back to sleep. Watch P-cores awake read "
        "zero through every light step, and watch the runtime figure: it is "
        "the battery's watt-hours divided by the watts being drawn, shown "
        "with its arithmetic. The watts are illustrative."
    ),
    technical=(
        "Day trace: lid, boot (all clusters), idle / call / playback on the "
        "LP island with the ring gated, a compile at PL2 then base power "
        "on the P-cores, Modern Standby. Ledger: Wh drawn equals the "
        "integral of package plus platform watts over each step. Runtime = "
        "Wh / W. Watts illustrative."
    ),
    expert=(
        "Lid, boot, island (idle, call, playback), PL2 burst, standby. "
        "Ledger closes; runtime = Wh / W."
    ),
)
