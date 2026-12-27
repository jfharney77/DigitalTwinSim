"""Scenario: inherits and specializes, the I and the S of LIVERPS (DCI-399).

A fifth pure trace over the engine's own layer model and resolver. The cell
gains a second robot that references the same ``robot.usd``, and a fifth
author, a safety officer, who writes one file with one opinion. Three things
come out of the resolver, none written by hand:

* an opinion on a class the asset's robot inherits reaches every robot in
  the cell, and beats the value in the asset the robots were referenced from
  (inherits are stronger than references);
* it does not beat an opinion the cell holds on one robot directly (local is
  stronger than inherits), wherever the two files sit in the sublayer list;
* a default on a base prim the gripper specializes loses to every other
  opinion and shows only once nobody else has one.

The class is reached from the cell through an *implied* inherit: the arc is
authored in ``robot.usd``, and because the class path lies outside the
referenced prim it maps to itself, so the cell's layer stack is asked for
its own opinions at ``/_class_Robot``. That is what lets ``safety.usda``,
which never mentions a robot, change one.

It starts where the happy path stands at its ``mute`` step: one robot,
``sim.usda`` holding 1.5 m/s on it, ``review.usda`` muted.

These files are written as real ``.usda`` (``engine.to_usda``).
``tests/test_usd_parity.py`` opens them with OpenUSD, where the package is
installed, and compares every opinion on every attribute, in order.
``tools/omniverse_class_rule_oracle.py`` prints the same comparison, and
``tests/test_classes.py`` pins what OpenUSD 26.11 read on 17 December 2026.

Not modelled: an inherit or specialize arc authored inside a variant;
list-editing of the two lists (they are explicit lists, as references are);
relocates. Values, names and times are illustrative; ``factory:gripForce``
has no unit in this twin and is given none here.

Same purity rule as the engine (AST-checked in ``tests/test_classes.py``).
"""

from __future__ import annotations

from dataclasses import replace

from .engine import (
    ASSET,
    CAD_SPEED,
    CAD_TOOL,
    LAYOUT,
    LAYOUT_LAYER,
    LAYOUT_TOOL,
    MASS_ATTR,
    REVIEW,
    REVIEW_LAYER,
    REVIEW_TOOL,
    ROBOT_V1,
    ROOT,
    SAFETY,
    SIM,
    SIM_LAYER,
    SIM_TOOL,
    WATCHED_ATTR,
    WATCHED_PRIM,
    Disk,
    Edit,
    Layer,
    Ledger,
    PrimSpec,
    _authored,
    _cell,
    _spec,
    apply_edit,
    count_conversions,
    digests,
    layer_stack,
    opinions_on,
    prim_sites,
    resolve,
    stage_prims,
)
from .leveling import L
from .models import (
    ClassesState,
    LayerFile,
    Opinion,
    RobotReading,
    ScenarioInfo,
    SitedOpinion,
    SourceLink,
)

CLASSES_ID = "inherits-and-specializes"

PHASE_ORDER = [
    "one-robot", "second-robot", "class", "safety", "mute-safety", "default", "strip",
]

#: The fifth author. Not a region of the map, as its file is not.
SAFETY_TOOL = "tool-safety"

SECOND_ROBOT = "/Cell/Robot2"
ROBOTS = (WATCHED_PRIM, SECOND_ROBOT)
GRIP_ATTR = "factory:gripForce"

CLASS_PATH = "/_class_Robot"
BASE_PATH = "/_spec_Gripper"

#: Metres per second, the safety officer's limit. Illustrative.
SAFETY_SPEED = 1.0
#: The asset's own grip force, and the default on the specialized base.
#: Illustrative, and unitless in this twin.
CAD_GRIP = 140.0
DEFAULT_GRIP = 100.0

#: Region ids and the two files that are not regions, strongest first.
_RANK = (ROOT, SAFETY, REVIEW, SIM, LAYOUT, ASSET)


def _order(ids) -> list[str]:
    return [lid for lid in _RANK if lid in ids]


def robot(inherits: bool, specializes: bool, own_grip: bool) -> Layer:
    """The asset at each of its four states: as the happy path exported it,
    with the class, with the specialized base, and without its own grip
    force. The speed limit and the mass never change."""
    body, gripper = ROBOT_V1.prims
    prims: list[PrimSpec] = []
    if inherits:
        # Empty on purpose. The arc needs a spec to point at in the layer
        # stack that authors it (Core Specification, Inherits); the opinions
        # come from whoever references the asset.
        prims.append(PrimSpec(path=CLASS_PATH, specifier="class"))
    if specializes:
        prims.append(
            PrimSpec(path=BASE_PATH, specifier="class", attrs=((GRIP_ATTR, DEFAULT_GRIP),))
        )
    prims.append(replace(body, inherits=(CLASS_PATH,) if inherits else ()))
    prims.append(
        replace(
            gripper,
            attrs=gripper.attrs if own_grip else (),
            specializes=(BASE_PATH,) if specializes else (),
        )
    )
    return replace(ROBOT_V1, usda_text=True, prims=tuple(prims))


def layout(two_robots: bool) -> Layer:
    """The layout layer, with or without the second robot."""
    placed, *rest = LAYOUT_LAYER.prims
    second = PrimSpec(
        path=SECOND_ROBOT,
        specifier="def",
        references=placed.references,
        attrs=(("xformOp:translate", (3.2, 0.0, 4.5)),),
    )
    prims = (placed, second, *rest) if two_robots else (placed, *rest)
    return replace(LAYOUT_LAYER, usda_text=True, prims=prims)


def cell(*sublayers: str) -> Layer:
    return replace(_cell(sublayers), usda_text=True)


SAFETY_LAYER = Layer(
    id=SAFETY,
    file="safety.usda",
    owner=SAFETY_TOOL,
    usda_text=True,
    # A class, as the OpenUSD glossary writes the overriding prim in its
    # Forest.usd example, so that a traversal of the stage skips it.
    prims=(PrimSpec(path=CLASS_PATH, specifier="class", attrs=((WATCHED_ATTR, SAFETY_SPEED),)),),
)

SIM_FILE = replace(SIM_LAYER, usda_text=True)
REVIEW_FILE = replace(REVIEW_LAYER, usda_text=True)

_GLOSSARY = SourceLink(
    label="OpenUSD glossary: Inherits, Specializes, LIVERPS Strength Ordering",
    url="https://openusd.org/release/glossary.html",
)
_CORE_SPEC = SourceLink(
    label=(
        "AOUSD USD Core Specification 1.1.0: Inherits (implied arcs, "
        "namespace mapping), Specializes, Strength Ordering"
    ),
    url="https://github.com/aousd/specifications-public",
)
_LEARN_INHERITS = SourceLink(
    label="NVIDIA Learn OpenUSD: What are inherit arcs?",
    url="https://docs.nvidia.com/learn-openusd/latest/creating-composition-arcs/inherits-specializes/what-is-inherits.html",  # noqa: E501
)
_LEARN_SPECIALIZES = SourceLink(
    label="NVIDIA Learn OpenUSD: What are specialize arcs?",
    url="https://docs.nvidia.com/learn-openusd/latest/creating-composition-arcs/inherits-specializes/what-is-specializes.html",  # noqa: E501
)

CLASSES = ScenarioInfo(
    id=CLASSES_ID,
    name="One rule for every robot",
    summary=(
        "A second robot joins the cell and a safety officer writes one "
        "opinion on the class both robots inherit. It beats the CAD file on "
        "one robot and loses to the cell's own override on the other. A "
        "specialized default then shows only where nobody else has a value."
    ),
    hero_metric="robots the class rule reaches, and robots it wins on",
    basis=(
        "Documented: inherits are stronger than references and weaker than "
        "local opinions, an inherit arc is implied in every layer stack that "
        "references the one that authored it, and specializes opinions are "
        "weaker than all others (OpenUSD glossary, AOUSD Core Specification "
        "1.1.0, NVIDIA Learn OpenUSD). Every step was also composed in "
        "OpenUSD 26.11 on 17 December 2026 and read the same. This twin's "
        "own: the robots, the safety officer, the values and the times."
    ),
    sources=[_CORE_SPEC, _GLOSSARY, _LEARN_INHERITS, _LEARN_SPECIALIZES],
)


_ONE_ROBOT = L(
    novice=(
        "This story picks up the factory cell where the main one left it. "
        "There is one robot. The CAD engineer's file, robot.usd, says it may "
        "move at up to 2.0 metres per second. The simulation engineer's "
        "file, sim.usda, says 1.5, and 1.5 is what the scene reads, because "
        "a statement made in the cell's own stack of files outranks one "
        "that arrives through a pointer to another file. The reviewer's "
        "file is still there, switched off. Look at the gripper too: its "
        "grip force reads 140, straight from the CAD file, because nobody "
        "else has said anything about it. The question for this story is "
        "how to give one instruction to every robot in the cell at once, "
        "without writing it once per robot and without editing the CAD "
        "engineer's file."
    ),
    plain=(
        "The cell is as the main trace left it once the review file was "
        "muted. One robot is on the stage, brought in from robot.usd by a "
        "reference. Its speed limit reads 1.5 m/s from sim.usda, which "
        "outranks the 2.0 in the CAD file: an opinion in the stage's own "
        "layer stack beats one reached through a reference. The gripper's "
        "grip force reads 140 from robot.usd, the only file that states "
        "it. Two kinds of link between prims have not appeared yet, "
        "inherits and specializes. The next six steps add them."
    ),
    standard=(
        "This trace starts where the main one stood with review.usda muted. "
        "One robot is in the cell, referenced from robot.usd. The CAD layer "
        "gives it a speed limit of 2.0 m/s and sim.usda gives it 1.5, which "
        "wins: a local opinion, one in the root layer stack, over one that "
        "arrives across a reference. The gripper's grip force is 140 from "
        "robot.usd, the only layer with an opinion on it. Of the arcs in "
        "LIVERPS the trace has used two, local and references. The steps "
        "that follow add inherits and specializes, the two that let one "
        "opinion reach many prims."
    ),
    technical=(
        "Starting state: the main trace at its mute step, files written as "
        "nested .usda. /Cell/Robot references robot.usd </Robot>. "
        "factory:maxSpeed resolves to 1.5 from sim.usda (local) over 2.0 in "
        "the asset (reference). factory:gripForce on /Cell/Robot/Gripper "
        "resolves to 140 from the asset. review.usda listed and muted. "
        "Eleven opinions authored: seven winning, three shadowed, one "
        "ignored. Five prims on the stage."
    ),
    expert=(
        "Main trace at mute. /Cell/Robot: maxSpeed 1.5 (L, sim) over 2.0 "
        "(R, asset); gripForce 140 (R). 11 authored, 7 winning, 3 "
        "shadowed, 1 ignored."
    ),
)

_SECOND_ROBOT = L(
    novice=(
        "The layout engineer puts a second robot in the cell. It is the "
        "same model as the first, so the layout file does not describe it "
        "again. It adds one more pointer to robot.usd and gives the new "
        "robot its own position. Nothing is copied. Now compare the two "
        "robots. The first still reads 1.5 metres per second, because the "
        "simulation file names that robot and sets its limit. The second "
        "reads 2.0, the CAD file's number, because no file in the cell "
        "mentions the second robot's speed at all. Two robots from one "
        "file, two different limits. With only what the story has shown so "
        "far, slowing both would take one override written for each robot, "
        "and one more for every robot added later."
    ),
    plain=(
        "The layout tool adds a second robot to layout.usda. It is another "
        "reference to the same robot in robot.usd, with its own position, "
        "and nothing is copied. The two robots read different speed "
        "limits. The first reads 1.5 m/s because sim.usda has an opinion on "
        "that robot by name. The second reads 2.0 from the CAD file, "
        "because nothing in the cell speaks about it. The stage has seven "
        "prims where it had five. To slow both robots now, a tool would "
        "have to write one override per robot or edit the CAD tool's file."
    ),
    standard=(
        "The layout tool adds /Cell/Robot2 to layout.usda: a second "
        "reference to the same /Robot in robot.usd, placed three metres "
        "along. Nothing is copied, and robot.usd is not written. The two "
        "robots now read different speed limits from one asset. Robot reads "
        "1.5 m/s, because sim.usda has an opinion on /Cell/Robot. Robot2 "
        "reads 2.0 from robot.usd, because no layer in the cell has an "
        "opinion on /Cell/Robot2. With local opinions and references alone, "
        "a limit for both robots is one override per robot, or an edit to "
        "the CAD tool's file."
    ),
    technical=(
        "layout.usda gains /Cell/Robot2, a second reference to robot.usd "
        "</Robot>, with its own xformOp:translate. Asset digest unchanged. "
        "maxSpeed: /Cell/Robot 1.5 (local, sim.usda), /Cell/Robot2 2.0 "
        "(reference, single opinion). Seven prims, eleven values. Twelve "
        "opinions authored: nine winning, two shadowed, one ignored. The "
        "asset's opinions now win on up to two prims each."
    ),
    expert=(
        "Robot2 references the same asset prim. maxSpeed 1.5 (L) on Robot, "
        "2.0 (R) on Robot2. 7 prims, 11 values, 12 authored."
    ),
)

_CLASS = L(
    novice=(
        "The CAD engineer saves robot.usd again with two small additions. "
        "The first is an empty placeholder named _class_Robot. It describes "
        "nothing and is marked as a class, which tells programs not to "
        "draw it. The second is a line on the robot that says it inherits "
        "from that placeholder: whatever anybody says about the "
        "placeholder is to be treated as said about the robot. Nobody has "
        "said anything about it yet, so both speed limits read as they did, "
        "1.5 and 2.0. What has changed is where the program looks. Because "
        "the placeholder sits outside the robot, its name means the same "
        "thing in the cell as in the CAD file. So for each robot the "
        "program now also asks the cell's own files whether they say "
        "anything about _class_Robot. That extra looking is real work: 73 "
        "places are checked to work the scene out, where 41 were checked a "
        "step ago."
    ),
    plain=(
        "The CAD tool re-exports robot.usd with an empty prim, "
        "/_class_Robot, marked as a class, and an inherits arc from the "
        "robot to it. A prim that inherits a class takes on every opinion "
        "written on the class. The class is empty, so nothing on the stage "
        "changes: 1.5 and 2.0 as before. The change is in where the "
        "resolver looks. The class is outside the robot, so its path is "
        "the same in the cell as in the CAD file, and the cell's own "
        "layers are now asked for opinions on /_class_Robot for both "
        "robots. Composing the stage consults 73 layer sites, up from 41."
    ),
    standard=(
        "The CAD tool re-exports robot.usd with two additions: an empty "
        "prim, /_class_Robot, written with the specifier 'class', and an "
        "inherits arc from /Robot to it. Nothing on the stage changes. "
        "Robot reads 1.5 and Robot2 reads 2.0, because the class holds no "
        "opinions. What changed is where the resolver looks. Inherits is "
        "the I in LIVERPS: opinions on an inherited prim are weaker than "
        "local ones and stronger than anything across a reference. The arc "
        "also does not stay inside the file that wrote it. The class path "
        "lies outside the referenced /Robot, so it maps to itself, and the "
        "cell's own layer stack is now asked for opinions at /_class_Robot "
        "on behalf of both robots. OpenUSD calls that an implied inherit. "
        "The resolver consults 73 layer sites where it consulted 41. The "
        "OpenUSD glossary says there is 'a runtime cost to keeping inherits "
        "live', and this is that cost at the size of one cell."
    ),
    technical=(
        "robot.usd re-exported by its owner: class \"_class_Robot\" with "
        "no opinions, and inherits = </_class_Robot> on /Robot. Composed "
        "values unchanged (1.5 local, 2.0 reference). The inherit is "
        "implied in the root layer stack for each referencing prim; the "
        "class path is outside the reference target, so the namespace "
        "mapping is the identity and the implied site is the cell's "
        "/_class_Robot. No spec there yet, so the stage still has seven "
        "prims. Sites consulted rise from 41 to 73. Second export "
        "by the CAD tool."
    ),
    expert=(
        "Asset: empty class /_class_Robot, /Robot inherits it. Implied "
        "inherit in the root stack at /_class_Robot, no specs. Values "
        "unchanged. Sites 41 to 73."
    ),
)

_SAFETY = L(
    novice=(
        "A fifth person joins: a safety officer. They write a file of "
        "their own, safety.usda, with one statement in it, and the "
        "statement does not name either robot. It says that _class_Robot "
        "has a speed limit of 1.0 metres per second. The layout engineer "
        "adds the file to the top of the cell's list. Now read the two "
        "robots. The second robot reads 1.0. It inherits from the "
        "placeholder, and an inherited statement outranks the CAD file's "
        "2.0, which only arrives through a pointer. The first robot still "
        "reads 1.5. The simulation file names that robot directly, and a "
        "statement made directly about a robot outranks one it inherits. "
        "It does not matter that the safety file is higher in the list: "
        "the list settles disagreements between files talking about the "
        "same thing, and these two files are talking about different "
        "things. So one statement reached both robots and changed one. A "
        "safety officer has to know that before trusting a rule written "
        "this way. Nobody opened the CAD file or the simulation file, and "
        "their fingerprints have not changed."
    ),
    plain=(
        "A safety officer writes safety.usda. It holds one opinion and "
        "names no robot: a speed limit of 1.0 m/s on /_class_Robot. The "
        "root layer's owner lists the file first. The opinion reaches both "
        "robots and wins on one. Robot2 reads 1.0, because an inherited "
        "opinion beats the 2.0 that comes through the reference. Robot "
        "still reads 1.5, because sim.usda's opinion is written on that "
        "robot itself, and a direct opinion beats an inherited one. Being "
        "listed above sim.usda does not help the safety file: sublayer "
        "order ranks opinions on the same prim, and these are on different "
        "prims. Neither robot.usd nor sim.usda was written."
    ),
    standard=(
        "A safety officer writes safety.usda. It holds one opinion and "
        "names no robot: on /_class_Robot, a speed limit of 1.0 m/s. The "
        "root layer's owner lists the file first, the strongest sublayer. "
        "The opinion reaches both robots and wins on one. Robot2 reads "
        "1.0: the class opinion is inherited, and inherits are stronger "
        "than the reference that brought 2.0 from robot.usd. Robot still "
        "reads 1.5, because sim.usda's opinion is authored on /Cell/Robot "
        "itself and local opinions are stronger than inherited ones. "
        "Listing safety.usda above sim.usda does not change that: sublayer "
        "order ranks opinions on one prim, and these two are on different "
        "prims. A class-wide rule holds on every robot except the ones the "
        "cell already overrides directly. The digests of robot.usd and "
        "sim.usda are what they were a step ago."
    ),
    technical=(
        "safety.usda authored (class \"_class_Robot\", factory:maxSpeed "
        "1.0) and listed first in the root layer's sublayers. Opinions on "
        "/Cell/Robot2, strongest first: safety 1.0 (inherit, implied), "
        "asset 2.0 (reference). On /Cell/Robot: sim 1.5 (local), safety "
        "1.0 (inherit), asset 2.0 (reference). Arc type ranks before "
        "sublayer position, so the first-listed layer loses on Robot. The "
        "class is now a prim on the stage: eight prims, twelve values, 96 "
        "sites consulted. Thirteen authored: nine winning, three shadowed, "
        "one ignored. No foreign-owner writes."
    ),
    expert=(
        "safety.usda: maxSpeed 1.0 on /_class_Robot, strongest sublayer. "
        "Robot2 1.0 (I over R). Robot 1.5 (L over I, sublayer order "
        "irrelevant across sites). Reaches 2, wins on 1. 8 prims, 96 "
        "sites."
    ),
)

_MUTE_SAFETY = L(
    novice=(
        "The safety officer's limit is no longer wanted. Nobody deletes "
        "safety.usda and nobody visits the robots one by one. The file is "
        "muted, which tells the program to work the scene out as if that "
        "one file were not there. The second robot reads 2.0 again, the "
        "CAD file's number, which was never erased. The first robot reads "
        "1.5, as it has all along. The placeholder disappears from the "
        "scene too, because the safety file was the only one in the cell "
        "that said anything about it, so the scene has seven objects "
        "again. No file was written at this step. Check the fingerprints: "
        "every one matches the step before. The rule went on with one "
        "statement in one file and came off with one switch."
    ),
    plain=(
        "safety.usda is muted. It stays on disk and stays listed, and the "
        "stage composes without it. Robot2 reads 2.0 again from robot.usd, "
        "and Robot reads 1.5 as before. The class prim leaves the stage, "
        "since the muted file held the only opinion on it in the cell: "
        "seven prims, down from eight. No file was written at this step "
        "and every digest matches the previous one. The rule took one "
        "opinion to apply and one mute to withdraw, and neither robot was "
        "edited either time."
    ),
    standard=(
        "safety.usda is muted on the stage. It stays on disk and in the "
        "sublayer list. Robot2 reads 2.0 again, from robot.usd across the "
        "reference, and Robot still reads 1.5. The class prim leaves the "
        "stage with its only opinion, so the stage has 7 prims where it "
        "had 8. No file was written at this step: every digest matches the "
        "step before. The rule was one opinion in one file, and taking it "
        "off the stage is one mute. Neither robot was edited to apply it, "
        "and neither is edited to withdraw it. The inherits arc in "
        "robot.usd is still there, so the next opinion anyone puts on the "
        "class will reach both robots the same way."
    ),
    technical=(
        "safety.usda muted (stage state; nothing written, all digests "
        "equal). The implied inherit site in the root stack has no specs "
        "again. /Cell/Robot2 maxSpeed resolves to 2.0 (reference); "
        "/Cell/Robot stays 1.5 (local). /_class_Robot leaves the stage: "
        "seven prims, eleven values, 73 sites. Thirteen authored: nine "
        "winning, two shadowed, two ignored (the muted review and safety "
        "opinions)."
    ),
    expert=(
        "safety.usda muted. Robot2 back to 2.0 (R); Robot 1.5 (L). Class "
        "prim off the stage. No writes. 2 ignored."
    ),
)

_DEFAULT = L(
    novice=(
        "The CAD engineer saves robot.usd once more. This time they add a "
        "second placeholder, _spec_Gripper, which says a gripper's grip "
        "force is 100, and a line on the robot's gripper that says it "
        "specializes that placeholder. Specializing is a way of saying: "
        "use this as my starting point, and let anything said about me "
        "count for more. The gripper still has its own number written on "
        "it, 140. So both robots still read 140. The 100 is there, the "
        "program finds it for both grippers, and it loses both times. Of "
        "all the kinds of link in this story this is the weakest one. A "
        "statement that arrives this way loses to every statement that "
        "arrives any other way."
    ),
    plain=(
        "The CAD tool re-exports robot.usd with a second class prim, "
        "/_spec_Gripper, holding a grip force of 100, and a specializes "
        "arc from the robot's gripper to it. Specializes is the weakest "
        "kind of link: the base prim supplies a value only where nothing "
        "else does. The gripper still states its own 140, so both robots "
        "still read 140. The default reaches both grippers and wins on "
        "neither. One more opinion is authored and it is counted as "
        "shadowed."
    ),
    standard=(
        "The CAD tool re-exports robot.usd again. It adds a second class "
        "prim, /_spec_Gripper, holding a grip force of 100, and a "
        "specializes arc from /Robot/Gripper to it. Specializes is the S "
        "in LIVERPS, the weakest arc. The gripper still authors its own "
        "140, and both robots still read 140. An opinion on the "
        "specializing prim beats the base's by whatever route it arrives: "
        "here the 140 comes across a reference and still wins over the "
        "100. The default reaches both grippers and wins on neither."
    ),
    technical=(
        "robot.usd re-exported: class \"_spec_Gripper\" with "
        "factory:gripForce 100, and specializes = </_spec_Gripper> on "
        "/Robot/Gripper. Opinions on gripForce for each robot's gripper: "
        "asset /Robot/Gripper 140 (reference), asset /_spec_Gripper 100 "
        "(specialize). Specializes sites are ordered after every other "
        "site of the prim, including the implied one in the root stack, "
        "which has no specs. Fourteen authored: nine winning, three "
        "shadowed, two ignored. 81 sites."
    ),
    expert=(
        "Gripper specializes /_spec_Gripper (gripForce 100). Asset's own "
        "140 (R) wins on both; S is globally weakest. Reaches 2, wins on "
        "0."
    ),
)

_STRIP = L(
    novice=(
        "The CAD engineer removes the 140 from the gripper and leaves the "
        "placeholder alone. Now nobody says anything about grip force "
        "except the placeholder, so its 100 is what both robots read. The "
        "default was there all along and shows only now, when every other "
        "voice on the subject is gone. One change to the CAD file moved "
        "both robots, which a pointer to a shared file does anyway. What "
        "specializing adds is the ranking. If the layout engineer, the "
        "simulation engineer or the CAD engineer writes a grip force on a "
        "gripper tomorrow, that number wins over the default without "
        "anyone touching the placeholder. The speed limits are where the "
        "mute left them, 1.5 and 2.0. Across the whole story the count of "
        "files changed by someone other than their owner is zero."
    ),
    plain=(
        "The CAD tool removes the grip force from the robot's gripper and "
        "leaves the base prim as it was. Both robots now read 100 from "
        "/_spec_Gripper. With no other opinion anywhere, the specialized "
        "default is what is left. One edit to the asset changed two "
        "robots, as a reference alone would. What specializes adds is "
        "that any other opinion on a gripper, in the cell or in the "
        "asset, will outrank this one. The speed limits are unchanged at "
        "1.5 and 2.0. Over the trace, owners wrote their own files eleven "
        "times and nobody wrote anyone else's."
    ),
    standard=(
        "The CAD tool removes the grip force from /Robot/Gripper and "
        "leaves the base as it was. Both robots now read 100, from "
        "/_spec_Gripper: with no other opinion anywhere, the specialized "
        "default is what is left. One edit to the asset changed two "
        "robots, which a reference alone already does. What specializes "
        "adds is the ranking: a grip force authored on a gripper by any "
        "layer in the cell, or by the asset itself, will win over this "
        "one. The speed limits are where the mute left them, 1.5 and 2.0. "
        "Final ledger: eleven edits by owners and none by anyone else."
    ),
    technical=(
        "robot.usd re-exported without factory:gripForce on "
        "/Robot/Gripper. The only opinion left for each gripper is asset "
        "/_spec_Gripper 100 (specialize), which now wins on both. "
        "maxSpeed unchanged: 1.5 (local) and 2.0 (reference). Thirteen "
        "authored: nine winning, two shadowed, two ignored. Ledger: "
        "eleven owner edits, zero foreign writes, four exports, zero "
        "non-USD layers read."
    ),
    expert=(
        "Asset drops its own gripForce. 100 (S) on both grippers: reaches "
        "2, wins on 2. maxSpeed 1.5 / 2.0. 11 owner edits, 0 foreign "
        "writes."
    ),
)


def _steps() -> list[dict]:
    return [
        dict(
            phase="one-robot",
            label="One robot, and the cell's own limit on it",
            description=_ONE_ROBOT,
            active=(ROOT, SIM, LAYOUT, ASSET, "resolver", "stage"),
            elapsed_minutes=150,
            edits=(
                Edit(CAD_TOOL, robot(False, False, True), exported_from="step"),
                Edit(LAYOUT_TOOL, cell(REVIEW, SIM, LAYOUT)),
                Edit(LAYOUT_TOOL, layout(False)),
                Edit(SIM_TOOL, SIM_FILE),
                Edit(REVIEW_TOOL, REVIEW_FILE),
            ),
            mute=(REVIEW,),
        ),
        dict(
            phase="second-robot",
            label="A second robot references the same file",
            description=_SECOND_ROBOT,
            active=(LAYOUT_TOOL, LAYOUT, ASSET, "resolver", "stage", "storage"),
            elapsed_minutes=170,
            edits=(Edit(LAYOUT_TOOL, layout(True)),),
        ),
        dict(
            phase="class",
            label="The robot in the CAD file inherits an empty class",
            description=_CLASS,
            active=(CAD_TOOL, ASSET, "resolver", "stage", "storage"),
            elapsed_minutes=200,
            edits=(Edit(CAD_TOOL, robot(True, False, True), exported_from="step"),),
        ),
        dict(
            phase="safety",
            label="One opinion on the class reaches both robots and wins on one",
            description=_SAFETY,
            active=(LAYOUT_TOOL, ROOT, SIM, LAYOUT, ASSET, "resolver", "stage", "runtime"),
            elapsed_minutes=230,
            edits=(
                Edit(SAFETY_TOOL, SAFETY_LAYER),
                Edit(LAYOUT_TOOL, cell(SAFETY, REVIEW, SIM, LAYOUT)),
            ),
        ),
        dict(
            phase="mute-safety",
            label="The safety file is muted, and the CAD value returns",
            description=_MUTE_SAFETY,
            active=(ROOT, SIM, LAYOUT, ASSET, "resolver", "stage", "runtime"),
            elapsed_minutes=245,
            mute=(SAFETY,),
        ),
        dict(
            phase="default",
            label="The gripper specializes a base that holds a default",
            description=_DEFAULT,
            active=(CAD_TOOL, ASSET, "resolver", "stage", "storage"),
            elapsed_minutes=280,
            edits=(Edit(CAD_TOOL, robot(True, True, True), exported_from="step"),),
        ),
        dict(
            phase="strip",
            label="The CAD file drops its own value, and the default shows",
            description=_STRIP,
            active=(CAD_TOOL, ASSET, "resolver", "stage", "runtime", "storage"),
            elapsed_minutes=300,
            edits=(Edit(CAD_TOOL, robot(True, True, False), exported_from="step"),),
        ),
    ]


def states_on_disk() -> list[tuple[dict, Disk, Ledger, set[str], frozenset[str]]]:
    """Each step with the files, the ledger and the stage's mute state as
    they stand after it. The parity test and the oracle script read this."""
    disk: Disk = {}
    ledger = Ledger()
    muted: frozenset[str] = frozenset()
    out = []
    for step in _steps():
        changed: set[str] = set()
        for edit in step.get("edits", ()):
            disk, ledger, touched = apply_edit(disk, ledger, edit)
            changed |= touched
        muted = muted | frozenset(step.get("mute", ()))
        out.append((step, disk, ledger, changed, muted))
    return out


def account(disk: Disk, muted: frozenset[str]) -> dict[str, object]:
    """Resolve every attribute of every prim on the stage and count opinions.

    ``engine.compose`` counts one winning opinion per value, which holds
    while every opinion can reach one prim. Here an opinion in the asset
    reaches two robots, and one on a class reaches every prim that inherits
    it, so the count is taken over opinions: each authored opinion is
    winning (the composed value of at least one prim), shadowed (reached,
    winning nowhere) or ignored (not reached)."""
    authored = _authored(disk)
    winning: set[tuple[str, str, str]] = set()
    reached: set[tuple[str, str, str]] = set()
    staged = list(layer_stack(disk, ROOT, muted))
    values = 0
    consulted = 0
    prims = stage_prims(disk, ROOT, muted)
    for path in prims:
        sites = prim_sites(disk, ROOT, path, muted)
        for lid, _, _ in sites:
            if lid not in staged:
                staged.append(lid)
        names: list[str] = []
        for lid, p, _ in sites:
            spec = _spec(disk[lid], p)
            for name, _ in spec.attrs if spec else ():
                if name not in names:
                    names.append(name)
        for name in names:
            values += 1
            consulted += len(sites)
            found = opinions_on(disk, ROOT, path, name, muted)
            winning.add((found[0][0], found[0][1], name))
            reached.update((lid, p, name) for lid, p, _, _ in found)
    return {
        "prims": prims,
        "staged": staged,
        "values": values,
        "consulted": consulted,
        "authored": len(authored),
        "winning": len(winning),
        "shadowed": len(reached - winning),
        "ignored": len(authored - reached),
    }


def _sited(found: list) -> list[SitedOpinion]:
    return [
        SitedOpinion(layer=lid, path=p, arc=arc, value=value, wins=(i == 0))
        for i, (lid, p, arc, value) in enumerate(found)
    ]


def read_robot(disk: Disk, muted: frozenset[str], prim: str) -> RobotReading | None:
    """One robot's two watched values with every opinion on each, or
    ``None`` while the robot is not on the stage."""
    if prim not in stage_prims(disk, ROOT, muted):
        return None
    speed = opinions_on(disk, ROOT, prim, WATCHED_ATTR, muted)
    grip = opinions_on(disk, ROOT, f"{prim}/Gripper", GRIP_ATTR, muted)
    return RobotReading(
        prim=prim,
        name=prim.rsplit("/", 1)[1],
        max_speed=speed[0][3] if speed else None,
        speed_layer=speed[0][0] if speed else None,
        speed_arc=speed[0][2] if speed else None,
        speed_opinions=_sited(speed),
        grip_force=grip[0][3] if grip else None,
        grip_layer=grip[0][0] if grip else None,
        grip_arc=grip[0][2] if grip else None,
        grip_opinions=_sited(grip),
    )


def simulate_classes() -> list[ClassesState]:
    """One rule on a class and one default on a base, as pure data."""
    conversions = 0
    before: dict[str, tuple] = {}
    trace: list[ClassesState] = []
    for index, (step, disk, ledger, changed, muted) in enumerate(states_on_disk()):
        counts = account(disk, muted)
        staged = counts["staged"]
        conversions += count_conversions(disk, list(staged))
        found = opinions_on(disk, ROOT, WATCHED_PRIM, WATCHED_ATTR, muted)
        mass = resolve(disk, ROOT, WATCHED_PRIM, MASS_ATTR, muted)
        sums = digests(disk)
        robots = [r for r in (read_robot(disk, muted, p) for p in ROBOTS) if r]
        now = {r.prim: (r.max_speed, r.grip_force) for r in robots}
        moved = sum(1 for prim, values in now.items() if before.get(prim) != values)
        before = now

        asset_robot = _spec(disk[ASSET], "/Robot")
        asset_gripper = _spec(disk[ASSET], "/Robot/Gripper")
        rule = _spec(disk[SAFETY], CLASS_PATH) if SAFETY in disk else None
        base = _spec(disk[ASSET], BASE_PATH)
        rule_site = (SAFETY, CLASS_PATH)
        base_site = (ASSET, BASE_PATH)

        trace.append(
            ClassesState(
                step=index,
                phase=step["phase"],
                label=step["label"],
                description=step["description"],
                active_regions=list(step["active"]),
                layers_on_disk=_order(set(disk)),
                layers_on_stage=_order(set(staged)),
                layers_muted=_order(set(muted)),
                files=[
                    LayerFile(
                        layer=lid,
                        file=disk[lid].file,
                        owner=disk[lid].owner,
                        digest=sums[lid][:12],
                        changed=lid in changed,
                        on_stage=lid in staged,
                        muted=lid in muted,
                    )
                    for lid in _order(set(disk))
                ],
                composed_max_speed=found[0][3] if found else None,
                winning_layer=found[0][0] if found else None,
                opinions=[
                    Opinion(layer=lid, arc=arc, value=value, wins=(i == 0))
                    for i, (lid, _, arc, value) in enumerate(found)
                ],
                composed_mass_kg=mass if isinstance(mass, float) else None,
                opinions_authored=counts["authored"],
                values_resolved=counts["values"],
                opinions_shadowed=counts["shadowed"],
                opinions_ignored=counts["ignored"],
                opinions_considered=counts["consulted"],
                source_layers_modified_by_others=ledger.modified_by_others,
                edits_by_owner=ledger.edits_by_owner,
                file_conversions=conversions,
                exports_to_usd=ledger.exports_to_usd,
                elapsed_minutes=step["elapsed_minutes"],
                cycle_cost=max(1, counts["consulted"]),
                robots=robots,
                robots_changed=moved,
                class_path=CLASS_PATH,
                class_inherited=bool(asset_robot and CLASS_PATH in asset_robot.inherits),
                class_rule=dict(rule.attrs).get(WATCHED_ATTR) if rule else None,
                class_rule_layer=SAFETY if rule else None,
                class_rule_muted=SAFETY in muted,
                class_rule_reaches=sum(
                    1 for r in robots
                    if any((o.layer, o.path) == rule_site for o in r.speed_opinions)
                ),
                class_rule_wins_on=sum(
                    1 for r in robots
                    if r.speed_opinions
                    and (r.speed_opinions[0].layer, r.speed_opinions[0].path) == rule_site
                ),
                default_path=BASE_PATH,
                default_specialized=bool(
                    asset_gripper and BASE_PATH in asset_gripper.specializes
                ),
                default_value=dict(base.attrs).get(GRIP_ATTR) if base else None,
                default_reaches=sum(
                    1 for r in robots
                    if any((o.layer, o.path) == base_site for o in r.grip_opinions)
                ),
                default_wins_on=sum(
                    1 for r in robots
                    if r.grip_opinions
                    and (r.grip_opinions[0].layer, r.grip_opinions[0].path) == base_site
                ),
                prims_on_stage=len(counts["prims"]),
                opinions_winning=counts["winning"],
            )
        )
    return trace
