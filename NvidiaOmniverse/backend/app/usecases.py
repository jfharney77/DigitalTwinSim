"""Use cases: three ways the composed stage gets used, as backend data.

Each is a build sheet whose category and option ids must resolve against
``catalog.py`` — enforced in ``tests/test_catalog.py``. Each states its
basis in its outcomes: the first is representative (it is this twin's own
trace, told as a project); the second and third rest on things NVIDIA has
published, named where they are used, with the detail around them
representative.
"""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="commissioning-review",
        title="A safety review that changes a value and nobody's file",
        summary=(
            "A reviewer lowers a robot's speed limit for commissioning, "
            "then lifts it, and the simulation engineer's file is the same "
            "bytes at the end as at the start."
        ),
        narrative=[
            "A machine builder is commissioning a robot cell. The robot "
            "comes from a CAD export, the cell from a layout tool, and the "
            "physics set-up from a simulation tool, which limits the robot "
            "to 1.5 metres per second. For the week that people will be "
            "inside the guarding, the safety reviewer wants 0.5.",
            "In a pipeline built on one shared scene file there are two "
            "ways to do this and both are poor. The reviewer edits the "
            "simulation engineer's file, and the 1.5 survives only in "
            "someone's memory or in version history. Or the reviewer sends "
            "a comment and waits for the owner to apply it, and then to "
            "un-apply it a week later.",
            "On an OpenUSD stage the reviewer writes a layer of their own "
            "holding one opinion and it is listed above the others. Every "
            "tool that opens the cell reads 0.5. When commissioning ends "
            "the layer is muted or taken off the list, and every tool "
            "reads 1.5 again, because that value never left the "
            "simulation layer. This twin's trace is this project, with a "
            "digest of every file at every step.",
            "The cost is real and worth stating to the team. The value "
            "the robot will run at is written in no single file. To know "
            "it you must compose the stage, and to know why it is what it "
            "is you must ask which layer won. Teams that adopt layering "
            "without a tool that shows the opinion stack end up guessing.",
        ],
        config=[
            UseCaseItem(
                category_id="composition", option_id="sublayers", qty=3,
                rationale=(
                    "One sublayer per author: layout, simulation, review. "
                    "Strength is their order in the root layer's list."
                ),
            ),
            UseCaseItem(
                category_id="composition", option_id="references", qty=1,
                rationale=(
                    "The robot is referenced from the CAD export, so a "
                    "re-export flows in without anyone re-importing it."
                ),
            ),
            UseCaseItem(
                category_id="composition", option_id="muting", qty=1,
                rationale=(
                    "Switching the review layer off is how the limit is "
                    "lifted; no value is typed back in."
                ),
            ),
            UseCaseItem(
                category_id="authoring", option_id="native-export", qty=1,
                rationale=(
                    "The CAD tool writes USD itself. That is the one "
                    "conversion, and it happens once per export."
                ),
            ),
            UseCaseItem(
                category_id="app-framework", option_id="kit-app-template", qty=2,
                rationale=(
                    "A Composer-style application for layout and an "
                    "Explorer-style one for review, both built from "
                    "NVIDIA's templates."
                ),
            ),
            UseCaseItem(
                category_id="storage", option_id="plain-files", qty=1,
                rationale=(
                    "Five small files with per-file write permission are "
                    "enough; nothing here needs live synchronization."
                ),
            ),
        ],
        outcomes=[
            Stat(label="Basis", value="Representative — this twin's own trace"),
            Stat(label="Files changed by a non-owner", value="0"),
            Stat(label="Speed limit", value="1.5 → 0.5 → 1.5 m/s (illustrative)"),
            Stat(label="Files written to lift the limit", value="0"),
        ],
    ),
    UseCase(
        id="fleet-in-a-facility",
        title="Testing a robot fleet in a facility that many teams describe",
        summary=(
            "A warehouse stage assembled from a building model, racking, "
            "and robot assets, with the simulation's changes kept in a "
            "layer of their own."
        ),
        narrative=[
            "NVIDIA publishes a blueprint named Mega for simulating fleets "
            "of robots in a facility's digital twin; it is listed on "
            "NVIDIA's Omniverse developer page. What follows is a "
            "representative way such a facility stage is put together, "
            "not a description of any named deployment.",
            "The building arrives from an architecture tool, the racking "
            "and conveyors from a layout tool, and each robot model from "
            "its maker. The robots are references: two hundred of them on "
            "the stage are two hundred pointers to a handful of asset "
            "files. A real stage of this size would also use payloads, "
            "which let parts of the scene stay unloaded, and variant "
            "sets, for alternatives such as a robot with and without a "
            "lift. This twin's engine models neither and says so.",
            "The simulation team must change things to run tests: block "
            "an aisle, move a charging station, slow a conveyor. Those "
            "changes go in a scenario layer, the strongest sublayer, one "
            "per test. The facility team's files are read and never "
            "written. A hundred scenarios are a hundred small layers over "
            "one facility, not a hundred copies of it.",
        ],
        config=[
            UseCaseItem(
                category_id="blueprints", option_id="mega", qty=1,
                rationale=(
                    "NVIDIA's reference workflow for exactly this job; "
                    "adapt it, do not expect a finished product."
                ),
            ),
            UseCaseItem(
                category_id="composition", option_id="references", qty=200,
                rationale=(
                    "Each robot on the floor is a reference to a shared "
                    "asset file (the count is illustrative)."
                ),
            ),
            UseCaseItem(
                category_id="composition", option_id="sublayers", qty=4,
                rationale=(
                    "Building, layout, operations, and a scenario layer "
                    "on top that holds only the test's changes."
                ),
            ),
            UseCaseItem(
                category_id="composition", option_id="other-arcs", qty=1,
                rationale=(
                    "Payloads and variant sets are what make a stage this "
                    "large practical. Not modelled by this twin."
                ),
            ),
            UseCaseItem(
                category_id="robotics", option_id="isaac-sim", qty=1,
                rationale="The simulator that runs the robots against the stage.",
            ),
            UseCaseItem(
                category_id="storage", option_id="nucleus-enterprise", qty=1,
                rationale=(
                    "Several teams editing at once want change "
                    "notification, which is what the server adds."
                ),
            ),
        ],
        outcomes=[
            Stat(
                label="Basis",
                value="Blueprint: NVIDIA's developer page. Configuration: representative",
            ),
            Stat(label="Copies of the facility per scenario", value="0"),
            Stat(label="Robot count", value="200 (illustrative)"),
        ],
    ),
    UseCase(
        id="library-in-an-existing-app",
        title="Adding rendering to an existing application without adopting Kit",
        summary=(
            "A software vendor keeps its own application and file "
            "handling, and takes one Omniverse library for one job."
        ),
        narrative=[
            "Before the libraries, using Omniverse's renderer meant "
            "building on Kit or sending data to a Kit application. "
            "NVIDIA's April 2026 "
            "post on the Omniverse libraries describes a different route: "
            "an existing application links a library such as ovrtx and "
            "calls it. The post names ABB Robotics, Adobe, Cadence, PTC, "
            "Siemens and Synopsys in connection with the libraries. The "
            "configuration below is representative of that route and is "
            "not a description of any one of those companies' products.",
            "The vendor's application already has a scene of its own. It "
            "writes that scene to USD layers, hands the composed stage to "
            "the rendering library, and gets images or simulated sensor "
            "data back. Its customers' files stay where they are; NVIDIA "
            "describes ovstorage as the piece that reaches existing "
            "stores without a migration.",
            "The libraries were early access at that date, by NVIDIA's "
            "own account, with interfaces that may change between "
            "releases and a production release planned for later in "
            "2026. On 27 November 2026 that release had not arrived: "
            "ovrtx stood at 0.7.0 and ovphysx at 0.8.0, both still "
            "labelled pre-release. A vendor shipping to customers in the "
            "meantime is building on something that can move.",
        ],
        config=[
            UseCaseItem(
                category_id="libraries", option_id="ovrtx", qty=1,
                rationale=(
                    "Rendering and sensor simulation as a call, with no "
                    "second application for the user to learn."
                ),
            ),
            UseCaseItem(
                category_id="libraries", option_id="ovstage", qty=1,
                rationale=(
                    "The shared run-time scene the renderer reads; the "
                    "composed stage of this twin's map."
                ),
            ),
            UseCaseItem(
                category_id="authoring", option_id="native-export", qty=1,
                rationale=(
                    "The application writes USD itself, the one "
                    "conversion on the path."
                ),
            ),
            UseCaseItem(
                category_id="storage", option_id="ovstorage", qty=1,
                rationale=(
                    "Customers' data stays in the stores and product-data "
                    "systems it is already in."
                ),
            ),
            UseCaseItem(
                category_id="scene-description", option_id="usd-layers", qty=1,
                rationale=(
                    "The hand-off between the application and the library "
                    "is layers, so nothing between them is converted."
                ),
            ),
        ],
        outcomes=[
            Stat(
                label="Basis",
                value="Route and partner names: NVIDIA, April 2026. Configuration: representative",
            ),
            Stat(
                label="Library status",
                value="Pre-release, 0.x (GitHub, 27 November 2026)",
            ),
            Stat(label="Conversions between application and renderer", value="0"),
        ],
    ),
]
