"""Use cases for the NVIDIA IGX twin: build sheets whose category and option
ids must resolve against the catalog (enforced in ``tests/test_catalog.py``).
Each summary says whether the deployment is sourced or representative.
Product facts come from the sources in ``anatomy.py``; quantities, latency
figures and outcomes are illustrative unless a source is named."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="surgical-video-guidance",
        title="Real-time guidance on a surgical video tower",
        summary=(
            "Representative. An endoscope feed with an AI overlay, where "
            "the dangerous failure is a picture that looks live and is not."
        ),
        narrative=[
            (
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
            (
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
            (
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
        summary=(
            "Sourced as an adoption, not as a design: Agility is reported "
            "as the first robotics adopter of IGX Thor with Halos Core, in "
            "its Digit robot."
        ),
        narrative=[
            (
                "All About Circuits reported in July 2026 that Agility is "
                "the first robotics adopter of NVIDIA's Halos safety "
                "system, integrating IGX Thor and Halos Core into its "
                "Digit humanoid robot, with Boston Dynamics and KION Group "
                "also named as participants. That report is the source for "
                "the adoption. The details of Agility's design are not "
                "public, and the build sheet below is this twin's sketch "
                "of what such a robot needs from the board."
            ),
            (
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
            (
                "A module with no carrier-board extras suits a robot's "
                "space and power budget, so this sheet uses the bare "
                "T5000 and a custom carrier. That moves the safety "
                "microcontroller from NVIDIA's board to the robot maker's "
                "design. The island still comes with the chip. NVIDIA "
                "says Halos Core is in early access, and that a "
                "manufacturer takes NVIDIA's inspection certificate to a "
                "certification body as one input to certifying the robot."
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
            Stat(label="Stop latency after a hang", value="42 ms in this illustrative ledger, 30 of it the heartbeat window"),
            Stat(label="Basis", value="Sourced adoption; the design shown is this twin's sketch"),
        ],
    ),
    UseCase(
        id="factory-cell-outside-in",
        title="A loading cell watched from outside",
        summary=(
            "Sourced as a reference design: NVIDIA describes a trailer-"
            "loading reference with a safety concept inspected by TÜV "
            "Rheinland. Quantities here are illustrative."
        ),
        narrative=[
            (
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
            (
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
            (
                "In an existing factory the cell usually already has a "
                "safety PLC that owns the emergency stops and door "
                "switches. The board's stop output goes into that "
                "controller as one more input. The safety PLC keeps the "
                "stop it is certified for, and the AI computer adds "
                "earlier and gentler reactions, such as slowing the robot "
                "when someone approaches, on top of it."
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
