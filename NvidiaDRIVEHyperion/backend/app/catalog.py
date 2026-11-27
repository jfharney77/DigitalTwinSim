"""Component catalog for the DRIVE Hyperion twin: backend data, not frontend
code, exactly like the other twins. Categories map onto the map's regions
via ``region_ids`` so the UI can light up where an option lives. Copy is
written for a technically skilled reader new to automated-driving platforms:
the vocabulary (SoC, TOPS, ASIL, level 4, minimal-risk manoeuvre) is spelled
out on first use. Figures are NVIDIA's where the sources in anatomy.py give
them and are labelled as NVIDIA's; anything about how the two computers hand
over is this twin's reading and says so.

The categories are ordered along the map, left to right: what senses, what
computes, what runs on it, how the safety claims are assessed, and last the
parts of a fail-operational vehicle that are not in Hyperion at all."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

_THOR = ["thor-a", "thor-b"]
_OS = ["os-a", "os-b"]
_FEED = ["feed-a", "feed-b"]
_LINK = ["link-a", "link-b"]
_SENSORS = ["cameras", "radars", "lidar", "ultrasonics"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="reference-architecture",
        name="Reference architecture",
        blurb=(
            "Hyperion itself: a qualified combination of computers, sensors "
            "and software that a vehicle maker builds to. NVIDIA sells the "
            "design and the computers, not a vehicle."
        ),
        limits="NVIDIA describes one architecture scaling from level 2 driver assistance to level 4",
        region_ids=[*_THOR, *_SENSORS],
        options=[
            CatalogOption(
                id="hyperion-l4",
                name="DRIVE AGX Hyperion 10, level 4 configuration",
                summary=(
                    "Two DRIVE AGX Thor computers and 36 exterior sensors, "
                    "the configuration the map draws."
                ),
                details=(
                    "The configuration NVIDIA announced on October 28, 2025: "
                    "two DRIVE AGX Thor in-vehicle computers, 14 cameras, "
                    "nine radars, one lidar and 12 ultrasonics, running "
                    "DriveOS. An NVIDIA blog post of September 10, 2026 "
                    "gives the same counts with three lidars; the twin "
                    "keeps the release's one. In September 2026 NVIDIA "
                    "renamed DRIVE Hyperion to NVIDIA Hyperion. NVIDIA says "
                    "the configuration makes any vehicle level 4 "
                    "ready. Level 4, on the SAE scale of driving automation, "
                    "means the system drives without expecting a human to "
                    "take over inside its approved operating area. That is "
                    "why the design carries two computers: with no driver "
                    "to fall back on, the fallback has to be on board. "
                    "NVIDIA's own product page calls the compute and "
                    "sensors redundant, and the September 2026 post says "
                    "the design supports fail-operational driving if a "
                    "sensor or compute component fails. NVIDIA does not "
                    "publish how the two computers share or pass control."
                ),
            ),
            CatalogOption(
                id="hyperion-l2",
                name="Hyperion for driver assistance (level 2 and 2+)",
                summary=(
                    "The same architecture scaled down for a vehicle whose "
                    "human driver remains the fallback."
                ),
                details=(
                    "NVIDIA describes Hyperion as scaling from level 2 "
                    "driver assistance to level 4. At level 2 the human "
                    "supervises at all times and takes over when the system "
                    "stops; the fallback is a person, so the fail-operational "
                    "requirement this twin models does not apply in the "
                    "same form. NVIDIA does not publish a parts list for a "
                    "scaled-down configuration in the material read for "
                    "this twin, so no computer or sensor count is given "
                    "here."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="compute",
        name="In-vehicle computers",
        blurb=(
            "The DRIVE AGX computer in each control channel. Hyperion 10 "
            "specifies two of the Thor generation."
        ),
        limits="Two per vehicle in the level 4 configuration",
        region_ids=_THOR,
        options=[
            CatalogOption(
                id="drive-agx-thor",
                name="DRIVE AGX Thor",
                summary=(
                    "NVIDIA's current automotive computer, on the Blackwell "
                    "architecture, rated by NVIDIA at more than 2,000 FP4 "
                    "teraflops."
                ),
                details=(
                    "A system-on-a-chip (SoC) combining processor cores with "
                    "a Blackwell-generation graphics and AI accelerator. "
                    "NVIDIA's figure is more than 2,000 FP4 teraflops, which "
                    "it also gives as 1,000 INT8 TOPS, trillions of 8-bit "
                    "integer operations per second. FP4 is a 4-bit "
                    "floating-point format, so the two figures describe the "
                    "same silicon at different numeric precisions. NVIDIA "
                    "says the chip is built for transformer and "
                    "vision-language-action models, the large neural "
                    "networks current driving software uses. On safety, "
                    "NVIDIA's Halos page states that the Thor-X SoC is "
                    "assessed as ASIL D conformant, without saying which "
                    "part of ISO 26262 that covers. The standard grades "
                    "two things separately: how carefully a part was "
                    "developed (systematic faults) and how well it detects "
                    "its own random hardware faults. NVIDIA's functional "
                    "safety brief for IGX Thor, an industrial product on "
                    "the Thor SoC, gives both: the development process is "
                    "compliant up to ASIL D, and the Thor SoC meets the "
                    "random hardware integrity requirements of ASIL B. "
                    "NVIDIA's safety report gives the same split for the "
                    "previous chip, Orin. No NVIDIA document read for this "
                    "twin gives a random-hardware grade for DRIVE AGX Thor "
                    "by name, so read the Halos sentence as the process "
                    "grade unless NVIDIA says otherwise. ASIL B hardware "
                    "in an ASIL D function is one reason a design carries "
                    "two computers."
                ),
            ),
            CatalogOption(
                id="drive-agx-orin",
                name="DRIVE AGX Orin",
                summary=(
                    "The previous generation, which NVIDIA rates at up to "
                    "254 TOPS and which is in production vehicles today."
                ),
                details=(
                    "Orin is the computer in most vehicles currently "
                    "shipping on NVIDIA DRIVE. NVIDIA rates it at up to 254 "
                    "TOPS. It is listed here because DriveOS 6.0's ASIL D "
                    "conformance was first reported on Orin, and trade "
                    "press at the time noted the software would need "
                    "assessment again on Thor. Hyperion 10 specifies Thor."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cameras",
        name="Cameras",
        blurb="The primary input to the driving models: 14 exterior cameras around the vehicle.",
        limits="14 in Hyperion 10; makes and models are set by NVIDIA's qualified sensor list",
        region_ids=["cameras"],
        options=[
            CatalogOption(
                id="surround-cameras",
                name="Fourteen high-definition exterior cameras",
                summary="Full surround vision at several focal lengths.",
                details=(
                    "NVIDIA's release gives the count, 14 high-definition "
                    "cameras, and calls the suite fully qualified, meaning "
                    "NVIDIA has tested these sensors with its computers and "
                    "software so a vehicle maker does not have to. Camera "
                    "resolutions and positions were not in the material "
                    "read for this twin. Cameras degrade in glare, darkness "
                    "and heavy rain, which is the reason for the other "
                    "three sensor types."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="radar",
        name="Radar",
        blurb="Nine radars that measure range and closing speed directly, in any weather.",
        limits="9 in Hyperion 10",
        region_ids=["radars"],
        options=[
            CatalogOption(
                id="surround-radar",
                name="Nine radars",
                summary="Long-range and corner radars covering the full circle.",
                details=(
                    "Radar's strengths are the camera's weaknesses: it "
                    "works in fog, spray and darkness and measures speed "
                    "directly. Its weakness is resolution. A design that "
                    "pairs sensors with different failure conditions is "
                    "using diversity as its redundancy, and NVIDIA "
                    "describes Hyperion's sensors as diverse. The split "
                    "between long-range and short-range units is not in "
                    "the material read for this twin."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="lidar-ultrasonic",
        name="Lidar and ultrasonics",
        blurb=(
            "One lidar for a precise three-dimensional view ahead, and 12 "
            "ultrasonic sensors for the last few metres."
        ),
        limits="1 lidar and 12 ultrasonics in Hyperion 10",
        region_ids=["lidar", "ultrasonics"],
        options=[
            CatalogOption(
                id="lidar-single",
                name="One lidar",
                summary="A laser scanner that returns a cloud of measured points.",
                details=(
                    "There is one in NVIDIA's October 2025 release, where "
                    "there are 14 cameras and nine radars. An NVIDIA blog "
                    "post of September 10, 2026 says three; the twin draws "
                    "one. The twin's fault analysis shows why one is "
                    "not a single point of failure: cameras and radars are "
                    "also long-range sensors, so its loss leaves two "
                    "long-range types. What the driving software does on "
                    "losing the lidar, whether it continues, slows or "
                    "stops, is not published."
                ),
            ),
            CatalogOption(
                id="ultrasonic-ring",
                name="Twelve ultrasonics",
                summary="Short-range sensors around the bumpers for parking and close objects.",
                details=(
                    "Ultrasonic sensors measure a few metres with sound. "
                    "They are part of the suite and cannot stand in for "
                    "the long-range sensors. The twin's model says so "
                    "explicitly: with only ultrasonics alive, no channel "
                    "can drive."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="operating-system",
        name="Operating system",
        blurb=(
            "The safety-assessed software layer between the Thor hardware "
            "and the driving software."
        ),
        limits="One instance per computer",
        region_ids=_OS,
        options=[
            CatalogOption(
                id="driveos",
                name="NVIDIA DriveOS",
                summary=(
                    "The operating system for DRIVE AGX, which NVIDIA "
                    "states is certified ASIL D conformant in version 6.0."
                ),
                details=(
                    "ASIL, Automotive Safety Integrity Level, is the "
                    "grading of the ISO 26262 functional-safety standard, "
                    "from A to D, with D for functions whose failure could "
                    "kill. In January 2025 NVIDIA said DriveOS 6.0 conforms "
                    "to ASIL D pending certification release, listing it "
                    "with the work of TÜV SÜD, a German test house. "
                    "NVIDIA's Halos page now says it is certified ASIL D "
                    "conformant, and NVIDIA's safety report says TÜV SÜD "
                    "certified DriveOS 6.0 as conformant with ASIL D "
                    "standards. Read the wording "
                    "with care. It certifies an operating system as fit to "
                    "be a component of an ASIL D function. It does not "
                    "certify a vehicle, and it says nothing about what "
                    "happens between two computers when one fails."
                ),
            ),
            CatalogOption(
                id="halos-os",
                name="NVIDIA Halos OS",
                summary=(
                    "A three-layer safety architecture on DriveOS, announced "
                    "in March 2026."
                ),
                details=(
                    "NVIDIA describes Halos OS as a unified, three-layer "
                    "safety architecture built on ASIL D-certified DriveOS "
                    "foundations, adding safety middleware and deployable "
                    "safety applications, including a classical driving "
                    "stack for active safety that complements the AI-based "
                    "one. NVIDIA's release notes that announced products "
                    "are offered when and if available. Whether Halos OS "
                    "is what arbitrates between the two computers is not "
                    "stated."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="driving-software",
        name="Driving software",
        blurb=(
            "The stack that turns sensor data into steering and braking "
            "commands. Hyperion is open to NVIDIA's own or a partner's."
        ),
        limits="NVIDIA calls the platform modular and able to host compatible driving software",
        region_ids=_OS,
        options=[
            CatalogOption(
                id="drive-av",
                name="NVIDIA DRIVE AV",
                summary="NVIDIA's own full driving stack.",
                details=(
                    "NVIDIA's driving software. In January 2025 NVIDIA said "
                    "TÜV Rheinland had performed an independent safety "
                    "assessment of DRIVE AV against United Nations "
                    "Economic Commission for Europe (UNECE) requirements "
                    "for complex electronic systems. That is an assessment "
                    "against a regulation, not an ASIL grade, and NVIDIA "
                    "gives no ASIL for DRIVE AV in the material read here. "
                    "NVIDIA has also said Thor is designed to run an "
                    "end-to-end AI driving stack and a proven safety stack "
                    "in parallel."
                ),
            ),
            CatalogOption(
                id="alpamayo",
                name="NVIDIA Alpamayo models",
                summary="Reasoning-based driving models with safety monitors on their output.",
                details=(
                    "NVIDIA's family of driving models that reason about a "
                    "scene before acting. NVIDIA's Halos page says policy "
                    "evaluation and safety monitors assess the actions "
                    "these models propose. That is a second kind of "
                    "redundancy, a checker beside a planner, and it is "
                    "separate from the two-computer redundancy this twin "
                    "traces."
                ),
            ),
            CatalogOption(
                id="partner-stack",
                name="A partner's driving stack",
                summary="Third-party level 4 software running on Hyperion hardware.",
                details=(
                    "NVIDIA lists level 4 software companies building on "
                    "the platform, among them Wayve, Nuro, Momenta, "
                    "Pony.ai, WeRide, Avride and May Mobility, and in "
                    "trucking Aurora, Volvo Autonomous Solutions and "
                    "Waabi. In March 2026 NVIDIA said Nissan's level 4 "
                    "programme on Hyperion is powered by Wayve software. A "
                    "partner that supplies the driving stack also decides "
                    "the fallback behaviour, which is one more reason the "
                    "handover in this twin is a model, not a specification."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="safety-assessment",
        name="Safety assessment",
        blurb=(
            "Who has checked what. The statements cover processes, an "
            "operating system and a chip; none of them is a vehicle "
            "approval."
        ),
        limits="Vehicle-level certification belongs to the vehicle maker and its regulators",
        region_ids=[*_THOR, *_OS],
        options=[
            CatalogOption(
                id="halos-system",
                name="NVIDIA Halos",
                summary="NVIDIA's name for its full safety system, from data centre to vehicle.",
                details=(
                    "Halos gathers NVIDIA's safety work under one name: "
                    "safety-assessed chips and operating system, simulation "
                    "and validation tools, and the processes behind them. "
                    "NVIDIA says TÜV SÜD certified its core hardware and "
                    "software process to ASIL D, and that platform safety "
                    "combines Hyperion's redundant architecture with DRIVE "
                    "AGX hardware protections."
                ),
            ),
            CatalogOption(
                id="halos-lab",
                name="Halos AI Systems Inspection Lab",
                summary=(
                    "An NVIDIA-run inspection body, accredited by ANAB, "
                    "that reviews how partners integrate NVIDIA's safety "
                    "elements."
                ),
                details=(
                    "NVIDIA said in January 2025 that it was accredited by "
                    "ANAB, the ANSI National Accreditation Board, to "
                    "inspect partners' safety and cybersecurity work, under "
                    "the lab's first name, the DRIVE AI Systems Inspection "
                    "Lab. NVIDIA's Halos page says ANAB accredited the "
                    "Halos AI Systems Inspection Lab as an ISO/IEC 17020 "
                    "inspection body. NVIDIA's October 2025 release names "
                    "AUMOVIO, Bosch, Nuro and Wayve among the inaugural "
                    "members. An inspection of this kind reviews how a "
                    "partner's product integrates with NVIDIA's platform; "
                    "it is not a certificate for a finished vehicle. ANSI "
                    "published a further announcement about the lab on "
                    "June 22, 2026; that page could not be opened and is "
                    "known here only from a search excerpt, so what it "
                    "added is not stated."
                ),
            ),
            CatalogOption(
                id="iso-21434",
                name="ISO 21434 cybersecurity process certification",
                summary="TÜV SÜD's certification of NVIDIA's automotive engineering processes for cybersecurity.",
                details=(
                    "Granted to NVIDIA for its automotive SoC, platform and "
                    "software engineering processes, by NVIDIA's January "
                    "2025 release. A redundant computer protects against a "
                    "part breaking. It does not protect against both "
                    "computers running the same compromised software, "
                    "which is why cybersecurity sits beside functional "
                    "safety in the list."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="handover",
        name="Redundancy and handover",
        blurb=(
            "What the second computer does and how control passes to it. "
            "NVIDIA publishes that the compute is redundant, that the "
            "design supports fail-operational driving, and that a level 4 "
            "system must reach a minimal-risk condition after a failure. "
            "It publishes no mechanism; this category is the twin's model."
        ),
        limits="Mechanism unpublished by NVIDIA; every option here is the twin's reading",
        region_ids=["crosscheck", *_LINK],
        options=[
            CatalogOption(
                id="hot-standby",
                name="Hot standby with cross-check",
                summary=(
                    "The second computer runs the whole drive in parallel "
                    "and takes authority when the first goes silent."
                ),
                details=(
                    "The design the trace follows. Both channels are "
                    "verified before the vehicle may drive itself. One "
                    "holds authority; the other computes the same drive and "
                    "its commands go unused. Each watches the other. When "
                    "the driving channel faults, the actuators hold the "
                    "last valid command for a short, bounded time, 120 ms "
                    "in the trace against a 200 ms budget, both "
                    "illustrative, and then follow the standby. There is "
                    "no arbiter between the computers and the vehicle, "
                    "because an arbiter would be one part both depend on. "
                    "The cost is a second computer working for the whole "
                    "trip."
                ),
            ),
            CatalogOption(
                id="minimal-risk-manoeuvre",
                name="Minimal-risk manoeuvre on the surviving channel",
                summary="With no spare left, the surviving computer stops the vehicle; it does not finish the trip.",
                details=(
                    "Regulators and standards bodies use minimal-risk "
                    "manoeuvre for the controlled stop an automated vehicle "
                    "performs when it can no longer drive normally, and "
                    "minimal-risk condition for the stopped state it "
                    "reaches. The trace allows 45 seconds, illustrative, to "
                    "slow from 90 km/h and reach the shoulder. NVIDIA's "
                    "safety report uses the same vocabulary: every NVIDIA "
                    "driving system includes a fallback strategy that lets "
                    "the vehicle return to a minimal-risk condition "
                    "independently, and minimal-risk conditions vary with "
                    "the type and extent of the failure. So a stop is one "
                    "documented outcome, not the only one; NVIDIA does not "
                    "say which follows the loss of one computer. NVIDIA's "
                    "automotive lead was reported by Fierce Sensors as "
                    "saying a redundant system steps in so a moving "
                    "vehicle can get to a safe stop; that report was read "
                    "from a search excerpt and the page could not be "
                    "opened."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="vehicle-side",
        name="The vehicle's own redundancy",
        blurb=(
            "Power, steering and braking. A second computer is useless "
            "without a second way to power it and a second way to act on "
            "what it says. None of this is in Hyperion."
        ),
        limits="Designed and certified by the vehicle maker",
        region_ids=[*_FEED, "actuation"],
        options=[
            CatalogOption(
                id="dual-power",
                name="Two independent low-voltage supplies",
                summary="A separate power feed for each computer, so one electrical fault cannot stop both.",
                details=(
                    "The map draws one feed per channel. Vehicles built for "
                    "driverless service generally carry two independent "
                    "low-voltage power networks for this purpose. It is the "
                    "vehicle maker's design, and NVIDIA's published "
                    "material does not describe it."
                ),
            ),
            CatalogOption(
                id="redundant-actuators",
                name="Redundant steering and braking",
                summary="Actuators that accept commands from either channel and survive their own single faults.",
                details=(
                    "Typically two brake circuits and a steering motor with "
                    "two windings and two controllers. In the twin's model "
                    "these actuators follow whichever channel holds "
                    "authority and hold the last valid command across a "
                    "handover. The twin's single-point-of-failure count "
                    "leaves the actuators out and says so: making them "
                    "redundant is the vehicle maker's job."
                ),
            ),
        ],
    ),
]
