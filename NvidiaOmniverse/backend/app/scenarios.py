"""Failure scenario: a layer references a file that is not there.

A second pure trace over the same layer model and the same resolver as
``engine.simulate()``. It starts from a composed stage of four files. Then
the CAD tool moves its own ``robot.usd`` away from the path that
``layout.usda`` references. The stage is recomposed without it, a tool reads
what is left, and the CAD tool puts the file back.

What must still hold, and is counted, not declared: the stage composes at
every step (there is always a value for every attribute a surviving layer
gives an opinion on), the unresolved reference is counted, and no file is
changed by anyone but its owner. The digests of ``cell.usda``,
``layout.usda`` and ``sim.usda`` are the same at every step. Nobody "fixes"
the stage by pasting the robot into somebody else's file.

Same purity rule as the engine (AST-checked in ``tests/test_scenarios.py``):
no FastAPI, no IO, no timers, no ``random``.

What is documented and what is not. Two things were read on OpenUSD's own
API pages (through a summarising fetch asked for verbatim quotations, on
4 December 2026): ``PcpErrorInvalidAssetPath`` is the composition error for
"invalid asset paths used by references or payloads", and
``UsdStage::GetCompositionErrors`` returns "all composition errors
encountered when composing the prims and layer stacks on this stage". That
the rest of the stage composes and the prim keeps its local opinions is how
OpenUSD is generally described; it was not quoted from a page read for this
scenario, and it is labelled the twin's reading. The engine's resolver does
it (a missing target contributes no sites) and this module counts the error
(``unresolved_references``). How each Omniverse application shows the
error, the story of a file being moved, and every value and time are this
twin's own.
"""

from __future__ import annotations

from .engine import (
    ASSET,
    CAD_TOOL,
    LAYOUT,
    LAYOUT_LAYER,
    LAYOUT_TOOL,
    MASS_ATTR,
    ROBOT_V1,
    ROOT,
    SIM,
    SIM_LAYER,
    SIM_TOOL,
    WATCHED_ATTR,
    WATCHED_PRIM,
    Disk,
    Edit,
    Ledger,
    _cell,
    _order,
    apply_edit,
    compose,
    count_conversions,
    digests,
    layer_stack,
    opinions_on,
    resolve,
)
from .leveling import L
from .models import BrokenReferenceState, LayerFile, Opinion, ScenarioInfo, SourceLink

DEFAULT_ID = "compose"
SCENARIO_ID = "broken-reference"

PHASE_ORDER = ["composed", "missing", "reads", "restored"]

#: The files nobody but their owner may touch while the reference is broken.
BYSTANDERS = (ROOT, LAYOUT, SIM)

_USD_STAGE = SourceLink(
    label="OpenUSD API — UsdStage (MuteLayer, layer stack)",
    url="https://openusd.org/release/api/class_usd_stage.html",
)
_PCP_ERROR = SourceLink(
    label=(
        "OpenUSD API — PcpErrorInvalidAssetPath ('Invalid asset paths used by "
        "references or payloads'). Read through a summarising fetch asked for "
        "verbatim quotations, 4 December 2026."
    ),
    url="https://openusd.org/release/api/class_pcp_error_invalid_asset_path.html",
)

COMPOSE = ScenarioInfo(
    id=DEFAULT_ID,
    name="One value, composed",
    summary=(
        "Three tools and a reviewer build one stage, and a speed limit is "
        "set, overridden and restored without anyone rewriting another's file."
    ),
    hero_metric="files changed by a non-owner",
    basis=(
        "The strength ordering and layer muting follow OpenUSD's "
        "documentation. Values, names and timings are illustrative."
    ),
)

SCENARIO = ScenarioInfo(
    id=SCENARIO_ID,
    name="A reference to a missing file",
    summary=(
        "The CAD tool moves robot.usd away from the path the layout layer "
        "references. The stage composes without it, and nobody rewrites "
        "another tool's file to patch the hole."
    ),
    hero_metric="unresolved references",
    basis=(
        "Documented: OpenUSD has a composition error for 'invalid asset "
        "paths used by references or payloads', and a stage keeps 'all "
        "composition errors encountered when composing the prims and layer "
        "stacks' for a tool to read. This twin's reading: that the rest of "
        "the stage composes and the prim keeps its local opinions, which is "
        "how OpenUSD is generally described and what this twin's resolver "
        "does; the story of a moved file; and every value and time. How "
        "each Omniverse application shows the error is not modelled."
    ),
    sources=[_PCP_ERROR, _USD_STAGE],
)

SCENARIOS = [COMPOSE, SCENARIO]


def remove_file(disk: Disk, ledger: Ledger, actor: str, layer_id: str) -> tuple[Disk, Ledger]:
    """Take one file off the disk and account for it as ``apply_edit`` does:
    charged to its owner if the remover is its owner, and to
    ``modified_by_others`` if not."""
    after = {lid: layer for lid, layer in disk.items() if lid != layer_id}
    if disk[layer_id].owner == actor:
        return after, Ledger(ledger.edits_by_owner + 1, ledger.modified_by_others, ledger.exports_to_usd)
    return after, Ledger(ledger.edits_by_owner, ledger.modified_by_others + 1, ledger.exports_to_usd)


def unresolved(disk: Disk, root: str = ROOT) -> list[str]:
    """Target layer ids of every reference in the root layer stack whose
    file is not on disk, one entry per reference."""
    out = []
    for lid in layer_stack(disk, root, frozenset()):
        for spec in disk[lid].prims:
            for target, _path in spec.references:
                if target not in disk:
                    out.append(target)
    return out


def _steps() -> list[dict]:
    return [
        dict(
            phase="composed",
            label="Four files, one stage, nothing wrong",
            description=L(
                novice=(
                    "Four files make up this factory cell. The CAD tool "
                    "saved the robot as robot.usd. The layout tool wrote "
                    "cell.usda, which is the list of files that make the "
                    "scene, and layout.usda, which places the robot and "
                    "the conveyor. The simulation tool wrote sim.usda. "
                    "The layout file does not contain the robot. It "
                    "contains a pointer to it, called a reference, that "
                    "says: the robot is whatever is in robot.usd. Put "
                    "together, the scene has five objects, the robot "
                    "weighs 250 kilograms, and its speed limit reads 1.5 "
                    "metres a second, because the simulation tool's file "
                    "outranks the CAD tool's. Every file was written by "
                    "its own owner."
                ),
                standard=(
                    "Four layers are on disk and the stage is composed: "
                    "cell.usda lists sim.usda and layout.usda as "
                    "sublayers, and layout.usda defines /Cell/Robot with a "
                    "reference to /Robot in robot.usd. The stage has 5 "
                    "prims. The robot's speed limit resolves to 1.5 m/s "
                    "from sim.usda, over the asset's 2.0, and its mass to "
                    "250 kg from the asset, which is the only layer with "
                    "an opinion on it. Unresolved references: 0. Files "
                    "changed by a non-owner: 0."
                ),
                expert=(
                    "4 layers staged, 5 prims. maxSpeed 1.5 (sim over "
                    "asset 2.0), mass 250 (asset only). 0 unresolved."
                ),
            ),
            active=(ROOT, SIM, LAYOUT, ASSET, "resolver", "stage"),
            elapsed_minutes=110,
            edits=(
                Edit(CAD_TOOL, ROBOT_V1, exported_from="step"),
                Edit(LAYOUT_TOOL, _cell((SIM, LAYOUT))),
                Edit(LAYOUT_TOOL, LAYOUT_LAYER),
                Edit(SIM_TOOL, SIM_LAYER),
            ),
        ),
        dict(
            phase="missing",
            label="robot.usd is moved, and the reference points at nothing",
            description=L(
                novice=(
                    "The CAD engineer tidies up and moves robot.usd into "
                    "another folder. It is the CAD tool's own file, so "
                    "that is allowed. But the layout file still points at "
                    "the old place, and there is nothing there now. The "
                    "scene is put together again, and it does not fall "
                    "over. The pointer simply brings in nothing, and the "
                    "software notes one error for it. The robot is still "
                    "in the scene as a named place with a position, "
                    "because the layout file says so itself. Its speed "
                    "limit still reads 1.5, because that number lives in "
                    "the simulation file. What has gone is everything "
                    "that only robot.usd knew: the weight and the gripper. "
                    "The scene has four objects, not five."
                ),
                standard=(
                    "The CAD tool moves robot.usd, its own file, away from "
                    "the path layout.usda references. The stage is "
                    "recomposed. The reference arc cannot be resolved, so "
                    "it contributes no opinions, and one unresolved "
                    "reference is counted. /Cell/Robot is still a prim, "
                    "because layout.usda defines it, and it keeps its "
                    "local opinions: its position from layout.usda and "
                    "its speed limit, 1.5 m/s, from sim.usda. Everything "
                    "only the asset said is gone: the mass reads nothing "
                    "and /Cell/Robot/Gripper is not on the stage, which "
                    "has 4 prims. No other file was touched; the count of "
                    "files changed by a non-owner is still 0. OpenUSD has "
                    "a composition error for exactly this, an invalid "
                    "asset path used by a reference. That the rest "
                    "composes is the twin's reading of OpenUSD, and how an "
                    "application shows the error is not modelled."
                ),
                expert=(
                    "Asset off disk (owner's move). 1 unresolved "
                    "reference; arc contributes nothing. 4 prims, "
                    "maxSpeed 1.5 (sim), mass unresolved. 0 non-owner "
                    "edits."
                ),
            ),
            active=(CAD_TOOL, LAYOUT, ASSET, "resolver", "stage", "storage"),
            elapsed_minutes=180,
            remove=(CAD_TOOL, ASSET),
        ),
        dict(
            phase="reads",
            label="A tool reads the stage, and nobody patches another's file",
            description=L(
                novice=(
                    "The simulation engineer opens the scene. It opens. "
                    "The conveyor is there, the physics settings are "
                    "there, and the robot is a spot on the floor with a "
                    "speed limit and no body. There is a tempting fix: "
                    "copy an old robot into the layout file so the scene "
                    "looks whole again. That would mean rewriting a file "
                    "that belongs to the layout tool, and it would leave "
                    "two copies of the robot to drift apart. It does not "
                    "happen. Compare the fingerprint of each file with "
                    "the step before: all three are the same, and the "
                    "counter for files changed by someone other than "
                    "their owner still reads zero. The hole stays "
                    "visible, as one counted error, until the owner of "
                    "the missing file mends it."
                ),
                standard=(
                    "The simulation tool reads the stage through the "
                    "runtime. It gets a value for every attribute a "
                    "surviving layer has an opinion on: 5 values where "
                    "there were 7. The unresolved reference is still "
                    "counted as 1. The stage could be made to look whole "
                    "by copying a robot into layout.usda or sim.usda, "
                    "which would be a write to another tool's file and a "
                    "second copy of the asset. Nobody does: the digests "
                    "of cell.usda, layout.usda and sim.usda are unchanged "
                    "and the non-owner count is 0. That nobody patches it "
                    "is this twin's story, counted from the digests; USD "
                    "does not forbid the write."
                ),
                expert=(
                    "Stage read: 5 values resolved (7 before), 1 "
                    "unresolved reference. Bystander digests unchanged; 0 "
                    "non-owner edits."
                ),
            ),
            active=(SIM_TOOL, ROOT, SIM, LAYOUT, "resolver", "stage", "runtime"),
            elapsed_minutes=185,
        ),
        dict(
            phase="restored",
            label="The owner puts the file back, and the stage is whole",
            description=L(
                novice=(
                    "The CAD engineer puts robot.usd back where the "
                    "layout file expects it. That is the whole repair, "
                    "and it is made by the file's owner. The scene is put "
                    "together again. The pointer finds its file, the "
                    "error count returns to zero, the gripper is back, "
                    "and the robot weighs 250 kilograms again. The speed "
                    "limit never changed. Look at the fingerprints one "
                    "last time. The three other files are exactly as "
                    "they were at the start, and robot.usd has the same "
                    "fingerprint it had before it was moved. A missing "
                    "file cost the scene some of its detail for a while. "
                    "It did not cost anyone their file."
                ),
                standard=(
                    "The CAD tool restores robot.usd to the referenced "
                    "path, an owner's write. On recomposition the "
                    "reference resolves: 0 unresolved, 5 prims, 7 values, "
                    "mass 250 kg from the asset, speed limit 1.5 m/s from "
                    "sim.usda as it was throughout. The asset's digest "
                    "equals its digest in the first step, and the other "
                    "three files' digests never changed. Files changed by "
                    "a non-owner: 0 across the whole trace. The repair "
                    "was at the file that was missing, by its owner."
                ),
                expert=(
                    "Asset restored by owner; digest as at step 0. 0 "
                    "unresolved, 5 prims, 7 values. 0 non-owner edits "
                    "throughout."
                ),
            ),
            active=(CAD_TOOL, ROOT, SIM, LAYOUT, ASSET, "resolver", "stage", "storage"),
            elapsed_minutes=200,
            edits=(Edit(CAD_TOOL, ROBOT_V1),),
        ),
    ]


def simulate_broken_reference() -> list[BrokenReferenceState]:
    """A reference loses its file and gets it back, as pure data."""
    disk: Disk = {}
    ledger = Ledger()
    muted: frozenset[str] = frozenset()
    conversions = 0
    trace: list[BrokenReferenceState] = []

    for index, step in enumerate(_steps()):
        changed: set[str] = set()
        for edit in step.get("edits", ()):
            disk, ledger, touched = apply_edit(disk, ledger, edit)
            changed |= touched
        if "remove" in step:
            actor, layer_id = step["remove"]
            disk, ledger = remove_file(disk, ledger, actor, layer_id)

        comp = compose(disk, ROOT, muted)
        conversions += count_conversions(disk, list(comp.staged))
        found = opinions_on(disk, ROOT, WATCHED_PRIM, WATCHED_ATTR, muted)
        mass = resolve(disk, ROOT, WATCHED_PRIM, MASS_ATTR, muted)
        sums = digests(disk)
        gone = unresolved(disk)

        trace.append(
            BrokenReferenceState(
                step=index,
                phase=step["phase"],
                label=step["label"],
                description=step["description"],
                active_regions=list(step["active"]),
                layers_on_disk=_order(set(disk)),
                layers_on_stage=_order(set(comp.staged)),
                layers_muted=[],
                files=[
                    LayerFile(
                        layer=lid,
                        file=disk[lid].file,
                        owner=disk[lid].owner,
                        digest=sums[lid][:12],
                        changed=lid in changed,
                        on_stage=lid in comp.staged,
                        muted=False,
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
                opinions_authored=comp.opinions_authored,
                values_resolved=comp.values_resolved,
                opinions_shadowed=comp.opinions_shadowed,
                opinions_ignored=comp.opinions_ignored,
                opinions_considered=comp.sites_consulted,
                source_layers_modified_by_others=ledger.modified_by_others,
                edits_by_owner=ledger.edits_by_owner,
                file_conversions=conversions,
                exports_to_usd=ledger.exports_to_usd,
                elapsed_minutes=step["elapsed_minutes"],
                cycle_cost=max(1, comp.sites_consulted),
                unresolved_references=len(gone),
                missing_files=_order(set(gone)),
                prims_on_stage=len(comp.prims),
            )
        )
    return trace
