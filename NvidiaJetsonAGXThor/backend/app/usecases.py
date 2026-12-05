"""Use-case build sheets for the Jetson AGX Thor twin — backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). Each use case says whether it is sourced or
representative. Times, rates and watts in the outcomes are the twin's
illustrative arithmetic unless they are labelled as NVIDIA's figure or an
independent measurement."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem
from .leveling import L

USE_CASES: list[UseCase] = [
    UseCase(
        id="humanoid-on-a-factory-floor",
        title="A humanoid that keeps working when the Wi-Fi does not",
        summary=(
            "Representative. A two-armed humanoid moving parts between "
            "stations in a building with patchy wireless coverage: the "
            "control cycle is entirely on the robot, and the radio carries "
            "only what can wait."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "NVIDIA names Agility Robotics, Boston Dynamics, Figure and "
                        "others as early adopters of Jetson Thor, but none of them "
                        "publishes its control architecture or loop timing, so this "
                        "build sheet is representative and its numbers are the "
                        "twin's. The robot runs a vision-language-action model at "
                        "20 Hz. Each cycle takes camera frames over Holoscan Sensor "
                        "Bridge, runs 41 ms of inference on the module's GPU, "
                        "checks the result on the real-time CPU cores, and writes "
                        "joint targets to the bus, with 2 ms to spare. The 41 ms "
                        "is what an independent engine reached for GR00T N1.6; "
                        "NVIDIA's own published figures on Thor are 92 ms for "
                        "that model with TensorRT and 35.6 ms for the newer N1.7, "
                        "so whether 20 Hz holds depends on the model and the "
                        "inference stack."
                    ),
                    novice=(
                        "NVIDIA names Agility Robotics, Boston Dynamics, Figure and "
                        "others as early users of Jetson Thor. None of them publishes "
                        "how its robot's control system is arranged or how its timing "
                        "works. So this description is a representative one, and its "
                        "numbers are this twin's own. The robot runs a "
                        "vision-language-action model, an AI model that takes in camera "
                        "pictures and an instruction and produces movements. It runs "
                        "it 20 times a second. In each cycle the robot takes pictures "
                        "from its cameras over Holoscan Sensor Bridge, NVIDIA's camera "
                        "link over Ethernet. It runs the model on the module's graphics "
                        "processor, which takes 41 milliseconds. It checks the result "
                        "on the processor cores that keep strict time. And it sends "
                        "positions to the joints, with 2 milliseconds left over. The 41 "
                        "milliseconds is what an independent developer's software "
                        "reached for the model called GR00T N1.6. NVIDIA's own "
                        "published figures on Thor are 92 milliseconds for that model "
                        "using its TensorRT tool, and 35.6 milliseconds for the newer "
                        "N1.7. So whether 20 cycles a second can be kept up depends on "
                        "the model and on the software used to run it."
                    ),
                    expert=(
                        "NVIDIA names Agility Robotics, Boston Dynamics, Figure and "
                        "others as early adopters, but none publishes its control "
                        "architecture or loop timing, so this build is representative "
                        "and the numbers are the twin's. A VLA at 20 Hz: frames over "
                        "HSB, 41 ms of inference, a check on the real-time cores, a bus "
                        "write, 2 ms spare. The 41 ms is an independent engine's GR00T "
                        "N1.6 figure; NVIDIA's own on Thor are 92 ms (N1.6, TensorRT) "
                        "and 35.6 ms (N1.7), so 20 Hz depends on model and stack."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "The building's wireless coverage is good in the aisles "
                        "and poor behind the racking. That does not matter to the "
                        "loop, because no stage of it touches the radio: the hop "
                        "counter reads zero on every step. The radio carries the "
                        "next task, the logs and tonight's model update. If the "
                        "same model ran on a server, each cycle would cross the "
                        "link twice, and with a 30 ms round trip it would finish "
                        "4 ms late even though the server's GPU is three times "
                        "faster. Behind the racking it would not finish at all."
                    ),
                    novice=(
                        "The wireless signal in the building is good in the aisles and "
                        "poor behind the storage racks. That makes no difference to the "
                        "control cycle, because no stage of it uses the radio. The "
                        "twin's counter of trips across a network reads zero on every "
                        "step. The radio carries the next job, the records of what the "
                        "robot did, and tonight's update to the AI model. Now suppose "
                        "the same model ran on a server elsewhere in the building. "
                        "Every cycle would have to cross the wireless link twice, there "
                        "and back. With a round trip of 30 milliseconds, the cycle "
                        "would finish 4 milliseconds late, even though the server's "
                        "graphics processor is three times faster. Behind the racks it "
                        "would not finish at all."
                    ),
                    expert=(
                        "Coverage is good in the aisles and poor behind the racking, "
                        "which the loop never notices: no stage touches the radio and "
                        "the hop counter reads zero on every step. The radio carries "
                        "tasks, logs and model updates. Offloaded, each cycle would "
                        "cross the link twice and, at a 30 ms round trip, finish 4 ms "
                        "late despite a GPU three times faster; behind the racking, not "
                        "at all."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(category_id="module", option_id="t5000", qty=1,
                        rationale="The 41 ms inference in the ledger is a T5000 figure; a smaller module would hold a lower rate."),
            UseCaseItem(category_id="policy-model", option_id="gr00t-vla", qty=1,
                        rationale="The two-part model the trace's reason and act stages are modelled on."),
            UseCaseItem(category_id="policy-model", option_id="action-chunking", qty=1,
                        rationale="Sixteen targets per inference keep the drives supplied if one cycle runs long."),
            UseCaseItem(category_id="sensor-inputs", option_id="hsb-ethernet", qty=1,
                        rationale="Head and wrist cameras are far from a chest-mounted computer; Ethernet reaches."),
            UseCaseItem(category_id="control-io", option_id="can-bus", qty=2,
                        rationale="Both of the kit's CAN headers: joint state in, joint targets out."),
            UseCaseItem(category_id="real-time", option_id="rt-kernel", qty=1,
                        rationale="Bounds the wake-up at the top of every cycle."),
            UseCaseItem(category_id="real-time", option_id="safety-check", qty=1,
                        rationale="Deterministic limits between a learned model and the motors."),
            UseCaseItem(category_id="power-mode", option_id="maxn", qty=1,
                        rationale="20 Hz needs the full inference speed; the cap model shows what a lower mode would cost. NVIDIA calls MAXN experimental and makes 120W the default."),
            UseCaseItem(category_id="connectivity", option_id="wifi-6e", qty=1,
                        rationale="Tasks, logs and updates. Nothing with a deadline."),
        ],
        outcomes=[
            Stat(label="Basis", value="Representative; adopters are NVIDIA's list, the build is the twin's"),
            Stat(label="Loop", value="20 Hz · 48,000 µs of work in a 50,000 µs period (illustrative)"),
            Stat(label="Network hops in the loop", value="0 (computed from the map)"),
            Stat(label="Same loop, inference offloaded", value="2 hops · 54,000 µs · late by 4,000 µs"),
        ],
    ),
    UseCase(
        id="mobile-robot-on-a-power-budget",
        title="A mobile robot that trades loop rate for battery",
        summary=(
            "Representative. A wheeled inspection robot on a long shift "
            "caps the module's power, and accepts a slower loop as the "
            "price."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "A wheeled robot that inspects a site for a whole shift "
                        "does not need a humanoid's reflexes, and it does need its "
                        "battery to last. The module's power range is 40 to 130 W "
                        "(NVIDIA). In the twin's ledger a full-rate cycle draws "
                        "about 103 W on average, so the computer alone would use "
                        "roughly 830 watt-hours over an eight-hour shift."
                    ),
                    novice=(
                        "A robot on wheels that inspects a site for a whole working "
                        "shift does not need the quick reflexes of a humanoid robot. It "
                        "does need its battery to last. NVIDIA gives the module a "
                        "power range of 40 to 130 watts. In the twin's ledger, a cycle "
                        "running at full rate uses about 103 watts on average. At that "
                        "rate the computer alone would use roughly 830 watt-hours over "
                        "a shift of eight hours. A watt-hour is one watt used for one "
                        "hour."
                    ),
                    expert=(
                        "A shift-long wheeled inspection robot needs battery life more "
                        "than reflexes. The module's range is 40 to 130 W (NVIDIA); at "
                        "the ledger's roughly 103 W average the computer alone uses "
                        "about 830 Wh over eight hours."
                    ),
                )
            ),
            (
                "Capping the module lower cuts that, and the twin's model "
                "says what it costs: a stage that would draw more than the "
                "cap takes proportionally longer. At a 70 W cap the work "
                "in a cycle grows from 48,000 µs to about 74,000 µs, so "
                "the loop can hold about 13.5 Hz where it held 20. For a "
                "robot rolling at walking pace that is a fair trade. The "
                "model is deliberately crude and the figures are "
                "arithmetic on illustrative inputs. NVIDIA's real 70W "
                "mode works differently, running 12 CPU cores and 6 of "
                "the GPU's 10 processing clusters, and NVIDIA publishes "
                "no inference time for it; a real deployment "
                "would measure its own model in each mode."
            ),
        ],
        config=[
            UseCaseItem(category_id="module", option_id="t5000", qty=1,
                        rationale="Headroom for a second model; the cap, not the module, sets the watts."),
            UseCaseItem(category_id="power-mode", option_id="custom-cap", qty=1,
                        rationale="NVIDIA's 70W mode or a custom cap for the shift; the loop rate falls with it."),
            UseCaseItem(category_id="policy-model", option_id="gr00t-vla", qty=1,
                        rationale="The same class of model, held at a lower rate."),
            UseCaseItem(category_id="policy-model", option_id="second-model", qty=1,
                        rationale="A slow vision-language model that reads gauges and signs."),
            UseCaseItem(category_id="gpu-isolation", option_id="mig", qty=1,
                        rationale="Keeps the gauge-reading model from disturbing the driving policy's timing."),
            UseCaseItem(category_id="sensor-inputs", option_id="mipi-csi", qty=1,
                        rationale="Cameras sit next to the computer on a small chassis."),
            UseCaseItem(category_id="storage-memory", option_id="nvme-1tb", qty=1,
                        rationale="A shift's worth of inspection images, uploaded at the dock."),
        ],
        outcomes=[
            Stat(label="Basis", value="Representative"),
            Stat(label="Average module power at 20 Hz", value="about 103 W (illustrative)"),
            Stat(label="Highest loop rate at a 70 W cap", value="about 13.5 Hz (the twin's cap model, not NVIDIA's 70W mode)"),
            Stat(label="Module power range", value="40–130 W (NVIDIA)"),
        ],
    ),
    UseCase(
        id="develop-on-the-kit-deploy-on-the-module",
        title="Develop on the kit, deploy on the module",
        summary=(
            "Sourced in outline. A robotics team measures its loop on the "
            "developer kit, then ships the same module on its own carrier "
            "board."
        ),
        narrative=[
            (
                "The developer kit is the module on NVIDIA's reference "
                "carrier board, with a fan, a 1 TB drive and every port "
                "brought out. NVIDIA sells it at $3,499 and sells the "
                "T5000 module separately through distributors for use on "
                "partner or custom carrier boards. NVIDIA also says the "
                "kit can emulate the smaller Thor modules: its July 2026 "
                "announcement promised T3000 emulation with JetPack 7.2.1 "
                "and T2000 emulation in a later release. Both modules are "
                "announced for early 2027."
            ),
            (
                L(
                    standard=(
                        "What the team does with it is the twin's suggestion: "
                        "build the ledger. Time each stage of the real loop on the "
                        "kit in the power mode the robot will use, check that the "
                        "stages fit the period with margin, and repeat with the "
                        "target module emulated. The trace in this twin is that "
                        "exercise done once with illustrative numbers and one "
                        "independently measured inference time, taken with a "
                        "third-party engine and not with NVIDIA's stack."
                    ),
                    novice=(
                        "What the team does with the kit is this twin's suggestion: "
                        "build the timing ledger. Measure how long each stage of the "
                        "robot's real control cycle takes on the kit, in the power "
                        "setting the robot will actually use. Check that the stages fit "
                        "inside the cycle with some time to spare. Then repeat the "
                        "measurement with the kit imitating the smaller module the "
                        "robot will carry. The trace in this twin is that exercise done "
                        "once. It uses illustrative numbers, plus one time for the AI "
                        "model that was measured independently, with another "
                        "developer's software and not with NVIDIA's own."
                    ),
                    expert=(
                        "The twin's suggestion: build the ledger. Time each stage on "
                        "the kit in the robot's power mode, check the fit with margin, "
                        "and repeat with the target module emulated. The trace is that "
                        "exercise once, with illustrative numbers and one independently "
                        "measured inference time from a third-party engine, not "
                        "NVIDIA's stack."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(category_id="module", option_id="t5000", qty=1,
                        rationale="The module in the kit, and the production module for the largest models."),
            UseCaseItem(category_id="module", option_id="t3000-t2000", qty=1,
                        rationale="Emulated on the kit to see what a smaller module does to the ledger."),
            UseCaseItem(category_id="software-stack", option_id="isaac", qty=1,
                        rationale="Simulation and the foundation models the policy starts from."),
            UseCaseItem(category_id="software-stack", option_id="tensorrt", qty=1,
                        rationale="Compiles and quantizes the model; the main lever on the inference line."),
            UseCaseItem(category_id="software-stack", option_id="holoscan", qty=1,
                        rationale="The sensor pipeline, including Sensor Bridge cameras."),
            UseCaseItem(category_id="power-mode", option_id="mode-120w", qty=1,
                        rationale="Measure in the mode the robot will ship in, not the fastest one. 120W is the T5000's default and clocks the GPU lower than MAXN."),
            UseCaseItem(category_id="storage-memory", option_id="unified-128", qty=1,
                        rationale="Room for the policy, a second model and the camera buffers together."),
        ],
        outcomes=[
            Stat(label="Basis", value="Kit, price and emulation are NVIDIA's; the workflow is the twin's"),
            Stat(label="Developer kit price", value="$3,499 (NVIDIA, August 2025)"),
            Stat(label="Announced smaller modules", value="T3000, T2000: first quarter of 2027 (NVIDIA)"),
        ],
    ),
]
