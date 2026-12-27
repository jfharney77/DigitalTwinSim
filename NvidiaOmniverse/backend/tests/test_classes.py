"""Inherits and specializes (DCI-399): what the resolver reads on each step,
why, and what OpenUSD itself read from the same files.

The rules are quoted from three documents read on 17 December 2026: the
OpenUSD glossary (openusd.org/release/glossary.html, entries "Inherits",
"Specializes", "LIVERPS Strength Ordering", "Direct Opinion"), the AOUSD USD
Core Specification 1.1.0 (core/1.1.0/core_spec.md in
github.com/aousd/specifications-public, sections "Inherits", "Specializes",
"Strength Ordering") and NVIDIA's Learn OpenUSD pages on the two arcs.

``OPENUSD_READS`` is not the twin's output. It is what usd-core 26.11 listed
for the same files (``tools/omniverse_class_rule_oracle.py``), pinned here so
the comparison runs without OpenUSD installed. ``tests/test_usd_parity.py``
repeats it live, and on 400 random stacks, where the package is present.
"""

from __future__ import annotations

import random
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.classes import (
    BASE_PATH,
    CLASS_PATH,
    CLASSES_ID,
    PHASE_ORDER,
    ROBOTS,
    SAFETY_LAYER,
    account,
    simulate_classes,
    states_on_disk,
)
from app.engine import (
    ASSET,
    FILE_NAMES,
    LAYOUT,
    ROOT,
    SAFETY,
    SIM,
    PrimSpec,
    _steps,
    opinions_on,
    prim_sites,
    resolve,
    serialize,
    simulate,
    stage_prims,
)
from app.flatten import states_on_disk as flatten_states
from app.leveling import resolve as at_level
from app.main import app
from app.variants import states_on_disk as variant_states
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

from .random_stacks import ATTRS, random_class_disk, random_disk

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
ROBOT, ROBOT2 = ROBOTS
SPEED, GRIP = "factory:maxSpeed", "factory:gripForce"

# What OpenUSD (usd-core 26.11) lists for each watched attribute on each step,
# strongest first: (file, prim path of the spec in that file, value). Printed
# by tools/omniverse_class_rule_oracle.py on 17 December 2026.
OPENUSD_READS = {
    "one-robot": {
        "prims": 5,
        "class prim on the stage": False,
        "/Cell/Robot.factory:maxSpeed": [
            ("sim.usda", "/Cell/Robot", 1.5),
            ("robot.usd", "/Robot", 2.0),
        ],
        "/Cell/Robot2.factory:maxSpeed": [],
        "/Cell/Robot/Gripper.factory:gripForce": [
            ("robot.usd", "/Robot/Gripper", 140.0),
        ],
        "/Cell/Robot2/Gripper.factory:gripForce": [],
    },
    "second-robot": {
        "prims": 7,
        "class prim on the stage": False,
        "/Cell/Robot.factory:maxSpeed": [
            ("sim.usda", "/Cell/Robot", 1.5),
            ("robot.usd", "/Robot", 2.0),
        ],
        "/Cell/Robot2.factory:maxSpeed": [
            ("robot.usd", "/Robot", 2.0),
        ],
        "/Cell/Robot/Gripper.factory:gripForce": [
            ("robot.usd", "/Robot/Gripper", 140.0),
        ],
        "/Cell/Robot2/Gripper.factory:gripForce": [
            ("robot.usd", "/Robot/Gripper", 140.0),
        ],
    },
    "class": {
        "prims": 7,
        "class prim on the stage": False,
        "/Cell/Robot.factory:maxSpeed": [
            ("sim.usda", "/Cell/Robot", 1.5),
            ("robot.usd", "/Robot", 2.0),
        ],
        "/Cell/Robot2.factory:maxSpeed": [
            ("robot.usd", "/Robot", 2.0),
        ],
        "/Cell/Robot/Gripper.factory:gripForce": [
            ("robot.usd", "/Robot/Gripper", 140.0),
        ],
        "/Cell/Robot2/Gripper.factory:gripForce": [
            ("robot.usd", "/Robot/Gripper", 140.0),
        ],
    },
    "safety": {
        "prims": 8,
        "class prim on the stage": True,
        "/Cell/Robot.factory:maxSpeed": [
            ("sim.usda", "/Cell/Robot", 1.5),
            ("safety.usda", "/_class_Robot", 1.0),
            ("robot.usd", "/Robot", 2.0),
        ],
        "/Cell/Robot2.factory:maxSpeed": [
            ("safety.usda", "/_class_Robot", 1.0),
            ("robot.usd", "/Robot", 2.0),
        ],
        "/Cell/Robot/Gripper.factory:gripForce": [
            ("robot.usd", "/Robot/Gripper", 140.0),
        ],
        "/Cell/Robot2/Gripper.factory:gripForce": [
            ("robot.usd", "/Robot/Gripper", 140.0),
        ],
    },
    "mute-safety": {
        "prims": 7,
        "class prim on the stage": False,
        "/Cell/Robot.factory:maxSpeed": [
            ("sim.usda", "/Cell/Robot", 1.5),
            ("robot.usd", "/Robot", 2.0),
        ],
        "/Cell/Robot2.factory:maxSpeed": [
            ("robot.usd", "/Robot", 2.0),
        ],
        "/Cell/Robot/Gripper.factory:gripForce": [
            ("robot.usd", "/Robot/Gripper", 140.0),
        ],
        "/Cell/Robot2/Gripper.factory:gripForce": [
            ("robot.usd", "/Robot/Gripper", 140.0),
        ],
    },
    "default": {
        "prims": 7,
        "class prim on the stage": False,
        "/Cell/Robot.factory:maxSpeed": [
            ("sim.usda", "/Cell/Robot", 1.5),
            ("robot.usd", "/Robot", 2.0),
        ],
        "/Cell/Robot2.factory:maxSpeed": [
            ("robot.usd", "/Robot", 2.0),
        ],
        "/Cell/Robot/Gripper.factory:gripForce": [
            ("robot.usd", "/Robot/Gripper", 140.0),
            ("robot.usd", "/_spec_Gripper", 100.0),
        ],
        "/Cell/Robot2/Gripper.factory:gripForce": [
            ("robot.usd", "/Robot/Gripper", 140.0),
            ("robot.usd", "/_spec_Gripper", 100.0),
        ],
    },
    "strip": {
        "prims": 7,
        "class prim on the stage": False,
        "/Cell/Robot.factory:maxSpeed": [
            ("sim.usda", "/Cell/Robot", 1.5),
            ("robot.usd", "/Robot", 2.0),
        ],
        "/Cell/Robot2.factory:maxSpeed": [
            ("robot.usd", "/Robot", 2.0),
        ],
        "/Cell/Robot/Gripper.factory:gripForce": [
            ("robot.usd", "/_spec_Gripper", 100.0),
        ],
        "/Cell/Robot2/Gripper.factory:gripForce": [
            ("robot.usd", "/_spec_Gripper", 100.0),
        ],
    },
}


def _at(phase: str):
    return next(s for s in simulate_classes() if s.phase == phase)


def _files(phase: str):
    for step, disk, _, _, muted in states_on_disk():
        if step["phase"] == phase:
            return disk, muted
    raise KeyError(phase)


def _robot(phase: str, prim: str):
    return next(r for r in _at(phase).robots if r.prim == prim)


def _stack(phase: str, prim: str, attr: str):
    disk, muted = _files(phase)
    return [
        (FILE_NAMES[lid], path, arc, value)
        for lid, path, arc, value in opinions_on(disk, ROOT, prim, attr, muted)
    ]


def test_trace_invariants():
    assert_trace_invariants(simulate_classes(), PROFILE)
    assert_deterministic(simulate_classes)
    import app.classes as module

    assert_engine_is_pure(module, also_ban=("random",))


# --- the happy path and the other scenarios did not move ---------------------


def test_the_new_fields_default_empty_and_no_existing_layer_uses_them():
    """``PrimSpec.inherits`` and ``.specializes`` default to ``()``; that is
    what keeps every earlier trace as it was. No layer the happy path, the
    variants scenario or the flatten scenario ever writes carries either arc
    or a class specifier."""
    assert PrimSpec(path="/X").inherits == () and PrimSpec(path="/X").specializes == ()
    layers = [edit.layer for step in _steps() for edit in step.edits]
    layers += [layer for state in variant_states() for layer in state[1].values()]
    layers += [layer for state in flatten_states() for layer in state[1].values()]
    assert layers
    for layer in layers:
        for spec in layer.prims:
            assert not spec.inherits and not spec.specializes, (layer.file, spec.path)
            assert spec.specifier in ("def", "over"), (layer.file, spec.path)
        assert "inherits" not in serialize(layer) and "specializes" not in serialize(layer)


def test_the_happy_path_reads_what_it_read_before_the_two_arcs_existed():
    """The golden digests pin every byte of the default trace. This pins the
    numbers a reader would notice, in the open: the nine composed speed
    limits, the count of sites consulted and the arcs in play."""
    trace = simulate()
    assert [s.composed_max_speed for s in trace] == [None, None, None, 2.0, 1.5, 1.5, 0.5, 1.5, 1.5]
    assert [s.opinions_considered for s in trace] == [0, 0, 0, 16, 25, 25, 32, 25, 25]
    assert {o.arc for s in trace for o in s.opinions} == {"local", "reference"}


def test_a_stack_without_the_two_arcs_ignores_every_class_prim():
    """With every inherits and specializes list emptied, a class prim is just
    a prim nobody points at: each robot reads what it reads with the class
    prims deleted from every file."""
    for seed in range(150):
        disk = random_class_disk(seed)
        bare = {
            lid: replace(
                layer,
                prims=tuple(replace(p, inherits=(), specializes=()) for p in layer.prims),
            )
            for lid, layer in disk.items()
        }
        gone = {
            lid: replace(
                layer, prims=tuple(p for p in layer.prims if not p.path.startswith("/_"))
            )
            for lid, layer in bare.items()
        }
        for path in ("/Cell/Robot", "/Cell/Robot2", "/Cell/Robot/Child"):
            for attr in ATTRS:
                assert resolve(bare, ROOT, path, attr) == resolve(gone, ROOT, path, attr), seed


def test_the_variants_stacks_still_have_no_inherit_or_specialize_site():
    for seed in range(100):
        disk = random_disk(seed)
        for path in stage_prims(disk, ROOT, frozenset()):
            arcs = {arc for _, _, arc in prim_sites(disk, ROOT, path, frozenset())}
            assert arcs <= {"local", "variant", "reference", "payload"}, seed


# --- the table, worked through LIVERPS ---------------------------------------


def test_a_second_reference_to_one_asset_reads_the_asset_where_the_cell_is_silent():
    """Robot has a local opinion (sim.usda, on /Cell/Robot) and a referenced
    one (robot.usd): L before R, so 1.5. Robot2 has no local opinion at all;
    the reference is the only arc with one, so 2.0. Same asset, two values."""
    assert _stack("second-robot", ROBOT, SPEED) == [
        ("sim.usda", "/Cell/Robot", "local", 1.5),
        ("robot.usd", "/Robot", "reference", 2.0),
    ]
    assert _stack("second-robot", ROBOT2, SPEED) == [("robot.usd", "/Robot", "reference", 2.0)]


def test_an_empty_class_changes_no_value_and_adds_sites_to_consult():
    """Glossary, Inherits: 'There is a runtime cost to keeping inherits
    live'. The arc adds places to look (the class in robot.usd, and the
    implied class in the cell's own stack) and, with no opinion on the class,
    no value."""
    before, after = _at("second-robot"), _at("class")
    assert [(r.max_speed, r.grip_force) for r in before.robots] == [
        (r.max_speed, r.grip_force) for r in after.robots
    ]
    assert after.robots_changed == 0
    assert (before.opinions_considered, after.opinions_considered) == (41, 73)
    disk, muted = _files("class")
    assert (ROOT, CLASS_PATH, "inherit") in prim_sites(disk, ROOT, ROBOT2, muted)
    # No layer of the cell has a spec there yet, so it is not a stage prim.
    assert CLASS_PATH not in stage_prims(disk, ROOT, muted)


def test_the_class_opinion_beats_the_asset_on_the_robot_the_cell_says_nothing_about():
    """Robot2 at the safety step, by LIVERPS. L: no layer of the root stack
    has an opinion on /Cell/Robot2's speed. I: /Robot in robot.usd inherits
    /_class_Robot, and the Core Specification says the arc 'implies the
    presence of an inherit arc in all upstream layer stacks that introduced
    the original layer stack ... up to and including the root layer stack';
    the class path is outside the referenced /Robot, and inherit arcs map
    'all other paths to themselves', so the cell's stack is read at
    /_class_Robot, where safety.usda says 1.0. R comes after I, so the
    asset's 2.0 is shadowed. Glossary, Inherits, on its Forest.usd example:
    'even though the referenced /TreeB had specified its own
    primvars:displayColor ... the reddish color override in /class_Tree
    wins.'"""
    assert _stack("safety", ROBOT2, SPEED) == [
        ("safety.usda", "/_class_Robot", "inherit", 1.0),
        ("robot.usd", "/Robot", "reference", 2.0),
    ]
    r = _robot("safety", ROBOT2)
    assert (r.max_speed, r.speed_layer, r.speed_arc) == (1.0, SAFETY, "inherit")


def test_the_class_opinion_loses_to_the_cells_own_override_however_the_files_are_listed():
    """Robot at the safety step. L: sim.usda has an opinion on /Cell/Robot
    itself, 1.5, and local is first. Glossary, Inherits: 'inherited opinions
    are weaker than direct opinions on prims that inherit the opinions. This
    allows us to always create exceptions to the broadcast behavior'.
    safety.usda is the *strongest* sublayer and still loses, because sublayer
    order ranks opinions with 'the same spec path' (Core Specification,
    Strength Ordering) and these two are at different paths: the arc type
    decides first. Reordering the sublayers changes nothing."""
    assert _stack("safety", ROBOT, SPEED) == [
        ("sim.usda", "/Cell/Robot", "local", 1.5),
        ("safety.usda", "/_class_Robot", "inherit", 1.0),
        ("robot.usd", "/Robot", "reference", 2.0),
    ]
    disk, muted = _files("safety")
    assert disk[ROOT].sublayers[0] == SAFETY
    for order in ((SAFETY, SIM, LAYOUT), (SIM, SAFETY, LAYOUT), (SIM, LAYOUT, SAFETY)):
        moved = {**disk, ROOT: replace(disk[ROOT], sublayers=order)}
        assert resolve(moved, ROOT, ROBOT, SPEED, muted) == 1.5, order
        assert resolve(moved, ROOT, ROBOT2, SPEED, muted) == 1.0, order


def test_one_opinion_reaches_two_robots_and_changes_one():
    """The spec for this item said 'one write, two prims changed'. Its own
    table has one robot changing: the rule reaches both and wins on one. The
    counters say exactly that, and both are counted from the resolver."""
    s = _at("safety")
    assert (s.class_rule, s.class_rule_layer) == (1.0, SAFETY)
    assert (s.class_rule_reaches, s.class_rule_wins_on, s.robots_changed) == (2, 1, 1)
    assert [s.robots_changed for s in simulate_classes()] == [1, 1, 0, 1, 1, 0, 2]
    assert [s.class_rule_reaches for s in simulate_classes()] == [0, 0, 0, 2, 0, 0, 0]
    # The safety file names no robot.
    assert all(not spec.path.startswith("/Cell") for spec in SAFETY_LAYER.prims)


def test_nobody_wrote_the_asset_or_the_simulation_layer_to_apply_the_rule():
    before, after = _at("class"), _at("safety")
    digest = lambda s, lid: next(f.digest for f in s.files if f.layer == lid)  # noqa: E731
    for lid in (ASSET, SIM, LAYOUT):
        assert digest(before, lid) == digest(after, lid)
    assert [f.file for f in after.files if f.changed] == ["cell.usda", "safety.usda"]
    assert all(s.source_layers_modified_by_others == 0 for s in simulate_classes())
    assert all(s.file_conversions == 0 for s in simulate_classes())


def test_muting_the_safety_file_brings_the_asset_value_back_and_writes_nothing():
    """A muted layer is in no layer stack, so the implied inherit site finds
    no spec and R is the first arc with an opinion again: 2.0."""
    before, after = _at("safety"), _at("mute-safety")
    assert _stack("mute-safety", ROBOT2, SPEED) == [("robot.usd", "/Robot", "reference", 2.0)]
    assert _robot("mute-safety", ROBOT).max_speed == 1.5
    assert [f.digest for f in before.files] == [f.digest for f in after.files]
    assert not any(f.changed for f in after.files)
    assert after.class_rule_muted and after.class_rule == 1.0
    assert (before.prims_on_stage, after.prims_on_stage) == (8, 7)


def test_a_specialized_default_loses_to_the_assets_own_value_across_the_reference():
    """Glossary, Specializes: 'any opinion expressed directly on the
    specialized prim will always be stronger than any opinion expressed on
    the base prim, in any referencing context.' Core Specification: 'opinions
    introduced by specializes arcs are globally weaker than other opinions.'
    The gripper's own 140 arrives by reference, the weaker of the two arcs
    left before S, and still wins."""
    for prim in ROBOTS:
        assert _stack("default", prim + "/Gripper", GRIP) == [
            ("robot.usd", "/Robot/Gripper", "reference", 140.0),
            ("robot.usd", "/_spec_Gripper", "specialize", 100.0),
        ]
    s = _at("default")
    assert (s.default_value, s.default_reaches, s.default_wins_on) == (100.0, 2, 0)
    assert s.robots_changed == 0


def test_the_default_shows_only_once_nobody_else_has_an_opinion():
    """NVIDIA Learn OpenUSD, specializes: the base's spec 'is applied to all
    specializes destination prims if there isn't another authored opinion for
    that spec.'"""
    for prim in ROBOTS:
        assert _stack("strip", prim + "/Gripper", GRIP) == [
            ("robot.usd", "/_spec_Gripper", "specialize", 100.0)
        ]
        r = _robot("strip", prim)
        assert (r.grip_force, r.grip_layer, r.grip_arc) == (100.0, ASSET, "specialize")
    s = _at("strip")
    assert (s.default_reaches, s.default_wins_on, s.robots_changed) == (2, 2, 2)
    # The speed limits are where the mute left them.
    assert [r.max_speed for r in s.robots] == [1.5, 2.0]


def test_any_other_opinion_beats_the_default_wherever_it_is_authored():
    """Three ways to say a grip force once the asset has dropped its own: on
    the gripper in the cell (local), on the base in the cell (the implied
    specialize, weak but ahead of the asset's base: Core Specification,
    Strength Ordering example 6), and on the class the robot inherits. Each
    wins over the asset's 100."""
    disk, muted = _files("strip")

    def with_sim(*specs: PrimSpec):
        return {**disk, SIM: replace(disk[SIM], prims=disk[SIM].prims + specs)}

    local = with_sim(PrimSpec(path="/Cell/Robot/Gripper", attrs=((GRIP, 120.0),)))
    assert resolve(local, ROOT, "/Cell/Robot/Gripper", GRIP, muted) == 120.0
    assert resolve(local, ROOT, "/Cell/Robot2/Gripper", GRIP, muted) == 100.0

    base = with_sim(PrimSpec(path=BASE_PATH, specifier="class", attrs=((GRIP, 90.0),)))
    for prim in ROBOTS:
        found = opinions_on(base, ROOT, prim + "/Gripper", GRIP, muted)
        assert [(lid, arc, v) for lid, _, arc, v in found] == [
            (SIM, "specialize", 90.0),
            (ASSET, "specialize", 100.0),
        ]

    inherited = with_sim(
        PrimSpec(path=CLASS_PATH, specifier="class"),
        PrimSpec(path=CLASS_PATH + "/Gripper", attrs=((GRIP, 80.0),)),
    )
    for prim in ROBOTS:
        assert resolve(inherited, ROOT, prim + "/Gripper", GRIP, muted) == 80.0


# --- against OpenUSD's own reading -------------------------------------------


def test_every_step_lists_the_opinions_openusd_lists_in_openusds_order():
    for step, disk, _, _, muted in states_on_disk():
        theirs = OPENUSD_READS[step["phase"]]
        prims = stage_prims(disk, ROOT, muted)
        assert len(prims) == theirs["prims"], step["phase"]
        assert (CLASS_PATH in prims) == theirs["class prim on the stage"], step["phase"]
        for prim, attr in ((ROBOT, SPEED), (ROBOT2, SPEED)) + tuple(
            (p + "/Gripper", GRIP) for p in ROBOTS
        ):
            ours = [
                (FILE_NAMES[lid], path, value)
                for lid, path, _, value in opinions_on(disk, ROOT, prim, attr, muted)
            ]
            assert ours == theirs[f"{prim}.{attr}"], (step["phase"], prim, attr)


def test_the_core_specifications_worked_examples_come_out_in_its_order():
    """Core Specification 1.1.0, the Inherits example and Strength Ordering
    examples 4 and 6, authored as the specification writes them. Each list is
    the specification's 'Opinions for /Root' table."""
    from app.engine import Layer

    def sites(root_prims, ref_prims):
        disk = {
            ROOT: Layer(id=ROOT, file="root.usda", owner="t", prims=root_prims),
            ASSET: Layer(id=ASSET, file="ref.usda", owner="t", prims=ref_prims),
        }
        names = {ROOT: "root.usda", ASSET: "ref.usda"}
        return [(names[lid], p) for lid, p, _ in prim_sites(disk, ROOT, "/Root", frozenset())]

    root = (PrimSpec(path="/Root", specifier="def", references=((ASSET, "/Ref"),)),)

    def chain(kind):
        return (
            PrimSpec(path="/C1", specifier="class", **{kind: ("/C2",)}),
            PrimSpec(path="/C2", specifier="class"),
            PrimSpec(path="/Ref", specifier="def", **{kind: ("/C1",)}),
        )

    assert sites(root, chain("inherits")) == [
        ("root.usda", "/Root"), ("root.usda", "/C1"), ("root.usda", "/C2"),
        ("ref.usda", "/Ref"), ("ref.usda", "/C1"), ("ref.usda", "/C2"),
    ]
    # Example 6: 'all opinions for prim A must be stronger than all opinions
    # for prim B', implied ones included.
    assert sites(root, chain("specializes")) == [
        ("root.usda", "/Root"), ("ref.usda", "/Ref"),
        ("root.usda", "/C1"), ("ref.usda", "/C1"),
        ("root.usda", "/C2"), ("ref.usda", "/C2"),
    ]
    # Example 4: an authored inherit ahead of an implied one.
    authored = (
        PrimSpec(path="/RootClass", specifier="class"),
        PrimSpec(path="/RefClass", specifier="class"),
        PrimSpec(
            path="/Root", specifier="def", inherits=("/RootClass",),
            references=((ASSET, "/Ref"),),
        ),
    )
    ref = (
        PrimSpec(path="/RefClass", specifier="class"),
        PrimSpec(path="/Ref", specifier="def", inherits=("/RefClass",)),
    )
    assert sites(authored, ref) == [
        ("root.usda", "/Root"), ("root.usda", "/RootClass"), ("root.usda", "/RefClass"),
        ("ref.usda", "/Ref"), ("ref.usda", "/RefClass"),
    ]


def test_on_random_stacks_the_tiers_hold():
    """Local sites first; every specialize site after every other site; and
    a cell-side opinion on a class the asset's robot inherits beats anything
    the reference brings."""
    rng = random.Random(399)
    for seed in range(300):
        disk = random_class_disk(seed)
        muted = frozenset(x for x in (SIM, LAYOUT) if rng.random() < 0.2)
        for path in stage_prims(disk, ROOT, muted):
            arcs = [arc for _, _, arc in prim_sites(disk, ROOT, path, muted)]
            assert arcs[: arcs.count("local")] == ["local"] * arcs.count("local"), seed
            weak = arcs.count("specialize")
            assert arcs[len(arcs) - weak :] == ["specialize"] * weak, seed
        if "/_class_Robot" in disk[ASSET].prims[-2].inherits:
            for prim in ("/Cell/Robot", "/Cell/Robot2"):
                for attr in ATTRS:
                    found = opinions_on(disk, ROOT, prim, attr, muted)
                    kinds = [
                        "cell-class" if lid != ASSET and p == "/_class_Robot"
                        else "asset-robot" if (lid, p) == (ASSET, "/Robot")
                        else "other"
                        for lid, p, _, _ in found
                    ]
                    if "cell-class" in kinds and "asset-robot" in kinds:
                        assert kinds.index("cell-class") < kinds.index("asset-robot"), seed


def test_a_cycle_of_inherits_ends():
    """OpenUSD reports a cycle as a composition error. The twin does not
    model the error; it must not loop."""
    from app.engine import Layer

    disk = {
        ROOT: Layer(
            id=ROOT, file="cell.usda", owner="t",
            prims=(
                PrimSpec(path="/A", specifier="def", inherits=("/B",), attrs=(("x", 1.0),)),
                PrimSpec(path="/B", specifier="class", inherits=("/A",), attrs=(("y", 2.0),)),
            ),
        )
    }
    assert resolve(disk, ROOT, "/A", "y") == 2.0
    assert resolve(disk, ROOT, "/B", "x") == 1.0


# --- the ledger, the files, the prose, the endpoint --------------------------


def test_the_ledger_closes_on_opinions_at_every_step():
    """Two prims share one asset, so a value count no longer equals an
    opinion count. authored == winning + shadowed + ignored."""
    for s in simulate_classes():
        assert s.opinions_authored == (
            s.opinions_winning + s.opinions_shadowed + s.opinions_ignored
        ), s.phase
        assert s.values_resolved >= s.opinions_winning
    for step, disk, _, _, muted in states_on_disk():
        counts = account(disk, muted)
        assert counts["values"] == sum(
            1
            for path in stage_prims(disk, ROOT, muted)
            for name in {
                n
                for lid, p, _ in prim_sites(disk, ROOT, path, muted)
                for spec in disk[lid].prims
                if spec.path == p
                for n, _ in spec.attrs
            }
        ), step["phase"]


def test_the_files_are_real_usda_and_each_arc_changes_the_digest():
    plain, _ = _files("second-robot")
    classed, _ = _files("class")
    based, _ = _files("default")
    text = serialize(based[ASSET])
    assert 'class "_class_Robot"' in text and "inherits = </_class_Robot>" in text
    assert 'class "_spec_Gripper"' in text and "specializes = </_spec_Gripper>" in text
    assert "inherits" not in serialize(plain[ASSET])
    digests = {serialize(d[ASSET]) for d in (plain, classed, based)}
    assert len(digests) == 3
    assert serialize(SAFETY_LAYER).count("factory:maxSpeed") == 1
    # The flat reading form writes the arcs too, so a digest cannot miss one.
    flat = replace(based[ASSET], usda_text=False)
    assert "(inherits = [</_class_Robot>])" in serialize(flat)
    assert "(specializes = [</_spec_Gripper>])" in serialize(flat)


def test_the_prose_is_leveled_at_five_levels_and_the_levels_differ():
    for s in simulate_classes():
        texts = [at_level(s.description, n) for n in (1, 2, 3, 4, 5)]
        assert len(set(texts)) == 5, s.phase
        assert len(texts[0]) > len(texts[4]), s.phase


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_the_numbers_are_the_same_at_every_level(level):
    client = TestClient(app)
    base = client.get(f"/api/compose?scenario={CLASSES_ID}").json()["trace"]
    other = client.get(f"/api/compose?scenario={CLASSES_ID}&level={level}").json()["trace"]
    strip = lambda t: [{k: v for k, v in s.items() if k != "description"} for s in t]  # noqa: E731
    assert strip(base) == strip(other)


def test_the_endpoint_serves_the_scenario_and_refuses_an_unknown_one():
    client = TestClient(app)
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed][-1] == CLASSES_ID
    assert [s["id"] for s in listed][0] == "compose"
    body = client.get(f"/api/compose?scenario={CLASSES_ID}").json()
    assert [s["phase"] for s in body["trace"]] == PHASE_ORDER
    safety = body["trace"][3]
    assert [(r["name"], r["maxSpeed"], r["speedArc"]) for r in safety["robots"]] == [
        ("Robot", 1.5, "local"),
        ("Robot2", 1.0, "inherit"),
    ]
    assert safety["classRuleReaches"] == 2 and safety["classRuleWinsOn"] == 1
    assert client.get("/api/compose?scenario=no-such-scenario").status_code == 404
    # The default request is the default trace, and carries none of this.
    default = client.get("/api/compose").json()
    assert "scenario" not in default and "robots" not in default["trace"][0]
