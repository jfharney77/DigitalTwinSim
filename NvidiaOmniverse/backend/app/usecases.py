"""Use cases: three ways the composed stage gets used, as backend data.

Each is a build sheet whose category and option ids must resolve against
``catalog.py`` — enforced in ``tests/test_catalog.py``. Each states its
basis in its outcomes: the first is representative (it is this twin's own
trace, told as a project); the second and third rest on things NVIDIA has
published, named where they are used, with the detail around them
representative.
"""

from __future__ import annotations

from .leveling import L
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
            L(
                standard=(
                    "A machine builder is commissioning a robot cell. The robot "
                    "comes from a CAD export, the cell from a layout tool, and the "
                    "physics set-up from a simulation tool, which limits the robot "
                    "to 1.5 metres per second. For the week that people will be "
                    "inside the guarding, the safety reviewer wants 0.5."
                ),
                novice=(
                    "A company that builds machines is getting a robot cell ready "
                    "for use. A cell is the fenced-off area in which a robot "
                    "works. The robot's 3D model comes out of an engineering "
                    "design program. The arrangement of the cell comes from a "
                    "layout program. The physics settings come from a simulation "
                    "program, which limits the robot to 1.5 metres per second. "
                    "For the week when people will be working inside the safety "
                    "fence, the person responsible for safety wants the limit to "
                    "be 0.5."
                ),
                expert=(
                    "A robot cell in commissioning: robot from a CAD export, cell "
                    "from a layout tool, physics from a simulation tool that "
                    "limits the robot to 1.5 m/s. For the week people are inside "
                    "the guarding, the safety reviewer wants 0.5."
                ),
            ),
            L(
                standard=(
                    "In a pipeline built on one shared scene file there are two "
                    "ways to do this and both are poor. The reviewer edits the "
                    "simulation engineer's file, and the 1.5 survives only in "
                    "someone's memory or in version history. Or the reviewer sends "
                    "a comment and waits for the owner to apply it, and then to "
                    "un-apply it a week later."
                ),
                novice=(
                    "Where the whole scene is kept in one shared file, there are "
                    "two ways to do this, and neither is good. In the first, the "
                    "safety reviewer changes the simulation engineer's file. The "
                    "figure of 1.5 then survives only in somebody's memory, or in "
                    "the file's history if one is kept. In the second, the "
                    "reviewer sends a note and waits for the file's owner to make "
                    "the change, and then to undo it a week later."
                ),
                expert=(
                    "With one shared scene file both options are poor: edit the "
                    "simulation engineer's file, leaving 1.5 in memory or version "
                    "history, or send a comment and wait for the owner to apply "
                    "it and later un-apply it."
                ),
            ),
            L(
                standard=(
                    "On an OpenUSD stage the reviewer writes a layer of their own "
                    "holding one opinion and it is listed above the others. Every "
                    "tool that opens the cell reads 0.5. When commissioning ends "
                    "the layer is muted or taken off the list, and every tool "
                    "reads 1.5 again, because that value never left the "
                    "simulation layer. This twin's trace is this project, with a "
                    "digest of every file at every step."
                ),
                novice=(
                    "In an OpenUSD scene, the reviewer writes a small file of "
                    "their own. It contains one value, and it is placed above the "
                    "others in the list. Every program that opens the cell now "
                    "reads 0.5. When the week is over, the reviewer's file is "
                    "switched off or taken out of the list. Every program reads "
                    "1.5 again, because that value never left the simulation "
                    "engineer's file. This twin's trace is this very project. At "
                    "each step it shows a fingerprint of every file, so you can "
                    "check that none was changed."
                ),
                expert=(
                    "The reviewer authors a one-opinion layer listed above the "
                    "others; every tool reads 0.5. Muted or delisted afterwards, "
                    "every tool reads 1.5, which never left the simulation layer. "
                    "The trace is this project, with a digest of every file at "
                    "every step."
                ),
            ),
            L(
                standard=(
                    "The cost is real and worth stating to the team. The value "
                    "the robot will run at is written in no single file. To know "
                    "it you must compose the stage, and to know why it is what it "
                    "is you must ask which layer won. Teams that adopt layering "
                    "without a tool that shows the opinion stack end up guessing."
                ),
                novice=(
                    "There is a real cost, and the team should be told about it. "
                    "The speed the robot will actually run at is not written in "
                    "any one file. To find it out, you have to combine the files "
                    "into the scene. To find out why it has that value, you have "
                    "to ask which file won. A team that takes up layering without "
                    "a tool that shows the full stack of competing values ends up "
                    "guessing."
                ),
                expert=(
                    "The cost: the effective value is in no single file. Knowing "
                    "it means composing the stage, and knowing why means asking "
                    "which layer won. Without a tool that shows the opinion "
                    "stack, teams guess."
                ),
            ),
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
            L(
                standard=(
                    "NVIDIA publishes a blueprint named Mega for simulating fleets "
                    "of robots in a facility's digital twin; it is listed on "
                    "NVIDIA's Omniverse developer page. What follows is a "
                    "representative way such a facility stage is put together, "
                    "not a description of any named deployment."
                ),
                novice=(
                    "NVIDIA publishes a worked example, which it calls a "
                    "blueprint, named Mega. It is for simulating whole fleets of "
                    "robots inside a 3D copy of a building, and it is listed on "
                    "NVIDIA's Omniverse developer page. What follows is a typical "
                    "way the scene for such a building is put together. It does "
                    "not describe any particular company's installation."
                ),
                expert=(
                    "Mega is NVIDIA's blueprint for multi-robot fleet simulation "
                    "in a facility's digital twin, listed on its Omniverse "
                    "developer page. What follows is a representative facility "
                    "stage, not a named deployment."
                ),
            ),
            L(
                standard=(
                    "The building arrives from an architecture tool, the racking "
                    "and conveyors from a layout tool, and each robot model from "
                    "its maker. The robots are references: two hundred of them on "
                    "the stage are two hundred pointers to a handful of asset "
                    "files. A real stage of this size would also use payloads, "
                    "which let parts of the scene stay unloaded, and variant "
                    "sets, for alternatives such as a robot with and without a "
                    "lift. This twin shows both in its variants-and-payloads "
                    "scenario, not at this scale."
                ),
                novice=(
                    "The building comes from an architect's design program. The "
                    "shelving and conveyor belts come from a layout program. Each "
                    "model of robot comes from the company that makes it. The "
                    "robots are brought in as references. Two hundred robots in "
                    "the scene are two hundred pointers to a handful of files, "
                    "not two hundred copies. A real scene of this size would also "
                    "use two features this twin leaves out. Payloads let parts of "
                    "the scene stay unloaded until they are needed. Variant sets "
                    "hold alternatives, such as a robot with a lift and one "
                    "without. This twin shows both in a scenario of its own, on "
                    "one robot rather than two hundred."
                ),
                expert=(
                    "Building from an architecture tool, racking and conveyors "
                    "from a layout tool, robot models from their makers. Robots "
                    "are references: two hundred on the stage point at a handful "
                    "of asset files. A real stage this size would also use "
                    "payloads and variant sets, shown on one robot in the "
                    "variants-and-payloads scenario."
                ),
            ),
            L(
                standard=(
                    "The simulation team must change things to run tests: block "
                    "an aisle, move a charging station, slow a conveyor. Those "
                    "changes go in a scenario layer, the strongest sublayer, one "
                    "per test. The facility team's files are read and never "
                    "written. A hundred scenarios are a hundred small layers over "
                    "one facility, not a hundred copies of it."
                ),
                novice=(
                    "To run tests, the simulation team has to change things: "
                    "block an aisle, move a charging point, slow down a conveyor. "
                    "Each test's changes go into a file of their own, called a "
                    "scenario layer, placed at the top of the stack where it wins "
                    "any disagreement. The files belonging to the team that runs "
                    "the building are read and never written to. A hundred tests "
                    "are then a hundred small files laid over one building. They "
                    "are not a hundred copies of the building."
                ),
                expert=(
                    "Test changes (a blocked aisle, a moved charger, a slowed "
                    "conveyor) go in a scenario layer, the strongest sublayer, "
                    "one per test. Facility files are read, never written. A "
                    "hundred scenarios are a hundred small layers over one "
                    "facility."
                ),
            ),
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
                category_id="composition", option_id="variants-payloads", qty=1,
                rationale=(
                    "Payloads and variant sets are what make a stage this "
                    "large practical."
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
            L(
                standard=(
                    "Before the libraries, using Omniverse's renderer meant "
                    "building on Kit or sending data to a Kit application. "
                    "NVIDIA's April 2026 "
                    "post on the Omniverse libraries describes a different route: "
                    "an existing application links a library such as ovrtx and "
                    "calls it. The post names ABB Robotics, Adobe, Cadence, PTC, "
                    "Siemens and Synopsys in connection with the libraries. The "
                    "configuration below is representative of that route and is "
                    "not a description of any one of those companies' products."
                ),
                novice=(
                    "Before the libraries existed, a company that wanted "
                    "Omniverse's image-making had two choices. It could build its "
                    "program on NVIDIA's Kit toolkit, or it could send its data "
                    "to a program built on Kit. NVIDIA's April 2026 post on the "
                    "Omniverse libraries describes another way. A program that "
                    "already exists includes a library such as ovrtx and calls on "
                    "it directly. The post names ABB Robotics, Adobe, Cadence, "
                    "PTC, Siemens and Synopsys in connection with the libraries. "
                    "The arrangement described below is typical of this approach. "
                    "It is not a description of any one of those companies' "
                    "products."
                ),
                expert=(
                    "Previously the renderer meant building on Kit or sending "
                    "data to a Kit application. NVIDIA's April 2026 post "
                    "describes linking a library such as ovrtx into an existing "
                    "application, and names ABB Robotics, Adobe, Cadence, PTC, "
                    "Siemens and Synopsys. The configuration below is "
                    "representative, not any one company's product."
                ),
            ),
            L(
                standard=(
                    "The vendor's application already has a scene of its own. It "
                    "writes that scene to USD layers, hands the composed stage to "
                    "the rendering library, and gets images or simulated sensor "
                    "data back. Its customers' files stay where they are; NVIDIA "
                    "describes ovstorage as the piece that reaches existing "
                    "stores without a migration."
                ),
                novice=(
                    "The software company's program already has its own way of "
                    "holding a scene. It writes that scene out as OpenUSD layers. "
                    "It hands the combined scene to the image-making library, and "
                    "gets back pictures, or imitation sensor readings. Its "
                    "customers' files stay where they already are. NVIDIA "
                    "describes ovstorage as the piece that reaches files in "
                    "existing storage without their having to be moved."
                ),
                expert=(
                    "The application writes its own scene to USD layers, hands "
                    "the composed stage to the rendering library and receives "
                    "images or simulated sensor data. Customer files stay put; "
                    "ovstorage is NVIDIA's piece for reaching existing stores "
                    "without migration."
                ),
            ),
            L(
                standard=(
                    "The libraries were early access at that date, by NVIDIA's "
                    "own account, with interfaces that may change between "
                    "releases and a production release planned for later in "
                    "2026. On 27 November 2026 that release had not arrived: "
                    "ovrtx stood at 0.7.0 and ovphysx at 0.8.0, both still "
                    "labelled pre-release. A vendor shipping to customers in the "
                    "meantime is building on something that can move."
                ),
                novice=(
                    "At that date the libraries were early access, in NVIDIA's "
                    "own words. That means the way programs use them might change "
                    "from one release to the next. A finished release was planned "
                    "for later in 2026. On 27 November 2026 it had not arrived. "
                    "ovrtx stood at version 0.7.0 and ovphysx at 0.8.0, and both "
                    "were still labelled pre-release. A software company selling "
                    "to customers in the meantime is building on something that "
                    "may shift under it."
                ),
                expert=(
                    "Early access by NVIDIA's account, interfaces subject to "
                    "change, production planned for later in 2026. Not arrived by "
                    "27 November 2026: ovrtx 0.7.0 and ovphysx 0.8.0, both "
                    "pre-release. A vendor shipping meanwhile builds on something "
                    "that can move."
                ),
            ),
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
