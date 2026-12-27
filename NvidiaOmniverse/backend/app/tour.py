"""The narrated tour of an OpenUSD stage under NVIDIA Omniverse — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats
that move a camera across the composition map, set aside the product's
outer parts (the runtime that reads the stage and the storage the files sit
in) to show the files and the composition step, pin the trace at the
moments that carry the argument, and narrate each one. The frontend player
owns the clock; nothing here knows about time, IO or the web (AST-checked
in ``tests/test_tour.py``, the same rule as ``engine.py``).

The storyboard: the whole map -> one file per author -> the root layer and
a stage -> a reference, not a copy -> position is strength -> a file that
is not on the stage yet -> the stronger opinion wins (the signature beat,
``stronger-opinion-wins``) -> muted, and the earlier value is back -> the
asset changes beneath everyone. Every claim the scripts make is one the
engine computes and ``tests/test_engine.py`` asserts; each beat's
``trace_cursor`` is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``StageAnatomy`` is unchanged:

    0  the product around the scene: the runtime and the storage
    1  the scene itself: tools, layer files, composition, the stage
"""

from __future__ import annotations

from twinkit.tour import (
    TourChoice,
    TourQuestion,
    CameraTarget,
    Tour,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import StageAnatomy

#: The step the tests pin: the twin's one idea (nobody overwrites anybody's
#: file) is proved where the override joins the stack and the stage is
#: recomposed.
SIGNATURE_STEP_ID = "stronger-opinion-wins"

_PRODUCT = 0
_SCENE = 1


def layer_map(anatomy: StageAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    product = {"runtime", "storage"}
    return {
        r.id: (_PRODUCT if r.kind in product else _SCENE) for r in anatomy.regions
    }


def build_tour(anatomy: StageAnatomy) -> Tour:
    """The Omniverse / OpenUSD tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 3.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="the-map",
            title="A scene that is not a file",
            script=L(
                novice=(
                    "This is a map of how NVIDIA Omniverse sees a 3D scene. "
                    "Omniverse is a set of software building blocks for "
                    "simulating real things, and it reads scenes written in "
                    "OpenUSD, an open file format from Pixar. Across the top "
                    "is the runtime, the software that draws the scene and "
                    "runs its physics. Across the bottom is storage, where "
                    "the files are kept. In between, from left to right: "
                    "the four parties who write files, the files stacked "
                    "one above another, a step called composition, and the "
                    "finished scene, which is called the stage. Nothing has "
                    "been saved yet. Keep one question in mind: when two of "
                    "these parties disagree about a number, whose file gets "
                    "changed?"
                ),
                standard=(
                    "NVIDIA Omniverse reads scenes written in OpenUSD, and "
                    "this map draws one. The runtime that renders and "
                    "simulates is across the top; the storage that holds "
                    "the files is across the bottom. Between them, left to "
                    "right: four authors, the layer files they own stacked "
                    "strongest first, the composition step, and the "
                    "composed stage. A stage is not a file. It is worked "
                    "out from the layers each time it is opened. Nothing is "
                    "on disk yet. The question for the tour is what happens "
                    "when two authors disagree about one value."
                ),
                expert=(
                    "Map: runtime above, storage below; authors, layer "
                    "stack, composition, composed stage left to right. No "
                    "layers on disk. The stage is computed, never stored."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_PRODUCT,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="one-file-per-author",
            title="Each author owns one file",
            script=L(
                novice=(
                    "We set the runtime and the storage aside and look at "
                    "the files. The mechanical engineer saves the robot out "
                    "of the CAD program as a USD file. This is the one "
                    "moment in the whole story where data is translated "
                    "from one format into another, and the panel counts it "
                    "as an export. The file says the robot may move at up "
                    "to 2.0 metres per second and weighs 250 kilograms. "
                    "Notice where the CAD tool is drawn: directly beside "
                    "its file, and beside no other. Every author on this "
                    "map has exactly one row. The panel also shows a "
                    "fingerprint of the file's contents, called a digest. "
                    "It changes if a single character of the file changes."
                ),
                standard=(
                    "With the runtime and storage set aside, the files. The "
                    "CAD tool exports the robot as a USD layer: a speed "
                    "limit of 2.0 metres per second, a mass of 250 "
                    "kilograms, a position at the origin. That export is "
                    "the one format conversion in the story and it is "
                    "counted. Each tool is drawn beside the one file it "
                    "owns. The ledger takes a digest of the file's content, "
                    "and that digest is how the trace will show, later, "
                    "that nobody else wrote to it."
                ),
                expert=(
                    "CAD exports the robot asset: one native-to-USD export, "
                    "counted. One owner per layer. Content digest recorded; "
                    "no stage yet."
                ),
            ),
            camera=frame("tool-cad", "layer-asset", "tool-layout", "layer-layout"),
            region_ids=["tool-cad", "layer-asset"],
            layer_reveal=_SCENE,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="root-layer-and-a-stage",
            title="The root layer, and a stage",
            script=L(
                novice=(
                    "The layout engineer creates the root layer, drawn as "
                    "the tall strip. It names the cell and will hold a "
                    "list: which other files are stacked beneath it, and in "
                    "what order. Opening the root layer gives a stage, the "
                    "finished scene on the right. At this moment the stage "
                    "holds only an empty cell. The robot file is on disk, "
                    "but nothing points to it, so the scene does not "
                    "include it. A file has no say in the scene until the "
                    "scene is told about it."
                ),
                standard=(
                    "The layout tool authors the root layer, the strip "
                    "beside the stack. It defines the cell and carries the "
                    "ordered list of sublayers, empty for now. Opening it "
                    "produces a stage with one empty prim, a prim being a "
                    "named object in the scene. The robot file is on disk "
                    "and unreferenced, so its opinions are ignored: a layer "
                    "has a say only when composition reaches it."
                ),
                expert=(
                    "Root layer authored; sublayer list empty. Stage: one "
                    "prim. Asset on disk, unreached, ignored."
                ),
            ),
            camera=frame("layer-root", "resolver", "stage", "layer-asset"),
            region_ids=["tool-layout", "layer-root", "resolver", "stage"],
            layer_reveal=_SCENE,
            trace_cursor=2,
            duration_ms=22_000,
        ),
        TourStep(
            id="a-reference-not-a-copy",
            title="A reference, not a copy",
            script=L(
                novice=(
                    "The layout engineer writes the layout file and adds it "
                    "to the root layer's list. It places the robot in the "
                    "cell with a reference, the dashed line running down to "
                    "the robot file. A reference is a pointer. It says the "
                    "robot here is the one described over there, and "
                    "nothing is copied. The layout file also gives the "
                    "robot a position in the cell. The robot file says the "
                    "robot is at the origin, so the two disagree, and the "
                    "layout file wins. That is why the robot file is drawn "
                    "at the bottom with a gap above it: what arrives "
                    "through a reference is weaker than anything in the "
                    "stack. The speed limit reads 2.0, from the robot "
                    "file, because nobody stronger has spoken about it."
                ),
                standard=(
                    "The layout layer joins the stack and brings the robot "
                    "in by reference: composed from the asset file each "
                    "time the stage is read, with its paths translated "
                    "into the cell, and never copied. The layout layer "
                    "also sets the robot's position, which the asset puts "
                    "at the origin. The layout value wins, because "
                    "opinions in the stage's own layer stack are stronger "
                    "than opinions that arrive across a reference. The "
                    "speed limit composes to 2.0 from the asset, the only "
                    "opinion on it. One opinion is now shadowed and the "
                    "asset's digest has not changed."
                ),
                expert=(
                    "Layout sublayered; robot referenced with namespace "
                    "translation. Local position shadows the asset's. "
                    "Speed limit 2.0 from the asset. One shadowed opinion; "
                    "asset digest unchanged."
                ),
            ),
            camera=frame("layer-root", "layer-layout", "layer-asset", "tool-layout"),
            region_ids=["tool-layout", "layer-root", "layer-layout", "layer-asset"],
            layer_reveal=_SCENE,
            trace_cursor=3,
            duration_ms=30_000,
        ),
        TourStep(
            id="position-is-strength",
            title="Position in the list is strength",
            script=L(
                novice=(
                    "The simulation engineer writes a file of their own, "
                    "and it is listed above the layout file. Look at how "
                    "the rows are drawn: every file is the same size. "
                    "Being higher in the stack is the only thing that "
                    "makes a file stronger. The simulation file says the "
                    "robot should be limited to 1.5 metres per second. "
                    "The speed limit now reads 1.5. The robot file still "
                    "says 2.0, and its fingerprint has not changed, "
                    "because the simulation engineer never opened it. The "
                    "2.0 is still written exactly where the mechanical "
                    "engineer put it. It is just no longer the strongest "
                    "statement."
                ),
                standard=(
                    "The simulation layer is listed ahead of the layout "
                    "layer, and earlier in the list is stronger. Every "
                    "layer is drawn the same size because strength is "
                    "position and nothing else. The new layer sets the "
                    "speed limit to 1.5 metres per second, and the stage "
                    "reads 1.5: a local opinion over the asset's 2.0. It "
                    "also slows the conveyor, a stronger sublayer over a "
                    "weaker one. Three opinions are shadowed. All three "
                    "are still on disk in files whose digests have not "
                    "moved."
                ),
                expert=(
                    "Simulation layer sublayered above layout. Speed limit "
                    "1.5 over the asset's 2.0; belt speed by sublayer "
                    "order. Three shadowed opinions, no foreign writes."
                ),
            ),
            camera=frame("tool-sim", "layer-sim", "layer-layout", "layer-asset"),
            region_ids=["tool-sim", "layer-root", "layer-sim", "layer-layout", "layer-asset"],
            layer_reveal=_SCENE,
            trace_cursor=4,
            duration_ms=30_000,
        ),
        TourStep(
            id="a-file-off-the-stage",
            title="An override, written and not yet heard",
            script=L(
                novice=(
                    "A safety reviewer wants the robot held to 0.5 metres "
                    "per second while people are working inside the cell. "
                    "The quick way would be to open the simulation "
                    "engineer's file and change the number. The reviewer "
                    "does not do that. They write a small file of their "
                    "own containing one statement: speed limit 0.5. Now "
                    "look at the speed limit in the panel. It still reads "
                    "1.5. The review file exists, but the root layer's "
                    "list does not name it yet, so the scene has not "
                    "heard it."
                ),
                standard=(
                    "The reviewer wants 0.5 metres per second during "
                    "commissioning. They do not edit the simulation layer, "
                    "where the winning 1.5 lives. They write a review "
                    "layer holding one opinion. The composed value is "
                    "still 1.5: the file is on disk and in no layer stack, "
                    "so its opinion is authored and ignored."
                ),
                expert=(
                    "Review layer authored: one override, 0.5. Unlisted, so "
                    "the stage is unchanged at 1.5."
                ),
            ),
            camera=frame("tool-review", "layer-review", "layer-sim"),
            region_ids=["tool-review", "layer-review"],
            layer_reveal=_SCENE,
            trace_cursor=5,
            duration_ms=24_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The reviewer's file is about to be put first in the list, "
                        "and the scene will then read a speed limit of 0.5. The "
                        "simulation engineer's file says 1.5. What do you think "
                        "happens to that 1.5?"
                    ),
                    standard=(
                        "The review layer is about to be listed first and the stage "
                        "will read 0.5. What happens to the 1.5 in the simulation "
                        "layer?"
                    ),
                    expert=(
                        "Review layer listed first; stage reads 0.5. Fate of sim's "
                        "1.5?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "It is replaced. The simulation engineer's file is "
                            "rewritten so that it says 0.5 as well"
                        ),
                        standard=(
                            "It is overwritten: sim.usda is rewritten to say 0.5"
                        ),
                        expert=(
                            "Overwritten in sim.usda"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "It stays exactly where it is. It is shadowed, not "
                            "removed, and the simulation engineer's file is "
                            "unchanged"
                        ),
                        standard=(
                            "It stays in sim.usda, shadowed, not removed, and the "
                            "file's digest is unchanged"
                        ),
                        expert=(
                            "Stays; shadowed, not removed; digest unchanged"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "It is taken out of the simulation engineer's file and "
                            "kept in the reviewer's file, in case it is wanted "
                            "again"
                        ),
                        standard=(
                            "It is moved out of sim.usda into the review layer for "
                            "safekeeping"
                        ),
                        expert=(
                            "Moved into the review layer"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "Three values for the speed limit are now in play: 0.5 in "
                        "the reviewer's file, 1.5 in the simulation file, and 2.0 "
                        "in the robot's own file. The strongest wins, so the scene "
                        "reads 0.5. The other two are shadowed, not removed. The "
                        "fingerprints of the simulation file and the robot's file "
                        "are what they were before, so nobody's file was changed by "
                        "anyone else. The price is that the answer is in no single "
                        "file, and every file has to be consulted to work it out."
                    ),
                    standard=(
                        "Three opinions are in play: 0.5 in the review layer and "
                        "1.5 in the simulation layer, both local, and 2.0 in the "
                        "asset across the reference. The strongest wins and the "
                        "stage reads 0.5. The other two are shadowed, not removed, "
                        "and the digests of the simulation layer and the asset are "
                        "what they were. The cost is that the value is in no single "
                        "file."
                    ),
                    expert=(
                        "0.5 wins over local 1.5 and referenced 2.0. Losers "
                        "shadowed, not removed; sim and asset digests unchanged."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The stronger opinion wins, and no file is rewritten",
            script=L(
                novice=(
                    "The review file is added to the top of the list, and "
                    "the scene is worked out again. There are now three "
                    "statements about the robot's speed limit: 0.5 in the "
                    "review file, 1.5 in the simulation file, and 2.0 in "
                    "the robot file. Composition puts them in order of "
                    "strength and takes the first. The speed limit reads "
                    "0.5. Now check the ledger. The simulation file's "
                    "fingerprint is the same as before. So is the robot "
                    "file's. Nobody's work was overwritten to make this "
                    "change, and the count of files changed by someone "
                    "other than their owner is zero. This is also the "
                    "slowest step, and that is the honest price: the "
                    "answer is not written in any one file, so every "
                    "program that wants it has to gather the statements "
                    "from all the layers and sort them first."
                ),
                standard=(
                    "The review layer is listed first and the stage "
                    "recomposes. Three opinions on the speed limit are in "
                    "play: 0.5 in the review layer and 1.5 in the "
                    "simulation layer, both local, and 2.0 in the asset "
                    "across the reference. The strongest wins and the "
                    "stage reads 0.5. The other two are shadowed, not "
                    "removed, and the digests of the simulation layer and "
                    "the asset are what they were. Files changed by a "
                    "non-owner: zero, counted from those digests. This is "
                    "the longest stage in the trace, and that is the "
                    "cost: the value is in no single file, so composition "
                    "consults every layer for every attribute."
                ),
                expert=(
                    "Review layer strongest. Speed limit 0.5 over 1.5 over "
                    "2.0. Four shadowed opinions, zero foreign writes by "
                    "digest. Longest stage: composition consults every "
                    "layer site."
                ),
            ),
            camera=frame(
                "layer-root", "layer-review", "layer-sim", "layer-layout",
                "layer-asset", "resolver", "stage",
            ),
            region_ids=[
                "layer-review", "layer-sim", "layer-asset", "resolver", "stage",
            ],
            layer_reveal=_SCENE,
            trace_cursor=6,
            duration_ms=44_000,
        ),
        TourStep(
            id="muted-and-back",
            title="Muted, and the earlier value is back",
            script=L(
                novice=(
                    "The work inside the cell is finished and the 0.5 "
                    "limit is no longer wanted. Nobody deletes the review "
                    "file, and nobody types 1.5 back in. The review layer "
                    "is muted, which tells the program to work the scene "
                    "out as if that one file were not there. The speed "
                    "limit reads 1.5 again. Look at the ledger: not one "
                    "fingerprint changed at this step. The earlier number "
                    "came back because it never went anywhere. It was in "
                    "the simulation engineer's file the whole time. This "
                    "is plain OpenUSD muting, which is not saved. Omniverse "
                    "applications have a setting that saves it into the "
                    "root layer's file, and with that on, one file would "
                    "change here."
                ),
                standard=(
                    "The review layer is muted: still on disk, still "
                    "listed, and ignored by composition. The speed limit "
                    "resolves to 1.5 again from the simulation layer. No "
                    "file was written at this step and every digest "
                    "matches the step before, because muting is state on "
                    "the open stage and not content in a layer. Nothing "
                    "was restored, because nothing had been overwritten. "
                    "That is OpenUSD's own muting. Omniverse Kit has a "
                    "global mute scope that saves the state in the root "
                    "layer's custom data, and under it this step would "
                    "write the root layer."
                ),
                expert=(
                    "Review layer muted. Speed limit 1.5 from the "
                    "simulation layer. Zero writes; digests identical. "
                    "Kit's global mute scope would write the root layer."
                ),
            ),
            camera=frame("layer-review", "layer-sim", "resolver", "stage"),
            region_ids=["layer-sim", "resolver", "stage"],
            layer_reveal=_SCENE,
            trace_cursor=7,
            duration_ms=28_000,
        ),
        TourStep(
            id="changed-beneath",
            title="The asset changes beneath everyone",
            script=L(
                novice=(
                    "The whole map again. The mechanical engineer revises "
                    "the robot and saves the robot file once more. The "
                    "new robot weighs 262 kilograms and is rated for 2.5 "
                    "metres per second. The scene's weight reads 262 "
                    "straight away, because nobody above ever said "
                    "anything about weight. The speed limit still reads "
                    "1.5, because the simulation engineer's statement is "
                    "stronger and is still there. Nothing built on top of "
                    "the robot had to be redone. The final ledger shows "
                    "nine edits, every one by the owner of the file. For "
                    "the same idea in hardware, see the Dell Private Cloud "
                    "model in this collection, where one layer of a stack "
                    "is swapped and nothing around it moves."
                ),
                standard=(
                    "Reassembled. The CAD tool re-exports the asset: mass "
                    "262 kilograms, rated speed 2.5. The composed mass is "
                    "262, since no stronger layer has an opinion on it and "
                    "the change flows through the reference. The composed "
                    "speed limit is still 1.5, because the simulation "
                    "layer's opinion is stronger. No layer above was "
                    "regenerated. Final ledger: nine edits by owners, none "
                    "by anyone else, no conversions between tools. The "
                    "Dell Private Cloud twin makes the same argument about "
                    "a hardware stack, and the Data Lakehouse twin about "
                    "data that is never copied to be used."
                ),
                expert=(
                    "Asset re-exported: mass flows through, rated speed "
                    "stays shadowed. Nine owner edits, zero foreign "
                    "writes, zero conversions."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["tool-cad", "layer-asset", "layer-sim", "stage"],
            layer_reveal=_PRODUCT,
            trace_cursor=8,
            duration_ms=30_000,
        ),
    ]

    return Tour(
        id="omniverse-tour",
        title="Inside an OpenUSD stage, as three tools and a reviewer build it",
        intro=L(
            novice=(
                "A guided walk through one small 3D scene as four parties "
                "build it, disagree about a number, and settle it without "
                "anyone editing anyone else's file. It is narrated step by "
                "step. Sit back and watch, or pause and click anything to "
                "look closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through one stage as its layers are "
                "authored, an override wins, and a mute brings the earlier "
                "value back. Watch it play, or pause and explore; Resume "
                "tour brings the camera back."
            ),
            expert=(
                "Narrated author, override, mute walk-through. Pause to "
                "explore; resume restores framing."
            ),
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: StageAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
