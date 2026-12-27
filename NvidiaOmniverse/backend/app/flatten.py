"""Flattening, and the scenario ``flattened-handoff`` (TI-075).

:func:`flatten` writes a composed stage into one layer: every prim on the
stage, every attribute at the value the stage reads, as a local opinion, with
no sublayers, references, payloads or variant sets. The scenario hands that
file off and then repeats the trace's last two moves against both the layered
stage and the flat file. Every reading in it comes out of the engine's own
resolver.

What is documented. OpenUSD's ``UsdStage::Flatten``
(https://openusd.org/release/api/class_usd_stage.html, read 12 December 2026
as downloaded page text) "Returns a single, anonymous, merged layer for this
composite scene", "removes most composition metadata and authors the resolved
values for each object directly into the flattened layer", and "All
VariantSets are removed and only the currently selected variants will be
present". That page says nothing about muted layers or unloaded payloads.
Both were tried with usd-core 26.11 on the same day: neither reaches the flat
layer, and ``tests/test_usd_parity.py`` compares the two where the package is
installed. NVIDIA's USD Composer lists a "Save Flattened As" menu item
(https://docs-prod.omniverse.nvidia.com/composer/latest/menu_file.html);
what it does beyond that one-line description is not modelled, and no other
application was checked.

The resolver is a subset, so this flatten is too: it has no instancing or
time samples to carry or to drop, and it has not been compared with OpenUSD
on a stage that uses inherits or specializes. The file name,
who runs the flatten, every value and every time are this twin's own.

Same purity rule as the engine (AST-checked in ``tests/test_flatten.py``).
"""

from __future__ import annotations

from .engine import (
    ASSET,
    CAD_TOOL,
    LAYOUT,
    LAYOUT_TOOL,
    MASS_ATTR,
    REVIEW,
    ROBOT_V2,
    ROOT,
    SIM,
    WATCHED_ATTR,
    WATCHED_PRIM,
    Disk,
    Edit,
    Layer,
    Ledger,
    PrimSpec,
    _order,
    _spec,
    _steps as happy_steps,
    apply_edit,
    compose,
    count_conversions,
    digests,
    opinions_on,
    prim_sites,
    resolve,
    stage_prims,
)
from .leveling import L
from .models import FlattenState, LayerFile, Opinion, ScenarioInfo, SourceLink

FLATTEN_ID = "flattened-handoff"
PHASE_ORDER = ["resolve", "flatten", "mute", "update"]

#: The flat file. It is not a region of the map: the UI draws it on storage.
FLAT = "layer-flat"
FLAT_FILE = "cell_flat.usda"


def flatten(
    disk: Disk, root: str, muted: frozenset[str] = frozenset(),
    unloaded: frozenset[str] = frozenset(),
) -> Layer:
    """The composed stage as one layer. A muted layer, an unloaded payload
    and an unselected variant are not on the stage, so they are not in it.
    The layer belongs to the layout tool, which runs the flatten here."""
    prims = []
    for path in stage_prims(disk, root, muted, unloaded):
        specs = [
            _spec(disk[lid], p)
            for lid, p, _ in prim_sites(disk, root, path, muted, unloaded=unloaded)
        ]
        specs = [spec for spec in specs if spec]
        names = dict.fromkeys(name for spec in specs for name, _ in spec.attrs)
        prims.append(
            PrimSpec(
                path=path,
                specifier="def" if any(s.specifier == "def" for s in specs) else "over",
                attrs=tuple(
                    (name, resolve(disk, root, path, name, muted, unloaded))
                    for name in names
                ),
            )
        )
    return Layer(
        id=FLAT, file=FLAT_FILE, owner=LAYOUT_TOOL, prims=tuple(prims), usda_text=True
    )


def opinions_discarded(
    disk: Disk, root: str, muted: frozenset[str] = frozenset(),
    unloaded: frozenset[str] = frozenset(),
) -> int:
    """Opinions authored about the prims on the stage, minus the values the
    flat layer keeps. A shadowed, muted or unselected opinion about such a
    prim is one the flat layer does not have."""
    authored: set[tuple[str, str, str]] = set()
    for path in stage_prims(disk, root, muted, unloaded):
        for lid, p, _ in prim_sites(disk, root, path, frozenset()):
            spec = _spec(disk[lid], p)
            if spec is None:
                continue
            authored.update((lid, p, name) for name, _ in spec.attrs)
            for vs in spec.variant_sets:
                for variant, inner in vs.variants:
                    for own in inner:
                        rest = own.path[len(spec.path) :]
                        where = f"{spec.path}{{{vs.name}={variant}}}{rest}"
                        authored.update((lid, where, name) for name, _ in own.attrs)
    kept = sum(len(spec.attrs) for spec in flatten(disk, root, muted, unloaded).prims)
    return len(authored) - kept


_USD_FLATTEN = SourceLink(
    label="OpenUSD API: UsdStage::Flatten, UsdStage::MuteLayer",
    url="https://openusd.org/release/api/class_usd_stage.html",
)
_COMPOSER_MENU = SourceLink(
    label="NVIDIA USD Composer, File menu: Save Flattened As",
    url="https://docs-prod.omniverse.nvidia.com/composer/latest/menu_file.html",
)

FLATTENED = ScenarioInfo(
    id=FLATTEN_ID,
    name="Flattened for handoff",
    summary=(
        "The composed stage is written into a single USD file and handed on. "
        "The override is then muted and the robot re-exported, and only the "
        "layered stage answers."
    ),
    hero_metric="opinions discarded by flattening",
    basis=(
        "Documented: OpenUSD's Flatten returns one merged layer, writes the "
        "resolved values into it and removes most composition metadata, "
        "keeping only the selected variants. Tried with usd-core 26.11: muted "
        "layers and unloaded payloads are not carried. This twin's resolver "
        "is a subset: time samples are not modelled, and this flatten has "
        "not been compared with OpenUSD on a stage with inherits or "
        "specializes. The file name, who runs it, and every value and time "
        "are illustrative."
    ),
    sources=[_USD_FLATTEN, _COMPOSER_MENU],
)


def _steps() -> list[dict]:
    return [
        dict(
            phase="resolve",
            label="The layered stage, with the review override on top",
            description=L(
                novice=(
                    "This starts where the main story reaches 0.5. Four "
                    "working files and the robot file are put together into "
                    "one scene, called a stage. The safety reviewer's file is "
                    "the strongest, so the robot's speed limit reads 0.5 "
                    "metres a second. The simulation engineer's 1.5 and the "
                    "mechanical engineer's 2.0 are still written in their own "
                    "files underneath, and the robot weighs 250 kilograms. "
                    "Now the team that receives this work asks for one single "
                    "file instead of five."
                ),
                standard=(
                    "The stage as the main trace leaves it at its resolve "
                    "step: review.usda over sim.usda and layout.usda, with "
                    "robot.usd referenced. The speed limit reads 0.5 m/s, "
                    "over 1.5 and 2.0, and the mass 250 kg. Eleven opinions "
                    "are authored, seven resolved and four shadowed. The team "
                    "taking the handoff asks for a single USD file."
                ),
                expert=(
                    "Main trace at resolve: maxSpeed 0.5 (review) over 1.5 "
                    "and 2.0, mass 250; 11 authored, 7 resolved, 4 shadowed. "
                    "Handoff asks for one file."
                ),
            ),
            active=(LAYOUT_TOOL, ROOT, REVIEW, SIM, LAYOUT, ASSET, "resolver", "stage", "runtime"),
            elapsed_minutes=135,
        ),
        dict(
            phase="flatten",
            label="The stage is flattened into one new file",
            description=L(
                novice=(
                    "The layout engineer flattens the stage. Flattening means "
                    "writing what the scene reads right now into one new file, "
                    "cell_flat.usda. It holds seven values, one for each "
                    "thing the scene could answer. It has no list of other "
                    "files and no pointer to robot.usd. The four weaker or "
                    "overridden statements are not in it, and neither is any "
                    "record of who said what: the reviewer's 0.5 and the "
                    "robot's weight now sit side by side in one file that "
                    "belongs to the layout engineer. Nobody's own file was "
                    "changed to do this. Read both sides now: they agree on "
                    "every value."
                ),
                standard=(
                    "The layout tool flattens the stage into cell_flat.usda, "
                    "a new layer it owns. Every prim on the stage is written "
                    "with the value the stage reads, as a local opinion, with "
                    "no sublayers and no reference. It keeps seven values and "
                    "discards four opinions: the shadowed speed limits, "
                    "position and belt speed. It also discards who said what. "
                    "At this moment the flat file and the layered stage agree "
                    "on every attribute of every prim, and no source file's "
                    "digest has changed."
                ),
                expert=(
                    "Flatten to cell_flat.usda (layout tool): 5 prims, 7 "
                    "values, no arcs; 4 opinions discarded. Flat equals "
                    "layered; source digests unchanged."
                ),
            ),
            active=(LAYOUT_TOOL, ROOT, REVIEW, SIM, LAYOUT, ASSET, "resolver", "stage", "storage"),
            elapsed_minutes=160,
            flatten=True,
        ),
        dict(
            phase="mute",
            label="The override is muted, and only the layered stage answers",
            description=L(
                novice=(
                    "Commissioning is over, so the reviewer's 0.5 is switched "
                    "off by muting that file, which means composing the scene "
                    "as if it were not there. The layered scene reads 1.5 "
                    "again, from the simulation engineer's file. The flat "
                    "file still says 0.5. It has nothing to switch off: there "
                    "is no reviewer's file inside it, and the 1.5 that would "
                    "have come back was never copied in. To change it, "
                    "somebody would have to type a number, from memory or "
                    "from the old files."
                ),
                standard=(
                    "The review layer is muted. The layered stage falls back "
                    "to sim.usda and reads 1.5 m/s. The flat file reads 0.5: "
                    "it holds one value for the speed limit, no layer to mute "
                    "and no earlier value beneath it. Muting wrote no file on "
                    "either side. Changing the flat file now means editing "
                    "the number, and the number it replaced has to be found "
                    "in the source layers, if they are still to hand."
                ),
                expert=(
                    "review.usda muted: layered maxSpeed 1.5 (sim), flat "
                    "0.5. Nothing to mute in one layer. No writes."
                ),
            ),
            active=(SIM, LAYOUT, ASSET, "resolver", "stage", "runtime"),
            elapsed_minutes=170,
            mute=(REVIEW,),
        ),
        dict(
            phase="update",
            label="The robot is re-exported, and the flat file does not move",
            description=L(
                novice=(
                    "The mechanical engineer saves a new robot.usd, rated 2.5 "
                    "metres a second and weighing 262 kilograms. The layered "
                    "scene points at that file, so it reads 262 at once. The "
                    "flat file made a copy of the old numbers and points at "
                    "nothing, so it still reads 250. Flattening is still the "
                    "right choice sometimes: when you want to hand over "
                    "exactly what was signed off, frozen, as one file that "
                    "cannot change underneath the person reading it. It is "
                    "the wrong choice when the work will carry on. Then hand "
                    "over the layered files."
                ),
                standard=(
                    "The CAD tool re-exports robot.usd: 262 kg, rated 2.5 "
                    "m/s. The layered stage references the file, so its mass "
                    "reads 262, and its speed limit stays 1.5 under sim.usda. "
                    "The flat file reads 250 kg and 0.5 m/s: it has no "
                    "reference for the update to arrive through. Flattening "
                    "is the right choice for a frozen delivery, such as the "
                    "signed-off cell as it was on the day, or a file for a "
                    "viewer that should not have to resolve anything. Where "
                    "authors are still working, hand off the layers. A flat "
                    "copy can always be made from them again; the layers "
                    "cannot be rebuilt from the copy."
                ),
                expert=(
                    "Asset re-exported: layered mass 262, speed 1.5; flat "
                    "250, 0.5. Flatten for a frozen delivery, not for work in "
                    "progress."
                ),
            ),
            active=(CAD_TOOL, ASSET, SIM, LAYOUT, "resolver", "stage", "runtime", "storage"),
            elapsed_minutes=240,
            edits=(Edit(CAD_TOOL, ROBOT_V2, exported_from="step"),),
        ),
    ]


def states_on_disk() -> list[tuple[dict, Disk, Ledger, set[str], frozenset[str]]]:
    """``(step, files, ledger, changed files, muted)`` after each step. The
    first state is the main trace's edits up to and including ``resolve``;
    the flat file, once written, is one of the files."""
    disk: Disk = {}
    ledger = Ledger()
    muted: frozenset[str] = frozenset()
    changed: set[str] = set()
    for step in happy_steps():
        changed = set()
        for edit in step.edits:
            disk, ledger, touched = apply_edit(disk, ledger, edit)
            changed |= touched
        if step.phase == "resolve":
            break

    out = []
    for index, step in enumerate(_steps()):
        if index:
            changed = set()
        for edit in step.get("edits", ()):
            disk, ledger, touched = apply_edit(disk, ledger, edit)
            changed |= touched
        if step.get("flatten"):
            disk, ledger, touched = apply_edit(
                disk, ledger, Edit(LAYOUT_TOOL, flatten(disk, ROOT, muted))
            )
            changed |= touched
        muted = muted | frozenset(step.get("mute", ()))
        out.append((step, disk, ledger, set(changed), muted))
    return out


def simulate_flattened() -> list[FlattenState]:
    """The layered stage and its flat copy, read side by side, as pure data."""
    conversions = 0
    discarded = 0
    trace: list[FlattenState] = []

    for index, (step, files, ledger, changed, muted) in enumerate(states_on_disk()):
        flat = files.get(FLAT)
        disk = {lid: layer for lid, layer in files.items() if lid != FLAT}
        if step.get("flatten"):
            discarded = opinions_discarded(disk, ROOT, muted)
        comp = compose(disk, ROOT, muted)
        conversions += count_conversions(disk, list(comp.staged))
        found = opinions_on(disk, ROOT, WATCHED_PRIM, WATCHED_ATTR, muted)
        mass = resolve(disk, ROOT, WATCHED_PRIM, MASS_ATTR, muted)
        sums = digests(files)
        order = _order(set(disk)) + ([FLAT] if flat else [])

        trace.append(
            FlattenState(
                step=index,
                phase=step["phase"],
                label=step["label"],
                description=step["description"],
                active_regions=list(step["active"]),
                layers_on_disk=order,
                layers_on_stage=_order(set(comp.staged)),
                layers_muted=_order(set(muted)),
                files=[
                    LayerFile(
                        layer=lid,
                        file=files[lid].file,
                        owner=files[lid].owner,
                        digest=sums[lid][:12],
                        changed=lid in changed,
                        on_stage=lid in comp.staged,
                        muted=lid in muted,
                    )
                    for lid in order
                ],
                composed_max_speed=found[0][3] if found else None,
                winning_layer=found[0][0] if found else None,
                opinions=[
                    Opinion(layer=lid, arc=arc, value=value, wins=(i == 0))
                    for i, (lid, _, arc, value) in enumerate(found)
                ],
                composed_mass_kg=mass,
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
                flat_file=flat.file if flat else None,
                flat_max_speed=(
                    resolve(files, FLAT, WATCHED_PRIM, WATCHED_ATTR) if flat else None
                ),
                flat_mass_kg=(
                    resolve(files, FLAT, WATCHED_PRIM, MASS_ATTR) if flat else None
                ),
                flat_values_kept=(
                    sum(len(spec.attrs) for spec in flat.prims) if flat else 0
                ),
                opinions_discarded=discarded,
            )
        )
    return trace
