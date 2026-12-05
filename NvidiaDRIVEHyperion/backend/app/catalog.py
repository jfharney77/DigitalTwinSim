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

from twinkit.glossary import term

from .leveling import L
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
                details=L(
                    standard=(
                        "The configuration NVIDIA announced on October 28, 2025: "
                        "two DRIVE AGX Thor in-vehicle computers, 14 cameras, "
                        "nine radars, one lidar and 12 ultrasonics, running "
                        "DriveOS. An NVIDIA blog post of September 10, 2026 "
                        "gives the same counts with three lidars; the twin "
                        "keeps the release's one. In September 2026 NVIDIA "
                        "renamed DRIVE Hyperion to NVIDIA Hyperion. NVIDIA says "
                        "the configuration makes any vehicle level 4 "
                        "ready. Level 4, on the SAE scale of driving automation, "
                        "means "
                        + term(
                            "level 4",
                            "the system drives without expecting a human to take over "
                            "inside its approved operating area",
                        )
                        + ". That is "
                        "why the design carries two computers: with no driver "
                        "to fall back on, the fallback has to be on board. "
                        "NVIDIA's own product page calls the compute and "
                        "sensors redundant, and the September 2026 post says "
                        "the design supports fail-operational driving if a "
                        "sensor or compute component fails. NVIDIA does not "
                        "publish how the two computers share or pass control."
                    ),
                    novice=(
                        "This is the set of parts NVIDIA announced on October 28, 2025. "
                        "It has two DRIVE AGX Thor computers that ride in the vehicle, "
                        "14 cameras, nine radars, one lidar (a laser scanner) and 12 "
                        "short-range ultrasonic sensors, and it runs NVIDIA's operating "
                        "system, DriveOS. An NVIDIA blog post of September 10, 2026 "
                        "gives the same numbers but says three lidars. This twin keeps "
                        "the one lidar from the original announcement. In September "
                        "2026 NVIDIA changed the name from DRIVE Hyperion to NVIDIA "
                        "Hyperion. NVIDIA says this set of parts makes any vehicle "
                        "'level 4 ready'. Level 4 comes from a scale of driving "
                        "automation published by the engineering body SAE. It means the "
                        "system does the driving and does not expect a person to take "
                        "over, as long as the vehicle stays inside the area it is "
                        "approved for. That is why the design has two computers. If "
                        "there is no driver to fall back on, the backup has to be in "
                        "the vehicle. NVIDIA's own product page calls the computers and "
                        "the sensors redundant, which means there are spares. The "
                        "September 2026 post says the design can keep driving if a "
                        "sensor or a computer part fails. NVIDIA does not publish how "
                        "the two computers share control or hand it over."
                    ),
                    expert=(
                        "Announced October 28, 2025: two DRIVE AGX Thor, 14 cameras, "
                        "nine radars, one lidar, 12 ultrasonics, DriveOS. A September "
                        "10, 2026 NVIDIA post says three lidars; the twin keeps one. "
                        "Renamed NVIDIA Hyperion in September 2026. 'Level 4 ready' per "
                        "NVIDIA; SAE level 4 has no human fallback inside the ODD, "
                        "hence two computers. NVIDIA calls compute and sensors "
                        "redundant and the design fail-operational, and publishes no "
                        "handover mechanism."
                    ),
                ),
            ),
            CatalogOption(
                id="hyperion-l2",
                name="Hyperion for driver assistance (level 2 and 2+)",
                summary=(
                    "The same architecture scaled down for a vehicle whose "
                    "human driver remains the fallback."
                ),
                details=L(
                    standard=(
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
                    novice=(
                        "NVIDIA says the Hyperion design can be scaled from level 2 "
                        "driver assistance up to level 4. At level 2 the car can steer "
                        "and brake, but a person has to watch the road the whole time "
                        "and take over whenever the system stops. The backup is the "
                        "person. So the requirement this twin models, that the car must "
                        "keep working after a fault with nobody to help, does not apply "
                        "in the same way. The material read for this twin contains no "
                        "NVIDIA parts list for a scaled-down version, so no number of "
                        "computers or sensors is given here."
                    ),
                    expert=(
                        "Hyperion scales from level 2 to level 4 (NVIDIA). At level 2 "
                        "the supervising human is the fallback, so the fail-operational "
                        "requirement modelled here does not apply in the same form. No "
                        "scaled-down parts list was found, so no counts are given."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "Thor is a system-on-a-chip, or SoC. It puts ordinary processor "
                        "cores and a graphics and AI processor of NVIDIA's Blackwell "
                        "generation on one piece of silicon. NVIDIA gives its speed as "
                        "more than 2,000 FP4 teraflops, and also as 1,000 INT8 TOPS, "
                        "which means a thousand trillion calculations a second on 8-bit "
                        "whole numbers. FP4 is a way of storing numbers in 4 bits. So "
                        "the two figures describe the same chip working with two "
                        "different sizes of number. NVIDIA says the chip is built for "
                        "the large AI models that today's driving software uses. On "
                        "safety, the wording needs care. The car industry's safety "
                        "standard, ISO 26262, has grades called ASIL A to D, and D is "
                        "the strictest. The standard grades two separate things. One is "
                        "how carefully a part was designed and developed. The other is "
                        "how well the part catches its own random hardware faults. "
                        "NVIDIA's Halos page says the Thor-X chip is assessed as ASIL D "
                        "conformant, and does not say which of the two that covers. "
                        "NVIDIA's safety document for IGX Thor, an industrial product "
                        "that uses the Thor chip, gives both grades: the development "
                        "process meets ASIL D, and the chip meets ASIL B for random "
                        "hardware faults. NVIDIA's safety report gives the same split "
                        "for the earlier chip, Orin. No NVIDIA document read for this "
                        "twin gives a random-hardware grade for DRIVE AGX Thor by name. "
                        "So it is safest to read the Halos sentence as the grade for "
                        "the development process, unless NVIDIA says otherwise. "
                        "Hardware graded B, used for a job that needs grade D, is one "
                        "reason a design carries two computers."
                    ),
                    expert=(
                        "Blackwell-generation SoC, more than 2,000 FP4 teraflops or "
                        "1,000 INT8 TOPS (NVIDIA), built for transformer and VLA "
                        "models. Halos page: Thor-X assessed ASIL D conformant, part of "
                        "ISO 26262 unstated. The IGX Thor safety brief splits it: "
                        "systematic capability to ASIL D, random hardware integrity "
                        "ASIL B; the safety report gives the same split for Orin. No "
                        "random-hardware grade is published for DRIVE AGX Thor by name, "
                        "so read the Halos sentence as the process grade. ASIL B "
                        "hardware in an ASIL D function is one reason for two "
                        "computers."
                    ),
                ),
            ),
            CatalogOption(
                id="drive-agx-orin",
                name="DRIVE AGX Orin",
                summary=(
                    "The previous generation, which NVIDIA rates at up to "
                    "254 TOPS and which is in production vehicles today."
                ),
                details=L(
                    standard=(
                        "Orin is the computer in most vehicles currently "
                        "shipping on NVIDIA DRIVE. NVIDIA rates it at up to 254 "
                        "TOPS. It is listed here because DriveOS 6.0's ASIL D "
                        "conformance was first reported on Orin, and trade "
                        "press at the time noted the software would need "
                        "assessment again on Thor. Hyperion 10 specifies Thor."
                    ),
                    novice=(
                        "Orin is the computer inside most of the vehicles being sold "
                        "today that use NVIDIA DRIVE. NVIDIA gives its speed as up to "
                        "254 TOPS, which means 254 trillion calculations a second. It "
                        "is listed here for one reason. The safety grade for version "
                        "6.0 of the DriveOS operating system, ASIL D, the strictest "
                        "grade in the car industry's safety standard, was first "
                        "reported for DriveOS running on Orin. The trade press pointed "
                        "out at the time that the software would have to be assessed "
                        "again on Thor. Hyperion 10 specifies Thor."
                    ),
                    expert=(
                        "The computer in most vehicles shipping on NVIDIA DRIVE, up to "
                        "254 TOPS. Listed because DriveOS 6.0's ASIL D conformance was "
                        "first reported on Orin, with trade press noting reassessment "
                        "would be needed on Thor. Hyperion 10 specifies Thor."
                    ),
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
                details=L(
                    standard=(
                        "NVIDIA's release gives the count, 14 high-definition "
                        "cameras, and calls the suite fully qualified, meaning "
                        "NVIDIA has tested these sensors with its computers and "
                        "software so a vehicle maker does not have to. Camera "
                        "resolutions and positions were not in the material "
                        "read for this twin. Cameras degrade in glare, darkness "
                        "and heavy rain, which is the reason for the other "
                        "three sensor types."
                    ),
                    novice=(
                        "NVIDIA's announcement gives the number, 14 high-definition "
                        "cameras. It calls the whole set of sensors fully qualified. "
                        "That means NVIDIA has tested these sensors together with its "
                        "computers and its software, so that a vehicle maker does not "
                        "have to do that testing itself. The material read for this "
                        "twin did not say how sharp the cameras are or where on the "
                        "vehicle they are fitted. Cameras see badly when the sun shines "
                        "straight into them, in the dark and in heavy rain. That is the "
                        "reason the design has three other kinds of sensor."
                    ),
                    expert=(
                        "Fourteen HD cameras in a suite NVIDIA calls fully qualified, "
                        "meaning tested with its computers and software. Resolutions "
                        "and positions were not in the material read. Glare, darkness "
                        "and heavy rain are why there are three other sensor types."
                    ),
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
                details=L(
                    standard=(
                        "Radar's strengths are the camera's weaknesses: it "
                        "works in fog, spray and darkness and measures speed "
                        "directly. Its weakness is resolution. A design that "
                        "pairs sensors with different failure conditions is "
                        "using diversity as its redundancy, and NVIDIA "
                        "describes Hyperion's sensors as diverse. The split "
                        "between long-range and short-range units is not in "
                        "the material read for this twin."
                    ),
                    novice=(
                        "Radar is good at exactly the things cameras are bad at. It "
                        "works in fog, in the spray thrown up by other vehicles and in "
                        "the dark, and it measures directly how fast something is "
                        "approaching. Its weak point is detail: the picture it gives is "
                        "coarse. When a design combines kinds of sensor that fail in "
                        "different conditions, so that one covers for another, the "
                        "variety itself is doing the job of a spare. This is called "
                        "diversity, and NVIDIA describes Hyperion's sensors as diverse. "
                        "The material read for this twin did not say how many of the "
                        "nine radars are long-range and how many are short-range."
                    ),
                    expert=(
                        "Works in fog, spray and darkness and measures closing speed "
                        "directly; weak on resolution. Pairing sensors with different "
                        "failure conditions is diversity used as redundancy, and NVIDIA "
                        "calls Hyperion's sensors diverse. The long-range/short-range "
                        "split is not in the material read."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "A lidar is a scanner that measures distances with pulses of "
                        "laser light. NVIDIA's announcement of October 2025 lists one "
                        "of them, beside 14 cameras and nine radars. An NVIDIA blog "
                        "post of September 10, 2026 says three. This twin draws one. "
                        "The twin's study of faults shows why a single lidar is not a "
                        "part whose failure stops everything. Cameras and radars can "
                        "also see far ahead, so if the lidar is lost there are still "
                        "two kinds of long-range sensor. What the driving software does "
                        "when it loses the lidar has not been published. It might carry "
                        "on, slow down or stop."
                    ),
                    expert=(
                        "One in the October 2025 release; a September 10, 2026 NVIDIA "
                        "post says three; the twin draws one. Not a single point of "
                        "failure in the twin's analysis, since cameras and radars "
                        "remain as long-range types. Software behaviour on lidar loss "
                        "is unpublished."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "The car industry has a standard for the safety of electronics, "
                        "called ISO 26262. It sorts functions into grades called ASIL, "
                        "short for Automotive Safety Integrity Level, from A to D. "
                        "Grade D is for functions that could kill someone if they "
                        "failed. In January 2025 NVIDIA said that version 6.0 of "
                        "DriveOS conforms to ASIL D, with the certificate still to be "
                        "released, and named TÜV SÜD, a German testing company, as the "
                        "assessor. NVIDIA's Halos page now says it is certified ASIL D "
                        "conformant. NVIDIA's safety report says TÜV SÜD certified "
                        "DriveOS 6.0 as conformant with ASIL D standards. Read these "
                        "words with care. They say that an operating system is fit to "
                        "be one part of a function graded D. They do not certify a "
                        "vehicle. And they say nothing about what happens between two "
                        "computers when one of them fails."
                    ),
                    expert=(
                        "ASIL is ISO 26262's A-to-D grading. January 2025: DriveOS 6.0 "
                        "conforms to ASIL D pending certification release (TÜV SÜD). "
                        "Halos page: certified ASIL D conformant; the safety report "
                        "says TÜV SÜD certified it. This certifies an OS as a component "
                        "of an ASIL D function, not a vehicle, and not the handover "
                        "between two computers."
                    ),
                ),
            ),
            CatalogOption(
                id="halos-os",
                name="NVIDIA Halos OS",
                summary=(
                    "A three-layer safety architecture on DriveOS, announced "
                    "in March 2026."
                ),
                details=L(
                    standard=(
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
                    novice=(
                        "NVIDIA describes Halos OS as one safety design in three "
                        "layers. The bottom layer is DriveOS, the operating system that "
                        "has the ASIL D safety grade. On top of it NVIDIA adds safety "
                        "software that sits between the operating system and the "
                        "applications, and safety applications that are ready to "
                        "install. One of those is a classical driving program, built "
                        "from written rules, for active safety. "
                        "It works beside the driving program that is based on "
                        "AI. NVIDIA's announcement notes that products it has announced "
                        "are offered when and if they become available. NVIDIA does not "
                        "say whether Halos OS is the thing that decides between the two "
                        "computers."
                    ),
                    expert=(
                        "A unified three-layer safety architecture on ASIL D-certified "
                        "DriveOS foundations: safety middleware plus deployable safety "
                        "applications, including a classical active-safety stack beside "
                        "the AI one. Offered when and if available. Whether it "
                        "arbitrates between the two computers is not stated."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "DRIVE AV is NVIDIA's own driving software. In January 2025 "
                        "NVIDIA said that TÜV Rheinland, a testing company, had carried "
                        "out an independent safety assessment of it. The assessment was "
                        "made against the requirements for complex electronic systems "
                        "set by UNECE, the United Nations Economic Commission for "
                        "Europe. That is a "
                        "check against a regulation. It is not an ASIL grade, the "
                        "safety grade used by the car industry's own standard, and "
                        "NVIDIA gives no ASIL grade for DRIVE AV in the material read "
                        "here. NVIDIA has also said that Thor is designed to run two "
                        "driving programs side by side: one that is AI from end to end, "
                        "and one proven safety program."
                    ),
                    expert=(
                        "NVIDIA's driving stack. January 2025: independent TÜV "
                        "Rheinland assessment against UNECE requirements for complex "
                        "electronic systems, a regulatory assessment and not an ASIL "
                        "grade; none is given for DRIVE AV. Thor is designed to run an "
                        "end-to-end AI stack and a proven safety stack in parallel."
                    ),
                ),
            ),
            CatalogOption(
                id="alpamayo",
                name="NVIDIA Alpamayo models",
                summary="Reasoning-based driving models with safety monitors on their output.",
                details=L(
                    standard=(
                        "NVIDIA's family of driving models that reason about a "
                        "scene before acting. NVIDIA's Halos page says policy "
                        "evaluation and safety monitors assess the actions "
                        "these models propose. That is a second kind of "
                        "redundancy, a checker beside a planner, and it is "
                        "separate from the two-computer redundancy this twin "
                        "traces."
                    ),
                    novice=(
                        "Alpamayo is NVIDIA's family of driving models that reason "
                        "about what is happening on the road before they act. NVIDIA's "
                        "Halos page says that other software checks the actions these "
                        "models propose. NVIDIA calls that software policy evaluation "
                        "and safety monitors. This is a second kind of backup: a "
                        "checker that sits beside a planner. It is a different thing "
                        "from the backup this twin follows, which is a second whole "
                        "computer."
                    ),
                    expert=(
                        "Reasoning-based driving models. Per the Halos page, policy "
                        "evaluation and safety monitors assess their proposed actions: "
                        "checker-beside-planner redundancy, separate from the "
                        "two-computer redundancy traced here."
                    ),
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
                details=L(
                    standard=(
                        "Granted to NVIDIA for its automotive SoC, platform and "
                        "software engineering processes, by NVIDIA's January "
                        "2025 release. A redundant computer protects against a "
                        "part breaking. It does not protect against both "
                        "computers running the same compromised software, "
                        "which is why cybersecurity sits beside functional "
                        "safety in the list."
                    ),
                    novice=(
                        "ISO 21434 is the car industry's standard for cybersecurity, "
                        "which means protection against attack through software or "
                        "networks. According to NVIDIA's announcement of January 2025, "
                        "the German testing company TÜV SÜD certified the way NVIDIA "
                        "engineers its automotive chips, platforms and software against "
                        "that standard. A second computer protects against a part "
                        "breaking. It does not protect against both computers running "
                        "the same software after an attacker has tampered with it. That "
                        "is why cybersecurity is listed next to functional safety."
                    ),
                    expert=(
                        "TÜV SÜD certification of NVIDIA's automotive SoC, platform and "
                        "software engineering processes (January 2025 release). "
                        "Redundant compute covers a broken part, not the same "
                        "compromised software on both computers."
                    ),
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
                details=L(
                    standard=(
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
                    novice=(
                        "This is the design the trace follows. A channel here means one "
                        "computer together with its own power supply and its own "
                        "connection to the vehicle. Both channels are checked before "
                        "the vehicle is allowed to drive itself. One channel is in "
                        "charge. The other works out the same drive at the same time, "
                        "and its commands are not used. Each one watches the other. "
                        "When the channel in charge develops a fault, the parts that "
                        "steer and brake keep doing what the last good command told "
                        "them, for a short and limited time, and then they follow the "
                        "standby. In the trace that time is 120 milliseconds, against "
                        "an allowance of 200 milliseconds. Both numbers are examples. "
                        "There is no separate device between the computers and the "
                        "vehicle that chooses which one to obey, because such a device "
                        "would be a single part that both depend on. The cost of this "
                        "design is a second computer that works for the entire trip."
                    ),
                    expert=(
                        "The trace's design: both channels verified before engagement, "
                        "one holding authority, the other computing the same drive "
                        "unused, each monitoring the other. On a fault the actuators "
                        "hold the last valid command for a bounded time (120 ms against "
                        "a 200 ms budget, both illustrative), then follow the standby. "
                        "No arbiter, since it would be a common dependency. Cost: a "
                        "second computer working all trip."
                    ),
                ),
            ),
            CatalogOption(
                id="minimal-risk-manoeuvre",
                name="Minimal-risk manoeuvre on the surviving channel",
                summary="With no spare left, the surviving computer stops the vehicle; it does not finish the trip.",
                details=L(
                    standard=(
                        "Regulators and standards bodies use minimal-risk "
                        "manoeuvre for "
                        + term(
                            "minimal-risk manoeuvre",
                            "the controlled stop an automated vehicle performs when "
                            "it can no longer drive normally",
                        )
                        + ", and "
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
                    novice=(
                        "Regulators and standards bodies use two terms here. A "
                        "minimal-risk manoeuvre is the controlled stop that an "
                        "automated vehicle makes when it can no longer drive normally. "
                        "The minimal-risk condition is the stopped state it ends up in. "
                        "The trace allows 45 seconds, as an example, for the vehicle to "
                        "slow down from 90 km/h and reach the hard shoulder at the side "
                        "of the road. NVIDIA's safety report uses the same words. It "
                        "says every NVIDIA driving system has a fallback plan that lets "
                        "the vehicle get itself to a minimal-risk condition, and that "
                        "the condition depends on what has failed and how badly. So a "
                        "stop is one outcome that the documents describe, and not the "
                        "only one. NVIDIA does not say which outcome follows the loss "
                        "of one computer. The trade site Fierce Sensors reported the "
                        "head of NVIDIA's automotive business as saying that a "
                        "redundant system steps in so that a moving vehicle can get to "
                        "a safe stop. That report was read only as a short extract in "
                        "search results, and the page itself could not be opened."
                    ),
                    expert=(
                        "MRM: the controlled stop when normal driving is no longer "
                        "possible; MRC: the stopped state. The trace allows 45 s "
                        "(illustrative) from 90 km/h to the shoulder. NVIDIA's safety "
                        "report: every driving system has a fallback to an MRC, which "
                        "varies with the failure, so a stop is one documented outcome "
                        "and NVIDIA does not say which follows loss of one computer. A "
                        "Fierce Sensors quote to the same effect was read from a search "
                        "excerpt only."
                    ),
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
                details=L(
                    standard=(
                        "The map draws one feed per channel. Vehicles built for "
                        "driverless service generally carry two independent "
                        "low-voltage power networks for this purpose. It is the "
                        "vehicle maker's design, and NVIDIA's published "
                        "material does not describe it."
                    ),
                    novice=(
                        "The map gives each channel, each computer with its "
                        "connections, a power supply of its own. Vehicles built to "
                        "carry passengers with no driver generally have two separate "
                        "low-voltage electrical systems for exactly this purpose, so "
                        "that one electrical fault cannot stop both computers. This "
                        "part of the design belongs to the vehicle maker. The material "
                        "NVIDIA has published does not describe it."
                    ),
                    expert=(
                        "One feed per channel on the map. Driverless vehicles generally "
                        "carry two independent low-voltage networks; this is the "
                        "vehicle maker's design and NVIDIA's published material does "
                        "not describe it."
                    ),
                ),
            ),
            CatalogOption(
                id="redundant-actuators",
                name="Redundant steering and braking",
                summary="Actuators that accept commands from either channel and survive their own single faults.",
                details=L(
                    standard=(
                        "Typically two brake circuits and a steering motor with "
                        "two windings and two controllers. In the twin's model "
                        "these actuators follow whichever channel holds "
                        "authority and hold the last valid command across a "
                        "handover. The twin's single-point-of-failure count "
                        "leaves the actuators out and says so: making them "
                        "redundant is the vehicle maker's job."
                    ),
                    novice=(
                        "Actuators are the parts that physically steer, brake and drive "
                        "the vehicle. For driverless use they are usually built with "
                        "spares inside them: two separate brake circuits, and a "
                        "steering motor that has two sets of windings and two "
                        "controllers. In this twin's model the actuators obey whichever "
                        "channel is in charge, and during a handover they keep doing "
                        "what the last good command told them. When the twin counts the "
                        "parts whose failure alone would stop the vehicle driving "
                        "itself, it leaves the actuators out, and says so. Making them "
                        "redundant is the vehicle maker's job."
                    ),
                    expert=(
                        "Typically two brake circuits and a dual-winding, "
                        "dual-controller steering motor. In the model they follow the "
                        "channel holding authority and hold the last valid command "
                        "across a handover. Excluded from the twin's "
                        "single-point-of-failure count, stated as such: the vehicle "
                        "maker's work."
                    ),
                ),
            ),
        ],
    ),
]
