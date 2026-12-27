"""Composition map: an OpenUSD stage under NVIDIA Omniverse, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. The geometry is a
logical diagram, not a screen from any product.

The map reads in two directions. Left to right is the path from authors to
readers: the tools that write files, the files, the composition step, the
composed stage. Top to bottom, inside the file column, is strength: the
strongest sublayer is the top row. Four features of the drawing carry the
lesson and are pinned in ``tests/test_anatomy.py``:

* Every layer is **the same box**. Strength is position in the stack and
  nothing else; a diagram that drew the winning layer larger would be
  saying the file is more important, and it is not.
* The sublayer rows are drawn top to bottom in **the engine's own strength
  order** — the test imports ``SUBLAYER_ORDER`` and compares.
* The referenced asset sits **below the stack with a gap**, and the root
  layer's strip does not reach it: the asset is not a sublayer, it is
  reached across a reference arc, and that is why it is weakest.
* Each tool sits **beside the one row it owns**, and the composed stage is
  **the only thing drawn across every layer** — because it belongs to none
  of them.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import Photo, SourceLink, StageAnatomy, StageRegion, Stat

# The only shipped visual is a self-contained schematic drawn for this
# project — not an NVIDIA product image — with an honest credit line.
STAGE_ILLO = Photo(
    url="/omniverse-stage.svg",
    caption=(
        "Four files, one composed stage. The sublayers are stacked strongest "
        "first; the robot asset is reached across a reference and sits "
        "beneath them all. The value a tool reads comes from the highest "
        "layer that has an opinion, and no lower file is rewritten."
    ),
    credit="Schematic illustration by this project — not an NVIDIA product image",
)

TOOL_X, TOOL_W = 2.0, 18.0
LAYER_X, LAYER_W = 23.0, 30.0
ROOT_X, ROOT_W = 55.0, 6.0
ROW_H = 9.0
ROW_Y = {"review": 12.0, "sim": 23.0, "layout": 34.0, "asset": 47.0}
RESOLVER_X, RESOLVER_W = 64.0, 8.0
STAGE_X, STAGE_W = 75.0, 23.0
BODY_Y, BODY_H = 12.0, 44.0


ANATOMY = StageAnatomy(
    id="omniverse",
    name="NVIDIA Omniverse — an OpenUSD stage, composed",
    vendor="NVIDIA (OpenUSD: Pixar, now the Alliance for OpenUSD)",
    form_factor="Software: libraries and a development kit over OpenUSD layers",
    generation=(
        "Omniverse libraries (pre-release, 0.x, November 2026) and Kit SDK; "
        "AOUSD Core Specification 1.0 (December 2025), 1.1.0 (August 2026)"
    ),
    year=2026,
    width=100,
    height=66,
    overview=L(
        novice=(
            "NVIDIA Omniverse is software for building 3D simulations of real "
            "things, such as a factory, a warehouse or a robot. It is not one "
            "program. It is a set of building blocks that other programs use, "
            "and all of them read scenes written in OpenUSD, an open file "
            "format for 3D scenes that Pixar created and published. The part "
            "worth understanding first is how OpenUSD lets several people "
            "work on one scene. Each person or tool saves its own file, "
            "called a layer. A layer holds statements, such as 'this robot "
            "may move at 2.0 metres per second'. The files are stacked in an "
            "order, and when two of them disagree, the higher one wins. The "
            "lower file is not changed. The finished scene, called the stage, "
            "is worked out from the stack each time a program opens it. This "
            "map shows four files on the left of centre, the tools that own "
            "them further left, and the worked-out scene on the right. Play "
            "the story and watch one number: a reviewer lowers the robot's "
            "speed limit without touching anyone's file, and when the "
            "reviewer's layer is switched off the earlier number is simply "
            "there again."
        ),
        plain=(
            "NVIDIA Omniverse is a set of libraries and a development kit for "
            "building simulation and digital-twin applications on OpenUSD, "
            "the open 3D scene format that came out of Pixar. Every Omniverse "
            "application reads a stage: a scene that is not one file but the "
            "result of combining many files, called layers. Each layer holds "
            "opinions, which are statements of a value. Layers are ordered "
            "by strength, and where two disagree the stronger wins when the "
            "stage is read. The weaker file is left exactly as it was. This "
            "map draws that arrangement: the tools on the left each own one "
            "file, the files are stacked strongest first, a composition step "
            "orders their opinions, and the composed stage on the right is "
            "what a renderer or a physics engine actually sees. The trace "
            "follows one value, a robot's speed limit, as a simulation tool "
            "and then a reviewer each set it, and then as the reviewer's "
            "layer is muted and the earlier value returns. Two counters stay "
            "at zero throughout: files changed by someone other than their "
            "owner, and files converted between tools."
        ),
        standard=(
            "NVIDIA Omniverse is a set of libraries, a development kit (Kit "
            "SDK) and reference workflows for building simulation and "
            "digital-twin applications on OpenUSD, the scene description "
            "Pixar open-sourced in 2016 and that the Alliance for OpenUSD "
            "now standardizes. What every Omniverse application reads is a "
            "stage, and a stage is not a file. It is composed on demand from "
            "layers, each holding opinions about prims (the scene's named "
            "objects) and their attributes. OpenUSD orders opinions by a "
            "fixed strength rule; the strongest wins at read time and no "
            "weaker layer is modified. The map draws one small stage: four "
            "authors on the left, each beside the one file it owns; the root "
            "layer and its three sublayers stacked strongest first; the "
            "robot asset below them, reached across a reference; the "
            "composition step; and the composed stage, the only shape that "
            "spans every layer. The trace follows a robot's speed limit "
            "through three opinions and a mute, with a per-file digest "
            "ledger showing that no author's file was changed by anyone "
            "else. Read it beside DellPrivateCloud, where a layer of a stack "
            "is swapped and nothing beneath moves, and DellDataLakehouse, "
            "where the data is never copied to be used."
        ),
        technical=(
            "Omniverse: NVIDIA's libraries (ovrtx, ovphysx, ovstorage and "
            "others, pre-release in 2026) and Kit SDK for applications on "
            "OpenUSD. The unit every one of them consumes is a composed "
            "stage. The map shows a root layer with three sublayers in "
            "strength order, an asset layer reached by a reference arc, the "
            "composition step, and the stage. The engine implements local "
            "(sublayer), inherit, variant-set, reference, payload and "
            "specialize strength ordering and layer muting, every arc of "
            "LIVERPS but relocates. The main trace uses only sublayers and "
            "references; variants and payloads have a scenario of their "
            "own, and so do inherits and specializes. The main trace follows one "
            "attribute through three opinions and a mute against a SHA-256 "
            "ledger of every layer file."
        ),
        expert=(
            "Omniverse libraries and Kit over OpenUSD. One stage: root "
            "layer, three sublayers, one referenced asset. Resolver models "
            "L, I, V, R, P and S of LIVERPS (no relocates) plus muting. One attribute, three opinions, "
            "a mute; per-layer digest ledger shows zero foreign writes."
        ),
    ),
    photo=STAGE_ILLO,
    regions=[
        StageRegion(
            id="runtime", kind="runtime",
            label="Omniverse runtime — Kit app or libraries reading the stage",
            x=2, y=2, w=96, h=7,
            description=L(
                standard=(
                    "What consumes the composed stage. Until 2025 this meant an "
                    "application built on Omniverse Kit, the SDK for full OpenUSD "
                    "applications with a viewport and a user interface, and Kit "
                    "remains NVIDIA's recommendation for building a new "
                    "application of that kind. In 2026 NVIDIA also publishes the "
                    "pieces separately as Omniverse libraries with C and Python "
                    "interfaces that run without a user interface: ovrtx (RTX "
                    "rendering and sensor simulation), ovphysx (PhysX-based "
                    "physics that reads USD directly), ovstage (a shared scene "
                    "data layer at run time), and others. NVIDIA's April 2026 "
                    "post describes ovrtx, ovphysx and ovstorage as early "
                    "access, with a production release planned for later in "
                    "2026. On 27 November 2026 that release had not appeared: "
                    "the newest GitHub releases were ovrtx 0.7.0, ovphysx 0.8.0 "
                    "and ovstorage 0.4.0, each still labelled pre-release or "
                    "preview. Either way the runtime reads the stage and has no "
                    "idea which file a value came from. That is the point of "
                    "drawing it above everything, connected only to the result."
                ),
                novice=(
                    "This is the software that uses the finished scene. Until "
                    "2025 that meant a program built on Omniverse Kit, NVIDIA's "
                    "toolkit for complete OpenUSD programs with a 3D view and "
                    "windows and buttons. Kit is still what NVIDIA recommends for "
                    "building a new program of that sort. In 2026 NVIDIA also "
                    "offers the parts separately, as Omniverse libraries that "
                    "other programs can call from the C and Python languages and "
                    "that run with no screen at all. There is ovrtx, for "
                    "realistic images and imitation sensors. There is ovphysx, "
                    "for physics read straight from OpenUSD. There is ovstage, a "
                    "shared copy of the scene held while programs are running. "
                    "And there are others. NVIDIA's April 2026 post describes "
                    "ovrtx, ovphysx and ovstorage as early access, with a "
                    "finished release planned for later in 2026. On 27 November "
                    "2026 that release had not appeared. The newest versions on "
                    "GitHub were ovrtx 0.7.0, ovphysx 0.8.0 and ovstorage 0.4.0, "
                    "each still labelled pre-release or preview. Whichever is "
                    "used, this software reads the finished scene and has no idea "
                    "which file any value came from. That is why it is drawn "
                    "above everything else and joined only to the result."
                ),
                expert=(
                    "The consumer of the composed stage. Kit remains NVIDIA's "
                    "recommendation for a new full application; in 2026 the "
                    "pieces are also published as headless libraries with C and "
                    "Python interfaces: ovrtx, ovphysx, ovstage and others. Early "
                    "access per NVIDIA's April 2026 post, production planned for "
                    "later in 2026; on 27 November 2026 still pre-release or "
                    "preview (ovrtx 0.7.0, ovphysx 0.8.0, ovstorage 0.4.0). The "
                    "runtime reads the stage and cannot tell which file a value "
                    "came from."
                ),
            ),
        ),
        StageRegion(
            id="tool-review", kind="tool", label="Reviewer",
            x=TOOL_X, y=ROW_Y["review"], w=TOOL_W, h=ROW_H,
            description=L(
                standard=(
                    "A person checking the cell in a review application. The "
                    "reviewer owns one file, review.usda, and writes nothing "
                    "else. In a pipeline built on a shared scene file a reviewer "
                    "either sends comments for someone else to apply or edits "
                    "the file directly. Here the reviewer's change is a file of "
                    "its own, which can be read, compared, switched off or "
                    "deleted without touching the work it comments on."
                ),
                novice=(
                    "A person checking the robot cell in a program made for "
                    "reviewing. The reviewer owns one file, review.usda, and "
                    "writes to nothing else. Where a whole scene is kept in one "
                    "shared file, a reviewer has two choices: send notes for "
                    "someone else to act on, or change the shared file directly. "
                    "Here the reviewer's change is a separate file. It can be "
                    "read, compared with other versions, switched off, or "
                    "deleted, all without touching the work it comments on."
                ),
                expert=(
                    "The reviewer owns review.usda and writes nothing else. The "
                    "change is a file of its own: readable, comparable, mutable "
                    "or deletable without touching the work it comments on."
                ),
            ),
        ),
        StageRegion(
            id="tool-sim", kind="tool", label="Simulation tool",
            x=TOOL_X, y=ROW_Y["sim"], w=TOOL_W, h=ROW_H,
            description=L(
                standard=(
                    "The tool that sets the scene up for physics: which bodies "
                    "are rigid, how fast things may move, how finely time is "
                    "stepped. It owns sim.usda. It reads the robot and the "
                    "layout through the composed stage and writes only its own "
                    "layer, so a simulation engineer never needs write access to "
                    "the CAD export or the layout."
                ),
                novice=(
                    "The program that prepares the scene for physics. It decides "
                    "which objects are solid bodies, how fast things are allowed "
                    "to move, and how small the steps of time are in the "
                    "calculation. It owns the file sim.usda. It sees the robot "
                    "and the layout by reading the finished scene, and it writes "
                    "only to its own file. So a simulation engineer never needs "
                    "permission to change the robot's design file or the layout "
                    "file."
                ),
                expert=(
                    "The simulation tool: rigid bodies, speed limits, time step. "
                    "Owns sim.usda, reads robot and layout through the composed "
                    "stage and writes only its own layer, so it needs no write "
                    "access to the CAD export or layout."
                ),
            ),
        ),
        StageRegion(
            id="tool-layout", kind="tool", label="Layout tool",
            x=TOOL_X, y=ROW_Y["layout"], w=TOOL_W, h=ROW_H,
            description=L(
                standard=(
                    "The tool that arranges the cell: where the robot stands, "
                    "how long the conveyor is. It owns layout.usda and, in this "
                    "twin's telling, the root layer cell.usda as well. The root "
                    "layer's sublayer list is the one piece of shared structure "
                    "on the stage, and whoever owns it decides which files have "
                    "a say and in what order. That assignment is this twin's "
                    "reading of a sensible workflow, not something OpenUSD "
                    "requires."
                ),
                novice=(
                    "The program that arranges the cell: where the robot stands, "
                    "how long the conveyor belt is. It owns the file layout.usda. "
                    "In this twin's telling it also owns the root file, "
                    "cell.usda. The root file holds the list of the other files, "
                    "and that list is the one thing in the scene that everyone "
                    "shares. Whoever owns it decides which files get a say, and "
                    "in what order. Giving it to the layout tool is this twin's "
                    "idea of a sensible way to work. OpenUSD does not require it."
                ),
                expert=(
                    "The layout tool: owns layout.usda and, in this twin's "
                    "telling, the root layer cell.usda, whose sublayer list is "
                    "the one shared structure and decides which files have a say "
                    "and in what order. The assignment is the twin's reading, not "
                    "an OpenUSD requirement."
                ),
            ),
        ),
        StageRegion(
            id="tool-cad", kind="tool", label="CAD tool",
            x=TOOL_X, y=ROW_Y["asset"], w=TOOL_W, h=ROW_H,
            description=L(
                standard=(
                    "Computer-aided design software holding the robot's "
                    "engineering model. It exports the robot to USD, and that "
                    "export is a conversion out of the tool's native format. The "
                    "twin counts it as an export and does not pretend it is "
                    "free: geometry is tessellated and not every CAD feature "
                    "has a USD equivalent. What OpenUSD removes is the "
                    "conversions after that point, between the tools that "
                    "consume the scene. NVIDIA says many of its own "
                    "connectors are now in maintenance mode, and recommends "
                    "the native USD support that application publishers ship."
                ),
                novice=(
                    "Computer-aided design software, CAD for short, which holds "
                    "the robot's engineering model. It saves the robot out as an "
                    "OpenUSD file. That is a conversion from the program's own "
                    "way of storing things. The twin counts it as one export and "
                    "does not pretend it costs nothing. Smooth surfaces are "
                    "turned into small flat pieces, and not every feature of an "
                    "engineering model has an equivalent in OpenUSD. What OpenUSD "
                    "takes away is the conversions that would come after this, "
                    "between the programs that use the scene. NVIDIA says many of "
                    "the add-ons it wrote for other companies' programs are now "
                    "only being maintained. It recommends the OpenUSD support "
                    "that the makers of those programs provide themselves."
                ),
                expert=(
                    "CAD holding the robot's engineering model. Its USD export is "
                    "a conversion and is counted: geometry is tessellated and not "
                    "every CAD feature has a USD equivalent. What OpenUSD removes "
                    "is the conversions downstream. NVIDIA says many of its "
                    "connectors are in maintenance mode and recommends "
                    "publishers' native USD support."
                ),
            ),
        ),
        StageRegion(
            id="layer-root", kind="rootlayer", label="cell.usda — root layer",
            x=ROOT_X, y=ROW_Y["review"], w=ROOT_W,
            h=ROW_Y["layout"] + ROW_H - ROW_Y["review"],
            description=L(
                standard=(
                    "The file a tool opens to get the stage. It defines the cell "
                    "and carries the sublayer list: the ordered names of the "
                    "files stacked beneath it, earlier meaning stronger. The "
                    "root layer and its sublayers together form one layer stack, "
                    "and every opinion in that stack counts as local, the "
                    "strongest class. Opinions written in the root layer itself "
                    "would beat every sublayer; this one holds none, which is "
                    "common practice. It is drawn as a strip spanning exactly "
                    "the three sublayers and stopping short of the asset, "
                    "because the asset is not on its list, and it sits between "
                    "the sublayers and the composition step because it is the "
                    "file composition opens first."
                ),
                novice=(
                    "The file a program opens to get the whole scene. It says "
                    "that the cell exists, and it holds the list of the files "
                    "stacked beneath it. The earlier a file is in that list, the "
                    "stronger it is. The root file and the files on its list "
                    "together make up one stack. Every value stated anywhere in "
                    "that stack counts as local, which is the strongest class. A "
                    "value written in the root file itself would beat every file "
                    "below it. This root file holds no such values, which is the "
                    "usual practice. On the map it is drawn as a strip that spans "
                    "exactly the three files on its list and stops short of the "
                    "robot's file, because the robot's file is not on the list. "
                    "It sits between those files and the combining step because "
                    "it is the file that step opens first."
                ),
                expert=(
                    "The root layer: defines the cell and carries the sublayer "
                    "list, earlier being stronger. Root and sublayers form one "
                    "layer stack whose opinions are all local. It holds no "
                    "opinions of its own, as is common. Drawn spanning the three "
                    "sublayers and stopping short of the asset, which is not on "
                    "its list; composition opens it first."
                ),
            ),
        ),
        StageRegion(
            id="layer-review", kind="sublayer", label="review.usda — override",
            x=LAYER_X, y=ROW_Y["review"], w=LAYER_W, h=ROW_H,
            description=L(
                standard=(
                    "The reviewer's layer: one opinion, the robot's speed limit "
                    "at 0.5 metres per second, written as an 'over', a spec "
                    "that defines nothing new and only overrides. Listed first, "
                    "it is the strongest sublayer. It can be muted, which leaves "
                    "it on disk and listed while the stage composes as if it "
                    "were absent. OpenUSD's documentation says muted layers "
                    "'do not participate in value resolution or composition'. "
                    "In OpenUSD the mute is not saved in any file. Omniverse "
                    "Kit can be set to save it in the root layer's custom data "
                    "(its 'global' muteness scope), which would make muting an "
                    "edit to cell.usda; the trace models the unsaved kind."
                ),
                novice=(
                    "The reviewer's file. It holds a single value: the robot's "
                    "speed limit, set at 0.5 metres per second. It is written as "
                    "an 'over', a kind of entry that creates nothing new and only "
                    "overrides something that already exists. Because it is first "
                    "in the list, it is the strongest of the stacked files. It "
                    "can be muted. Muting leaves the file where it is and still "
                    "on the list, while the scene is put together as if the file "
                    "were absent. OpenUSD's documentation says muted layers 'do "
                    "not participate in value resolution or composition'. In "
                    "OpenUSD itself, the fact that a file is muted is not saved "
                    "in any file. Omniverse Kit can be set to save it inside the "
                    "root file, in what it calls its 'global' scope, and that "
                    "would make muting a change to cell.usda. The trace models "
                    "the kind that is not saved."
                ),
                expert=(
                    "The review layer: one opinion, the speed limit at 0.5 m/s, "
                    "authored as an 'over'. Listed first, so the strongest "
                    "sublayer. Mutable: muted layers 'do not participate in value "
                    "resolution or composition'. OpenUSD saves the mute nowhere; "
                    "Kit's 'global' muteness scope saves it in the root layer's "
                    "custom data, which would edit cell.usda. The trace models "
                    "the unsaved kind."
                ),
            ),
        ),
        StageRegion(
            id="layer-sim", kind="sublayer", label="sim.usda — simulation set-up",
            x=LAYER_X, y=ROW_Y["sim"], w=LAYER_W, h=ROW_H,
            description=L(
                standard=(
                    "The simulation tool's layer: a speed limit of 1.5 metres "
                    "per second on the robot, a slower belt on the conveyor, and "
                    "a physics scene. It is stronger than the layout layer and "
                    "weaker than the review layer, by position in the list and "
                    "for no other reason. While the review layer is on the "
                    "stage, this layer's speed limit is shadowed: still in the "
                    "file, not the value anyone reads."
                ),
                novice=(
                    "The simulation program's file. It holds a speed limit of 1.5 "
                    "metres per second for the robot, a slower setting for the "
                    "conveyor belt, and the set-up for the physics. It is "
                    "stronger than the layout file and weaker than the reviewer's "
                    "file. The only reason is its place in the list. While the "
                    "reviewer's file is part of the scene, this file's speed "
                    "limit is hidden behind it. It is still in the file. It is "
                    "just not the value anyone reads."
                ),
                expert=(
                    "The simulation layer: 1.5 m/s on the robot, a slower belt, a "
                    "physics scene. Stronger than layout and weaker than review "
                    "by list position alone. While the review layer is present "
                    "its speed limit is shadowed: in the file, not read."
                ),
            ),
        ),
        StageRegion(
            id="layer-layout", kind="sublayer", label="layout.usda — layout",
            x=LAYER_X, y=ROW_Y["layout"], w=LAYER_W, h=ROW_H,
            description=L(
                standard=(
                    "The layout tool's layer and the weakest sublayer. It "
                    "places the robot by reference, a pointer to the robot prim "
                    "in robot.usd, and gives it a position in the cell. It also "
                    "defines the conveyor. The reference is the dashed line "
                    "running down to the asset: the robot is composed in from "
                    "that file each time the stage is read, never copied into "
                    "this one."
                ),
                novice=(
                    "The layout program's file, and the weakest of the stacked "
                    "files. It puts the robot into the cell by reference. That "
                    "means it holds a pointer to the robot in the file robot.usd, "
                    "together with the robot's position in the cell. It also "
                    "defines the conveyor belt. The reference is the dashed line "
                    "that runs down to the robot's file. Each time the scene is "
                    "read, the robot is brought in from that file. It is never "
                    "copied into this one."
                ),
                expert=(
                    "The layout layer, the weakest sublayer: places the robot by "
                    "reference to the robot prim in robot.usd with a position, "
                    "and defines the conveyor. The dashed line is the reference: "
                    "composed in on each read, never copied."
                ),
            ),
        ),
        StageRegion(
            id="layer-asset", kind="asset", label="robot.usd — referenced asset",
            x=LAYER_X, y=ROW_Y["asset"], w=LAYER_W, h=ROW_H,
            description=L(
                standard=(
                    "The CAD export: the robot, its rated speed, its mass, and "
                    "its gripper. It is not a sublayer. The layout layer "
                    "references it, and opinions that arrive across a reference "
                    "are weaker than every local opinion, which is why any "
                    "sublayer can override the asset and the asset cannot "
                    "override them. Its own paths are translated on the way in: "
                    "the gripper it calls /Robot/Gripper appears on the stage "
                    "as /Cell/Robot/Gripper. The same file could be referenced "
                    "by a hundred cells and would still be one file."
                ),
                novice=(
                    "The file saved out of the engineering design program. It "
                    "holds the robot, the speed it is rated for, its mass, and "
                    "its gripper. It is not one of the stacked files. The layout "
                    "file points to it with a reference. Values that arrive "
                    "through a reference are weaker than every value stated in "
                    "the stack. That is why any stacked file can override this "
                    "one, and this one cannot override them. Its addresses are "
                    "changed on the way in. The gripper that this file calls "
                    "/Robot/Gripper appears in the scene as /Cell/Robot/Gripper. "
                    "A hundred cells could all point to this same file, and it "
                    "would still be one file."
                ),
                expert=(
                    "The CAD export: robot, rated speed, mass, gripper. Not a "
                    "sublayer; referenced by the layout layer, so its opinions "
                    "are weaker than every local one. Paths translate on the way "
                    "in (/Robot/Gripper becomes /Cell/Robot/Gripper). Referenced "
                    "by a hundred cells it is still one file."
                ),
            ),
        ),
        StageRegion(
            id="resolver", kind="resolver", label="Composition",
            x=RESOLVER_X, y=BODY_Y, w=RESOLVER_W, h=BODY_H,
            description=L(
                standard=(
                    "The step that turns files into a scene. For each prim it "
                    "builds the ordered list of places an opinion could live, "
                    "strongest first, and for each attribute it takes the first "
                    "opinion it finds. OpenUSD's ordering rule is known as "
                    "LIVERPS: Local, Inherits, Variant sets, rElocates, "
                    "References, Payloads, Specializes. That is the spelling "
                    "in the OpenUSD glossary and the AOUSD Core Specification; "
                    "material written before relocates existed says LIVRPS. "
                    "This twin's engine implements "
                    "the L, V, R and P, of which this stage uses the L and "
                    "the R, and names what it leaves out. Composition is where the cost of the "
                    "idea is paid: no file holds the answer, so every read "
                    "goes through here."
                ),
                novice=(
                    "The step that turns files into a scene. For each object, it "
                    "makes a list of every place a value for it might be stated, "
                    "strongest first. For each property of that object, it takes "
                    "the first value it finds. OpenUSD's rule for the order is "
                    "remembered by the word LIVERPS, which stands for Local, "
                    "Inherits, Variant sets, rElocates, References, Payloads, "
                    "Specializes. That is how the OpenUSD glossary and the "
                    "written AOUSD standard spell it. Material written before "
                    "relocates existed says LIVRPS. This twin's engine carries "
                    "out the L, V, R and P. This scene uses the L and the R; "
                    "the other two have a scenario of their own. The engine "
                    "names what it leaves out. This step is also where the price "
                    "of the whole idea is paid. No file holds the answer, so "
                    "every question about the scene has to go through here."
                ),
                expert=(
                    "Composition: per prim, the ordered list of opinion sites, "
                    "strongest first; per attribute, the first opinion found. "
                    "Order is LIVERPS (Local, Inherits, Variant sets, rElocates, "
                    "References, Payloads, Specializes) per the OpenUSD glossary "
                    "and the AOUSD Core Specification; older material says "
                    "LIVRPS. The engine implements L, V, R and P; this stage uses L and R. "
                    "No file holds the answer, so every read goes through here."
                ),
            ),
        ),
        StageRegion(
            id="stage", kind="stage", label="The composed stage",
            x=STAGE_X, y=BODY_Y, w=STAGE_W, h=BODY_H,
            description=L(
                standard=(
                    "The scene as every tool and every runtime sees it: one "
                    "robot at one position with one speed limit. It is computed "
                    "from the layers and stored in none of them. It is drawn "
                    "spanning every layer because it is the only thing here "
                    "that belongs to all of them and to no one author. A stage "
                    "can be written out as a single flattened file, and doing "
                    "so throws away exactly what this twin is about: which "
                    "author said what, and the ability to take one author's "
                    "say away. DellPowerScale and DellPowerScaleAzure in this "
                    "repository draw one namespace over many nodes; this is "
                    "one scene over many files, by the same kind of "
                    "indirection."
                ),
                novice=(
                    "The scene as every program sees it: one robot, in one "
                    "position, with one speed limit. It is worked out from the "
                    "files and is not stored in any of them. It is drawn "
                    "stretching across every file because it is the only thing "
                    "here that belongs to all of them and to no single author. A "
                    "scene can be saved out as one merged file, which is called "
                    "flattening. Doing that throws away exactly what this twin is "
                    "about: the record of which author said what, and the ability "
                    "to take one author's say away again. DellPowerScale and "
                    "DellPowerScaleAzure in this repository draw one set of "
                    "folders spread over many machines. This is one scene spread "
                    "over many files, made by the same kind of indirection."
                ),
                expert=(
                    "The composed stage: one robot, one position, one speed "
                    "limit, computed from the layers and stored in none. "
                    "Flattening to a single file discards authorship and the "
                    "ability to remove one author's say. Compare DellPowerScale "
                    "and DellPowerScaleAzure: one namespace over many nodes, by "
                    "the same kind of indirection."
                ),
            ),
        ),
        StageRegion(
            id="storage", kind="storage",
            label="Storage — the layer files, wherever they already live",
            x=2, y=58, w=96, h=6,
            description=L(
                standard=(
                    "Layers are ordinary files and composition does not care where "
                    "they are kept. Omniverse's original answer was Nucleus, "
                    + term(
                        "Nucleus",
                        "a server that stores USD files and tells connected "
                        "applications when one changes"
                    )
                    + ". Nucleus Workstation, the single-user edition, was "
                    "deprecated with the Omniverse Launcher on October 1, 2025; "
                    "Enterprise Nucleus Server remains available from NVIDIA's NGC "
                    "catalog, and live synchronization between applications still "
                    "runs through it. In 2026 NVIDIA added ovstorage, a library "
                    "(still a pre-1.0 preview in November 2026) that reads and "
                    "writes layers in existing stores such as S3 or Azure object "
                    "storage and, by NVIDIA's description, connects product-data "
                    "systems, so the files need not be moved to be composed."
                ),
                novice=(
                    "Layers are ordinary files, and it makes no difference to "
                    "combining them where they are kept. Omniverse's first answer "
                    "to where was Nucleus, a server that stores OpenUSD files and "
                    "tells connected programs when one of them changes. The "
                    "single-user edition, Nucleus Workstation, was retired along "
                    "with the Omniverse Launcher on October 1, 2025. Enterprise "
                    "Nucleus Server is still available from NVIDIA's NGC "
                    "catalogue, and live sharing of changes between programs "
                    "still runs through it. In 2026 NVIDIA added ovstorage. It is "
                    "a library, still a preview short of version 1.0 in November "
                    "2026, that reads and writes layers in storage a company "
                    "already has, such as S3 or Azure object storage. By NVIDIA's "
                    "description it also connects to the systems companies use to "
                    "manage product data. So the files do not have to be moved "
                    "before they can be combined."
                ),
                expert=(
                    "Layers are ordinary files and composition is indifferent to "
                    "where they live. Nucleus stores USD and notifies on change; "
                    "Nucleus Workstation was deprecated with the Launcher on "
                    "October 1, 2025, while Enterprise Nucleus Server remains on "
                    "NGC and carries live sync. ovstorage (2026, pre-1.0 preview "
                    "in November 2026) reads and writes layers in existing stores "
                    "such as S3 or Azure and, per NVIDIA, connects product-data "
                    "systems, so files need not move."
                ),
            ),
        ),
    ],
    stats=[
        Stat(label="Scene format", value="OpenUSD (open-sourced by Pixar, 2016)"),
        Stat(
            label="Standard",
            value=(
                "AOUSD Core Specification 1.0, announced 17 December 2025; "
                "1.1.0 released 13 August 2026"
            ),
        ),
        Stat(
            label="Strength order",
            value="LIVERPS (LIVRPS in material older than relocates)",
        ),
        Stat(label="Arcs this twin models", value="Local (sublayers), Inherits, Variant sets, References, Payloads, Specializes; plus layer muting"),
        Stat(
            label="Arcs omitted",
            value="Relocates",
        ),
        Stat(
            label="Omniverse libraries",
            value=(
                "ovrtx 0.7.0, ovphysx 0.8.0, ovstorage 0.4.0: still "
                "pre-release on 27 November 2026"
            ),
        ),
        Stat(label="Omniverse Launcher", value="Deprecated 1 October 2025"),
        Stat(
            label="Nucleus",
            value="Workstation deprecated 1 October 2025; Enterprise server continues",
        ),
        Stat(label="Files in this stage", value="5 (root, 3 sublayers, 1 referenced asset)"),
        Stat(label="Files changed by a non-owner", value="0, counted from digests"),
        Stat(label="Values and timings", value="Illustrative"),
    ],
    # Each URL is one string literal so that scripts/gen_sources.py reads it
    # whole. How each source was read is recorded in sources.json and
    # VERIFICATION.md (all re-read as raw text on 27 November 2026).
    sources=[
        SourceLink(
            label="NVIDIA Developer — Omniverse Libraries (libraries, blueprints)",
            url="https://developer.nvidia.com/omniverse",
        ),
        SourceLink(
            label=(
                "NVIDIA Developer blog, 8 April 2026 — Integrate physical AI "
                "capabilities into existing apps with Omniverse libraries"
            ),
            url="https://developer.nvidia.com/blog/integrate-physical-ai-capabilities-into-existing-apps-with-nvidia-omniverse-libraries/",  # noqa: E501
        ),
        SourceLink(
            label="NVIDIA Developer — Omniverse Launcher (deprecated) and legacy tools",
            url="https://developer.nvidia.com/omniverse/legacy-tools",
        ),
        SourceLink(
            label=(
                "NVIDIA-Omniverse on GitHub — ovrtx releases (0.7.0, "
                "14 November 2026, pre-release)"
            ),
            url="https://github.com/NVIDIA-Omniverse/ovrtx",
        ),
        SourceLink(
            label=(
                "NVIDIA-Omniverse on GitHub — PhysX repository, ovphysx "
                "(0.8.0, 13 November 2026, pre-release)"
            ),
            url="https://github.com/NVIDIA-Omniverse/PhysX/tree/main/ovphysx",
        ),
        SourceLink(
            label=(
                "NVIDIA-Omniverse on GitHub — ovstorage (0.4.0, "
                "15 October 2026, preview)"
            ),
            url="https://github.com/NVIDIA-Omniverse/ovstorage",
        ),
        SourceLink(
            label="NVIDIA Learn OpenUSD — What is LIVERPS? (strength ordering)",
            url="https://docs.nvidia.com/learn-openusd/latest/creating-composition-arcs/strength-ordering/what-is-liverps.html",  # noqa: E501
        ),
        SourceLink(
            label="NVIDIA Learn OpenUSD — Edit Targets and Layer Muting",
            url="https://docs.nvidia.com/learn-openusd/latest/beyond-basics/edit-targets-layer-muting.html",  # noqa: E501
        ),
        SourceLink(
            label=(
                "Omniverse Kit — omni.kit.usd.layers overview (local and "
                "global muteness scope)"
            ),
            url="https://docs-prod.omniverse.nvidia.com/kit/docs/omni.kit.usd.layers/latest/Overview.html",  # noqa: E501
        ),
        SourceLink(
            label="OpenUSD API — UsdStage (MuteLayer, layer stack)",
            url="https://openusd.org/release/api/class_usd_stage.html",
        ),
        SourceLink(
            label=(
                "OpenUSD glossary — LayerStack, LIVERPS Strength Ordering, "
                "Direct Opinion, List Editing, Opinions, SubLayers"
            ),
            url="https://openusd.org/release/glossary.html",
        ),
        SourceLink(
            label="Pixar, 26 July 2016 — Open Source Release of Universal Scene Description",
            url="https://openusd.org/release/press_opensource_release.html",
        ),
        SourceLink(
            label=(
                "Linux Foundation, 17 December 2025 — Alliance for OpenUSD "
                "announces Core Specification 1.0"
            ),
            url="https://www.linuxfoundation.org/press/alliance-for-openusd-announces-core-specification-1.0-the-universal-language-for-building-3d-worlds",  # noqa: E501
        ),
        SourceLink(
            label=(
                "AOUSD — USD Core Specification, versions 1.0.1 "
                "(12 December 2025) and 1.1.0 (13 August 2026)"
            ),
            url="https://github.com/aousd/specifications-public",
        ),
        SourceLink(
            label=(
                "NVIDIA blog — Omniverse services on Microsoft Azure "
                "(editor's note: on DGX Cloud as of 24 July 2025)"
            ),
            url="https://blogs.nvidia.com/blog/omniverse-cloud-services-microsoft-azure/",
        ),
        SourceLink(
            label="NVIDIA documentation — Omniverse on DGX Cloud (read at the docs-prod address)",
            url="https://docs-prod.omniverse.nvidia.com/omniverse-dgxc/latest/index.html",
        ),
        SourceLink(
            label="NVIDIA newsroom, 18 March 2024 — Omniverse Cloud APIs",
            url="https://nvidianews.nvidia.com/news/omniverse-cloud-apis-industrial-digital-twin",
        ),
    ],
)
