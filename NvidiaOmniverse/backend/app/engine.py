"""Pure composition engine for the NVIDIA Omniverse / OpenUSD twin.

``simulate()`` returns the deterministic trace of one factory-cell stage
being assembled by three tools and a reviewer, and of one value on it — the
robot's speed limit — being set, overridden, and restored. Same purity rule
as every other twin in this repo: no FastAPI, no IO, no timers, no
``random``. The frontend owns the playback clock. ``hashlib`` is used for
content digests; it is deterministic and touches nothing outside the
process.

The idea this twin exists to teach: **nobody overwrites anybody's file.**

An OpenUSD stage is not a file. It is the result of composing many files,
called layers. Each layer holds opinions, a stronger layer's opinion wins
when the stage is resolved, and the weaker layer's file is not modified to
make that so. Take the stronger opinion away and the weaker one is simply
what the stage reads again.

The composed values here are not written into the trace by hand. The module
holds a small layer model and a real resolver over it, and every number in
every step comes out of that resolver.

What the resolver models, and what it leaves out
------------------------------------------------

OpenUSD orders opinions by a rule known as LIVERPS — Local, Inherits,
Variant sets, rElocates, References, Payloads, Specializes — strongest
first, applied recursively. That is the spelling in the OpenUSD glossary and
in the AOUSD Core Specification (1.0.1 and 1.1.0); older material, written
before relocates existed, says LIVRPS. This engine implements six of those
arcs, every one but relocates:

* **L, local**: the root layer and its sublayers, gathered depth-first in
  listed order, earlier entries stronger. The whole list is one layer
  stack and all of it is "local".
* **R, references**: a prim that references a prim in another layer pulls
  that layer's opinions in beneath every local one, with the target's
  paths translated into the referencing prim's namespace
  (``/Robot/Gripper`` is read as ``/Cell/Robot/Gripper``). The referenced
  layer's own layer stack is resolved by the same rule, recursively.
* **V, variant sets**: named alternatives authored on a prim. The selection
  is itself an opinion, taken from the strongest site that states one (the
  variant sites aside); the selected variant's opinions arrive beneath the
  local ones of the layer stack that authored the set and above its
  references. A variant set with no selection contributes nothing.
* **P, payloads**: a reference that the stage may leave unloaded, weaker
  than references. Unloading (``UsdStage::Unload``) is state on the open
  stage, like muting: its prims and opinions leave the stage and no file is
  written.
* **I, inherits**: a prim takes every opinion authored on another prim, its
  class, beneath its own local ones and above everything else. The arc is
  also *implied* in every layer stack that references the one that authored
  it: that stack is read at the class path too, mapped through the
  reference, and a class outside the referenced prim maps to itself. So a
  layer of the cell can put an opinion on ``/_class_Robot`` and it beats the
  asset's own value on every robot that came from the asset.
* **S, specializes**: the same reach as inherits and the opposite strength.
  Every opinion that arrives by a specializes arc, implied ones included, is
  weaker than every opinion that arrives any other way, at every level of
  referencing.

The happy-path trace uses only L and R. V and P are exercised by the
``variants-and-payloads`` scenario (``variants.py``), I and S by
``inherits-and-specializes`` (``classes.py``). Between arcs, the arc type
orders opinions first and depth in namespace second, as the Core
Specification's "Strength Ordering" section states; between two inherits at
one depth an authored arc is ahead of an implied one. Specializes arcs are
ordered by where they are met, strongest site first, which puts one that a
referenced asset authors ahead of one the referencing prim authors itself.
That last order is OpenUSD 26.11's behaviour, observed with
``UsdProperty::GetPropertyStack``; the Core Specification's examples do not
cover it.

It also models **layer muting**, which is not an arc: a muted layer stays
on disk and stays listed, and the stage composes as if it were absent. This
is OpenUSD's ``UsdStage::MuteLayer``: state on the open stage, recorded in
no layer and not saved (NVIDIA's Learn OpenUSD says so in those words, and
the AOUSD Core Specification does not define muting at all). Omniverse Kit
adds something OpenUSD does not have: a "global" muteness scope in which
Kit saves the mute state inside the root layer's ``customLayerData``. Under
that setting a mute *is* a write to the root layer's file. The trace models
OpenUSD's own behaviour, which Kit calls the "local" scope, and the ``mute``
step says so.

It omits relocates; references, payloads, inherits, specializes or
selections authored inside a variant; the composition error OpenUSD reports
for an inherit or specialize whose target has no spec, or for a cycle (a
cycle here simply stops); fallback selections registered by an
application; the session layer's selections; list-editing of reference lists (prepend, append, delete); time samples
and value clips; layer offsets; instancing; the session layer; and
metadata, whose resolution rules differ from attribute values (variant
selections excepted). Reference
lists are explicit lists, which is what :func:`serialize` writes: where two
layers of one stack each give a prim a reference list, the stronger layer's
list replaces the weaker one's, as OpenUSD's list-editing rules say an
explicit list does. Where a prim's own reference and an ancestor's would
both apply, the prim's own is stronger. That is OpenUSD's documented rule,
not a simplification: the glossary's "Direct Opinion" entry says ancestral
references are weaker than direct ones, and the Core Specification orders
an arc authored deeper in namespace above a shallower one of the same type.
A value is a default value: the strongest opinion wins and nothing is
merged. A muted reference target is skipped silently here; OpenUSD reports
a composition error.

The counters
------------

``source_layers_modified_by_others`` is counted, not declared. Every write
goes through :func:`apply_edit`, which digests every file before and after
and charges any change to a file the writer does not own.
:func:`overwrite_counterfactual` runs the same model the other way — the
reviewer edits the file that holds the value — and the same counter reads
1. ``file_conversions`` is counted from the format of every layer on the
stage; :func:`exchange_counterfactual` gives each tool its own format and
the same counter reads 3.

Values, names and timings are illustrative. The ``factory:`` attributes are
this twin's own; ``physics:mass`` and ``xformOp:translate`` are real
OpenUSD attribute names.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, replace

from .leveling import L
from .models import ComposeState, LayerFile, Opinion

Value = float | tuple[float, ...]

# --- the layer model ---------------------------------------------------------


@dataclass(frozen=True)
class PrimSpec:
    """One layer's say about one prim: attribute opinions and references."""

    path: str
    attrs: tuple[tuple[str, Value], ...] = ()
    # (layer id, prim path in that layer)
    references: tuple[tuple[str, str], ...] = ()
    # "def" where the prim is defined, "over" where a layer only overrides,
    # "class" for a prim that exists to be inherited or specialized.
    specifier: str = "over"
    variant_sets: tuple["VariantSet", ...] = ()
    # (set name, variant name): this layer's opinion on which variant.
    variant_selection: tuple[tuple[str, str], ...] = ()
    # (layer id, prim path in that layer), as references; may be unloaded.
    payloads: tuple[tuple[str, str], ...] = ()
    # Prim paths in this layer's own namespace: the classes this prim
    # inherits, and the base prims it specializes. Empty on every layer of
    # the happy path, so those layers resolve exactly as they did.
    inherits: tuple[str, ...] = ()
    specializes: tuple[str, ...] = ()


@dataclass(frozen=True)
class VariantSet:
    """Named alternatives on one prim. Each variant holds prim specs whose
    paths are the owning prim's path, or paths beneath it."""

    name: str
    variants: tuple[tuple[str, tuple[PrimSpec, ...]], ...]


@dataclass(frozen=True)
class Layer:
    """One file. Ids are the map's region ids, so the trace lights them."""

    id: str
    file: str
    owner: str
    fmt: str = "usda"
    # Layer ids, strongest first.
    sublayers: tuple[str, ...] = ()
    prims: tuple[PrimSpec, ...] = ()
    # True: the file's content is written as real, nested .usda (see
    # :func:`to_usda`) rather than the flat reading form.
    usda_text: bool = False


Disk = dict[str, Layer]

USD_FORMATS = frozenset({"usda", "usdc", "usdz"})

ROOT = "layer-root"
REVIEW = "layer-review"
SIM = "layer-sim"
LAYOUT = "layer-layout"
ASSET = "layer-asset"
# The robot's geometry, reached only through a payload. It is not a region of
# the map: the UI draws it on the composed robot.
GEOM = "layer-geom"
# The safety officer's file in the ``inherits-and-specializes`` scenario
# (``classes.py``). Not a region of the map either: the UI draws the class it
# holds apart from the file rows.
SAFETY = "layer-safety"

FILE_NAMES = {
    ROOT: "cell.usda",
    REVIEW: "review.usda",
    SIM: "sim.usda",
    LAYOUT: "layout.usda",
    ASSET: "robot.usd",
    GEOM: "robot_geom.usdc",
    SAFETY: "safety.usda",
}

CAD_TOOL = "tool-cad"
LAYOUT_TOOL = "tool-layout"
SIM_TOOL = "tool-sim"
REVIEW_TOOL = "tool-review"

#: Who owns which file. ``tests/test_anatomy.py`` checks the map draws each
#: tool beside the layer it owns.
OWNER = {
    ROOT: LAYOUT_TOOL,
    REVIEW: REVIEW_TOOL,
    SIM: SIM_TOOL,
    LAYOUT: LAYOUT_TOOL,
    ASSET: CAD_TOOL,
    GEOM: CAD_TOOL,
}

#: The root layer's finished sublayer list, strongest first. The map draws
#: the sublayer rows top to bottom in this order.
SUBLAYER_ORDER = (REVIEW, SIM, LAYOUT)

WATCHED_PRIM = "/Cell/Robot"
WATCHED_ATTR = "factory:maxSpeed"
MASS_ATTR = "physics:mass"

# The four speed limits in the story, metres per second. Illustrative.
CAD_SPEED = 2.0
SIM_SPEED = 1.5
REVIEW_SPEED = 0.5
CAD_SPEED_V2 = 2.5


def _robot(max_speed: float, mass_kg: float) -> Layer:
    return Layer(
        id=ASSET,
        file="robot.usd",
        owner=CAD_TOOL,
        fmt="usdc",
        prims=(
            PrimSpec(
                path="/Robot",
                specifier="def",
                attrs=(
                    (WATCHED_ATTR, max_speed),
                    (MASS_ATTR, mass_kg),
                    ("xformOp:translate", (0.0, 0.0, 0.0)),
                ),
            ),
            PrimSpec(
                path="/Robot/Gripper",
                specifier="def",
                attrs=(("factory:gripForce", 140.0),),
            ),
        ),
    )


ROBOT_V1 = _robot(CAD_SPEED, 250.0)
ROBOT_V2 = _robot(CAD_SPEED_V2, 262.0)


def _cell(sublayers: tuple[str, ...]) -> Layer:
    return Layer(
        id=ROOT,
        file="cell.usda",
        owner=LAYOUT_TOOL,
        sublayers=sublayers,
        prims=(PrimSpec(path="/Cell", specifier="def"),),
    )


LAYOUT_LAYER = Layer(
    id=LAYOUT,
    file="layout.usda",
    owner=LAYOUT_TOOL,
    prims=(
        PrimSpec(
            path="/Cell/Robot",
            specifier="def",
            references=((ASSET, "/Robot"),),
            attrs=(("xformOp:translate", (3.2, 0.0, 1.5)),),
        ),
        PrimSpec(
            path="/Cell/Conveyor",
            specifier="def",
            attrs=(("factory:length", 6.0), ("factory:beltSpeed", 0.4)),
        ),
    ),
)

SIM_LAYER = Layer(
    id=SIM,
    file="sim.usda",
    owner=SIM_TOOL,
    prims=(
        PrimSpec(path="/Cell/Robot", attrs=((WATCHED_ATTR, SIM_SPEED),)),
        PrimSpec(path="/Cell/Conveyor", attrs=(("factory:beltSpeed", 0.3),)),
        PrimSpec(
            path="/Cell/PhysicsScene",
            specifier="def",
            attrs=(("factory:stepsPerSecond", 120.0),),
        ),
    ),
)

REVIEW_LAYER = Layer(
    id=REVIEW,
    file="review.usda",
    owner=REVIEW_TOOL,
    prims=(PrimSpec(path="/Cell/Robot", attrs=((WATCHED_ATTR, REVIEW_SPEED),)),),
)


# --- files: text and digests -------------------------------------------------


def _fmt_value(value: Value) -> str:
    if isinstance(value, tuple):
        return "(" + ", ".join(repr(v) for v in value) + ")"
    return repr(value)


def serialize(layer: Layer, disk: Disk | None = None) -> str:
    """The layer as usda-style text: what a digest is taken over.

    Close to real ``.usda`` and meant to be read, not parsed: every prim is
    written flat with its full path where real usda nests them.
    """
    if layer.usda_text:
        return to_usda(layer)
    names = {lid: lay.file for lid, lay in (disk or {}).items()}
    lines = ["#usda 1.0", f"# file: {layer.file}  format: {layer.fmt}"]
    if layer.sublayers:
        lines.append("(")
        lines.append("    subLayers = [")
        lines.extend(f"        @./{names.get(s, s)}@," for s in layer.sublayers)
        lines.append("    ]")
        lines.append(")")
    for spec in layer.prims:
        head = f'{spec.specifier} "{spec.path}"'
        if spec.references:
            refs = ", ".join(
                f"@./{names.get(lid, lid)}@<{path}>" for lid, path in spec.references
            )
            head += f" (references = [{refs}])"
        # Written only where authored, so a file without these arcs has the
        # text, and the digest, it always had.
        if spec.inherits:
            head += f" (inherits = [{', '.join(f'<{c}>' for c in spec.inherits)}])"
        if spec.specializes:
            head += f" (specializes = [{', '.join(f'<{c}>' for c in spec.specializes)}])"
        lines.append(head)
        lines.append("{")
        lines.extend(f"    {name} = {_fmt_value(v)}" for name, v in spec.attrs)
        lines.append("}")
    return "\n".join(lines) + "\n"


def _usda_attr(name: str, value: Value) -> str:
    kind = f"double{len(value)}" if isinstance(value, tuple) else "double"
    return f"{kind} {name} = {_fmt_value(value)}"


def to_usda(layer: Layer) -> str:
    """The layer as real ``.usda``: nested prims, typed attributes, variant
    sets, and payload, inherit and specialize arcs. ``tests/test_usd_parity.py`` opens these files
    with OpenUSD where the package is installed."""
    lines = ["#usda 1.0"]
    if layer.sublayers:
        lines.append("(")
        lines.append("    subLayers = [")
        lines.extend(f"        @./{FILE_NAMES[s]}@," for s in layer.sublayers)
        lines.append("    ]")
        lines.append(")")

    def arcs(targets: tuple[tuple[str, str], ...]) -> str:
        items = [f"@./{FILE_NAMES[lid]}@<{path}>" for lid, path in targets]
        return items[0] if len(items) == 1 else "[" + ", ".join(items) + "]"

    def classes(paths: tuple[str, ...]) -> str:
        items = [f"<{path}>" for path in paths]
        return items[0] if len(items) == 1 else "[" + ", ".join(items) + "]"

    def body(specs: tuple[PrimSpec, ...], parent: str, depth: int) -> None:
        pad = "    " * depth
        names: list[str] = []
        for spec in specs:
            if spec.path.startswith(parent + "/"):
                name = spec.path[len(parent) + 1 :].split("/")[0]
                if name not in names:
                    names.append(name)
        for name in names:
            path = f"{parent}/{name}"
            spec = next((sp for sp in specs if sp.path == path), PrimSpec(path))
            meta: list[str] = []
            if spec.variant_selection:
                meta.append("variants = {")
                meta.extend(f'    string {k} = "{v}"' for k, v in spec.variant_selection)
                meta.append("}")
            if spec.variant_sets:
                quoted = ", ".join(f'"{vs.name}"' for vs in spec.variant_sets)
                meta.append(f"prepend variantSets = [{quoted}]")
            if spec.inherits:
                meta.append(f"inherits = {classes(spec.inherits)}")
            if spec.specializes:
                meta.append(f"specializes = {classes(spec.specializes)}")
            if spec.references:
                meta.append(f"references = {arcs(spec.references)}")
            if spec.payloads:
                meta.append(f"payload = {arcs(spec.payloads)}")
            head = f'{pad}{spec.specifier} "{name}"'
            if meta:
                lines.append(head + " (")
                lines.extend(f"{pad}    {m}" for m in meta)
                lines.append(f"{pad})")
            else:
                lines.append(head)
            lines.append(f"{pad}{{")
            lines.extend(f"{pad}    {_usda_attr(n, v)}" for n, v in spec.attrs)
            for vs in spec.variant_sets:
                lines.append(f'{pad}    variantSet "{vs.name}" = {{')
                for variant, inner in vs.variants:
                    lines.append(f'{pad}        "{variant}" {{')
                    for own in inner:
                        if own.path == path:
                            lines.extend(
                                f"{pad}            {_usda_attr(n, v)}" for n, v in own.attrs
                            )
                    body(inner, path, depth + 3)
                    lines.append(f"{pad}        }}")
                lines.append(f"{pad}    }}")
            body(specs, path, depth + 1)
            lines.append(f"{pad}}}")

    body(layer.prims, "", 0)
    return "\n".join(lines) + "\n"


def digest(layer: Layer) -> str:
    """SHA-256 of the file's content, as hex."""
    return hashlib.sha256(serialize(layer).encode("utf-8")).hexdigest()


def digests(disk: Disk) -> dict[str, str]:
    return {lid: digest(layer) for lid, layer in disk.items()}


# --- the ledger: who changed what --------------------------------------------


@dataclass(frozen=True)
class Edit:
    """A tool writes one file. ``exported_from`` names a native format the
    tool converted out of on the way in, or is ``None``."""

    actor: str
    layer: Layer
    exported_from: str | None = None


@dataclass(frozen=True)
class Ledger:
    edits_by_owner: int = 0
    modified_by_others: int = 0
    exports_to_usd: int = 0


def apply_edit(disk: Disk, ledger: Ledger, edit: Edit) -> tuple[Disk, Ledger, set[str]]:
    """Write one file and account for it from digests alone.

    Every file is digested before and after. A file whose digest changed, or
    that did not exist before, is charged to its owner if the writer is its
    owner and to ``modified_by_others`` if not. The owner of an existing
    file is whoever owned it *before* the write, so a write cannot excuse
    itself by changing the name on the file.
    """
    before = digests(disk)
    after_disk = dict(disk)
    after_disk[edit.layer.id] = edit.layer
    after = digests(after_disk)
    changed = {lid for lid in after if before.get(lid) != after[lid]}
    by_owner = ledger.edits_by_owner
    by_others = ledger.modified_by_others
    for lid in sorted(changed):
        owner = disk[lid].owner if lid in disk else after_disk[lid].owner
        if owner == edit.actor:
            by_owner += 1
        else:
            by_others += 1
    exports = ledger.exports_to_usd + (1 if edit.exported_from else 0)
    return after_disk, Ledger(by_owner, by_others, exports), changed


def count_conversions(disk: Disk, staged: list[str]) -> int:
    """Layers on the stage that a reading tool would have to convert: any
    whose format is not a USD file format."""
    return sum(1 for lid in staged if disk[lid].fmt not in USD_FORMATS)


# --- the resolver ------------------------------------------------------------


def layer_stack(disk: Disk, root: str, muted: frozenset[str]) -> list[str]:
    """The root layer, then its sublayers depth-first in listed order.
    Earlier is stronger. Muted and missing layers are skipped."""
    if root not in disk or root in muted:
        return []
    out = [root]
    for sub in disk[root].sublayers:
        out.extend(layer_stack(disk, sub, muted))
    return out


_VARIANT_PATH = re.compile(r"^(?P<base>[^{]+)\{(?P<set>\w+)=(?P<variant>\w+)\}(?P<rest>.*)$")


def _specs_in(layer: Layer, path: str) -> tuple[tuple[PrimSpec, ...], str]:
    """The prim specs a site path looks among, and the plain path to look for.
    A site inside a variant is written as USD writes it:
    ``/Robot{mode=collaborative}``."""
    found = _VARIANT_PATH.match(path)
    if not found:
        return layer.prims, path
    owner = _spec(layer, found["base"])
    for vs in owner.variant_sets if owner else ():
        if vs.name == found["set"]:
            for name, inner in vs.variants:
                if name == found["variant"]:
                    return inner, found["base"] + found["rest"]
    return (), path


def _spec(layer: Layer, path: str) -> PrimSpec | None:
    specs, plain = _specs_in(layer, path) if "{" in path else (layer.prims, path)
    for spec in specs:
        if spec.path == plain:
            return spec
    return None


def _with_ancestors(path: str) -> list[tuple[str, str]]:
    """``(ancestor, suffix)`` pairs, the path itself first, so that
    ``ancestor + suffix == path``."""
    parts = path.strip("/").split("/")
    out = []
    for n in range(len(parts), 0, -1):
        ancestor = "/" + "/".join(parts[:n])
        suffix = "".join("/" + p for p in parts[n:])
        out.append((ancestor, suffix))
    return out


Site = tuple[str, str, str]  # (layer id, path inside that layer, arc)

#: (levels above the prim, set name) -> the selected variant.
Selections = dict[tuple[int, str], str]


def _map_up(path: str, source: str, target: str) -> str:
    """A class path carried from a referenced layer stack to the stack that
    referenced it. A path at or under the referenced prim moves with it; any
    other path maps to itself. That identity is what makes a class at the
    root of an asset "global": ``/_class_Robot`` in robot.usd is
    ``/_class_Robot`` in the cell (Core Specification, Inherits, Namespace
    Mapping: "and all other paths to themselves")."""
    if path == source or path.startswith(source + "/"):
        return target + path[len(source) :]
    return path


#: One specializes arc: (levels above the prim, the base's path in the stack
#: that reports it, the sites it contributes strongest first, the inherit
#: arcs met inside the base).
_Group = tuple[int, str, list[Site], list[tuple[int, str]]]


def _node(
    disk: Disk,
    root: str,
    path: str,
    muted: frozenset[str],
    arc: str,
    selections: Selections,
    unloaded: frozenset[int],
    trail: frozenset[tuple[str, str]],
    implied: tuple[tuple[int, str], ...] = (),
) -> tuple[list[Site], list[tuple[int, str]], list[_Group]]:
    """One layer stack's sites for one path, and what the stack that
    reached it has to know.

    Returns ``(main, classes, groups)``. ``main`` is strongest first: local,
    inherits, variants, references, payloads, each resolved by this same
    function (LIVERP, without the S). ``classes`` lists every inherit arc met
    here, so that a referencing stack can look for its own opinions at the
    same class path: the implied inherit. ``groups`` holds the specializes
    arcs, kept apart because they are weaker than everything in ``main`` at
    every level above. ``implied`` names inherit arcs met further down that
    apply here as well (a specialized base that inherits, seen again from the
    stack that referenced it).

    Between two arcs of one type the order is the Core Specification's: the
    one authored deeper in namespace first, then an authored arc ahead of an
    implied one, then listed order.
    """
    stack = layer_stack(disk, root, muted)
    if not stack or (root, path) in trail:
        return [], [], []
    trail = trail | {(root, path)}
    ancestors = list(enumerate(_with_ancestors(path)))

    def listed(kind: str, ancestor: str) -> tuple:
        # Lists are explicit: the strongest layer that gives one decides.
        for lid in stack:
            spec = _spec(disk[lid], ancestor)
            targets = getattr(spec, kind) if spec else ()
            if targets:
                return targets
        return ()

    # (levels up, 0 authored / 1 implied, class path)
    inherit_arcs: list[tuple[int, int, str]] = [(u, 1, c) for u, c in implied]
    # (levels up, base path, sites gathered below). Three lists, weakest
    # last: OpenUSD orders the specializes arcs by where they were met, in
    # strength order, so the ones met inside an inherited class or across a
    # reference come before the ones this prim authors itself.
    special_classes: list[_Group] = []
    special_remote: list[_Group] = []
    special_own: list[_Group] = []
    for up, (ancestor, suffix) in ancestors:
        inherit_arcs += [(up, 0, c + suffix) for c in listed("inherits", ancestor)]
        special_own += [(up, c + suffix, [], []) for c in listed("specializes", ancestor)]

    variant_sites: list[Site] = []
    for up, (ancestor, suffix) in ancestors:
        specs = [(lid, _spec(disk[lid], ancestor)) for lid in stack]
        names: list[str] = []
        for _, spec in specs:
            for vs in spec.variant_sets if spec else ():
                if vs.name not in names:
                    names.append(vs.name)
        for name in names:
            chosen = selections.get((up, name))
            for lid, spec in specs:
                for vs in spec.variant_sets if spec else ():
                    if vs.name == name and chosen in dict(vs.variants):
                        variant_sites.append(
                            (lid, f"{ancestor}{{{name}={chosen}}}{suffix}", "variant")
                        )

    # References and payloads are walked before the inherits are placed,
    # because the class arcs inside them are implied here, in the stronger
    # inherit tier of this stack.
    remote: list[Site] = []
    for kind in ("references", "payloads"):
        for up, (ancestor, suffix) in ancestors:
            if kind == "payloads" and up in unloaded:
                continue
            for target_layer, target_path in listed(kind, ancestor):
                main, classes, groups = _node(
                    disk, target_layer, target_path + suffix, muted,
                    kind[:-1], selections, unloaded, trail,
                )
                remote += main
                inherit_arcs += [
                    (u, 1, _map_up(c, target_path, ancestor)) for u, c in classes
                ]
                special_remote += [
                    (
                        u,
                        _map_up(c, target_path, ancestor),
                        below,
                        [(v, _map_up(k, target_path, ancestor)) for v, k in inner],
                    )
                    for u, c, below, inner in groups
                ]

    inherit_sites: list[Site] = []
    met: list[tuple[int, str]] = []
    for up, _, cpath in sorted(inherit_arcs, key=lambda a: a[:2]):
        if (up, cpath) in met:
            continue
        main, classes, groups = _node(
            disk, root, cpath, muted, "inherit", selections, unloaded, trail
        )
        inherit_sites += main
        met.append((up, cpath))
        met += [(up, c) for _, c in classes if (up, c) not in met]
        special_classes += groups

    out_groups: list[_Group] = []
    for up, cpath, below, inner in special_classes + special_remote + special_own:
        main, classes, groups = _node(
            disk, root, cpath, muted, "specialize", selections, unloaded, trail,
            implied=tuple(inner),
        )
        sites = [(lid, p, "specialize") for lid, p, _ in main] + below
        # The base's own inherits stay in the weak tier with it, and its own
        # specializes follow as arcs of their own.
        out_groups.append((up, cpath, sites, classes))
        out_groups += groups

    main_sites = [(lid, path, arc) for lid in stack]
    main_sites += inherit_sites + variant_sites + remote
    return main_sites, met, out_groups


def _arc_sites(
    disk: Disk,
    root: str,
    path: str,
    muted: frozenset[str],
    arc: str,
    selections: Selections,
    unloaded: frozenset[int],
) -> list[Site]:
    """Strongest first for one layer stack, recursively across its arcs:
    local, inherits, variants, references, payloads, and last of all, from
    every level, specializes. Within one arc type the prim's own arc is ahead
    of an ancestor's. A site reached twice counts once, at its stronger
    place."""
    main, _, groups = _node(
        disk, root, path, muted, arc, selections, unloaded, frozenset()
    )
    out: list[Site] = []
    seen: set[tuple[str, str]] = set()
    for site in main + [s for _, _, sites, _ in groups for s in sites]:
        if site[:2] not in seen:
            seen.add(site[:2])
            out.append(site)
    return out


def _unloaded_levels(path: str, unloaded: frozenset[str]) -> frozenset[int]:
    return frozenset(
        up for up, (ancestor, _) in enumerate(_with_ancestors(path)) if ancestor in unloaded
    )


def variant_selections(
    disk: Disk, root: str, path: str, muted: frozenset[str],
    unloaded: frozenset[str] = frozenset(),
) -> dict[tuple[int, str], tuple[str, str]]:
    """``(levels up, set) -> (variant, layer id that said so)``. The strongest
    site with an opinion wins. The variant sites themselves are left out: a
    selection authored inside a variant is not modelled. The choice made here
    is used in every layer stack below, so the asset's default loses to the
    cell's selection."""
    levels = _unloaded_levels(path, unloaded)
    sites = _arc_sites(disk, root, path, muted, "local", {}, levels)
    out: dict[tuple[int, str], tuple[str, str]] = {}
    for up, (_, suffix) in enumerate(_with_ancestors(path)):
        parts = suffix.count("/")
        for lid, p, _ in sites:
            own = p.rsplit("/", parts)[0] if parts else p
            spec = _spec(disk[lid], own)
            for name, variant in spec.variant_selection if spec else ():
                out.setdefault((up, name), (variant, lid))
    return out


def prim_sites(
    disk: Disk,
    root: str,
    path: str,
    muted: frozenset[str],
    arc: str = "local",
    unloaded: frozenset[str] = frozenset(),
) -> list[Site]:
    """Every place an opinion about ``path`` could live, strongest first.

    Local first: each layer of the stack rooted at ``root``. Then the
    selected variants of the sets authored in that stack, then its
    references, then its payloads unless unloaded — for the prim and then
    each ancestor (direct before ancestral, as OpenUSD orders them), from
    the strongest stack layer that lists one, resolved by these same rules
    in the target layer, with the path translated. Lists are explicit, so a
    stronger layer's list replaces a weaker layer's.
    """
    chosen = {
        key: variant
        for key, (variant, _) in variant_selections(disk, root, path, muted, unloaded).items()
    }
    return _arc_sites(
        disk, root, path, muted, arc, chosen, _unloaded_levels(path, unloaded)
    )


def stage_prims(
    disk: Disk, root: str, muted: frozenset[str], unloaded: frozenset[str] = frozenset()
) -> list[str]:
    """Every prim path on the composed stage, parents before children."""
    found: list[str] = []

    def visit(path: str) -> None:
        if path in found:
            return
        sites = prim_sites(disk, root, path, muted, unloaded=unloaded)
        if not any(_spec(disk[lid], p) for lid, p, _ in sites):
            return
        found.append(path)
        children: set[str] = set()
        for lid, p, _ in sites:
            specs, plain = _specs_in(disk[lid], p)
            for spec in specs:
                parent, _, name = spec.path.rpartition("/")
                if parent == plain:
                    children.add(name)
        for name in sorted(children):
            visit(f"{path}/{name}")

    for lid in layer_stack(disk, root, muted):
        for spec in disk[lid].prims:
            if spec.path.count("/") == 1:
                visit(spec.path)
    return found


def opinions_on(
    disk: Disk, root: str, path: str, attr: str, muted: frozenset[str],
    unloaded: frozenset[str] = frozenset(),
) -> list[tuple[str, str, str, Value]]:
    """``(layer id, path in layer, arc, value)`` for every opinion on one
    attribute, strongest first. The first is the composed value."""
    out = []
    for lid, p, arc in prim_sites(disk, root, path, muted, unloaded=unloaded):
        spec = _spec(disk[lid], p)
        if spec is None:
            continue
        for name, value in spec.attrs:
            if name == attr:
                out.append((lid, p, arc, value))
    return out


def resolve(
    disk: Disk, root: str, path: str, attr: str, muted: frozenset[str] = frozenset(),
    unloaded: frozenset[str] = frozenset(),
) -> Value | None:
    """The composed value: the strongest opinion, or ``None`` if nobody
    has one."""
    found = opinions_on(disk, root, path, attr, muted, unloaded)
    return found[0][3] if found else None


@dataclass(frozen=True)
class Composition:
    """The whole stage, resolved, with the accounting the trace reports."""

    prims: tuple[str, ...]
    # Layers that contributed a site: the stack plus reference targets.
    staged: tuple[str, ...]
    values_resolved: int
    opinions_shadowed: int
    opinions_authored: int
    opinions_ignored: int
    sites_consulted: int
    # Authored in a variant that is not the selected one.
    opinions_unselected: int = 0
    # Authored beneath a payload the stage has not loaded.
    opinions_unloaded: int = 0


def _authored(disk: Disk) -> set[tuple[str, str, str]]:
    """``(layer id, spec path, attribute)`` for every opinion in every file,
    the ones inside variants included."""
    out = set()
    for lid, layer in disk.items():
        for spec in layer.prims:
            out.update((lid, spec.path, name) for name, _ in spec.attrs)
            for vs in spec.variant_sets:
                for variant, inner in vs.variants:
                    for own in inner:
                        rest = own.path[len(spec.path) :]
                        where = f"{spec.path}{{{vs.name}={variant}}}{rest}"
                        out.update((lid, where, name) for name, _ in own.attrs)
    return out


def compose(
    disk: Disk, root: str, muted: frozenset[str], unloaded: frozenset[str] = frozenset()
) -> Composition:
    """Resolve every attribute of every prim on the stage and count the
    work. With no root layer on disk there is no stage and nothing counts
    but what was authored."""
    authored = _authored(disk)
    reached: set[tuple[str, str, str]] = set()
    unchosen: set[tuple[str, str, str]] = set()
    staged: list[str] = list(layer_stack(disk, root, muted))
    resolved = 0
    consulted = 0
    prims = stage_prims(disk, root, muted, unloaded) if root in disk else []
    for path in prims:
        sites = prim_sites(disk, root, path, muted, unloaded=unloaded)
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
            resolved += 1
            consulted += len(sites)
            for lid, p, _, _ in opinions_on(disk, root, path, name, muted, unloaded):
                reached.add((lid, p, name))
        # Variants beside the selected one, wherever the set itself is on
        # the stage.
        chosen = variant_selections(disk, root, path, muted, unloaded)
        for lid, p, _ in sites:
            spec = _spec(disk[lid], p)
            for vs in spec.variant_sets if spec else ():
                picked = chosen.get((0, vs.name), (None, None))[0]
                for variant, inner in vs.variants:
                    if variant == picked:
                        continue
                    for own in inner:
                        rest = own.path[len(spec.path) :]
                        where = f"{spec.path}{{{vs.name}={variant}}}{rest}"
                        unchosen.update((lid, where, name) for name, _ in own.attrs)
    # What loading everything would have reached and this stage does not.
    held_back: set[tuple[str, str, str]] = set()
    if unloaded and root in disk:
        for path in stage_prims(disk, root, muted):
            for lid, p, _ in prim_sites(disk, root, path, muted):
                spec = _spec(disk[lid], p)
                held_back.update((lid, p, name) for name, _ in (spec.attrs if spec else ()))
        held_back -= reached
    unchosen -= reached | held_back
    return Composition(
        prims=tuple(prims),
        staged=tuple(staged),
        values_resolved=resolved,
        opinions_shadowed=len(reached) - resolved,
        opinions_authored=len(authored),
        opinions_ignored=len(authored - reached - unchosen - held_back),
        sites_consulted=consulted,
        opinions_unselected=len(unchosen),
        opinions_unloaded=len(held_back),
    )


# --- counterfactuals: the same model, run the other way ----------------------


def disk_before_override() -> Disk:
    """The files as they stand once the simulation layer is on the stage."""
    return {
        ASSET: ROBOT_V1,
        ROOT: _cell((SIM, LAYOUT)),
        LAYOUT: LAYOUT_LAYER,
        SIM: SIM_LAYER,
    }


def overwrite_counterfactual() -> dict[str, object]:
    """The reviewer changes the speed limit the way a shared file invites:
    by editing the file that holds the value.

    Same disk, same ledger, same resolver. The composed value comes out the
    same — 0.5 — and the counter this twin exists for reads 1. The earlier
    value is then in no file, so "undo" depends on somebody remembering it.
    """
    disk = disk_before_override()
    strongest = opinions_on(disk, ROOT, WATCHED_PRIM, WATCHED_ATTR, frozenset())[0]
    holder = disk[strongest[0]]
    edited = replace(
        holder,
        prims=tuple(
            replace(
                spec,
                attrs=tuple(
                    (name, REVIEW_SPEED if name == WATCHED_ATTR else value)
                    for name, value in spec.attrs
                ),
            )
            if spec.path == strongest[1]
            else spec
            for spec in holder.prims
        ),
    )
    after, ledger, changed = apply_edit(disk, Ledger(), Edit(REVIEW_TOOL, edited))
    survivors = [
        value
        for layer in after.values()
        for spec in layer.prims
        for name, value in spec.attrs
        if name == WATCHED_ATTR
    ]
    return {
        "composed": resolve(after, ROOT, WATCHED_PRIM, WATCHED_ATTR),
        "modified_by_others": ledger.modified_by_others,
        "changed": sorted(changed),
        "previous_value_survives": strongest[3] in survivors,
    }


def exchange_counterfactual() -> dict[str, object]:
    """The same four files, each kept in its own tool's format, as a
    pipeline of exports and imports would have them. The same counter that
    reads 0 in the trace reads 3 here: every hand-off is a conversion."""
    native = {ASSET: "step", LAYOUT: "layoutdb", SIM: "simproj", ROOT: "usda"}
    disk = {
        lid: replace(layer, fmt=native[lid])
        for lid, layer in disk_before_override().items()
    }
    staged = list(compose(disk, ROOT, frozenset()).staged)
    return {"file_conversions": count_conversions(disk, staged)}


# --- the trace ---------------------------------------------------------------


@dataclass(frozen=True)
class _Step:
    phase: str
    label: str
    description: str
    active: tuple[str, ...]
    elapsed_minutes: int
    edits: tuple[Edit, ...] = ()
    mute: tuple[str, ...] = ()


def _order(ids: set[str] | tuple[str, ...] | list[str]) -> list[str]:
    """Region ids strongest first: root, the sublayers, then the asset."""
    rank = (ROOT, *SUBLAYER_ORDER, ASSET, GEOM)
    return [lid for lid in rank if lid in ids]


def simulate() -> list[ComposeState]:
    """One value on one stage: set, overridden, restored, and never once
    by rewriting someone else's file."""
    disk: Disk = {}
    ledger = Ledger()
    muted: frozenset[str] = frozenset()
    conversions = 0
    trace: list[ComposeState] = []

    for index, step in enumerate(_steps()):
        changed: set[str] = set()
        for edit in step.edits:
            disk, ledger, touched = apply_edit(disk, ledger, edit)
            changed |= touched
        muted = muted | frozenset(step.mute)

        comp = compose(disk, ROOT, muted)
        conversions += count_conversions(disk, list(comp.staged))
        found = opinions_on(disk, ROOT, WATCHED_PRIM, WATCHED_ATTR, muted)
        mass = resolve(disk, ROOT, WATCHED_PRIM, MASS_ATTR, muted)
        sums = digests(disk)

        trace.append(
            ComposeState(
                step=index,
                phase=step.phase,
                label=step.label,
                description=step.description,
                active_regions=list(step.active),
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
                elapsed_minutes=step.elapsed_minutes,
                cycle_cost=max(1, comp.sites_consulted),
            )
        )
    return trace


def _steps() -> list[_Step]:
    return [
        _Step(
            phase="empty",
            label="Three tools, a reviewer, and no files yet",
            description=L(
                novice=(
                    "A factory wants a digital twin of one work cell: a "
                    "robot arm beside a conveyor belt, modelled on a computer "
                    "so changes can be tried before anyone moves real "
                    "machinery. Four parties will work on it. A mechanical "
                    "engineer has the robot in a CAD program, which is "
                    "software for designing parts. A second engineer will "
                    "arrange the cell. A third will set up a physics "
                    "simulation. A safety reviewer will check the result. "
                    "Nothing has been saved yet. The question for the whole "
                    "story is what happens when two of them disagree about "
                    "the same number, and the usual answer, where one of them "
                    "edits the other's file, is the one that never happens "
                    "here."
                ),
                plain=(
                    "One factory cell, a robot beside a conveyor, is to be "
                    "built as a digital twin by four parties: a CAD tool that "
                    "holds the robot, a layout tool that arranges the cell, a "
                    "simulation tool that sets up the physics, and a reviewer "
                    "who signs it off. Nothing is on disk yet. The question "
                    "the trace answers is what happens when two of them "
                    "disagree about one value. In a pipeline built on a "
                    "shared file, one of them edits the other's work. Here "
                    "nobody does, and two counters in the panel prove it."
                ),
                standard=(
                    "One factory cell, a robot beside a conveyor, is to be "
                    "assembled as a digital twin by a CAD tool, a layout "
                    "tool, a simulation tool and a reviewer. Nothing is on "
                    "disk. The question the trace answers is what happens "
                    "when two of them disagree about one value. Where the "
                    "scene is a single shared file, one edits the other's "
                    "work and the earlier value is gone. On an OpenUSD stage "
                    "each writes its own layer, and the disagreement is "
                    "settled when the stage is read, not when a file is "
                    "saved."
                ),
                technical=(
                    "A factory cell to be assembled by four authors: CAD, "
                    "layout, simulation, review. No layers on disk and no "
                    "stage. The trace follows one attribute, the robot's "
                    "speed limit, through authoring, override and mute, with "
                    "a per-file digest ledger recording who wrote what."
                ),
                expert=(
                    "Four authors, no layers, no stage. One attribute "
                    "followed through author, override, mute; digest ledger "
                    "per file."
                ),
            ),
            active=(CAD_TOOL, LAYOUT_TOOL, SIM_TOOL, REVIEW_TOOL),
            elapsed_minutes=0,
        ),
        _Step(
            phase="asset",
            label="The CAD tool exports the robot as a USD layer",
            description=L(
                novice=(
                    "The mechanical engineer saves the robot out of the CAD "
                    "program as a USD file, robot.usd. USD stands for "
                    "Universal Scene Description, an open file format for 3D "
                    "scenes that Pixar published and many tools now read. "
                    "This is the one place in the story where data is "
                    "translated from one format to another, and the panel "
                    "counts it as an export. The file says three things "
                    "about the robot: it may move at up to 2.0 metres per "
                    "second, it weighs 250 kilograms, and it sits at the "
                    "origin. The panel also shows the file's digest, a "
                    "short fingerprint worked out from its exact contents. "
                    "If one character of the file changes, the fingerprint "
                    "changes. Watch that fingerprint for the rest of the "
                    "story."
                ),
                plain=(
                    "The CAD tool exports the robot as robot.usd, a file in "
                    "USD, the open scene format. This is the only format "
                    "translation in the story, and it is counted as an "
                    "export. The file states the robot's speed limit as 2.0 "
                    "metres per second, its mass as 250 kg, and its position "
                    "as the origin, plus a grip force on the gripper beneath "
                    "it. The ledger records a digest of the file, a "
                    "fingerprint of its exact contents. There is no stage "
                    "yet, so nothing reads these values: four statements "
                    "have been written and none is in use."
                ),
                standard=(
                    "The CAD tool exports the robot as robot.usd. This is "
                    "the one conversion in the story, out of a native CAD "
                    "format into USD, and the ledger counts it as an export "
                    "rather than hiding it. The layer holds four opinions: a "
                    "speed limit of 2.0 m/s, a mass of 250 kg and a position "
                    "at the origin on the robot, and a grip force on its "
                    "gripper. An opinion is one layer's statement of one "
                    "value. The ledger takes a SHA-256 digest of the file. "
                    "No stage exists, so all four opinions are authored and "
                    "none is resolved."
                ),
                technical=(
                    "CAD exports robot.usd: /Robot with factory:maxSpeed "
                    "2.0, physics:mass 250, xformOp:translate at the origin, "
                    "and /Robot/Gripper with a grip force. One export from a "
                    "native format, counted. Four opinions authored, none "
                    "resolved, since no root layer exists. The ledger "
                    "records the file's SHA-256."
                ),
                expert=(
                    "robot.usd exported: /Robot and /Robot/Gripper, four "
                    "attribute opinions. One native-to-USD export. No stage; "
                    "nothing resolved. Digest recorded."
                ),
            ),
            active=(CAD_TOOL, ASSET, "storage"),
            elapsed_minutes=30,
            edits=(Edit(CAD_TOOL, ROBOT_V1, exported_from="step"),),
        ),
        _Step(
            phase="root",
            label="The layout tool authors the root layer, and a stage exists",
            description=L(
                novice=(
                    "The layout engineer creates a second file, cell.usda. "
                    "It is nearly empty: it names the cell and will hold a "
                    "list of other files to stack on top of one another. "
                    "This file is called the root layer, and opening it "
                    "gives you a stage. A stage is the finished scene as a "
                    "program sees it, worked out fresh from the files each "
                    "time. It is not saved anywhere as a file of its own. "
                    "Right now the stage contains only the empty cell. The "
                    "robot file is sitting on disk, but nothing in the root "
                    "layer points to it, so the stage does not include it. "
                    "A file has a say only once the stage is told about it."
                ),
                plain=(
                    "The layout tool writes cell.usda, the root layer. It "
                    "defines an empty cell and will carry the ordered list "
                    "of sublayers, the files stacked beneath it. Opening the "
                    "root layer produces a stage: the scene as composed from "
                    "its layers, computed on demand and stored in no file. "
                    "The stage holds one empty prim, the cell. A prim is a "
                    "named object in the scene. The robot file is on disk "
                    "but nothing refers to it, so its four statements are "
                    "still ignored."
                ),
                standard=(
                    "The layout tool authors cell.usda, the root layer: one "
                    "prim, the cell, and a sublayer list that is still "
                    "empty. Opening it gives a stage, which is the scene "
                    "composed from its layers on demand and stored in no "
                    "file. The stage holds the one prim and no attributes. "
                    "robot.usd is on disk and unreferenced, so its four "
                    "opinions are counted as ignored: a layer has a say "
                    "only when the stage's composition reaches it."
                ),
                technical=(
                    "cell.usda authored: defines /Cell, sublayer list "
                    "empty. A stage now opens on it with one prim and no "
                    "attributes. robot.usd is not in the layer stack and no "
                    "arc targets it, so its four opinions remain ignored."
                ),
                expert=(
                    "Root layer cell.usda defines /Cell; no sublayers. "
                    "Stage: one prim. robot.usd unreached; four opinions "
                    "ignored."
                ),
            ),
            active=(LAYOUT_TOOL, ROOT, "resolver", "stage", "storage"),
            elapsed_minutes=45,
            edits=(Edit(LAYOUT_TOOL, _cell(())),),
        ),
        _Step(
            phase="reference",
            label="The layout sublayer references the robot and places it",
            description=L(
                novice=(
                    "The layout engineer writes layout.usda and adds it to "
                    "the root layer's list. Inside, a robot is placed in the "
                    "cell with a reference: a pointer that says 'the robot "
                    "here is the one described in robot.usd'. Nothing is "
                    "copied. The layout file then gives the robot a position "
                    "in the cell, 3.2 metres along and 1.5 metres across. "
                    "The CAD file says the robot is at the origin, so the "
                    "two files now disagree. The layout file wins, because "
                    "a statement made directly in the cell's own stack of "
                    "files is stronger than one that arrives through a "
                    "reference. Look at the fingerprint of robot.usd: it "
                    "has not changed. The speed limit, which the layout "
                    "file says nothing about, still reads 2.0 from the CAD "
                    "file."
                ),
                plain=(
                    "The layout tool writes layout.usda and lists it as a "
                    "sublayer of the root. It places the robot with a "
                    "reference, a pointer to the robot inside robot.usd, so "
                    "nothing is copied. It also sets the robot's position. "
                    "The CAD file has its own opinion of the position, the "
                    "origin, and loses: opinions in the stage's own layer "
                    "stack are stronger than opinions reached through a "
                    "reference. The speed limit reads 2.0, straight from the "
                    "CAD file, because nothing stronger speaks to it. The "
                    "digest of robot.usd is unchanged."
                ),
                standard=(
                    "The layout tool writes layout.usda and lists it as a "
                    "sublayer. It defines the cell's robot with a reference "
                    "to the robot in robot.usd, so the asset is composed in, "
                    "not copied, and its paths are translated into the "
                    "cell's namespace. It also authors the robot's position, "
                    "which the CAD layer puts at the origin. The layout "
                    "value wins: local opinions, those in the root layer "
                    "stack, are stronger than opinions that arrive across a "
                    "reference. The speed limit composes to 2.0 from the "
                    "CAD layer, the only opinion on it. robot.usd's digest "
                    "is unchanged, and one opinion is now shadowed."
                ),
                technical=(
                    "layout.usda joins the root layer stack. /Cell/Robot "
                    "references robot.usd at /Robot; namespace is "
                    "translated, so /Robot/Gripper resolves as "
                    "/Cell/Robot/Gripper. Layout authors xformOp:translate, "
                    "which shadows the asset's: local over reference. "
                    "factory:maxSpeed resolves to 2.0 from the asset. Seven "
                    "opinions authored, six resolved, one shadowed. Asset "
                    "digest unchanged."
                ),
                expert=(
                    "layout.usda sublayered; /Cell/Robot references "
                    "robot.usd </Robot>. Local translate shadows the "
                    "asset's (L over R). maxSpeed 2.0 from the asset. 7 "
                    "authored, 6 resolved, 1 shadowed."
                ),
            ),
            active=(LAYOUT_TOOL, ROOT, LAYOUT, ASSET, "resolver", "stage", "storage"),
            elapsed_minutes=70,
            edits=(
                Edit(LAYOUT_TOOL, LAYOUT_LAYER),
                Edit(LAYOUT_TOOL, _cell((LAYOUT,))),
            ),
        ),
        _Step(
            phase="simulate",
            label="The simulation tool's sublayer sets a stronger opinion",
            description=L(
                novice=(
                    "The simulation engineer writes a third working file, "
                    "sim.usda, and the layout engineer adds it to the root "
                    "layer's list, above the layout file. Position in that "
                    "list is strength: higher wins. The simulation file "
                    "says the robot should be limited to 1.5 metres per "
                    "second, slower than the 2.0 in the CAD file, and it "
                    "slows the conveyor from 0.4 to 0.3. Read the speed "
                    "limit now: 1.5. Then read the fingerprints of the CAD "
                    "file and the layout file: neither has changed. The "
                    "simulation engineer did not open them, and did not "
                    "need to. The 2.0 and the 0.4 are still written exactly "
                    "where their authors put them. They are simply not the "
                    "strongest statements any more."
                ),
                plain=(
                    "The simulation tool writes sim.usda, and the root "
                    "layer's owner lists it above the layout layer. Order in "
                    "the sublayer list is strength, earlier being stronger. "
                    "The new layer limits the robot to 1.5 m/s and slows the "
                    "conveyor to 0.3. Both values win: the first over the "
                    "CAD file's 2.0, the second over the layout file's 0.4. "
                    "Neither losing file is modified. Their digests are the "
                    "same as before, and the counter of files changed by "
                    "someone other than their owner is still zero."
                ),
                standard=(
                    "The simulation tool writes sim.usda and the root "
                    "layer's owner lists it ahead of the layout layer. "
                    "Earlier in the sublayer list is stronger. The layer "
                    "authors a speed limit of 1.5 m/s on the robot, a belt "
                    "speed of 0.3 on the conveyor, and a physics scene. The "
                    "composed speed limit is now 1.5: a local opinion over "
                    "the asset's 2.0. The belt speed is 0.3: a stronger "
                    "sublayer over a weaker one. Three opinions are "
                    "shadowed and every one of them is still on disk, in a "
                    "file whose digest has not moved. The only file two "
                    "parties care about is the root layer's sublayer list, "
                    "and its owner made that edit."
                ),
                technical=(
                    "sim.usda is listed ahead of layout.usda. It authors "
                    "factory:maxSpeed 1.5 on /Cell/Robot, a belt speed on "
                    "the conveyor and a physics scene prim. maxSpeed "
                    "resolves to 1.5 (local over reference); belt speed to "
                    "0.3 (sublayer order). Ten opinions authored, seven "
                    "resolved, three shadowed. Asset and layout digests "
                    "unchanged; the sublayer-list edit to cell.usda is by "
                    "its owner."
                ),
                expert=(
                    "sim.usda sublayered above layout. maxSpeed 1.5 over the "
                    "asset's 2.0 (L over R); belt 0.3 over 0.4 (sublayer "
                    "order). 10 authored, 7 resolved, 3 shadowed. No "
                    "foreign-owner writes."
                ),
            ),
            active=(
                SIM_TOOL, LAYOUT_TOOL, ROOT, SIM, LAYOUT, ASSET,
                "resolver", "stage", "runtime", "storage",
            ),
            elapsed_minutes=110,
            edits=(
                Edit(SIM_TOOL, SIM_LAYER),
                Edit(LAYOUT_TOOL, _cell((SIM, LAYOUT))),
            ),
        ),
        _Step(
            phase="override",
            label="The reviewer writes an override file, not yet on the stage",
            description=L(
                novice=(
                    "The safety reviewer wants the robot limited to 0.5 "
                    "metres per second while people are inside the cell for "
                    "commissioning. The obvious way to do that would be to "
                    "open the simulation engineer's file and change 1.5 to "
                    "0.5. The reviewer does not. They write a new, tiny "
                    "file of their own, review.usda, holding exactly one "
                    "statement: the robot's speed limit is 0.5. Now look at "
                    "the composed speed limit: it still reads 1.5. The "
                    "review file exists on disk, but the root layer's list "
                    "does not mention it yet, so the stage has not been "
                    "told. A file sitting in a folder changes nothing by "
                    "itself."
                ),
                plain=(
                    "The reviewer wants the robot held to 0.5 m/s during "
                    "commissioning. They do not edit the simulation file, "
                    "where the current 1.5 lives. They write review.usda, a "
                    "new file holding one opinion: speed limit 0.5. The "
                    "composed value has not moved. It is still 1.5, because "
                    "the root layer does not list review.usda yet, and a "
                    "layer outside the stage's composition has no say. Its "
                    "one opinion is counted as ignored."
                ),
                standard=(
                    "The reviewer wants the robot held to 0.5 m/s during "
                    "commissioning. They do not open sim.usda, where the "
                    "winning 1.5 lives. They author review.usda, a layer "
                    "with a single opinion: speed limit 0.5, written as an "
                    "'over', a spec that defines nothing and only overrides. "
                    "The composed value is still 1.5. The file is on disk "
                    "and in no layer stack, so its opinion is authored and "
                    "ignored: eleven authored, seven resolved, three "
                    "shadowed, one ignored."
                ),
                technical=(
                    "review.usda authored: one 'over' on /Cell/Robot "
                    "setting factory:maxSpeed 0.5. Not yet in the root "
                    "layer's sublayer list, so the stage is unchanged and "
                    "maxSpeed still resolves to 1.5. Eleven authored, seven "
                    "resolved, three shadowed, one ignored."
                ),
                expert=(
                    "review.usda: one over, maxSpeed 0.5. Unlisted; stage "
                    "unchanged at 1.5. 11 authored, 1 ignored."
                ),
            ),
            active=(REVIEW_TOOL, REVIEW, "storage"),
            elapsed_minutes=130,
            edits=(Edit(REVIEW_TOOL, REVIEW_LAYER),),
        ),
        _Step(
            phase="resolve",
            label="The override joins the stack and the stage is recomposed",
            description=L(
                novice=(
                    "The layout engineer adds review.usda to the top of the "
                    "root layer's list, and every program looking at the "
                    "cell works the scene out again. There are now three "
                    "statements about the robot's speed limit: 0.5 in the "
                    "review file, 1.5 in the simulation file, and 2.0 in "
                    "the CAD file. The program puts them in order of "
                    "strength and takes the first. The speed limit reads "
                    "0.5. All three statements are still written down, "
                    "each in its own file, and the fingerprints of the "
                    "simulation file and the CAD file are the same as they "
                    "were. This step takes the longest, and that is the "
                    "honest cost of working this way: the answer is not "
                    "stored in any one file, so every reader has to gather "
                    "the statements from every layer and put them in order "
                    "before it can say what the value is."
                ),
                plain=(
                    "The root layer's owner lists review.usda first, making "
                    "it the strongest sublayer, and the stage is "
                    "recomposed. Three opinions on the speed limit now "
                    "exist: 0.5 in the review layer, 1.5 in the simulation "
                    "layer, and 2.0 in the CAD file by reference. The "
                    "strongest wins and the stage reads 0.5. The two losing "
                    "values are untouched on disk. This is the longest "
                    "stage in the trace, and the reason is the price of the "
                    "approach: the value is stored in no single file, so "
                    "composing the stage means consulting every layer for "
                    "every attribute."
                ),
                standard=(
                    "The root layer's owner lists review.usda first, so it "
                    "is the strongest sublayer, and the stage recomposes. "
                    "Three opinions on the speed limit are now in play: 0.5 "
                    "in the review layer and 1.5 in the simulation layer, "
                    "both local, and 2.0 in the CAD layer across the "
                    "reference. The strongest wins: 0.5. The weaker two are "
                    "shadowed, not removed, and the digests of sim.usda and "
                    "robot.usd are what they were. Composition is the "
                    "longest stage here, and that is the honest cost: the "
                    "answer is in no one file, so the resolver consults "
                    "every layer site for every attribute, 32 in this small "
                    "scene against 25 a step earlier."
                ),
                technical=(
                    "review.usda is listed first; the stage recomposes. "
                    "Opinions on factory:maxSpeed, strongest first: review "
                    "0.5 (local), sim 1.5 (local), asset 2.0 (reference). "
                    "Resolved value 0.5. Eleven authored, seven resolved, "
                    "four shadowed, none ignored. Unique longest stage: the "
                    "resolver consults 32 layer sites, up from 25. Digests "
                    "of sim.usda and robot.usd unchanged."
                ),
                expert=(
                    "review.usda strongest sublayer. maxSpeed 0.5 over 1.5 "
                    "over 2.0. 11 authored, 7 resolved, 4 shadowed. 32 "
                    "sites consulted, the trace maximum. No weaker layer "
                    "rewritten."
                ),
            ),
            active=(
                LAYOUT_TOOL, ROOT, REVIEW, SIM, LAYOUT, ASSET,
                "resolver", "stage", "runtime",
            ),
            elapsed_minutes=135,
            edits=(Edit(LAYOUT_TOOL, _cell((REVIEW, SIM, LAYOUT))),),
        ),
        _Step(
            phase="mute",
            label="The override is muted, and the earlier value returns",
            description=L(
                novice=(
                    "Commissioning is over and the 0.5 limit is no longer "
                    "wanted. Nobody deletes the review file and nobody "
                    "types 1.5 back in anywhere. The review layer is muted, "
                    "which means the program is told to compose the scene "
                    "as if that one file were not there. The speed limit "
                    "reads 1.5 again. Look at the ledger: no fingerprint "
                    "changed at this step, not even the review file's, "
                    "because muting is a setting on the open scene and not "
                    "an edit to any file. The earlier value came back "
                    "because it never went anywhere. It was in the "
                    "simulation engineer's file the whole time. One "
                    "caution if you try this in an NVIDIA Omniverse "
                    "application: those applications have a setting that "
                    "remembers which layers are muted by writing a note "
                    "into the root layer's file. With that setting on, "
                    "muting does change one file. This story uses plain "
                    "OpenUSD muting, which is forgotten when the program "
                    "closes."
                ),
                plain=(
                    "The reviewer's limit is no longer wanted. The review "
                    "layer is muted: it stays on disk and stays listed, and "
                    "the stage composes as if it were absent. The speed "
                    "limit reads 1.5 again. No file changed at this step. "
                    "Every digest in the ledger is identical to the "
                    "previous step's, because muting is state held by the "
                    "open stage, not content in a layer. The earlier value "
                    "did not have to be restored from anywhere, since it "
                    "was never overwritten. This is OpenUSD's own muting, "
                    "which is not saved anywhere. Omniverse Kit "
                    "applications can be set to a 'global' mute scope that "
                    "saves the mute state into the root layer's file; with "
                    "that on, this step would write cell.usda."
                ),
                standard=(
                    "The review layer is muted. A muted layer stays on "
                    "disk and in the sublayer list, and the stage composes "
                    "as if it were absent. The speed limit resolves to 1.5 "
                    "again, from sim.usda. No file was written at this "
                    "step: every digest matches the step before, because "
                    "muting is state on the open stage and not content in "
                    "any layer. Nothing was restored, because nothing had "
                    "been overwritten. The value that returned was on disk "
                    "the whole time, shadowed. In OpenUSD muting is a call "
                    "on the open stage and not a field in any layer: "
                    "NVIDIA's Learn OpenUSD says it 'is not recorded in any "
                    "layer, it is not saved'. Omniverse Kit differs here. "
                    "Its documentation describes a 'global' muteness scope "
                    "in which mute states are 'persistent inside the "
                    "customLayerData of root layer', so under that setting "
                    "this step would write cell.usda. The trace models "
                    "OpenUSD's behaviour, Kit's 'local' scope. Removing the "
                    "entry from the sublayer list is the saved equivalent "
                    "in plain OpenUSD, and that too would be an edit to "
                    "cell.usda by its owner."
                ),
                technical=(
                    "review.usda muted on the stage. It is skipped when "
                    "the layer stack is built; maxSpeed resolves to 1.5 "
                    "from sim.usda. Zero files written; all five digests "
                    "equal the previous step's. Eleven authored, seven "
                    "resolved, three shadowed, one ignored. Muting is a "
                    "stage-level call (UsdStage::MuteLayer); in OpenUSD no "
                    "layer records it. Omniverse Kit's 'global' muteness "
                    "scope does record it, in the root layer's "
                    "customLayerData; the trace models the 'local' scope."
                ),
                expert=(
                    "review.usda muted. maxSpeed 1.5 from sim.usda. No "
                    "writes; digests identical. Mute is stage state, not "
                    "layer content (Kit's global muteness scope excepted: "
                    "it writes root customLayerData)."
                ),
            ),
            active=(ROOT, SIM, LAYOUT, ASSET, "resolver", "stage", "runtime"),
            elapsed_minutes=150,
            mute=(REVIEW,),
        ),
        _Step(
            phase="update",
            label="The CAD tool re-exports beneath everyone, and nothing breaks",
            description=L(
                novice=(
                    "The mechanical engineer revises the robot and saves "
                    "robot.usd again. The new version weighs 262 kilograms "
                    "and is rated for 2.5 metres per second. This is an "
                    "owner changing their own file, so its fingerprint "
                    "changes and the panel counts it as an owner's edit, "
                    "not as someone else's work being modified. Now look at "
                    "what the scene reads. The weight is 262, because "
                    "nobody above the CAD file ever said anything about "
                    "weight, so the new number flows straight through. The "
                    "speed limit is still 1.5, because the simulation "
                    "engineer's statement is stronger and is still there. "
                    "The work done on top of the robot did not have to be "
                    "redone when the robot underneath changed. At the end, "
                    "the count of files changed by someone other than their "
                    "owner is zero."
                ),
                plain=(
                    "The CAD tool re-exports robot.usd with a mass of 262 "
                    "kg and a rated speed of 2.5 m/s. It is the owner "
                    "editing its own file, so the digest changes and the "
                    "edit is counted as the owner's. The composed mass is "
                    "262, since no stronger layer has an opinion on mass "
                    "and the new value flows through. The composed speed "
                    "limit is still 1.5: the simulation layer's opinion is "
                    "stronger than anything in the asset, old or new. The "
                    "layers above did not need to be redone. Final ledger: "
                    "nine edits by owners, none by anyone else, and no "
                    "layer read in a format other than USD."
                ),
                standard=(
                    "The CAD tool re-exports robot.usd: mass 262 kg, rated "
                    "speed 2.5 m/s. The owner rewrote its own file, so the "
                    "digest changes and the ledger counts an owner's edit "
                    "and a second export. The composed mass is 262, because "
                    "no stronger layer holds an opinion on mass and the "
                    "change flows through the reference. The composed speed "
                    "limit is still 1.5, because sim.usda's opinion is "
                    "stronger than anything in the asset. The layers above "
                    "were not regenerated. This is the DellPrivateCloud "
                    "twin's claim in another medium: a layer was swapped "
                    "and nothing above it moved. Final ledger: nine edits "
                    "by owners, zero by others, zero conversions between "
                    "tools."
                ),
                technical=(
                    "robot.usd re-exported by its owner: physics:mass 262, "
                    "factory:maxSpeed 2.5. Digest changes; one owner edit, "
                    "one more export. Composed mass 262 (single opinion, via "
                    "reference). Composed maxSpeed 1.5: sim.usda still "
                    "shadows the asset. No stronger layer regenerated. "
                    "Ledger: nine owner edits, zero foreign writes, zero "
                    "non-USD layers read."
                ),
                expert=(
                    "Asset re-exported: mass 262 flows through, maxSpeed "
                    "2.5 stays shadowed by sim's 1.5. 9 owner edits, 0 "
                    "foreign writes, 0 conversions."
                ),
            ),
            active=(
                CAD_TOOL, ASSET, ROOT, SIM, LAYOUT,
                "resolver", "stage", "runtime", "storage",
            ),
            elapsed_minutes=240,
            edits=(Edit(CAD_TOOL, ROBOT_V2, exported_from="step"),),
        ),
    ]
