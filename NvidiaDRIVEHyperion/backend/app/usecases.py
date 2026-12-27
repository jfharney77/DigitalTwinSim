"""Use-case build sheets for the DRIVE Hyperion twin: backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). The first is a sourced, announced deployment; the
other two are representative. Each summary says which. Quantities are per
vehicle; outcomes are the twin's arithmetic and are illustrative."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="robotaxi-fleet",
        title="A robotaxi with nobody in the driver's seat",
        summary=(
            "Sourced: Uber and NVIDIA's announced level 4 robotaxi "
            "programme, due to begin in Los Angeles and the San Francisco "
            "Bay Area in the first half of 2027. The build sheet is the "
            "Hyperion 10 parts list; the handover is the twin's model."
        ),
        narrative=[
            L(
                standard=(
                    "In October 2025 NVIDIA and Uber announced a plan to scale "
                    "a robotaxi fleet on DRIVE AGX Hyperion 10, with a target "
                    "of 100,000 vehicles over time; Stellantis, Lucid and "
                    "Mercedes-Benz were named as vehicle makers building on "
                    "the platform. In March 2026 NVIDIA said the rollout would "
                    "begin in Los Angeles and the San Francisco Bay Area in "
                    "the first half of 2027 and reach 28 cities by 2028. These "
                    "are announcements of intent. NVIDIA's own releases note "
                    "that such products are offered when and if available."
                ),
                novice=(
                    "In October 2025 NVIDIA and Uber announced a plan to build up a "
                    "fleet of robotaxis, taxis with no driver, on DRIVE AGX "
                    "Hyperion 10. The target is 100,000 vehicles over time. "
                    "Stellantis, Lucid and Mercedes-Benz were named as vehicle "
                    "makers that are building on the design. In March 2026 NVIDIA "
                    "said the service would begin in Los Angeles and the San "
                    "Francisco Bay Area in the first half of 2027, and would reach "
                    "28 cities by 2028. These are statements of what the companies "
                    "intend to do. NVIDIA's own announcements note that such "
                    "products are offered when and if they become available."
                ),
                expert=(
                    "October 2025: NVIDIA and Uber announce a robotaxi fleet on "
                    "DRIVE AGX Hyperion 10, targeting 100,000 vehicles over time, "
                    "with Stellantis, Lucid and Mercedes-Benz building on the "
                    "platform. March 2026: rollout from Los Angeles and the Bay "
                    "Area in 1H 2027, 28 cities by 2028. Announcements of intent, "
                    "offered when and if available."
                ),
            ),
            L(
                standard=(
                    "A robotaxi is the case the two computers exist for. "
                    "There is no steering wheel to hand back, so a compute "
                    "fault at speed has to be handled by whatever else is on "
                    "board. The trace shows the twin's reading of that: the "
                    "second computer is already running, it takes authority "
                    "after a 120 ms hold, and it stops the vehicle. For the "
                    "fleet operator the fault is then an operations problem, "
                    "a stranded passenger and a tow, and not a safety one."
                ),
                novice=(
                    "A robotaxi is the situation the two computers exist for. There "
                    "is no steering wheel to hand back to a person. So if a "
                    "computer develops a fault while the vehicle is moving fast, "
                    "whatever else is on board has to deal with it. The trace shows "
                    "how this twin understands that to work. The second computer is "
                    "already running. It takes charge after the vehicle has held "
                    "its last command for 120 milliseconds, and then it brings the "
                    "vehicle to a stop. For the company running the fleet, the "
                    "fault is then a practical problem, a passenger left at the "
                    "roadside and a vehicle to tow. It is not a safety problem."
                ),
                expert=(
                    "The case the two computers exist for: no steering wheel to "
                    "hand back. In the twin's reading the running standby takes "
                    "authority after a 120 ms hold and stops the vehicle. For the "
                    "operator the fault is an operations problem, not a safety one."
                ),
            ),
            L(
                standard=(
                    "The operator pays for this on every trip. The standby "
                    "computer runs for the whole journey and its work is "
                    "discarded: eleven minutes of it in the trace, before the "
                    "fault. Across a fleet that is a real share of each "
                    "vehicle's compute and electrical budget spent on an "
                    "event that should be rare."
                ),
                novice=(
                    "The fleet's operator pays for this protection on every trip. "
                    "The standby computer runs for the whole journey, and "
                    "everything it works out is thrown away. In the trace that is "
                    "eleven minutes of work before the fault happens. Across a "
                    "whole fleet, a real share of every vehicle's computing power "
                    "and electricity goes on preparing for an event that should be "
                    "rare."
                ),
                expert=(
                    "The standby runs all trip and its output is discarded: eleven "
                    "minutes of it in the trace before the fault. Fleet-wide, a "
                    "real share of compute and electrical budget goes to a rare "
                    "event."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="reference-architecture", option_id="hyperion-l4", qty=1,
                rationale="Level 4 with no human fallback needs the full redundant configuration.",
            ),
            UseCaseItem(
                category_id="compute", option_id="drive-agx-thor", qty=2,
                rationale="One per control channel; NVIDIA specifies two.",
            ),
            UseCaseItem(
                category_id="cameras", option_id="surround-cameras", qty=14,
                rationale="NVIDIA's count for Hyperion 10.",
            ),
            UseCaseItem(
                category_id="radar", option_id="surround-radar", qty=9,
                rationale="NVIDIA's count; the all-weather long-range sensor.",
            ),
            UseCaseItem(
                category_id="lidar-ultrasonic", option_id="lidar-single", qty=1,
                rationale="NVIDIA's count; a third long-range sensor type.",
            ),
            UseCaseItem(
                category_id="lidar-ultrasonic", option_id="ultrasonic-ring", qty=12,
                rationale="NVIDIA's count; close-range coverage for pick-up and drop-off.",
            ),
            UseCaseItem(
                category_id="operating-system", option_id="driveos", qty=2,
                rationale="One instance on each computer.",
            ),
            UseCaseItem(
                category_id="handover", option_id="hot-standby", qty=1,
                rationale="The twin's model of how the second computer earns its place.",
            ),
            UseCaseItem(
                category_id="handover", option_id="minimal-risk-manoeuvre", qty=1,
                rationale="With one computer left the vehicle stops; it does not finish the fare.",
            ),
            UseCaseItem(
                category_id="vehicle-side", option_id="dual-power", qty=1,
                rationale="Two computers on one supply would share a single point of failure.",
            ),
            UseCaseItem(
                category_id="vehicle-side", option_id="redundant-actuators", qty=1,
                rationale="The surviving computer needs brakes and steering that still answer.",
            ),
        ],
        outcomes=[
            Stat(label="Seconds without a safe controller", value="0 (twin's ledger)"),
            Stat(label="Command hold at the fault", value="120 ms, 3.0 m at 90 km/h (illustrative)"),
            Stat(label="After the fault", value="A controlled stop, not the rest of the trip"),
            Stat(label="Announced start of service", value="First half of 2027 (NVIDIA and Uber)"),
        ],
    ),
    UseCase(
        id="driverless-truck",
        title="A driverless truck that cannot simply brake in lane",
        summary=(
            "Representative. NVIDIA names Aurora, Volvo Autonomous "
            "Solutions and Waabi as trucking partners on the platform; "
            "this build and its numbers are the twin's illustration, not "
            "a report of any of them."
        ),
        narrative=[
            L(
                standard=(
                    "A loaded truck at motorway speed takes far longer to stop "
                    "than a car, and a stopped truck in a live lane is itself "
                    "a hazard. For this vehicle the minimal-risk manoeuvre is "
                    "the hard part of the design. The surviving computer has "
                    "to keep perceiving, planning and steering for long enough "
                    "to reach a shoulder or an exit, which may be a minute or "
                    "more."
                ),
                novice=(
                    "A loaded truck travelling at motorway speed takes far longer "
                    "to stop than a car. And a truck standing still in a lane that "
                    "traffic is using is a danger in itself. So for this vehicle "
                    "the hard part of the design is the minimal-risk manoeuvre, the "
                    "controlled stop a self-driving vehicle makes when it can no "
                    "longer drive normally. The computer that is still working has "
                    "to keep watching the road, planning and steering for long "
                    "enough to reach the hard shoulder or an exit. That may take a "
                    "minute or more."
                ),
                expert=(
                    "A loaded truck stops slowly, and a stopped truck in a live "
                    "lane is a hazard, so the minimal-risk manoeuvre is the hard "
                    "part: the surviving computer must perceive, plan and steer to "
                    "a shoulder or exit, perhaps a minute or more."
                ),
            ),
            L(
                standard=(
                    "That changes what the standby is asked to do. In the "
                    "trace the surviving channel drives for 47 seconds after "
                    "the handover. A truck operator would want that figure "
                    "larger, and would want to know that the surviving "
                    "channel has every long-range sensor type it needs for "
                    "the whole of it. The map's reading, that each sensor "
                    "group reaches both computers, is the property that "
                    "makes a long manoeuvre possible. NVIDIA does not publish "
                    "the sensor wiring, so an operator would have to ask."
                ),
                novice=(
                    "That changes what is asked of the standby computer. In the "
                    "trace, the channel that survives drives for 47 seconds after "
                    "it takes over. A company running trucks would want that number "
                    "to be larger. It would also want to be sure that the surviving "
                    "channel has every kind of long-range sensor it needs for all "
                    "of that time. The map assumes that each group of sensors is "
                    "connected to both computers, and that is what makes a long "
                    "manoeuvre possible. NVIDIA does not publish how the sensors "
                    "are wired, so a truck operator would have to ask."
                ),
                expert=(
                    "The surviving channel drives 47 s after handover in the trace; "
                    "a truck operator would want more, with every long-range sensor "
                    "type available throughout. The map's reading that each sensor "
                    "group reaches both computers is what allows it. The wiring is "
                    "unpublished."
                ),
            ),
            L(
                standard=(
                    "The command hold matters more for a heavy vehicle as "
                    "well. Three metres of road is the same for a truck as "
                    "for a car, but a truck has less room to correct "
                    "afterwards. The 200 ms budget in the trace is an "
                    "illustrative number for a car and would be set per "
                    "vehicle."
                ),
                novice=(
                    "The short time during which the vehicle holds its last command "
                    "also matters more for a heavy vehicle. In that time a truck "
                    "covers the same three metres of road as a car. But a truck has "
                    "less room to put things right afterwards. The allowance of 200 "
                    "milliseconds in the trace is an example figure for a car. A "
                    "real one would be set for each kind of vehicle."
                ),
                expert=(
                    "The command hold matters more for a heavy vehicle: the same "
                    "three metres, less room to correct. The 200 ms budget is an "
                    "illustrative car figure and would be set per vehicle."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="reference-architecture", option_id="hyperion-l4", qty=1,
                rationale="No driver in the cab, so the fallback is on board.",
            ),
            UseCaseItem(
                category_id="compute", option_id="drive-agx-thor", qty=2,
                rationale="One per control channel.",
            ),
            UseCaseItem(
                category_id="radar", option_id="surround-radar", qty=9,
                rationale="Long stopping distances make all-weather range the first requirement.",
            ),
            UseCaseItem(
                category_id="driving-software", option_id="partner-stack", qty=1,
                rationale="Trucking partners bring their own driving software and fallback policy.",
            ),
            UseCaseItem(
                category_id="handover", option_id="minimal-risk-manoeuvre", qty=1,
                rationale="The longest and most demanding stage for a heavy vehicle.",
            ),
            UseCaseItem(
                category_id="vehicle-side", option_id="redundant-actuators", qty=1,
                rationale="Air brakes and steering must also survive a single fault.",
            ),
            UseCaseItem(
                category_id="safety-assessment", option_id="halos-lab", qty=1,
                rationale="A partner stack's integration with the platform is what the lab inspects.",
            ),
        ],
        outcomes=[
            Stat(label="Seconds without a safe controller", value="0 (twin's ledger)"),
            Stat(label="Time driven on one computer", value="47 s in the trace; longer for a truck"),
            Stat(label="What decides the manoeuvre", value="The partner's software, not Hyperion"),
        ],
    ),
    UseCase(
        id="supervised-passenger-car",
        title="A passenger car whose driver is the backup",
        summary=(
            "Representative. NVIDIA describes Hyperion as scaling down to "
            "level 2 driver assistance; this case is here for contrast, "
            "to show what the second computer replaces."
        ),
        narrative=[
            L(
                standard=(
                    "Most cars sold with NVIDIA DRIVE today offer driver "
                    "assistance, not driverless operation. The system steers "
                    "and brakes while a person watches the road with hands "
                    "ready. If the computer faults, the car warns the driver "
                    "and the driver takes over. The human is the redundant "
                    "channel."
                ),
                novice=(
                    "Most cars sold today with NVIDIA DRIVE offer driver "
                    "assistance. They do not drive without a person. The system "
                    "steers and brakes while the person in the driver's seat "
                    "watches the road and keeps their hands ready. If the computer "
                    "develops a fault, the car warns the driver and the driver "
                    "takes over. Here the human being is the backup."
                ),
                expert=(
                    "Most NVIDIA DRIVE cars today offer assistance, not driverless "
                    "operation. On a compute fault the car warns and the driver "
                    "takes over: the human is the redundant channel."
                ),
            ),
            L(
                standard=(
                    "Run the twin's ledger on that design and the result is "
                    "the single-computer line under the hero counter: from "
                    "the moment of the fault there is no safe automated "
                    "controller for the rest of the drive. That is acceptable "
                    "at level 2 because the design never claimed otherwise. "
                    "A person fills the gap, with a human's reaction time "
                    "measured in seconds, not in the 120 ms of the trace."
                ),
                novice=(
                    "Apply this twin's counting to that design, and the answer is "
                    "the line for a single computer shown under the twin's main "
                    "counter. From the moment of the fault, nothing automatic is "
                    "safely in control for the rest of the drive. At level 2, the "
                    "level of driver assistance, that is acceptable, because the "
                    "design never claimed anything else. A person fills the gap. A "
                    "person takes seconds to react. The handover in the trace takes "
                    "120 thousandths of a second."
                ),
                expert=(
                    "The twin's ledger on that design gives the single-computer "
                    "line under the hero counter: no safe automated controller from "
                    "the fault onward. Acceptable at level 2; a person fills the "
                    "gap in seconds, not the trace's 120 ms."
                ),
            ),
            L(
                standard=(
                    "The step from this car to a robotaxi is therefore not "
                    "mainly a step in how well the software drives. It is the "
                    "removal of the person who was covering for a hardware "
                    "fault, and the addition of a second computer, a second "
                    "power feed and redundant actuators to do that job "
                    "instead."
                ),
                novice=(
                    "So the step from this car to a robotaxi is not mainly about "
                    "how well the software drives. It is about taking away the "
                    "person who was covering for a hardware fault. In that person's "
                    "place the design adds a second computer, a second power "
                    "supply, and steering and brakes that have their own spares "
                    "built in."
                ),
                expert=(
                    "The step to a robotaxi is the removal of the person covering "
                    "for a hardware fault and the addition of a second computer, a "
                    "second feed and redundant actuators."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="reference-architecture", option_id="hyperion-l2", qty=1,
                rationale="The driver supervises and is the fallback.",
            ),
            UseCaseItem(
                category_id="compute", option_id="drive-agx-orin", qty=1,
                rationale="The generation in most NVIDIA DRIVE production cars today; the count is the twin's illustration.",
            ),
            UseCaseItem(
                category_id="cameras", option_id="surround-cameras", qty=1,
                rationale="A camera set; NVIDIA publishes no count for a scaled-down configuration here.",
            ),
            UseCaseItem(
                category_id="operating-system", option_id="driveos", qty=1,
                rationale="One instance on the one computer.",
            ),
            UseCaseItem(
                category_id="driving-software", option_id="drive-av", qty=1,
                rationale="NVIDIA's own stack in its driver-assistance form.",
            ),
        ],
        outcomes=[
            Stat(label="Fallback after a compute fault", value="The human driver"),
            Stat(label="Twin's ledger, one computer", value="47.12 s with no safe automated controller"),
            Stat(label="What level 4 adds", value="A second channel in place of the person"),
        ],
    ),
]
