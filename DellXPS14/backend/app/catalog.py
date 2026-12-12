"""Configuration catalog for the XPS 14 (2026) twin — backend data, not
frontend code. Categories map onto the board map via ``region_ids`` so the UI
can light up where an option lives. Copy is written for a technically skilled
reader new to laptop power management; Intel and Dell vocabulary (P-core,
LP E-core, Thread Director, PL1/PL2, NPU, LPDDR5X, Modern Standby) is spelled
out on first use. Figures are Dell's or Intel's where cited; everything else
is illustrative."""

from __future__ import annotations

from twinkit.glossary import term
from .models import CatalogCategory, CatalogOption
from .leveling import L
from .machines import CONFLICTS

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
                    L(
                        standard=(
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
                        novice=(
                            "A processor is made of cores, and each core is a unit that "
                            "runs programs. This chip has two kinds. It has four P-cores, "
                            "or performance cores, which are big and fast; Intel's name for "
                            "the design is Cougar Cove. And it has four LP E-cores, "
                            "low-power efficient cores of a design called Darkmont, which "
                            "sit together in a part of the chip this twin calls the island. "
                            "It has none of the ordinary middle-sized E-cores. Its "
                            "built-in graphics, called Intel Graphics, has 4 graphics cores "
                            "of the Xe3 type. This is the chip in the starting "
                            "configuration that Dell listed at $1,599, with 16 gigabytes of "
                            "memory and the FHD+ LCD screen, as reported by Windows "
                            "Central. For the kind of day this twin follows, the island is "
                            "the same on all three chips. So on light work the three models "
                            "last much closer to the same time on battery than their "
                            "scores in speed tests would suggest."
                        ),
                        expert=(
                            "4 Cougar Cove P-cores and 4 Darkmont LP E-cores on the island, "
                            "no standard E-cores, 4-Xe3-core Intel Graphics. Dell's $1,599 "
                            "starting configuration with 16 GB and the FHD+ LCD (via "
                            "Windows Central). The island is the same on every chip, so "
                            "light-work battery life is much closer across the three SKUs "
                            "than their benchmarks."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="cu7-355",
                name="Core Ultra 7 355",
                summary="Four P-cores and four LP E-cores at higher clocks — Dell's battery-test chip.",
                details=(
                    L(
                        standard=(
                            "Same 4P + 4 LP E layout as the 325, clocked higher "
                            "(P-cores up to 4.7 GHz, per Intel), with 4-Xe3-core "
                            "graphics. It matters here because it is the chip Dell "
                            "quoted its battery claims on: up to 27 hours of Netflix "
                            "streaming and 40+ hours of local video, tested with the "
                            "2K LCD and 16 GB. Those are Dell's claims, on Dell's "
                            "test configuration."
                        ),
                        novice=(
                            "This chip has the same arrangement as the 325: four big "
                            "performance cores and four low-power cores on the island. It "
                            "runs faster, with the big cores reaching up to 4.7 GHz "
                            "according to Intel, and it has the same built-in graphics with "
                            "4 Xe3 cores. It matters here because it is the chip Dell used "
                            "for its battery claims: up to 27 hours of streaming Netflix, "
                            "and more than 40 hours of playing video stored on the laptop. "
                            "Dell tested those with the 2K LCD screen and 16 gigabytes of "
                            "memory. They are Dell's claims, measured on Dell's chosen "
                            "configuration."
                        ),
                        expert=(
                            "The 325's 4P + 4 LP E layout, clocked higher (P-cores to 4.7 "
                            "GHz per Intel), 4-Xe3-core graphics. Dell quoted its battery "
                            "claims on it: up to 27 hours of Netflix and 40+ hours of local "
                            "video, with the 2K LCD and 16 GB. Dell's claims, Dell's "
                            "configuration."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="cx7-358h",
                name="Core Ultra X7 358H",
                summary="The top chip: 4P + 8E + 4 LP E, 16 cores, with Arc B390 graphics.",
                details=(
                    L(
                        standard=(
                            "Four P-cores up to 4.8 GHz, two clusters of four "
                            "Darkmont E-cores up to 3.5 GHz, and the four LP E-cores "
                            "at up to 3.3 GHz; 18 MB of L3 on the ring; 25 W "
                            "processor base power, 80 W maximum turbo power, 15 W "
                            "minimum assured power; NPU 5 at 50 TOPS; Arc B390 with "
                            "12 Xe3 cores (all Intel ARK). The E-cores are what a "
                            "compile or an export gains most from. This twin's "
                            "trace is drawn on this chip."
                        ),
                        novice=(
                            "This is the largest of the three chips. It has four big "
                            "performance cores that reach up to 4.8 GHz. It has two groups "
                            "of four efficient cores (E-cores, of the Darkmont design) that "
                            "reach up to 3.5 GHz. And it has the four low-power cores of "
                            "the island, which reach up to 3.3 GHz. The big and efficient "
                            "cores share 18 megabytes of fast working memory called the L3 "
                            "cache, on a shared connection called the ring. Intel gives "
                            "three power figures: 25 watts as the base power, 80 watts as "
                            "the most it may draw in a short burst, and 15 watts as the "
                            "least it is guaranteed to work at. Its part for AI tasks, NPU "
                            "5, is rated at 50 TOPS, a count of trillions of operations per "
                            "second. Its graphics is the Arc B390 with 12 Xe3 cores. All "
                            "of these figures are from Intel's ARK product database. The "
                            "E-cores are what help most when a programmer builds software "
                            "(a compile) or when a finished video or file is being produced "
                            "(an export). The trace in this twin is drawn on this chip."
                        ),
                        expert=(
                            "4 P-cores to 4.8 GHz, two clusters of four Darkmont E-cores to "
                            "3.5 GHz, 4 LP E-cores to 3.3 GHz; 18 MB L3 on the ring; 25 W "
                            "base, 80 W maximum turbo, 15 W minimum assured; NPU 5 at 50 "
                            "TOPS; Arc B390 with 12 Xe3 cores (all Intel ARK). The E-cores "
                            "are what a compile or export gains from. The trace is drawn on "
                            "this chip."
                        ),
                    )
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
                    L(
                        standard=(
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
                        novice=(
                            "Intel Thread Director is a set of measurements the chip takes "
                            "of itself. It tells Windows what kind of work each running "
                            "task is doing, so Windows can choose which core to put it on. "
                            "On this generation of chip, called Panther Lake, a task starts "
                            "on the low-power cores. If it turns out to be too much for "
                            "them, it moves to the efficient cores. It reaches the big "
                            "performance cores only after that. This is from Intel, as "
                            "reported by PCWorld. The low-power cores, the island, are not "
                            "attached to the ring bus, the connection the other cores "
                            "share. So while the island is doing the work, the ring, the "
                            "shared L3 cache and both groups of larger cores can have their "
                            "electricity switched off completely. Engineers call that "
                            "power gating."
                        ),
                        expert=(
                            "Hardware telemetry telling the Windows scheduler what each "
                            "thread is doing. On Panther Lake work starts on the LP "
                            "E-cores, escalates to the E-cores, then the P-cores (Intel, "
                            "via PCWorld). With the island off the ring, the ring, L3 and "
                            "both big-core clusters can be power-gated while it runs."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="power-modes",
                name="Windows power mode",
                summary="Best power efficiency, Balanced or Best performance: how eagerly work escalates.",
                details=(
                    L(
                        standard=(
                            (
                                "The Windows power mode biases how readily work leaves the "
                                "island and how long the chip may hold PL2, "
                                + term("PL2", "the short-term power limit")
                                + ". The twin's trace is a balanced day; a performance mode "
                                "would make the burst shorter and hungrier, an efficiency "
                                "mode longer and cooler. Reviewers' battery results vary by "
                                "more than two to one with mode, brightness and refresh rate, "
                                "which is why any single hours figure needs its conditions "
                                "beside it."
                            )
                        ),
                        novice=(
                            "Windows has a power mode setting. It affects two things. One "
                            "is how easily work is allowed to move off the low-power island "
                            "onto the bigger cores. The other is how long the chip may "
                            "stay at PL2, its limit for short bursts of high power. The "
                            "trace in this twin is a day in the balanced mode. A "
                            "performance mode would make the burst shorter and use more "
                            "power during it. An efficiency mode would make it longer and "
                            "cooler. Reviewers' battery results differ by more than two to "
                            "one depending on the power mode, the screen brightness and how "
                            "often the screen redraws. That is why any single figure for "
                            "hours of battery life needs to have its test conditions stated "
                            "next to it."
                        ),
                        expert=(
                            "The Windows power mode biases how readily work leaves the "
                            "island and how long the chip may hold PL2. The trace is a "
                            "balanced day; performance mode makes the burst shorter and "
                            "hungrier, efficiency mode longer and cooler. Reviewers' "
                            "results vary more than two to one with mode, brightness and "
                            "refresh rate."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="modern-standby",
                name="Modern Standby",
                summary="Phone-like sleep: panel off, Wi-Fi associated, the island waking briefly to sync.",
                details=(
                    L(
                        standard=(
                            (
                                "Modern Standby is "
                                + term("Modern Standby", "Windows' connected sleep state")
                                + ". The screen is off and nearly every power domain is gated, "
                                "but the Wi-Fi stays associated and an LP E-core wakes now "
                                "and then to fetch mail and updates. The twin draws it at "
                                "about 0.15 W for the night, an illustrative figure; real "
                                "standby drain depends heavily on what installed software "
                                "does in those wake-ups."
                            )
                        ),
                        novice=(
                            "Modern Standby is the way Windows sleeps while staying "
                            "connected. The screen is off, and nearly every part of the "
                            "laptop has its power switched off. But the Wi-Fi stays joined "
                            "to the network, and now and then one of the low-power cores "
                            "wakes up to fetch mail and updates. The twin shows this as "
                            "using about 0.15 watts through the night. That figure is "
                            "illustrative. How much a real laptop drains while asleep "
                            "depends heavily on what the programs installed on it do each "
                            "time it wakes."
                        ),
                        expert=(
                            "Windows' connected sleep: screen off, nearly every domain "
                            "gated, Wi-Fi associated, an LP E-core waking periodically for "
                            "mail and updates. Drawn at about 0.15 W overnight "
                            "(illustrative); real drain depends on what software does in "
                            "the wake-ups."
                        ),
                    )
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
                    L(
                        standard=(
                            (
                                "A neural processing unit is "
                                + term("neural processing unit", "a block built for the multiply-and-add arithmetic of neural networks")
                                + ", at far lower energy per operation than a CPU core. TOPS "
                                "(trillions of operations per second) is Intel's peak INT8 "
                                "figure. In the twin's video call it carries the camera "
                                "effects, which is what keeps the call on the island."
                            )
                        ),
                        novice=(
                            "A neural processing unit, or NPU, is a part of the chip made "
                            "for one kind of sum: the multiplying and adding that neural "
                            "networks, the basis of modern AI, are built from. It does each "
                            "of those operations using far less energy than an ordinary "
                            "processor core would. Its speed is given in TOPS, trillions of "
                            "operations per second. The figure Intel quotes is the peak "
                            "rate for a simple number format called INT8. In the video call "
                            "in this twin, the NPU handles the camera effects. That is "
                            "what allows the whole call to stay on the low-power island."
                        ),
                        expert=(
                            "A block for neural-network multiply-and-add at far lower "
                            "energy per operation than a CPU core. TOPS is Intel's peak "
                            "INT8 figure. In the video call it carries the camera effects, "
                            "which keeps the call on the island."
                        ),
                    )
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
                    L(
                        standard=(
                            (
                                "LPDDR5X is "
                                + term("LPDDR5X", "the low-power DRAM family used in phones and thin laptops")
                                + "; it can drop into self-refresh between accesses, which is a "
                                "large share of what idle and standby cost. 7467 MT/s is the "
                                "base configuration's speed (Dell, via Windows Central)."
                            )
                        ),
                        novice=(
                            "LPDDR5X is a low-power kind of memory, the kind used in phones "
                            "and thin laptops. Between uses it can drop into a resting "
                            "state called self-refresh, where it keeps its contents while "
                            "using very little power. That resting power is a large part of "
                            "what a laptop uses when it is idle or asleep. The speed of "
                            "the memory in the basic configuration is 7467 MT/s, according "
                            "to Dell as reported by Windows Central."
                        ),
                        expert=(
                            "Low-power DRAM that drops into self-refresh between accesses, "
                            "a large share of idle and standby cost. 7467 MT/s in the base "
                            "configuration (Dell, via Windows Central)."
                        ),
                    )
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
                    L(
                        standard=(
                            "The panel Dell's battery claims were tested on. "
                            "Variable refresh lets the panel redraw as little as "
                            "once a second when nothing moves, which is how one "
                            "reviewer's browsing test reached 43 hours at 150 nits "
                            "(Hardware Canucks, reported by TweakTown); at standard "
                            "settings Notebookcheck measured about 16.75 hours of "
                            "Wi-Fi browsing on a 358H unit."
                        ),
                        novice=(
                            "This is the screen that Dell used when testing its battery "
                            "claims. It has a variable refresh rate. That means it can "
                            "redraw the picture as rarely as once a second when nothing on "
                            "screen is moving, which saves power. That is how one "
                            "reviewer's web browsing test reached 43 hours with the screen "
                            "at a brightness of 150 nits (Hardware Canucks, as reported by "
                            "TweakTown). At standard settings, Notebookcheck measured about "
                            "16.75 hours of browsing over Wi-Fi on a laptop with the 358H "
                            "chip."
                        ),
                        expert=(
                            "The panel behind Dell's battery claims. Variable refresh down "
                            "to 1 Hz is how one browsing test reached 43 hours at 150 nits "
                            "(Hardware Canucks, via TweakTown); at standard settings "
                            "Notebookcheck measured about 16.75 hours of Wi-Fi browsing on "
                            "a 358H unit."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="oled-28k",
                name="14\" 2.8K tandem OLED",
                summary="Two stacked emitting layers: more brightness per unit of stress, perfect blacks.",
                details=(
                    L(
                        standard=(
                            "Tandem OLED stacks two light-emitting layers so each "
                            "runs less hard for the same brightness. OLED power "
                            "depends on what is on screen (dark content is cheap, "
                            "white pages are not), so it can cost more on a "
                            "document-heavy day and less on a film. The twin's "
                            "platform watts are illustrative either way."
                        ),
                        novice=(
                            "In an OLED screen, every dot makes its own light. A tandem "
                            "OLED has two light-making layers stacked on top of each other, "
                            "so each layer does not have to work as hard to reach the same "
                            "brightness. How much power an OLED uses depends on what it is "
                            "showing. Dark pictures are cheap to show, and white pages are "
                            "not. So it can use more power on a day spent in documents and "
                            "less while watching a film. The power figures for the screen "
                            "and the rest of the laptop in this twin are illustrative in "
                            "either case."
                        ),
                        expert=(
                            "Two stacked emitting layers, each driven less hard for the "
                            "same brightness. OLED power is content-dependent, so it can "
                            "cost more on documents and less on film. Platform watts are "
                            "illustrative either way."
                        ),
                    )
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
                    L(
                        standard=(
                            (
                                "A watt-hour is "
                                + term("watt-hour", "one watt drawn for one hour")
                                + ". At the twin's idle draw of about 3.2 W this pack lasts "
                                "about 22 hours; at a 45 W PL2 burst it lasts about an hour "
                                "and a half. Dell's claim of up to 27 hours of Netflix "
                                "streaming implies an average draw near 2.6 W on its test "
                                "configuration."
                            )
                        ),
                        novice=(
                            "A watt-hour is a measure of stored energy: one watt used for "
                            "one hour. This battery pack holds 70 of them. When the laptop "
                            "in this twin is sitting idle it uses about 3.2 watts, and at "
                            "that rate the pack lasts about 22 hours. During a short burst "
                            "of heavy work at 45 watts, the limit called PL2, the pack "
                            "would last about an hour and a half. Dell claims up to 27 "
                            "hours of streaming Netflix. Working backwards from the 70 "
                            "watt-hours, that means the laptop in Dell's test used about "
                            "2.6 watts on average."
                        ),
                        expert=(
                            "70 Wh: about 22 hours at the twin's 3.2 W idle, about an hour "
                            "and a half at a 45 W PL2 burst. Dell's 27 hours of Netflix "
                            "implies an average near 2.6 W on its test configuration."
                        ),
                    )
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
                    L(
                        standard=(
                            "USB Power Delivery negotiates voltage and current with "
                            "the charger before any real power flows. This twin "
                            "follows the laptop on battery; the plugged-in power "
                            "path, from adapter handshake to charge ramp, is the "
                            "subject of the DellAlienware twin, and PhysicsClient "
                            "models the same burst-then-fade and battery arithmetic "
                            "as an interactive simulator."
                        ),
                        novice=(
                            "The laptop charges through its USB-C sockets using USB Power "
                            "Delivery. With that standard, the laptop and the charger first "
                            "agree on a voltage and a current, and only then does any real "
                            "power flow. This twin follows the laptop while it runs on "
                            "battery. What happens when a laptop is plugged in, from the "
                            "first exchange with the adapter to the build-up of charging, "
                            "is covered by the DellAlienware twin. The PhysicsClient app "
                            "models the same pattern of a short burst that then fades, and "
                            "the same battery sums, as a simulator you can adjust."
                        ),
                        expert=(
                            "USB PD negotiates voltage and current before real power flows. "
                            "This twin is on battery; the plugged-in path, adapter "
                            "handshake to charge ramp, is the DellAlienware twin's, and "
                            "PhysicsClient models the same burst-then-fade and battery "
                            "arithmetic interactively."
                        ),
                    )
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
                    L(
                        standard=(
                            "A thin chassis limits how long the package can hold "
                            "high power: PL2, the short-term limit, lasts tens of "
                            "seconds before PL1, the sustained limit, takes over. "
                            "In the twin the fans run in the boot and the compile "
                            "and nowhere else, because island work produces too "
                            "little heat to need them."
                        ),
                        novice=(
                            "A thin laptop can only get rid of so much heat, and that "
                            "limits how long the chip can run at high power. The chip has "
                            "two power limits. PL2 is the limit for short bursts, and it "
                            "lasts for tens of seconds. Then PL1, the limit the chip can "
                            "keep up for as long as it likes, takes over. In this twin the "
                            "fans run during start-up and during the compile, the step "
                            "where a programmer builds software, and at no other time. Work "
                            "done on the low-power island makes too little heat to need "
                            "them."
                        ),
                        expert=(
                            "A thin chassis bounds time at high power: PL2 holds for tens "
                            "of seconds before PL1 takes over. The fans run in the boot and "
                            "the compile only; island work makes too little heat."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="machine",
        name="Which XPS",
        blurb=(
            "Two XPS laptops share this twin. The day trace and the tour were "
            "built on the XPS 14; the XPS 13 runs the same day on a smaller "
            "pack and a different chip."
        ),
        limits="Where the XPS 13's documents differ. " + " ".join(CONFLICTS),
        region_ids=["battery", "panel"],
        options=[
            CatalogOption(
                id="xps14",
                name="XPS 14 (DA14260)",
                summary="14-inch, 70 Wh, Core Ultra Series 3, three Thunderbolt 4 ports.",
                details=(
                    L(
                        standard=(
                            "The machine the trace is drawn on. Dell claims up "
                            "to 27 hours of Netflix on the Core Ultra 7 355 "
                            "with the 2K LCD at 250 nits, which is an average "
                            "of 2.59 W."
                        ),
                        novice=(
                            "The bigger of the two, and the one this twin's "
                            "day was built around. Dell says it can stream "
                            "Netflix for up to 27 hours with the screen at 250 "
                            "nits. Spread the 70 watt-hour battery over that "
                            "and it uses about 2.59 watts."
                        ),
                        expert="DA14260: 70 Wh / 27 h (355, 2K, 250 nits) = 2.59 W.",
                    )
                ),
            ),
            CatalogOption(
                id="xps13",
                name="XPS 13 (DX13260)",
                summary="13.4-inch, 52 Wh, Core 5 320 or Core Ultra, 1 kg, from $749.99.",
                details=(
                    L(
                        standard=(
                            "Dell claims up to 17 hours of Netflix on the Core "
                            "5 320 with the 2.5K LCD at 150 nits, an average "
                            "of 3.06 W. A Core 5 320 model has two USB 3.2 Gen "
                            "2 ports; a Core Ultra model has two Thunderbolt 4 "
                            "ports. Launch price $699, $749.99 on the product "
                            "page on 2026-12-11."
                        ),
                        novice=(
                            "The smaller, lighter and cheaper one: 1 kg, with "
                            "a 13.4-inch screen. Dell says it streams Netflix "
                            "for up to 17 hours, which works out to about 3.06 "
                            "watts. Which sockets you get depends on the "
                            "processor: the Core 5 model has two ordinary fast "
                            "USB-C ports, and the Core Ultra models have two "
                            "faster Thunderbolt ports. It cost $699 at launch "
                            "and $749.99 when last read."
                        ),
                        expert=(
                            "DX13260: 52 Wh / 17 h (320, 2.5K, 150 nits) = 3.06 "
                            "W. USB 3.2 Gen 2 (320) or TB4 (Ultra). $699 launch, "
                            "$749.99 now."
                        ),
                    )
                ),
            ),
        ],
    ),
]
