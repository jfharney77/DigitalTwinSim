"""Use cases for the NVIDIA IGX twin: build sheets whose category and option
ids must resolve against the catalog (enforced in ``tests/test_catalog.py``).
Each summary says whether the deployment is sourced or representative.
Product facts come from the sources in ``anatomy.py``; quantities, latency
figures and outcomes are illustrative unless a source is named."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="surgical-video-guidance",
        title="Real-time guidance on a surgical video tower",
        summary=L(
            standard=(
                "Representative. An endoscope feed with an AI overlay, where "
                "the dangerous failure is a picture that looks live and is not."
            ),
            novice=(
                "Representative, which means an example and not a named "
                "customer. The live video from an endoscope, the camera a "
                "surgeon looks inside the body with, has markings drawn "
                "over it by an artificial intelligence model. The "
                "dangerous way for this to fail is a picture that looks "
                "live and is not."
            ),
            expert=(
                "Representative. An endoscope feed with an AI overlay; the "
                "hazard is a stale frame that looks live."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "A surgical video tower takes the feed from an endoscope, "
                    "runs a model that outlines an instrument or a structure, "
                    "and shows the result on the monitor the surgeon is "
                    "operating from. The surgeon's hands follow the picture, so "
                    "the delay between the camera and the screen is a clinical "
                    "property of the device, not a benchmark. NVIDIA names "
                    "medical imaging as a target for IGX and quotes surgical "
                    "robotics companies on its product page saying they see "
                    "the potential to deploy guidance on it; this build sheet "
                    "is a representative design, not one of theirs."
                ),
                novice=(
                    "A surgical video tower is the equipment in an "
                    "operating room that takes the video from an "
                    "endoscope. Here it also runs a model that draws an "
                    "outline around an instrument or a part of the body, "
                    "and shows the result on the screen the surgeon is "
                    "working from. The surgeon's hands follow that "
                    "picture. So the delay between the camera and the "
                    "screen is a medical property of the device. It is not "
                    "just a speed score. NVIDIA names medical imaging as "
                    "one of the uses IGX is meant for. Its product page "
                    "quotes surgical robotics companies saying they see "
                    "the potential to use it for guidance. The list of "
                    "parts below is a representative design. It is not one "
                    "of theirs."
                ),
                expert=(
                    "A surgical video tower runs a model on an endoscope "
                    "feed and shows the overlay on the surgeon's monitor. "
                    "Hands follow the picture, so glass-to-glass delay is "
                    "a clinical property, not a benchmark. NVIDIA names "
                    "medical imaging as an IGX target and quotes surgical "
                    "robotics companies on its potential; this build sheet "
                    "is representative, not theirs."
                ),
            ),
            L(
                standard=(
                    "The frame ledger in the trace is the design tool. Capture "
                    "and the display are fixed costs the computer cannot touch, "
                    "22 of the 46 ms in this illustration. What the designer "
                    "controls is the middle: getting the frame into GPU memory "
                    "without copies, and keeping inference inside its budget. "
                    "NVIDIA's own figures for scale are a claim of under 50 ms "
                    "for 4K at 60 Hz on the IGX Orin Developer Kit, made in "
                    "2022. Nothing comparable is published for IGX Thor, so a "
                    "real project measures its own pipeline with Holoscan's "
                    "flow-benchmarking tool."
                ),
                novice=(
                    "The designer's main tool is the list in the twin's "
                    "story of where each picture's time goes. The camera "
                    "and the screen cost a fixed amount of time that the "
                    "computer cannot change: 22 of the 46 milliseconds in "
                    "this illustration. What the designer can control is "
                    "the part in between. That means getting the picture "
                    "into the graphics processor's memory without copying "
                    "it, and keeping the time the model takes within its "
                    "allowance. For a sense of scale, NVIDIA claimed in "
                    "2022 a delay of under 50 milliseconds for 4K video at "
                    "60 pictures a second on the developer kit for the "
                    "earlier IGX Orin. Nothing comparable has been "
                    "published for IGX Thor. So a real project measures "
                    "its own chain of steps, using the measuring tool that "
                    "comes with Holoscan."
                ),
                expert=(
                    "The frame ledger is the design tool. Capture and "
                    "display are fixed, 22 of the 46 ms here; the designer "
                    "controls the middle: zero-copy ingest and inference "
                    "within budget. NVIDIA's 2022 claim was under 50 ms "
                    "for 4K at 60 Hz on the IGX Orin Developer Kit; "
                    "nothing comparable is published for IGX Thor, so a "
                    "project measures its own pipeline with Holoscan's "
                    "flow-benchmarking tool."
                ),
            ),
            L(
                standard=(
                    "The safety path matters here in a specific way. If the "
                    "application hangs, the display keeps showing the last "
                    "frame. A frozen image of an operating field is worse than "
                    "a blank screen, because nothing about it says it is old. "
                    "The independent path is what can act on that: in this "
                    "design it signals the tower to drop the overlay and switch "
                    "the monitor to the camera's direct feed, and holds any "
                    "motorized instrument. What the safe state is for a given "
                    "device is a clinical and regulatory decision the "
                    "manufacturer makes."
                ),
                novice=(
                    "The safety route matters here for a particular "
                    "reason. If the application freezes, the screen keeps "
                    "showing the last picture. A frozen picture of the "
                    "place where a surgeon is operating is worse than a "
                    "blank screen, because nothing about it shows that it "
                    "is old. The independent safety route is the thing "
                    "that can do something about it. In this design it "
                    "signals the tower to remove the markings and switch "
                    "the screen to the camera's direct picture, and it "
                    "holds still any instrument that is moved by a motor. "
                    "What counts as the safe state for a particular device "
                    "is a medical and regulatory decision, and the maker "
                    "of the device takes it."
                ),
                expert=(
                    "If the application hangs the display holds the last "
                    "frame, worse than a blank screen because nothing "
                    "marks it as old. The independent path acts: here it "
                    "has the tower drop the overlay, switch the monitor to "
                    "the camera's direct feed and hold any motorized "
                    "instrument. The safe state is the manufacturer's "
                    "clinical and regulatory decision."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="igx-t7000", qty=1,
                rationale="One board per tower; the BMC lets service engineers reach it in a hospital they cannot visit.",
            ),
            UseCaseItem(
                category_id="sensor-io", option_id="holoscan-sensor-bridge", qty=1,
                rationale="The endoscope's sensor data arrives as Ethernet, with no capture card in the path.",
            ),
            UseCaseItem(
                category_id="sensor-io", option_id="connectx-7", qty=1,
                rationale="RDMA into GPU-readable memory keeps ingest to a few milliseconds.",
            ),
            UseCaseItem(
                category_id="discrete-gpu", option_id="rtx-pro-6000", qty=1,
                rationale="Composites the overlay and drives the surgical display.",
            ),
            UseCaseItem(
                category_id="safety-island", option_id="fsi-on-soc", qty=1,
                rationale="Times the application's heartbeat from outside the application.",
            ),
            UseCaseItem(
                category_id="safety-mcu", option_id="smcu-on-carrier", qty=1,
                rationale="Drives the signal that switches the monitor to the direct feed.",
            ),
            UseCaseItem(
                category_id="sensor-software", option_id="holoscan-sdk", qty=1,
                rationale="The pipeline, and the tool that measures its latency per frame.",
            ),
            UseCaseItem(
                category_id="sensor-software", option_id="ai-enterprise-igx", qty=1,
                rationale="A device cleared with fixed software versions needs those versions supported for its life.",
            ),
            UseCaseItem(
                category_id="lifecycle", option_id="ten-year-lifecycle", qty=1,
                rationale="Regulatory clearance outlasts an ordinary embedded part's availability.",
            ),
        ],
        outcomes=[
            Stat(label="Glass-to-glass latency", value="46 ms in this illustrative ledger; measure the real pipeline"),
            Stat(label="Fixed share", value="22 ms of it is camera and display, outside the computer"),
            Stat(label="If the application hangs", value="Stale picture detected by timeout, not by the application"),
            Stat(label="Basis", value="Representative design"),
        ],
    ),
    UseCase(
        id="humanoid-robot-safety",
        title="A humanoid robot with the safety stack on board",
        summary=L(
            standard=(
                "Sourced as an adoption, not as a design: Agility is reported "
                "as the first robotics adopter of IGX Thor with Halos Core, in "
                "its Digit robot."
            ),
            novice=(
                "Sourced as an adoption, not as a design. That means a "
                "published report says a company is using the product, and "
                "nothing public says how. Agility is reported to be the "
                "first robotics company to adopt IGX Thor with NVIDIA's "
                "Halos Core safety software, in its robot called Digit."
            ),
            expert=(
                "Sourced as an adoption, not a design: Agility is reported "
                "as first robotics adopter of IGX Thor with Halos Core, in "
                "Digit."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "All About Circuits reported in July 2026 that Agility is "
                    "the first robotics adopter of NVIDIA's Halos safety "
                    "system, integrating IGX Thor and Halos Core into its "
                    "Digit humanoid robot, with Boston Dynamics and KION Group "
                    "also named as participants. That report is the source for "
                    "the adoption. The details of Agility's design are not "
                    "public, and the build sheet below is this twin's sketch "
                    "of what such a robot needs from the board."
                ),
                novice=(
                    "The publication All About Circuits reported in July "
                    "2026 that Agility is the first robotics company to "
                    "adopt NVIDIA's Halos safety system. According to the "
                    "report, Agility is building IGX Thor and Halos Core "
                    "into Digit, its robot shaped like a person, and "
                    "Boston Dynamics and KION Group are also named as "
                    "taking part. That report is the source for saying the "
                    "product has been adopted. How Agility has designed "
                    "its robot is not public. The list of parts below is "
                    "this twin's own sketch of what a robot like that "
                    "needs from the board."
                ),
                expert=(
                    "All About Circuits reported in July 2026 that Agility "
                    "is the first robotics adopter of Halos, integrating "
                    "IGX Thor and Halos Core into Digit, with Boston "
                    "Dynamics and KION Group also named. That report "
                    "sources the adoption. Agility's design is not public; "
                    "the build sheet is this twin's sketch."
                ),
            ),
            L(
                standard=(
                    "A robot that walks among people cannot treat its AI as "
                    "trustworthy enough to be its own safety function. Its "
                    "perception and planning are large learned models on the "
                    "GPU, and the interesting failures are the ones where "
                    "that stack stops, slows, or is confidently wrong. The "
                    "arrangement the board offers is the one in the trace: "
                    "the models run in the compute domain, and a small state "
                    "machine on the Functional Safety Island, with a safety "
                    "microcontroller behind it, holds the authority to slow "
                    "or stop the machine."
                ),
                novice=(
                    "A robot that walks among people cannot rely on its "
                    "own artificial intelligence to keep those people "
                    "safe. The parts of it that see and plan are very "
                    "large models, learned from data, running on the "
                    "graphics processor. The failures to worry about are "
                    "the ones where that software stops, slows down, or is "
                    "confidently wrong. What the board offers is the "
                    "arrangement shown in the twin's story. The models run "
                    "in the main computing part of the chip. A small "
                    "program that follows fixed rules runs on the "
                    "Functional Safety Island, with a safety "
                    "microcontroller behind it. That small program, and "
                    "not the models, has the authority to slow the machine "
                    "down or stop it."
                ),
                expert=(
                    "A robot among people cannot make its AI its own "
                    "safety function: perception and planning are large "
                    "learned models on the GPU, and the failures that "
                    "matter are the stack stopping, slowing or being "
                    "confidently wrong. The board's arrangement is the "
                    "trace's: models in the compute domain, and a small "
                    "state machine on the FSI, backed by an sMCU, with "
                    "authority to slow or stop."
                ),
            ),
            L(
                standard=(
                    "A module with no carrier-board extras suits a robot's "
                    "space and power budget, so this sheet uses the bare "
                    "T5000 and a custom carrier. That moves the safety "
                    "microcontroller from NVIDIA's board to the robot maker's "
                    "design. The island still comes with the chip. NVIDIA "
                    "says Halos Core is in early access, and that a "
                    "manufacturer takes NVIDIA's inspection certificate to a "
                    "certification body as one input to certifying the robot."
                ),
                novice=(
                    "A robot has little room and little power to spare. A "
                    "bare module, without the extra parts of a full board, "
                    "suits it. So this list uses the bare T5000 module and "
                    "a board the robot maker designs itself. That changes "
                    "who is responsible for the safety microcontroller. It "
                    "is no longer on a board from NVIDIA. It is part of "
                    "the robot maker's own design. The safety island still "
                    "comes with the chip. NVIDIA says Halos Core is in "
                    "early access, meaning it is not yet generally "
                    "released. NVIDIA also says a maker takes the "
                    "certificate from NVIDIA's inspection to a "
                    "certification body, where it counts as one piece of "
                    "evidence towards certifying the robot."
                ),
                expert=(
                    "A bare module suits a robot's space and power budget, "
                    "so this sheet uses the T5000 on a custom carrier. "
                    "That moves the sMCU into the robot maker's design; "
                    "the island still comes with the chip. Halos Core is "
                    "in early access, and NVIDIA's inspection certificate "
                    "is one input to the certification body."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="igx-t5000", qty=1,
                rationale="The module alone, on a carrier shaped for the robot's torso.",
            ),
            UseCaseItem(
                category_id="soc", option_id="thor-igpu", qty=1,
                rationale="Perception and planning models run here, inside the module's 40 to 130 W.",
            ),
            UseCaseItem(
                category_id="discrete-gpu", option_id="igpu-only", qty=1,
                rationale="No room or power for a workstation card in a walking robot.",
            ),
            UseCaseItem(
                category_id="safety-island", option_id="fsi-on-soc", qty=1,
                rationale="The state machine that can slow or stop the robot runs outside the AI stack.",
            ),
            UseCaseItem(
                category_id="safety-mcu", option_id="smcu-custom-carrier", qty=1,
                rationale="With a custom carrier the safety microcontroller is the robot maker's part.",
            ),
            UseCaseItem(
                category_id="management", option_id="bmc-none", qty=1,
                rationale="A robot is serviced in person; the safety chain does not need a BMC.",
            ),
            UseCaseItem(
                category_id="safety-software", option_id="halos-core", qty=1,
                rationale="Firmware for the island and the safety MCU, and the protocol between them.",
            ),
            UseCaseItem(
                category_id="stop-circuit", option_id="stop-to-drive", qty=1,
                rationale="The stop ends at the joint drives' safe-torque-off inputs.",
            ),
            UseCaseItem(
                category_id="lifecycle", option_id="halos-inspection-lab", qty=1,
                rationale="An inspection certificate for the module is one input to certifying the robot.",
            ),
        ],
        outcomes=[
            Stat(label="Adoption", value="Agility's Digit, as reported by All About Circuits (July 2026)"),
            Stat(label="Safety actions depending on the AI stack", value="0 in this twin's graph"),
            Stat(label="Torque removed after a hang", value="42 ms in this illustrative ledger, 30 of it the heartbeat window; braking to rest comes after"),
            Stat(label="Basis", value="Sourced adoption; the design shown is this twin's sketch"),
        ],
    ),
    UseCase(
        id="factory-cell-outside-in",
        title="A loading cell watched from outside",
        summary=L(
            standard=(
                "Sourced as a reference design: NVIDIA describes a trailer-"
                "loading reference with a safety concept inspected by TÜV "
                "Rheinland. Quantities here are illustrative."
            ),
            novice=(
                "Sourced as a reference design, which means NVIDIA has "
                "published it as an example to build from. NVIDIA "
                "describes a reference system for loading trailers, and "
                "says its safety concept was inspected by the testing "
                "organisation TÜV Rheinland. The quantities in this list "
                "are illustrative."
            ),
            expert=(
                "Sourced as a reference design: NVIDIA's trailer-loading "
                "reference, safety concept inspected by TÜV Rheinland. "
                "Quantities illustrative."
            ),
        ),
        narrative=[
            L(
                standard=(
                    "NVIDIA's Halos post describes an outside-in arrangement: "
                    "fixed cameras watch a work area, an AI monitor detects "
                    "people and hazards, and a decision maker on the IGX "
                    "board's Functional Safety Island sends safe-stop signals "
                    "or adjusts a robot's speed. NVIDIA says the safety "
                    "concept of its trailer-loading reference was inspected "
                    "by TÜV Rheinland. This is the nearest thing to a "
                    "published design for the product, and it is a reference, "
                    "not a customer's cell."
                ),
                novice=(
                    "NVIDIA's announcement of Halos describes an "
                    "arrangement it calls outside-in. Cameras fixed in "
                    "place watch a work area from the outside. An "
                    "artificial intelligence model picks out people and "
                    "dangers. A decision-making program on the IGX board's "
                    "Functional Safety Island then sends signals to stop a "
                    "robot safely, or changes its speed. NVIDIA says the "
                    "safety concept of its reference system for loading "
                    "trailers was inspected by TÜV Rheinland. This is the "
                    "closest thing there is to a published design for the "
                    "product. It is an example to build from. It is not a "
                    "real customer's work area."
                ),
                expert=(
                    "NVIDIA's Halos post describes outside-in safety: "
                    "fixed cameras, an AI monitor detecting people and "
                    "hazards, and a decision maker on the FSI issuing "
                    "safe-stop signals or speed changes. The "
                    "trailer-loading reference's safety concept was "
                    "inspected by TÜV Rheinland. The nearest thing to a "
                    "published design, and a reference, not a customer's "
                    "cell."
                ),
            ),
            L(
                standard=(
                    "It is also where the twin's one idea needs stating "
                    "carefully. A function that stops a robot because a "
                    "person has walked in depends on perception, and "
                    "perception here is AI on the GPU. The design does not "
                    "pretend otherwise. It separates deciding from seeing: "
                    "the decision runs on the island, events arrive with "
                    "timestamps, events that arrive late are discarded as "
                    "stale, and when perception degrades the decision maker "
                    "falls back to a safe operating state. The reaction the "
                    "trace shows, a stop when the AI stack goes silent, is "
                    "that fallback's hardest case."
                ),
                novice=(
                    "This is also the place where the twin's main idea has "
                    "to be put carefully. A function that stops a robot "
                    "because a person has walked in depends on seeing the "
                    "person. Here the seeing is done by an artificial "
                    "intelligence model on the graphics processor. The "
                    "design does not pretend otherwise. It keeps deciding "
                    "apart from seeing. The deciding runs on the safety "
                    "island. Each report from the seeing part arrives "
                    "marked with the time it was made. A report that "
                    "arrives too late is thrown away as out of date. And "
                    "when the seeing part gets worse, the deciding part "
                    "falls back to a safe way of running. The reaction in "
                    "the twin's story, a stop when the artificial "
                    "intelligence side goes silent, is the most extreme "
                    "case of that fallback."
                ),
                expert=(
                    "The twin's idea needs care here. A stop on a person "
                    "entering depends on perception, which is AI on the "
                    "GPU, and the design says so. It separates deciding "
                    "from seeing: decision on the island, timestamped "
                    "events, stale events discarded, safe-state fallback "
                    "when perception degrades. The trace's stop on a "
                    "silent AI stack is that fallback's hardest case."
                ),
            ),
            L(
                standard=(
                    "In an existing factory the cell usually already has a "
                    "safety PLC that owns the emergency stops and door "
                    "switches. The board's stop output goes into that "
                    "controller as one more input. The safety PLC keeps the "
                    "stop it is certified for, and the AI computer adds "
                    "earlier and gentler reactions, such as slowing the robot "
                    "when someone approaches, on top of it."
                ),
                novice=(
                    "In a factory that is already running, the work area "
                    "usually has a safety PLC, a rugged controller "
                    "certified for safety work, which is in charge of the "
                    "emergency stop buttons and the switches on the doors. "
                    "The board's stop signal is wired into that controller "
                    "as one more thing it listens to. The safety PLC keeps "
                    "the stop function it was certified for. The "
                    "artificial intelligence computer adds reactions that "
                    "come earlier and are gentler, such as slowing the "
                    "robot when someone comes near."
                ),
                expert=(
                    "An existing cell usually has a safety PLC owning the "
                    "e-stops and door switches; the board's stop output is "
                    "one more input to it. The PLC keeps its certified "
                    "stop, and the AI computer adds earlier, gentler "
                    "reactions such as slowing on approach."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="platform", option_id="igx-t7000", qty=1,
                rationale="One board per cell, with network ports for several cameras.",
            ),
            UseCaseItem(
                category_id="sensor-io", option_id="holoscan-sensor-bridge", qty=4,
                rationale="Four fixed cameras in this sketch; the bridge has a safety protocol for sensor data.",
            ),
            UseCaseItem(
                category_id="sensor-io", option_id="connectx-7", qty=1,
                rationale="All four streams arrive on the 200 GbE ports.",
            ),
            UseCaseItem(
                category_id="safety-software", option_id="outside-in-agent", qty=1,
                rationale="Perception on the GPU, the decision on the island.",
            ),
            UseCaseItem(
                category_id="safety-software", option_id="safety-extension-package", qty=1,
                rationale="Hardware errors reach the island and the safety MCU without the application.",
            ),
            UseCaseItem(
                category_id="safety-island", option_id="fsi-on-soc", qty=1,
                rationale="Runs the decision maker and times the heartbeat.",
            ),
            UseCaseItem(
                category_id="safety-mcu", option_id="smcu-on-carrier", qty=1,
                rationale="Drives the output into the cell's safety controller.",
            ),
            UseCaseItem(
                category_id="stop-circuit", option_id="stop-to-safety-plc", qty=1,
                rationale="The cell's existing safety PLC keeps ownership of the stop.",
            ),
            UseCaseItem(
                category_id="management", option_id="bmc-reference", qty=1,
                rationale="A hung board is diagnosed and reset from the control room.",
            ),
        ],
        outcomes=[
            Stat(label="Reference", value="NVIDIA's trailer-loading design; safety concept inspected by TÜV Rheinland (NVIDIA)"),
            Stat(label="What depends on AI", value="Seeing a person does; stopping when the AI goes silent does not"),
            Stat(label="Stale perception", value="Late events discarded; fallback to a safe state (NVIDIA's description)"),
            Stat(label="Basis", value="Sourced reference design; quantities illustrative"),
        ],
    ),
]
