"""Architecture-map data: NVIDIA DRIVE Hyperion, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized; favor a correct mental model over a wiring diagram (project scope
guardrail).

The view is a logical map, not a picture of a car. Sensing is on the left,
the vehicle's own steering and brakes are on the right, and between them
run two control channels drawn as two identical lanes. A channel is one
DRIVE AGX Thor computer with its own power feed, its own copy of DriveOS
and the driving software, and its own command path to the vehicle. The four
sensor groups are tall strips that reach both lanes, because both computers
see the road. Between the lanes sits one small block: the cross-check by
which each channel watches the other.

The geometry is the lesson, and tests pin it: everything a channel needs in
order to hold authority sits inside that channel's lane; the two lanes are
identical; nothing stands between the computers and the vehicle that both
channels must pass through; and removing any one region still leaves a
complete path from the road to the brakes.

What is NVIDIA's and what is this twin's: the two computers, the sensor
counts, DriveOS and the safety statements are NVIDIA's and are sourced
below. The separate power feeds, the separate command paths, the cross-check
and the absence of an arbiter are this twin's reading of "redundant
compute"; NVIDIA publishes no wiring for them. NVIDIA does publish the goal:
its September 2026 post says the redundant design "supports fail-operational
driving if a sensor or compute component fails", and its safety report says a
level 3 or 4 system must reach a minimal-risk condition after a failure.
"""

from __future__ import annotations

from .leveling import L
from .models import Photo, SourceLink, Stat, VehicleAnatomy, VehicleRegion

# Photographs of real parts, attached to the regions they illustrate. Local
# files under frontend/public/photos, fetched and locked by
# scripts/fetch_images.py (images.json, photos.lock.json); url, caption and
# credit are literals copied from the lock.
PHOTO_ROOF_LIDAR_VOLVO_EX90 = Photo(
    url="/photos/roof-lidar-volvo-ex90-1600.webp",
    caption=(
        "A lidar above the windscreen of a Volvo EX90 (made by Luminar). An "
        "example of the sensor type on a production car; it is not a picture "
        "of the Hyperion reference sensor set."
    ),
    credit="Ciggsaftrcryi · CC0 · Wikimedia Commons",
)
PHOTO_DRIVE_PX_2015 = Photo(
    url="/photos/drive-px-2015-1600.webp",
    caption=(
        "Not a DRIVE AGX Thor: NVIDIA DRIVE PX, the first computer in the "
        "DRIVE line, shown by NVIDIA at Computex in 2015, with two Tegra X1 "
        "processors on one board. Hyperion's two Thor computers are its "
        "descendants."
    ),
    credit="NVIDIA Taiwan · CC BY 2.0 · Wikimedia Commons",
)

# The only shipped visual is a self-contained schematic drawn for this
# project, not an NVIDIA product image, with an honest credit line.
MAP_ILLO = Photo(
    url="/hyperion-channels.svg",
    caption=(
        "Two control channels, schematically: each sensor group reaches "
        "both computers, each computer has its own path to the vehicle, "
        "and nothing sits between them that both must pass through."
    ),
    credit="Schematic illustration by this project, not an NVIDIA product image",
)

CHANNELS = ["a", "b"]

#: Top edge of each channel's lane and the lane height, in map units.
LANE_Y = {"a": 4.0, "b": 28.0}
LANE_H = 18.0
#: The tall strips run from the top of lane A to the bottom of lane B.
SPAN_Y = LANE_Y["a"]
SPAN_H = LANE_Y["b"] + LANE_H - LANE_Y["a"]

#: NVIDIA's published sensor counts for DRIVE AGX Hyperion 10 (October 2025
#: release): region id -> number of units. An NVIDIA blog post of September
#: 10, 2026 gives three lidars for Hyperion 10 where the release gives one;
#: the map keeps the release's count and the lidar's description says so.
SENSOR_COUNTS = {"cameras": 14, "radars": 9, "lidar": 1, "ultrasonics": 12}

_FEED_DESC = (
    "This channel's power feed from the vehicle. A computer that shares its "
    "supply with its backup is not a backup: one blown fuse would stop "
    "both. So the map gives each channel its own feed. This is the twin's "
    "reading and it is the vehicle maker's part to build: NVIDIA's "
    "published material says Hyperion has redundant compute and does not "
    "publish how a vehicle powers it. A production vehicle built for "
    "driverless operation normally carries two independent low-voltage "
    "supplies for this reason."
)

_THOR_DESC = (
    "One NVIDIA DRIVE AGX Thor in-vehicle computer. Thor is a system-on-a-"
    "chip (SoC: processor cores, graphics and AI accelerators on one piece "
    "of silicon) built on NVIDIA's Blackwell architecture. NVIDIA rates each "
    "at more than 2,000 FP4 teraflops, which it also states as 1,000 INT8 "
    "TOPS (trillions of operations per second on 8-bit integers, the usual "
    "yardstick for running neural networks). Hyperion carries two. NVIDIA "
    "says its Thor-X SoC is assessed as ASIL D conformant; ASIL is the "
    "Automotive Safety Integrity Level of the ISO 26262 standard, and D is "
    "its strictest grade. That sentence does not say which part of the "
    "standard it covers. NVIDIA's safety brief for IGX Thor, an industrial "
    "product on the same chip, splits the grade: the development process "
    "meets ASIL D, and the Thor SoC meets ASIL B for random hardware "
    "faults. The two computers are drawn identical because "
    "they are the same part. Which one drives, and what the other does "
    "meanwhile, is not published; the twin models the second as a hot "
    "standby that computes the same drive in parallel."
)

_OS_DESC = (
    "The software on this computer: NVIDIA DriveOS, the operating system "
    "for DRIVE AGX, and the driving software above it. NVIDIA calls DriveOS "
    "safety-certified and states that DriveOS 6.0 is certified ASIL D "
    "conformant by TÜV SÜD, a German test house. In March 2026 NVIDIA "
    "announced Halos OS, a three-layer safety architecture built on DriveOS "
    "that adds safety middleware and a classical, rule-based driving stack "
    "beside the AI one. A channel's software also checks itself: NVIDIA "
    "counts more than 22,000 platform safety monitors. Whether the two "
    "computers run identical software or deliberately different software "
    "is not published. The trace's fault is detected here, by the "
    "channel's own monitors and by its neighbour."
)

_LINK_DESC = (
    "This channel's command path to the vehicle: the network connection "
    "over which its steering, braking and acceleration requests travel. "
    "Each channel has its own, and the map puts nothing between the two "
    "paths and the vehicle that both must cross. A single box choosing "
    "between the computers would be a part whose failure stops both. In the "
    "twin's model the vehicle's actuators accept commands from either path "
    "and follow whichever channel currently holds authority. NVIDIA does "
    "not publish this wiring; a vehicle maker designs it."
)


def _sensor_desc(what: str) -> str:
    return (
        f"{what} Every sensor group is drawn across both lanes because both "
        "computers see the road. How NVIDIA's reference design divides or "
        "duplicates sensor connections between the two computers is not "
        "published; the map's reading is that each group reaches both."
    )


def _lane(ch: str) -> list[VehicleRegion]:
    y = LANE_Y[ch]
    name = ch.upper()
    return [
        VehicleRegion(
            id=f"feed-{ch}", kind="feed", label=f"Power feed {name}",
            x=27, y=y, w=8, h=LANE_H, description=_FEED_DESC,
        ),
        VehicleRegion(
            id=f"thor-{ch}", kind="compute", label=f"DRIVE AGX Thor · {name}",
            x=37, y=y, w=22, h=LANE_H, description=_THOR_DESC,
        ),
        VehicleRegion(
            id=f"os-{ch}", kind="software", label=f"DriveOS + stack · {name}",
            x=61, y=y, w=13, h=LANE_H, description=_OS_DESC,
        ),
        VehicleRegion(
            id=f"link-{ch}", kind="link", label=f"Command path {name}",
            x=76, y=y, w=9, h=LANE_H, description=_LINK_DESC,
        ),
    ]


ANATOMY = VehicleAnatomy(
    id="drive-hyperion",
    name="NVIDIA DRIVE Hyperion · two computers, one vehicle",
    vendor="NVIDIA",
    form_factor="Reference architecture: 2 DRIVE AGX Thor computers and 36 exterior sensors",
    generation="DRIVE AGX Hyperion 10 (Thor, Blackwell architecture), DriveOS",
    year=2025,
    width=100,
    height=50,
    overview=L(
        novice=(
            "This is NVIDIA's blueprint for the electronics of a self-driving "
            "car. NVIDIA does not build the car. It publishes a design, "
            "called DRIVE Hyperion, that car makers copy: which computers to "
            "fit, which sensors, and what software runs on them. The "
            "blueprint has two computers, not one, and 36 sensors of four "
            "different kinds: cameras, radars, a laser scanner called a "
            "lidar, and short-range ultrasonic sensors like the ones that "
            "beep when you park. The reason for the doubling is simple. A "
            "laptop that freezes can be restarted. A car at motorway speed "
            "cannot wait half a minute for its computer to come back. So "
            "the second computer is already running, already watching the "
            "road, and ready to take over. In the picture, each computer "
            "sits in its own lane with its own power and its own wire to "
            "the brakes and steering. Nothing in the middle is shared, "
            "because a shared part could stop both at once. When one "
            "computer fails, the other does not finish the journey. It "
            "brings the car to a safe stop. That is the promise, and this "
            "page shows how it is kept."
        ),
        plain=(
            "DRIVE Hyperion is NVIDIA's reference design for an automated "
            "vehicle's computers and sensors. Vehicle makers build to it; "
            "NVIDIA does not build the vehicle. The current design has two "
            "DRIVE AGX Thor computers and 36 exterior sensors: 14 cameras, "
            "9 radars, 1 lidar (a laser scanner) and 12 ultrasonics. It "
            "runs NVIDIA's DriveOS operating system. NVIDIA describes the "
            "compute and sensors as redundant. The map shows what that "
            "means for a vehicle that cannot restart at speed: two control "
            "channels, each with its own computer, power feed, software and "
            "command path to the steering and brakes. One drives while the "
            "other computes the same drive in parallel. If the driving "
            "channel fails, the other takes over and brings the vehicle to "
            "a controlled stop. How the two computers hand over is not "
            "published by NVIDIA; that part is this twin's model."
        ),
        standard=(
            "DRIVE Hyperion is NVIDIA's reference architecture for automated "
            "vehicles: a qualified set of in-vehicle computers, sensors and "
            "software that a vehicle maker builds to. The configuration "
            "NVIDIA announced in October 2025, DRIVE AGX Hyperion 10, has "
            "two DRIVE AGX Thor computers, each rated by NVIDIA at more "
            "than 2,000 FP4 teraflops (1,000 INT8 TOPS), with 14 cameras, "
            "9 radars, 1 lidar and 12 ultrasonics, running DriveOS. NVIDIA "
            "says the design makes a vehicle ready for level 4 driving, "
            "meaning no human is expected to take over, and that its "
            "redundant compute, sensors and functional safety mechanisms "
            "meet ISO 26262 ASIL D requirements (ASIL, Automotive Safety "
            "Integrity Level, D being the strictest). Those are NVIDIA's "
            "statements about its parts and processes; the finished vehicle "
            "is the vehicle maker's to certify. This twin's one idea is "
            "what the redundancy is for. A vehicle with no driver cannot "
            "reboot at speed, so it must stay controllable through a "
            "fault, a property engineers call fail-operational. NVIDIA "
            "uses the word too: a September 2026 NVIDIA post says the "
            "redundant compute and sensing design supports fail-operational "
            "driving if a sensor or compute component fails. The map draws two identical "
            "control channels with nothing shared between them, and the "
            "trace faults the one that is driving. The other is already "
            "computing, takes authority after a short gap that the trace "
            "counts, and performs a minimal-risk manoeuvre: it stops the "
            "vehicle safely, it does not finish the trip. NVIDIA's safety "
            "report says a level 3 or 4 system must keep operating safely "
            "and reach a minimal-risk condition after a failure, and that "
            "the condition varies with the type and extent of the failure. "
            "It does not publish how the two computers hand over, how long "
            "that takes, or which condition a compute fault leads to; the "
            "handover and the stop shown here are the twin's reading. Compare the "
            "DellPowerEdgeC6600 twin, where a faulted sled's neighbours "
            "never notice, and the DellProRugged14 twin, which also never "
            "turns off."
        ),
        technical=(
            "DRIVE AGX Hyperion 10: 2x DRIVE AGX Thor (Blackwell; NVIDIA: "
            ">2,000 FP4 TFLOPS / 1,000 INT8 TOPS each), 14 cameras, 9 "
            "radars, 1 lidar, 12 ultrasonics, DriveOS (6.0 stated ASIL D "
            "conformant, TÜV SÜD), Halos OS three-layer safety architecture "
            "announced March 2026. NVIDIA: redundant compute, sensors and "
            "safety mechanisms meet ISO 26262 ASIL D; Thor-X SoC assessed "
            "ASIL D conformant. Vehicle-level certification is the OEM's. "
            "NVIDIA (September 2026): the design supports fail-operational "
            "driving on a sensor or compute fault; safety report: L3/L4 "
            "must reach a minimal-risk condition, which varies with the "
            "failure. NVIDIA's IGX Thor brief: process ASIL D, Thor SoC "
            "random hardware integrity ASIL B. A September 2026 NVIDIA post "
            "gives three lidars where the October 2025 release gives one. "
            "Unpublished: sensor fan-out per computer, power topology, "
            "authority arbitration, handover time, which minimal-risk "
            "condition follows a compute fault. "
            "Modelled here as 1oo2 hot standby: two symmetric channels "
            "(feed, SoC, software, command path), cross-monitoring, no "
            "central arbiter, actuators hold the last valid command across "
            "the gap, surviving channel executes a minimal-risk manoeuvre."
        ),
        expert=(
            "2x Thor, 14 cam / 9 radar / 1 lidar / 12 USS, DriveOS. Twin "
            "models 1oo2 hot standby, no arbiter, bounded command-hold gap, "
            "MRM on the survivor. Arbitration and timing are unpublished."
        ),
    ),
    photo=MAP_ILLO,
    regions=[
        VehicleRegion(
            id="cameras", kind="camera", label="14 cameras",
            x=2, y=SPAN_Y, w=5, h=SPAN_H,
            description=_sensor_desc(
                "The 14 high-definition exterior cameras of NVIDIA's "
                "Hyperion 10 sensor suite. Cameras read lane markings, "
                "signs, lights and the shape of everything around the "
                "vehicle, and they are the main input to the driving "
                "models. They see poorly in glare, darkness and heavy rain, "
                "which is why they are not the only kind of sensor."
            ),
        ),
        VehicleRegion(
            id="radars", kind="radar", label="9 radars",
            x=8, y=SPAN_Y, w=5, h=SPAN_H,
            description=_sensor_desc(
                "The nine radars. Radar measures distance and closing speed "
                "directly with radio waves and keeps working in rain, fog "
                "and darkness, where cameras struggle. Its picture is "
                "coarse. A design that mixes sensor types so that no single "
                "weakness blinds the vehicle is called sensor diversity, "
                "and NVIDIA describes Hyperion's sensors as diverse."
            ),
        ),
        VehicleRegion(
            id="lidar", kind="lidar", label="1 lidar",
            photo=PHOTO_ROOF_LIDAR_VOLVO_EX90,
            x=14, y=SPAN_Y, w=4, h=SPAN_H,
            description=_sensor_desc(
                "The single lidar, a scanner that measures distance with "
                "laser pulses and returns a three-dimensional cloud of "
                "points. There is one of it, and the map shows why that is "
                "acceptable: the cameras and radars also see far ahead, so "
                "the loss of the lidar leaves two other long-range sensor "
                "types. Whether the driving software would continue a trip "
                "without it is the software's decision and is not "
                "published. NVIDIA's own counts differ: its October 2025 "
                "release for Hyperion 10 says one lidar, and an NVIDIA blog "
                "post of September 10, 2026 says three. The map draws the "
                "release's one, the harder case for this argument."
            ),
        ),
        VehicleRegion(
            id="ultrasonics", kind="ultrasonic", label="12 ultrasonics",
            x=19, y=SPAN_Y, w=5, h=SPAN_H,
            description=_sensor_desc(
                "The 12 ultrasonic sensors: short-range sound-based sensors "
                "around the bumpers, used for parking and for objects "
                "within a few metres. They cannot see far enough to drive "
                "on. The twin's fault analysis treats them as short range "
                "only: a vehicle left with nothing but ultrasonics has no "
                "channel able to drive."
            ),
        ),
        *[r for ch in CHANNELS for r in _lane(ch)],
        VehicleRegion(
            id="crosscheck", kind="crosscheck", label="Cross-check",
            x=37, y=23, w=22, h=4,
            description=(
                "The two channels watching each other. In a hot-standby "
                "design each computer sends the other a regular sign of "
                "life and compares what it is about to command. When the "
                "driving channel goes silent or reports a fault, this is "
                "how the standby knows. It is drawn small and between the "
                "lanes on purpose: it carries no steering or braking "
                "command, so losing it does not stop either channel from "
                "driving. NVIDIA does not publish how its two computers "
                "monitor each other; this block is the twin's reading, and "
                "the 120 ms the trace allows for detection is illustrative."
            ),
        ),
        VehicleRegion(
            id="actuation", kind="vehicle", label="Steering · brakes · drive",
            x=88, y=SPAN_Y, w=10, h=SPAN_H,
            description=(
                "The vehicle's own steering, braking and propulsion. These "
                "are not part of Hyperion: the vehicle maker builds them, "
                "and for driverless operation builds them with their own "
                "redundancy, such as two brake circuits and a steering "
                "motor with two windings. They are drawn here because both "
                "command paths end at them. In the twin's model they follow "
                "whichever channel holds authority and, when that channel "
                "goes silent, hold the last valid command until the other "
                "channel's commands are accepted. The twin's single-point-"
                "of-failure count leaves this block out and says so: its "
                "redundancy is real work, and it is not NVIDIA's."
            ),
        ),
    ],
    stats=[
        Stat(label="Computers", value="2 DRIVE AGX Thor (Blackwell architecture)"),
        Stat(label="Each computer (NVIDIA's figure)", value="More than 2,000 FP4 teraflops, 1,000 INT8 TOPS"),
        Stat(label="Exterior sensors", value="14 cameras, 9 radars, 1 lidar, 12 ultrasonics (October 2025 release; a September 2026 NVIDIA post says three lidars)"),
        Stat(label="Name", value="NVIDIA renamed DRIVE Hyperion to NVIDIA Hyperion in September 2026"),
        Stat(label="Operating system", value="NVIDIA DriveOS; Halos OS announced March 2026"),
        Stat(label="NVIDIA's safety statement", value="Redundant compute, sensors and safety mechanisms meet ISO 26262 ASIL D"),
        Stat(label="DriveOS 6.0 (NVIDIA's statement)", value="Certified ASIL D conformant by TÜV SÜD"),
        Stat(label="Vehicle-level certification", value="The vehicle maker's, not NVIDIA's"),
        Stat(label="After a failure (NVIDIA's safety report)", value="Level 3 and 4 systems must reach a minimal-risk condition; it varies with the failure"),
        Stat(label="Handover between computers", value="Mechanism and timing not published; modelled here"),
        Stat(label="First driverless service named", value="Uber, Los Angeles and San Francisco Bay Area, first half of 2027"),
        Stat(label="In public driverless service on Hyperion", value="None found as of November 27, 2026"),
    ],
    sources=[
        SourceLink(
            label="NVIDIA: DRIVE Hyperion product page (dual DRIVE AGX Thor; redundant compute, sensors and functional safety mechanisms; ASIL D statement)",
            url="https://www.nvidia.com/en-us/solutions/autonomous-vehicles/drive-hyperion/",
        ),
        SourceLink(
            label="NVIDIA press release, October 28, 2025: Uber partnership and DRIVE AGX Hyperion 10 (two Thor computers, teraflops, 14 cameras, 9 radars, 1 lidar, 12 ultrasonics, level 4 ready)",
            url="https://nvidianews.nvidia.com/news/nvidia-uber-robotaxi",
        ),
        SourceLink(
            label="NVIDIA Halos for autonomous vehicles (redundant safety architecture, diverse sensors, DriveOS 6.0 and Thor-X ASIL D conformance statements, 22,000+ safety monitors)",
            url="https://www.nvidia.com/en-us/ai-trust-center/halos/autonomous-vehicles/",
        ),
        SourceLink(
            label="NVIDIA press release, January 6, 2025: safety and cybersecurity milestones (TÜV SÜD ISO 21434 process certification, TÜV Rheinland UNECE assessment, DriveOS 6.0 ASIL D pending certification release)",
            url="https://nvidianews.nvidia.com/news/nvidia-drive-hyperion-platform-achieves-critical-automotive-safety-and-cybersecurity-milestones-for-av-development",
        ),
        SourceLink(
            label="NVIDIA press release, March 16, 2026: BYD, Geely, Isuzu and Nissan adopt Hyperion; Halos OS; Uber rollout from the first half of 2027",
            url="https://nvidianews.nvidia.com/news/drive-hyperion-level-4",
        ),
        SourceLink(
            label="ANSI, June 22, 2026: ANAB accredits the NVIDIA Halos AI Systems Inspection Lab (page returned 403 again in November 2026; read from a search excerpt)",
            url="https://www.ansi.org/standards-news/all-news/6-22-26-anab-accredits-nvidia-halos-ai-inspection-lab",
        ),
        SourceLink(
            label="Fierce Sensors, October 2025: a redundant system steps in so the vehicle can reach a safe stop (page returned 403 again in November 2026; read from a search excerpt)",
            url="https://www.fiercesensors.com/sensors/sensors-are-key-nvidia-tie-uber-100k-robotaxis",
        ),
        SourceLink(
            label="NVIDIA Autonomous Vehicles Safety Report, June 2026 edition (PDF text): L3/L4 must reach a minimal-risk condition; fallback strategy; redundant and diverse functionality; DriveOS 6.0 certified by TÜV SÜD; Orin ASIL D systematic and ASIL B random-fault split",
            url="https://images.nvidia.com/aem-dam/en-zz/Solutions/auto-self-driving-safety-report.pdf",
        ),
        SourceLink(
            label="NVIDIA blog, Ali Kani, September 10, 2026: Hyperion 10's redundant compute and sensing design supports fail-operational driving; gives three lidars (verbatim quotes through a summarising fetch)",
            url="https://blogs.nvidia.com/blog/robotaxi-leaders-full-stack-open-platform/",
        ),
        SourceLink(
            label="NVIDIA IGX Thor functional safety product brief (PDF text): development process ASIL D, Thor SoC random hardware integrity ASIL B",
            url="https://developer.download.nvidia.com/assets/igx/robotics-product-brief-igx-thor-safety-4473375.pdf",
        ),
    ],
)


# The landing page's prose, leveled by the same mechanism as everything
# else; the frontend renders whatever it is sent.
DRIVE_INTRO_TITLE = L(
    novice="A self-driving car's computer fails at speed, and the car is never left without one",
    plain="One drive, one computer fault, and no moment without a working controller",
    standard="Two control channels, shown by faulting the one that is driving",
    technical="Hyperion trace: self-test, hot standby, primary fault, command hold, handover, minimal-risk manoeuvre",
    expert="Hyperion 1oo2 handover trace",
)

DRIVE_INTRO = L(
    novice=(
        "A car with nobody at the wheel cannot stop and restart its "
        "computer on the motorway. NVIDIA's blueprint for such a car, DRIVE "
        "Hyperion, fits two computers. Play the timeline to see why. Both "
        "computers start and test themselves before the car is allowed to "
        "move. One drives while the other works out the same drive "
        "alongside it, unused. Then, at 90 km/h, the driving computer "
        "fails. Watch the counter at the top: it counts seconds in which "
        "the car had no working computer ready, and it stays at zero. The "
        "second computer takes over about a tenth of a second later and "
        "brings the car to a safe stop at the side of the road. It does "
        "not carry on to the destination. NVIDIA publishes the parts; the "
        "way the two computers hand over is this simulation's own model."
    ),
    plain=(
        "DRIVE Hyperion puts two DRIVE AGX Thor computers in the vehicle. "
        "The trace follows one drive. Both computers boot and test "
        "themselves, and automated driving engages only when both are "
        "verified. Channel A drives while channel B computes the same drive "
        "in parallel. At 90 km/h channel A faults. The actuators hold the "
        "last valid command for 120 ms, channel B takes authority, and "
        "because one computer is no longer enough it performs a "
        "minimal-risk manoeuvre: slow down, pull over, stop. The hero "
        "counter, seconds without a safe controller, stays at zero. The "
        "handover timing and wiring are illustrative; NVIDIA does not "
        "publish them."
    ),
    standard=(
        "Hyperion's two DRIVE AGX Thor computers are drawn here as two "
        "control channels, and the trace tests what they are for. Both "
        "boot DriveOS and verify themselves; automated driving engages "
        "only with two safe controllers. Channel A holds authority and "
        "channel B runs as a hot standby, computing a drive nobody uses, "
        "which is the standing price of the design. At 90 km/h channel A's "
        "computer faults. The fault is real: A's commands stop and the "
        "count of safe controllers falls from two to one. The actuators "
        "hold the last valid command for 120 ms, three metres of road, "
        "until B's commands are accepted. B then does the only thing a "
        "vehicle with no redundancy left should do, a minimal-risk "
        "manoeuvre to a stop, which is the long stage. Seconds without a "
        "safe controller is counted from the ledger and reads zero "
        "throughout. The two computers and the sensors are NVIDIA's; the "
        "handover is the twin's reading, with illustrative timings."
    ),
    technical=(
        "Trace of a 1oo2 hot-standby drive: dual self-test, engage gated "
        "on two verified channels, A in authority with B shadowing, SoC "
        "fault on A at 90 km/h, 120 ms command hold (3.0 m), authority to "
        "B, minimal-risk manoeuvre (max dwell), minimal-risk condition. "
        "Authority ledger sums to elapsed time exactly; "
        "secondsWithoutASafeController and singlePointsOfFailure are 0 on "
        "every step; cold-standby and single-computer runs of the same "
        "ledger are not. Timings illustrative; arbitration unpublished."
    ),
    expert=(
        "1oo2 hot standby: A faults at 90 km/h, 120 ms hold, B to MRM. "
        "secondsWithoutASafeController = singlePointsOfFailure = 0."
    ),
)

# Regions built by helpers take their photographs here.
_REGION_PHOTOS = {"thor-a": PHOTO_DRIVE_PX_2015}
for _region in ANATOMY.regions:
    if _region.id in _REGION_PHOTOS:
        _region.photo = _REGION_PHOTOS[_region.id]
