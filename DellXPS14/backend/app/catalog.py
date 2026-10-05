"""Configuration catalog for the XPS 14 (2026) twin — backend data, not
frontend code. Categories map onto the board map via ``region_ids`` so the UI
can light up where an option lives. Copy is written for a technically skilled
reader new to laptop power management; Intel and Dell vocabulary (P-core,
LP E-core, Thread Director, PL1/PL2, NPU, LPDDR5X, Modern Standby) is spelled
out on first use. Figures are Dell's or Intel's where cited; everything else
is illustrative."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

_PCORES = [f"pcore-{i}" for i in range(1, 5)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=(
            "Three Core Ultra Series 3 (Panther Lake) chips. All three have "
            "four P-cores and the four-core low-power island; only the X7 "
            "358H adds the eight E-cores and the big graphics tile."
        ),
        limits="One SoC, soldered; the core mix is fixed by the SKU you order",
        region_ids=[*_PCORES, "ecluster-a", "ecluster-b", "ring-l3", "lp-island"],
        options=[
            CatalogOption(
                id="cu5-325",
                name="Core Ultra 5 325",
                summary="The entry chip: four P-cores and four LP E-cores, 8 threads.",
                details=(
                    "Four Cougar Cove P-cores (performance cores) and four "
                    "Darkmont LP E-cores (low-power efficient cores) on the "
                    "island, no standard E-cores, with the 4-Xe3-core Intel "
                    "Graphics. It is the $1,599 starting configuration Dell "
                    "listed with 16 GB and the FHD+ LCD (via Windows "
                    "Central). For the day this twin models, the island is "
                    "the same on every chip, so light-work battery life is "
                    "much closer across the three SKUs than their "
                    "benchmark scores are."
                ),
            ),
            CatalogOption(
                id="cu7-355",
                name="Core Ultra 7 355",
                summary="Four P-cores and four LP E-cores at higher clocks — Dell's battery-test chip.",
                details=(
                    "Same 4P + 4 LP E layout as the 325, clocked higher "
                    "(P-cores up to 4.7 GHz, per Intel), with 4-Xe3-core "
                    "graphics. It matters here because it is the chip Dell "
                    "quoted its battery claims on: up to 27 hours of Netflix "
                    "streaming and 40+ hours of local video, tested with the "
                    "2K LCD and 16 GB. Those are Dell's claims, on Dell's "
                    "test configuration."
                ),
            ),
            CatalogOption(
                id="cx7-358h",
                name="Core Ultra X7 358H",
                summary="The top chip: 4P + 8E + 4 LP E, 16 cores, with Arc B390 graphics.",
                details=(
                    "Four P-cores up to 4.8 GHz, two clusters of four "
                    "Darkmont E-cores up to 3.5 GHz, and the four LP E-cores "
                    "at up to 3.3 GHz; 18 MB of L3 on the ring; 25 W "
                    "processor base power, 80 W maximum turbo power, 15 W "
                    "minimum assured power; NPU 5 at 50 TOPS; Arc B390 with "
                    "12 Xe3 cores (all Intel ARK). The E-cores are what a "
                    "compile or an export gains most from. This twin's "
                    "trace is drawn on this chip."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power-management",
        name="Low-power island and scheduling",
        blurb=(
            "Not a line item, but the reason for the battery life: which "
            "cores a piece of work lands on, and how quickly the big ones "
            "go back to sleep."
        ),
        limits="Behaviour of the silicon and Windows; set by the power mode, not by a part",
        region_ids=["lp-island", "ring-l3", "ec"],
        options=[
            CatalogOption(
                id="thread-director",
                name="Thread Director, island first",
                summary="New work lands on the LP E-cores and escalates only when it outgrows them.",
                details=(
                    "Intel Thread Director is hardware telemetry that tells "
                    "the Windows scheduler what kind of work each thread is "
                    "doing. On Panther Lake a workload starts on the "
                    "low-power E-cores, moves to the E-cores if it proves "
                    "too much for them, and reaches the P-cores only after "
                    "that (Intel, via PCWorld). Because the island is off "
                    "the ring bus, the ring, the L3 and both big-core "
                    "clusters can be power-gated, their rails switched "
                    "off, while it runs."
                ),
            ),
            CatalogOption(
                id="power-modes",
                name="Windows power mode",
                summary="Best power efficiency, Balanced or Best performance: how eagerly work escalates.",
                details=(
                    "The Windows power mode biases how readily work leaves "
                    "the island and how long the chip may hold PL2, the "
                    "short-term power limit. The twin's trace is a balanced "
                    "day; a performance mode would make the burst shorter "
                    "and hungrier, an efficiency mode longer and cooler. "
                    "Reviewers' battery results vary by more than two to one "
                    "with mode, brightness and refresh rate, which is why "
                    "any single hours figure needs its conditions beside it."
                ),
            ),
            CatalogOption(
                id="modern-standby",
                name="Modern Standby",
                summary="Phone-like sleep: panel off, Wi-Fi associated, the island waking briefly to sync.",
                details=(
                    "Modern Standby is Windows' connected sleep state. The "
                    "screen is off and nearly every power domain is gated, "
                    "but the Wi-Fi stays associated and an LP E-core wakes "
                    "now and then to fetch mail and updates. The twin draws "
                    "it at about 0.15 W for the night, an illustrative "
                    "figure; real standby drain depends heavily on what "
                    "installed software does in those wake-ups."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="graphics",
        name="Graphics",
        blurb="Set by the processor: a 4-core Intel Graphics tile or the 12-core Arc B390.",
        limits="Integrated only; the graphics tile ships with the chosen SoC",
        region_ids=["gpu-tile"],
        options=[
            CatalogOption(
                id="intel-graphics-4xe",
                name="Intel Graphics, 4 Xe3 cores",
                summary="On the Core Ultra 5 325 and Core Ultra 7 355.",
                details=(
                    "The smaller graphics tile. Desktop composition, video "
                    "playback and the video call in this twin do not wake "
                    "it at all: the display and media engines that do that "
                    "work live on the compute tile, beside the island."
                ),
            ),
            CatalogOption(
                id="arc-b390",
                name="Intel Arc B390, 12 Xe3 cores",
                summary="On the Core Ultra X7 358H: up to 2.5 GHz and 122 INT8 TOPS (Intel).",
                details=(
                    "The large graphics tile, and the reason the 358H is an "
                    "'X' part. It matters for games, 3D and GPU-accelerated "
                    "exports; for the light day this twin follows it stays "
                    "power-gated after boot."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="npu",
        name="NPU",
        blurb="NPU 5 on every configuration: the block that runs camera and audio effects cheaply.",
        limits="One NPU on the compute tile, 50 TOPS INT8 (Intel)",
        region_ids=["npu"],
        options=[
            CatalogOption(
                id="npu5",
                name="Intel NPU 5, 50 TOPS",
                summary="Background blur, framing and noise suppression without waking a big core.",
                details=(
                    "A neural processing unit is a block built for the "
                    "multiply-and-add arithmetic of neural networks, at far "
                    "lower energy per operation than a CPU core. TOPS "
                    "(trillions of operations per second) is Intel's peak "
                    "INT8 figure. In the twin's video call it carries the "
                    "camera effects, which is what keeps the call on the "
                    "island."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Memory",
        blurb="Soldered LPDDR5X beside the package, in three sizes.",
        limits="Soldered; choose at order time. Up to 64 GB offered on the XPS 14",
        region_ids=["lpddr5x", "msc"],
        options=[
            CatalogOption(
                id="lp5x-16",
                name="16 GB LPDDR5X-7467",
                summary="The base configuration, and the one Dell's battery claims were tested with.",
                details=(
                    "LPDDR5X is the low-power DRAM family used in phones "
                    "and thin laptops; it can drop into self-refresh "
                    "between accesses, which is a large share of what idle "
                    "and standby cost. 7467 MT/s is the base configuration's "
                    "speed (Dell, via Windows Central)."
                ),
            ),
            CatalogOption(
                id="lp5x-32",
                name="32 GB LPDDR5X-9600",
                summary="Faster memory for the 358H's graphics and bigger working sets.",
                details=(
                    "9600 MT/s is the fastest speed the X7 358H supports "
                    "(Intel ARK), and the integrated Arc graphics feed on "
                    "memory bandwidth, so the faster, larger kit is the one "
                    "that makes the B390 worth having."
                ),
            ),
            CatalogOption(
                id="lp5x-64",
                name="64 GB LPDDR5X-9600",
                summary="The top kit: for large local models, VMs and big builds.",
                details=(
                    "The most memory offered on the XPS 14 (Dell, via "
                    "Windows Central). More DRAM costs a little more in "
                    "self-refresh during idle and standby, a real but small "
                    "entry in the day's ledger."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="display",
        name="Display",
        blurb="The largest single consumer at light load, so the panel choice is a battery choice.",
        limits="One 14-inch panel, chosen at order time",
        region_ids=["panel", "media"],
        options=[
            CatalogOption(
                id="fhd-lcd",
                name="14\" FHD+ LCD, 1–120 Hz",
                summary="1920 x 1200, 500 nits, variable refresh down to 1 Hz (Dell).",
                details=(
                    "The panel Dell's battery claims were tested on. "
                    "Variable refresh lets the panel redraw as little as "
                    "once a second when nothing moves, which is how one "
                    "reviewer's browsing test reached 43 hours at 150 nits "
                    "(Hardware Canucks, reported by TweakTown); at standard "
                    "settings Notebookcheck measured about 16.75 hours of "
                    "Wi-Fi browsing on a 358H unit."
                ),
            ),
            CatalogOption(
                id="oled-28k",
                name="14\" 2.8K tandem OLED",
                summary="Two stacked emitting layers: more brightness per unit of stress, perfect blacks.",
                details=(
                    "Tandem OLED stacks two light-emitting layers so each "
                    "runs less hard for the same brightness. OLED power "
                    "depends on what is on screen (dark content is cheap, "
                    "white pages are not), so it can cost more on a "
                    "document-heavy day and less on a film. The twin's "
                    "platform watts are illustrative either way."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="battery",
        name="Battery",
        blurb="One pack, fixed. The whole day is spent against it.",
        limits="70 Wh, 3-cell, internal (Dell spec page; some reviews print 69 Wh)",
        region_ids=["battery"],
        options=[
            CatalogOption(
                id="pack-70wh",
                name="70 Wh, 3-cell lithium-ion",
                summary="Runtime is watt-hours divided by watts; the cores set the watts.",
                details=(
                    "A watt-hour is one watt drawn for one hour. At the "
                    "twin's idle draw of about 3.2 W this pack lasts about "
                    "22 hours; at a 45 W PL2 burst it lasts about an hour "
                    "and a half. Dell's claim of up to 27 hours of Netflix "
                    "streaming implies an average draw near 2.6 W on its "
                    "test configuration."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Storage",
        blurb="An NVMe SSD on PCIe from the platform controller tile.",
        limits="One M.2 SSD, 512 GB to 4 TB offered (Dell, via Windows Central)",
        region_ids=["pct"],
        options=[
            CatalogOption(
                id="ssd-512",
                name="512 GB NVMe SSD",
                summary="The entry capacity.",
                details=(
                    "NVMe is the protocol fast flash storage uses over "
                    "PCIe. An idle SSD drops into a low-power state within "
                    "moments, so capacity barely moves the battery ledger."
                ),
            ),
            CatalogOption(
                id="ssd-4tb",
                name="4 TB NVMe SSD",
                summary="The top capacity, on the $3,299 configuration Dell listed.",
                details=(
                    "Listed with the X7 358H, 64 GB and the 2.8K tandem "
                    "OLED at $3,299 (via Windows Central). For builds, the "
                    "SSD's job in the burst is to feed source files fast "
                    "enough that the P-cores finish and sleep sooner."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="ports-charging",
        name="Ports and charging",
        blurb="Three Thunderbolt 4 USB-C ports, which also carry power in.",
        limits="3 x Thunderbolt 4 with DisplayPort 2.1 and Power Delivery (Dell); adapter wattage not confirmed in the sources used",
        region_ids=["pct", "ec", "battery"],
        options=[
            CatalogOption(
                id="tb4-usbc",
                name="3 x Thunderbolt 4 (USB-C) with Power Delivery",
                summary="Data, displays and charging on the same connectors.",
                details=(
                    "USB Power Delivery negotiates voltage and current with "
                    "the charger before any real power flows. This twin "
                    "follows the laptop on battery; the plugged-in power "
                    "path, from adapter handshake to charge ramp, is the "
                    "subject of the DellAlienware twin, and PhysicsClient "
                    "models the same burst-then-fade and battery arithmetic "
                    "as an interactive simulator."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="thermals",
        name="Cooling and chassis",
        blurb="A 14.6 mm chassis with fans that spin only when the big cores wake.",
        limits="Fan count drawn here is illustrative; chassis 14.6 mm, about 1.36 kg (Dell)",
        region_ids=["fan-a", "fan-b"],
        options=[
            CatalogOption(
                id="active-cooling",
                name="Active cooling, fans on demand",
                summary="Silent on the island; audible only for a burst.",
                details=(
                    "A thin chassis limits how long the package can hold "
                    "high power: PL2, the short-term limit, lasts tens of "
                    "seconds before PL1, the sustained limit, takes over. "
                    "In the twin the fans run in the boot and the compile "
                    "and nowhere else, because island work produces too "
                    "little heat to need them."
                ),
            ),
        ],
    ),
]
