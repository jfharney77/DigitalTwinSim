"""Scenario: variant sets and payloads, the V and P of LIVERPS (DCI-174).

A third pure trace over the engine's own layer model and resolver. The robot
asset gains a ``mode`` variant set (``standard`` and ``collaborative``) and a
payload that holds its geometry. Three things a reader often gets wrong are
shown, and every value comes out of the resolver:

* a variant cannot beat a value its own asset also authors outside it;
* the selection is itself an opinion, settled by strength;
* unloading a payload removes what only the payload said, and nothing else.

One difference from the happy path's scene: here ``cell.usda`` holds the
reference to ``robot.usd`` and ``layout.usda`` holds the placement and the
mode selection. With the reference in ``layout.usda``, muting that layer to
withdraw the selection would take the robot away with it.

These files are written as real ``.usda`` (``engine.to_usda``).
``tests/test_usd_parity.py`` opens them with OpenUSD, where the package is
installed, and compares what the two resolvers read.

Modelled: explicit selections and the asset's own default. Not modelled:
references, payloads or selections authored inside a variant, and fallback
selections an application registers. Values, names, triangle counts and
times are illustrative.

Same purity rule as the engine (AST-checked in ``tests/test_variants.py``).
"""

from __future__ import annotations

from dataclasses import replace

from .engine import (
    ASSET,
    CAD_SPEED,
    CAD_TOOL,
    GEOM,
    LAYOUT,
    LAYOUT_LAYER,
    LAYOUT_TOOL,
    MASS_ATTR,
    REVIEW,
    REVIEW_LAYER,
    REVIEW_TOOL,
    ROOT,
    SIM,
    SIM_LAYER,
    SIM_TOOL,
    SUBLAYER_ORDER,
    WATCHED_ATTR,
    WATCHED_PRIM,
    Disk,
    Edit,
    Layer,
    Ledger,
    PrimSpec,
    VariantSet,
    _cell,
    _order,
    apply_edit,
    compose,
    count_conversions,
    digests,
    opinions_on,
    resolve,
    variant_selections,
)
from .leveling import L
from .models import (
    LayerFile,
    Opinion,
    ScenarioInfo,
    SourceLink,
    VariantSetState,
    VariantsState,
)

VARIANTS_ID = "variants-and-payloads"

PHASE_ORDER = ["stock", "select", "unmask", "variant", "unload", "deselect"]

SET_NAME = "mode"
STANDARD = "standard"
COLLABORATIVE = "collaborative"
#: Metres per second in collaborative mode. Illustrative.
COLLAB_SPEED = 0.25


def robot(speed_outside: bool) -> Layer:
    """The asset. With ``speed_outside`` the speed is authored on the prim
    itself and the ``standard`` variant is empty; without it the speed is
    authored only inside the two variants."""

    def variant(*attrs: tuple[str, float]) -> tuple[PrimSpec, ...]:
        return (PrimSpec(path="/Robot", attrs=attrs),)

    local: tuple = (("xformOp:translate", (0.0, 0.0, 0.0)),)
    if speed_outside:
        local = ((WATCHED_ATTR, CAD_SPEED), *local)
    return Layer(
        id=ASSET,
        file="robot.usd",
        owner=CAD_TOOL,
        fmt="usdc",
        usda_text=True,
        prims=(
            PrimSpec(
                path="/Robot",
                specifier="def",
                attrs=local,
                payloads=((GEOM, "/Geom"),),
                variant_selection=((SET_NAME, STANDARD),),
                variant_sets=(
                    VariantSet(
                        name=SET_NAME,
                        variants=(
                            (
                                COLLABORATIVE,
                                variant((WATCHED_ATTR, COLLAB_SPEED)),
                            ),
                            (
                                STANDARD,
                                variant()
                                if speed_outside
                                else variant((WATCHED_ATTR, CAD_SPEED)),
                            ),
                        ),
                    ),
                ),
            ),
            PrimSpec(
                path="/Robot/Gripper",
                specifier="def",
                attrs=(("factory:gripForce", 140.0),),
            ),
        ),
    )


GEOMETRY = Layer(
    id=GEOM,
    file="robot_geom.usdc",
    owner=CAD_TOOL,
    fmt="usdc",
    usda_text=True,
    prims=(
        PrimSpec(path="/Geom", specifier="def", attrs=((MASS_ATTR, 250.0),)),
        PrimSpec(
            path="/Geom/ArmMesh",
            specifier="def",
            attrs=(("factory:triangleCount", 84000.0),),
        ),
        PrimSpec(
            path="/Geom/BaseMesh",
            specifier="def",
            attrs=(("factory:triangleCount", 12000.0),),
        ),
    ),
)

CELL = replace(
    _cell(SUBLAYER_ORDER),
    usda_text=True,
    prims=(
        PrimSpec(path="/Cell", specifier="def"),
        PrimSpec(path="/Cell/Robot", specifier="def", references=((ASSET, "/Robot"),)),
    ),
)


def layout(selection: str | None) -> Layer:
    """The layout layer without the reference, with or without a mode."""
    placed, *rest = LAYOUT_LAYER.prims
    over = PrimSpec(
        path=placed.path,
        attrs=placed.attrs,
        variant_selection=((SET_NAME, selection),) if selection else (),
    )
    return replace(LAYOUT_LAYER, usda_text=True, prims=(over, *rest))


SIM_FILE = replace(SIM_LAYER, usda_text=True)
REVIEW_FILE = replace(REVIEW_LAYER, usda_text=True)

_GLOSSARY = SourceLink(
    label="OpenUSD glossary: VariantSet, Payload, Load / Unload, LIVERPS",
    url="https://openusd.org/release/glossary.html",
)
_CORE_SPEC = SourceLink(
    label=(
        "AOUSD USD Core Specification 1.1.0: Variants, Computing Variant "
        "Selection, Payloads, Strength Ordering"
    ),
    url="https://github.com/aousd/specifications-public",
)

VARIANTS = ScenarioInfo(
    id=VARIANTS_ID,
    name="Variants and payloads",
    summary=(
        "The robot gains a standard and a collaborative mode and a geometry "
        "payload. A selected variant can still lose, the selection can be "
        "withdrawn, and unloading removes only what the payload said."
    ),
    hero_metric="composed speed limit under each mode",
    basis=(
        "Documented: the arc order LIVERPS, that the strongest selection "
        "opinion decides a variant, and that payloads are weaker than "
        "references and can be left unloaded (OpenUSD glossary and AOUSD "
        "Core Specification 1.1.0). This twin's own: the robot, its modes, "
        "the values, and the arrangement in which the root layer holds the "
        "reference."
    ),
    sources=[_CORE_SPEC, _GLOSSARY],
)


def _steps() -> list[dict]:
    return [
        dict(
            phase="stock",
            label="A robot with two modes, and its geometry in a payload",
            description=L(
                novice=(
                    "The CAD tool has given the robot two modes, standard "
                    "and collaborative, the second being the slow one used "
                    "beside people. A set of named alternatives like this is "
                    "called a variant set. The robot's shape has moved into "
                    "a separate file, robot_geom.usdc, attached by a payload: "
                    "a link the scene may choose not to follow. The robot "
                    "file picks standard by default. The reviewer's 0.5 "
                    "metres a second is still the strongest statement, so "
                    "that is what the scene reads."
                ),
                standard=(
                    "robot.usd now carries a variant set, mode, with the "
                    "variants standard and collaborative, a default "
                    "selection of standard, and a payload arc to "
                    "robot_geom.usdc. It authors 2.0 m/s on the prim itself "
                    "and 0.25 inside collaborative. cell.usda holds the "
                    "reference to the robot; layout.usda places it. The "
                    "stage reads 0.5 m/s from review.usda, over sim.usda's "
                    "1.5 and the asset's 2.0."
                ),
                expert=(
                    "Asset: mode{standard, collaborative}, default standard, "
                    "local maxSpeed 2.0, 0.25 in collaborative, payload to "
                    "geom. Composed 0.5 (review)."
                ),
            ),
            active=(CAD_TOOL, ROOT, REVIEW, SIM, LAYOUT, ASSET, "resolver", "stage"),
            elapsed_minutes=0,
            edits=(
                Edit(CAD_TOOL, robot(True), exported_from="step"),
                Edit(CAD_TOOL, GEOMETRY),
                Edit(LAYOUT_TOOL, CELL),
                Edit(LAYOUT_TOOL, layout(None)),
                Edit(SIM_TOOL, SIM_FILE),
                Edit(REVIEW_TOOL, REVIEW_FILE),
            ),
        ),
        dict(
            phase="select",
            label="The layout tool selects collaborative, and nothing moves",
            description=L(
                novice=(
                    "The layout engineer writes one line in their own file: "
                    "this robot is in collaborative mode. That choice beats "
                    "the robot file's default, because the layout file sits "
                    "nearer the top. So the slow mode is now chosen. Yet the "
                    "speed still reads 0.5. The mode's 0.25 arrives from "
                    "inside the robot file, below the reviewer's and the "
                    "simulation's files, so it is on the stage and hidden."
                ),
                standard=(
                    "layout.usda authors the selection mode = collaborative "
                    "on /Cell/Robot. The selection is an opinion like any "
                    "other: the local one beats the asset's default, "
                    "standard. The composed speed limit stays 0.5 m/s. The "
                    "variant's 0.25 arrived through the reference, so every "
                    "local opinion of the cell is stronger than it; it is "
                    "counted as shadowed."
                ),
                expert=(
                    "Selection collaborative (local) over asset default. "
                    "0.25 sits under the reference; composed stays 0.5."
                ),
            ),
            active=(LAYOUT_TOOL, LAYOUT, ASSET, "resolver", "stage"),
            elapsed_minutes=15,
            edits=(Edit(LAYOUT_TOOL, layout(COLLABORATIVE)),),
        ),
        dict(
            phase="unmask",
            label="Review and simulation muted, and the variant still loses",
            description=L(
                novice=(
                    "To see the robot file's own answer, the reviewer's and "
                    "the simulation's files are switched off. Collaborative "
                    "is selected, so you might expect 0.25. The scene reads "
                    "2.0. The robot file states 2.0 on the robot itself and "
                    "0.25 inside the mode, and within one file the direct "
                    "statement beats the one inside a mode. Choosing the "
                    "mode changed nothing."
                ),
                standard=(
                    "review.usda and sim.usda are muted. The stage reads 2.0 "
                    "m/s, although collaborative is selected. Within the "
                    "asset's own layer stack the local opinion (L) beats the "
                    "variant's (V), so the 0.25 the author put in the "
                    "variant can never be read while 2.0 is also authored "
                    "outside it. No file was written."
                ),
                expert=(
                    "Muted review, sim. 2.0: L beats V inside the asset's "
                    "stack. Selection has no effect on this attribute."
                ),
            ),
            active=(REVIEW, SIM, ASSET, "resolver", "stage"),
            elapsed_minutes=25,
            mute=(REVIEW, SIM),
        ),
        dict(
            phase="variant",
            label="The CAD tool moves the speed into the variants",
            description=L(
                novice=(
                    "The fix is the robot author's to make. They save the "
                    "robot file again with the speed written only inside the "
                    "two modes: 2.0 in standard, 0.25 in collaborative. The "
                    "choice of mode is the same as before, and now the scene "
                    "reads 0.25."
                ),
                standard=(
                    "The CAD tool re-exports robot.usd with no speed on the "
                    "prim: 2.0 is authored in standard and 0.25 in "
                    "collaborative. The selection has not changed, and the "
                    "stage reads 0.25 m/s. The standard variant's 2.0 is on "
                    "disk, unselected, and counted as such."
                ),
                expert=(
                    "Speed authored only in variants. Same selection: 0.25. "
                    "standard's 2.0 counted unselected."
                ),
            ),
            active=(CAD_TOOL, ASSET, "resolver", "stage"),
            elapsed_minutes=60,
            edits=(Edit(CAD_TOOL, robot(False), exported_from="step"),),
        ),
        dict(
            phase="unload",
            label="The geometry payload is unloaded",
            description=L(
                novice=(
                    "To open the scene faster, a user unloads the robot's "
                    "shape. The two mesh objects leave the scene, and so "
                    "does the weight, because only the shape file stated it. "
                    "The speed limit still reads 0.25: the shape file says "
                    "nothing about speed. Unloading is a setting of the open "
                    "scene, so no file changes."
                ),
                standard=(
                    "The payload on /Cell/Robot is unloaded. ArmMesh and "
                    "BaseMesh leave the stage and their opinions leave the "
                    "count. physics:mass was authored only in the payload, "
                    "so the composed mass is now empty. factory:maxSpeed "
                    "reads 0.25 as before, because no speed is authored in "
                    "the payload. Unloading is stage state: no file is "
                    "written."
                ),
                expert=(
                    "Unload: 2 prims and 3 opinions gone, mass unresolved "
                    "(payload-only), maxSpeed unchanged. Stage state."
                ),
            ),
            active=(ASSET, "resolver", "stage", "runtime"),
            elapsed_minutes=70,
            unload=(WATCHED_PRIM,),
        ),
        dict(
            phase="deselect",
            label="Muting the layout layer withdraws the selection",
            description=L(
                novice=(
                    "The layout file is switched off. Its choice of "
                    "collaborative goes with it, the robot file's default, "
                    "standard, is the only choice left, and the speed reads "
                    "2.0 again. Every file is exactly as it was a moment "
                    "ago. The layout file's positions are ignored too, "
                    "because muting is all or nothing for a file."
                ),
                standard=(
                    "layout.usda is muted. The selection it held no longer "
                    "competes, so the asset's default, standard, is the "
                    "strongest and the stage reads 2.0 m/s from the standard "
                    "variant. No file is written. Muting takes everything in "
                    "the layer, so its placement and the conveyor go as "
                    "well; the robot stays because cell.usda holds the "
                    "reference."
                ),
                expert=(
                    "Muted layout: selection falls back to the asset "
                    "default, 2.0. Placement gone with the layer."
                ),
            ),
            active=(LAYOUT, ASSET, "resolver", "stage"),
            elapsed_minutes=80,
            mute=(LAYOUT,),
        ),
    ]


def states_on_disk() -> list[tuple[dict, Disk, Ledger, set[str], frozenset[str], frozenset[str]]]:
    """``(step, files, ledger, changed, muted, unloaded)`` after each step."""
    disk: Disk = {}
    ledger = Ledger()
    muted: frozenset[str] = frozenset()
    unloaded: frozenset[str] = frozenset()
    out = []
    for step in _steps():
        changed: set[str] = set()
        for edit in step.get("edits", ()):
            disk, ledger, touched = apply_edit(disk, ledger, edit)
            changed |= touched
        muted = muted | frozenset(step.get("mute", ()))
        unloaded = unloaded | frozenset(step.get("unload", ()))
        out.append((step, disk, ledger, changed, muted, unloaded))
    return out


def simulate_variants() -> list[VariantsState]:
    """One mode, selected, hidden, fixed and withdrawn, as pure data."""
    conversions = 0
    trace: list[VariantsState] = []
    for index, (step, disk, ledger, changed, muted, unloaded) in enumerate(
        states_on_disk()
    ):
        comp = compose(disk, ROOT, muted, unloaded)
        conversions += count_conversions(disk, list(comp.staged))
        found = opinions_on(disk, ROOT, WATCHED_PRIM, WATCHED_ATTR, muted, unloaded)
        mass = resolve(disk, ROOT, WATCHED_PRIM, MASS_ATTR, muted, unloaded)
        sums = digests(disk)
        picked = variant_selections(disk, ROOT, WATCHED_PRIM, muted, unloaded).get(
            (0, SET_NAME)
        )
        payload_prims = [p.path.rsplit("/", 1)[1] for p in disk[GEOM].prims[1:]]
        trace.append(
            VariantsState(
                step=index,
                phase=step["phase"],
                label=step["label"],
                description=step["description"],
                active_regions=list(step["active"]),
                layers_on_disk=_order(set(disk)),
                layers_on_stage=_order(set(comp.staged)),
                layers_muted=_order(set(muted)),
                files=[
                    LayerFile(
                        layer=lid,
                        file=disk[lid].file,
                        owner=disk[lid].owner,
                        digest=sums[lid][:12],
                        changed=lid in changed,
                        on_stage=lid in comp.staged,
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
                variant_sets=[
                    VariantSetState(
                        name=SET_NAME,
                        options=[STANDARD, COLLABORATIVE],
                        selection=picked[0] if picked else None,
                        selected_by=picked[1] if picked else None,
                    )
                ],
                payload_file=disk[GEOM].file,
                payload_loaded=GEOM in comp.staged,
                payload_prims=payload_prims,
                prims_on_stage=len(comp.prims),
                opinions_unselected=comp.opinions_unselected,
                opinions_unloaded=comp.opinions_unloaded,
            )
        )
    return trace
