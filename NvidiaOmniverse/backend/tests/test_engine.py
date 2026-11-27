"""Full-trace invariants for the Omniverse / OpenUSD composition engine:
assert over the whole simulate() trace and over the resolver itself, no
HTTP layer."""

from __future__ import annotations

from dataclasses import replace

from app.anatomy import ANATOMY
from app.engine import (
    ASSET,
    CAD_SPEED,
    CAD_SPEED_V2,
    CAD_TOOL,
    LAYOUT,
    LAYOUT_LAYER,
    LAYOUT_TOOL,
    OWNER,
    REVIEW,
    REVIEW_LAYER,
    REVIEW_SPEED,
    REVIEW_TOOL,
    ROBOT_V1,
    ROOT,
    SIM,
    SIM_LAYER,
    SIM_SPEED,
    SUBLAYER_ORDER,
    WATCHED_ATTR,
    WATCHED_PRIM,
    Edit,
    Layer,
    Ledger,
    PrimSpec,
    apply_edit,
    compose,
    count_conversions,
    digest,
    disk_before_override,
    exchange_counterfactual,
    layer_stack,
    opinions_on,
    overwrite_counterfactual,
    prim_sites,
    resolve,
    serialize,
    simulate,
    stage_prims,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "empty", "asset", "root", "reference", "simulate",
    "override", "resolve", "mute", "update",
]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

NONE: frozenset[str] = frozenset()


def _at(phase: str):
    return next(s for s in simulate() if s.phase == phase)


def _full_disk():
    disk = disk_before_override()
    disk[REVIEW] = REVIEW_LAYER
    disk[ROOT] = replace(disk[ROOT], sublayers=SUBLAYER_ORDER)
    return disk


# --- the shared invariants -----------------------------------------------------


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle — and deterministic.
    The shared definitions live in twinkit.testing."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- the hero counter, both halves ---------------------------------------------


def test_nobody_modifies_anybodys_file():
    """THE invariant. On every step the count of files changed by a tool
    that does not own them is zero — while files demonstrably are being
    changed, by their owners, so the zero is not the zero of nothing
    happening."""
    trace = simulate()
    for s in trace:
        assert s.source_layers_modified_by_others == 0, (
            f"step {s.step} ({s.phase}): a file was changed by a non-owner"
        )
    assert trace[-1].edits_by_owner == 9
    owner_edits = [s.edits_by_owner for s in trace]
    assert owner_edits == sorted(owner_edits)


def test_the_counter_is_counted_not_declared():
    """The same ledger, given a write by a non-owner, counts it. A counter
    that could not read 1 would prove nothing by reading 0."""
    disk = disk_before_override()
    vandalised = replace(disk[SIM], prims=())
    _, ledger, changed = apply_edit(disk, Ledger(), Edit(REVIEW_TOOL, vandalised))
    assert changed == {SIM}
    assert ledger.modified_by_others == 1 and ledger.edits_by_owner == 0
    # And an owner's own write is charged to the owner.
    _, ledger, _ = apply_edit(disk, Ledger(), Edit(OWNER[SIM], vandalised))
    assert ledger.modified_by_others == 0 and ledger.edits_by_owner == 1


def test_a_write_cannot_excuse_itself_by_renaming_the_owner():
    """Ownership is read from the file as it was before the write."""
    disk = disk_before_override()
    hijack = replace(disk[SIM], owner=REVIEW_TOOL, prims=())
    _, ledger, _ = apply_edit(disk, Ledger(), Edit(REVIEW_TOOL, hijack))
    assert ledger.modified_by_others == 1


def test_a_write_that_changes_nothing_is_not_an_edit():
    disk = disk_before_override()
    _, ledger, changed = apply_edit(disk, Ledger(), Edit(REVIEW_TOOL, disk[SIM]))
    assert not changed
    assert ledger == Ledger()


def test_the_overwrite_counterfactual_reaches_the_same_value_by_damage():
    """Same model, the reviewer edits the file that holds the value. The
    stage reads the same 0.5; the counter reads 1; and the earlier value is
    in no file afterwards — which is what 'restore' would have needed."""
    cf = overwrite_counterfactual()
    assert cf["composed"] == REVIEW_SPEED == _at("resolve").composed_max_speed
    assert cf["modified_by_others"] == 1
    assert cf["changed"] == [SIM]
    assert cf["previous_value_survives"] is False


def test_every_digest_change_belongs_to_the_files_owner():
    """Recomputed here from the trace's own ledger rows: any file whose
    digest differs from the previous step's was lit together with its
    owner, and its row is flagged changed."""
    trace = simulate()
    for prev, cur in zip(trace, trace[1:]):
        before = {f.layer: f.digest for f in prev.files}
        for f in cur.files:
            moved = before.get(f.layer) != f.digest
            assert moved == f.changed, f"step {cur.step}: {f.file} flag is wrong"
            assert f.owner == OWNER[f.layer]
            if moved:
                assert f.owner in cur.active_regions, (
                    f"step {cur.step}: {f.file} changed without its owner acting"
                )


def test_the_weaker_files_are_byte_identical_across_the_override():
    """From before the override exists to after it has won, the simulation
    layer, the layout layer and the asset do not change by one byte."""
    before = {f.layer: f.digest for f in _at("simulate").files}
    after = {f.layer: f.digest for f in _at("resolve").files}
    for lid in (SIM, LAYOUT, ASSET):
        assert before[lid] == after[lid], f"{lid} was rewritten by the override"
    assert before[SIM] == digest(SIM_LAYER)[:12]
    assert before[ASSET] == digest(ROBOT_V1)[:12]


# --- the value: override, then mute --------------------------------------------


def test_the_stronger_opinion_wins():
    s = _at("resolve")
    assert s.composed_max_speed == REVIEW_SPEED
    assert s.winning_layer == REVIEW
    assert [(o.layer, o.arc, o.value) for o in s.opinions] == [
        (REVIEW, "local", REVIEW_SPEED),
        (SIM, "local", SIM_SPEED),
        (ASSET, "reference", CAD_SPEED),
    ]
    assert [o.wins for o in s.opinions] == [True, False, False]


def test_the_composed_value_follows_the_stack():
    """2.0 from the asset, 1.5 once the simulation layer is on the stage,
    still 1.5 while the override is only a file, 0.5 once it is listed,
    1.5 again when it is muted."""
    got = {s.phase: s.composed_max_speed for s in simulate()}
    assert got == {
        "empty": None, "asset": None, "root": None,
        "reference": CAD_SPEED, "simulate": SIM_SPEED, "override": SIM_SPEED,
        "resolve": REVIEW_SPEED, "mute": SIM_SPEED, "update": SIM_SPEED,
    }


def test_a_file_off_the_stage_has_no_say():
    """The override exists on disk for a whole step before the stage reads
    it: being a file is not being composed."""
    s = _at("override")
    assert REVIEW in s.layers_on_disk and REVIEW not in s.layers_on_stage
    assert s.composed_max_speed == _at("simulate").composed_max_speed
    assert s.opinions_ignored == 1


def test_muting_restores_the_earlier_value_and_writes_nothing():
    """The original returns, and no file changed to make it return."""
    before, muted = _at("resolve"), _at("mute")
    assert muted.composed_max_speed == _at("simulate").composed_max_speed
    assert muted.winning_layer == SIM
    assert muted.layers_muted == [REVIEW]
    assert REVIEW in muted.layers_on_disk and REVIEW not in muted.layers_on_stage
    assert [(f.layer, f.digest) for f in muted.files] == [
        (f.layer, f.digest) for f in before.files
    ]
    assert not any(f.changed for f in muted.files)
    assert muted.edits_by_owner == before.edits_by_owner


def test_a_change_beneath_flows_through_where_nobody_overrides():
    """The asset is re-exported. Mass, which no stronger layer speaks to,
    takes the new value; the speed limit, which one does, keeps the
    stronger opinion; and the asset's new opinion is there, shadowed."""
    before, after = _at("mute"), _at("update")
    assert (before.composed_mass_kg, after.composed_mass_kg) == (250.0, 262.0)
    assert after.composed_max_speed == SIM_SPEED
    assert after.opinions[-1].layer == ASSET
    assert after.opinions[-1].value == CAD_SPEED_V2
    changed = [f.layer for f in after.files if f.changed]
    assert changed == [ASSET]


# --- exact arithmetic ----------------------------------------------------------


def test_every_opinion_is_accounted_for():
    """authored == resolved + shadowed + ignored on every step, exactly.
    An overridden opinion is not lost: it is counted as shadowed."""
    for s in simulate():
        assert s.opinions_authored == (
            s.values_resolved + s.opinions_shadowed + s.opinions_ignored
        ), f"step {s.step} ({s.phase})"


def test_ignored_opinions_are_exactly_those_in_files_off_the_stage():
    """The ignored count, recomputed independently from the ledger rows:
    opinions in files that are muted, unlisted or unreferenced."""
    per_file = {
        ASSET: 4, LAYOUT: 3, SIM: 3, REVIEW: 1, ROOT: 0,
    }
    assert per_file[SIM] == sum(len(p.attrs) for p in SIM_LAYER.prims)
    assert per_file[LAYOUT] == sum(len(p.attrs) for p in LAYOUT_LAYER.prims)
    assert per_file[ASSET] == sum(len(p.attrs) for p in ROBOT_V1.prims)
    for s in simulate():
        off_stage = sum(per_file[f.layer] for f in s.files if not f.on_stage)
        assert s.opinions_ignored == off_stage, f"step {s.step} ({s.phase})"
        assert s.opinions_authored == sum(per_file[f.layer] for f in s.files)


def test_the_trace_numbers_are_the_resolvers():
    """Pinned so the prose can quote them."""
    got = [
        (s.phase, s.opinions_authored, s.values_resolved,
         s.opinions_shadowed, s.opinions_ignored, s.opinions_considered)
        for s in simulate()
    ]
    assert got == [
        ("empty", 0, 0, 0, 0, 0),
        ("asset", 4, 0, 0, 4, 0),
        ("root", 4, 0, 0, 4, 0),
        ("reference", 7, 6, 1, 0, 16),
        ("simulate", 10, 7, 3, 0, 25),
        ("override", 11, 7, 3, 1, 25),
        ("resolve", 11, 7, 4, 0, 32),
        ("mute", 11, 7, 3, 1, 25),
        ("update", 11, 7, 3, 1, 25),
    ]


def test_composition_is_the_unique_longest_stage():
    """The honest cost of the idea: the answer is in no one file, so the
    resolver consults every layer site for every attribute, and it does
    the most of that on the step where the most layers are in play."""
    trace = simulate()
    for s in trace:
        assert s.cycle_cost == max(1, s.opinions_considered)
    top = max(s.cycle_cost for s in trace)
    longest = [s.phase for s in trace if s.cycle_cost == top]
    assert longest == ["resolve"]


# --- no conversions, and the one export said plainly ----------------------------


def test_no_tool_reads_a_layer_in_another_format():
    for s in simulate():
        assert s.file_conversions == 0, f"step {s.step} ({s.phase})"


def test_the_export_into_usd_is_counted_not_hidden():
    """The CAD tool converts on the way in, once per export. The twin's
    claim is about hand-offs between tools, not about that."""
    exports = {s.phase: s.exports_to_usd for s in simulate()}
    assert exports["empty"] == 0
    assert exports["asset"] == 1
    assert exports["mute"] == 1
    assert exports["update"] == 2


def test_the_exchange_counterfactual_converts_at_every_hand_off():
    """The same counter, with each tool's file in its own format."""
    assert exchange_counterfactual()["file_conversions"] == 3
    disk = _full_disk()
    assert count_conversions(disk, list(compose(disk, ROOT, NONE).staged)) == 0


# --- the resolver, directly ----------------------------------------------------


def test_layer_stack_is_root_then_sublayers_in_listed_order():
    disk = _full_disk()
    assert layer_stack(disk, ROOT, NONE) == [ROOT, *SUBLAYER_ORDER]
    assert layer_stack(disk, ROOT, frozenset({REVIEW})) == [ROOT, SIM, LAYOUT]


def test_sublayers_of_sublayers_are_gathered_depth_first():
    """A sublayer's own sublayers rank above the next sibling."""
    a = Layer("a", "a.usda", "t", sublayers=("a1",))
    disk = {
        "root": Layer("root", "root.usda", "t", sublayers=("a", "b")),
        "a": a,
        "a1": Layer("a1", "a1.usda", "t"),
        "b": Layer("b", "b.usda", "t"),
    }
    assert layer_stack(disk, "root", NONE) == ["root", "a", "a1", "b"]


def test_swapping_two_sublayers_swaps_the_winner():
    """Strength is the order of the list and nothing else: the same files,
    listed the other way round, resolve the other way round."""
    disk = _full_disk()
    assert resolve(disk, ROOT, WATCHED_PRIM, WATCHED_ATTR) == REVIEW_SPEED
    flipped = dict(disk)
    flipped[ROOT] = replace(disk[ROOT], sublayers=(SIM, REVIEW, LAYOUT))
    assert resolve(flipped, ROOT, WATCHED_PRIM, WATCHED_ATTR) == SIM_SPEED
    for lid in (REVIEW, SIM, LAYOUT, ASSET):
        assert digest(flipped[lid]) == digest(disk[lid])


def test_local_beats_reference_even_from_the_weakest_sublayer():
    """The layout layer is the weakest sublayer and still overrides the
    referenced asset's position."""
    disk = _full_disk()
    assert resolve(disk, ROOT, WATCHED_PRIM, "xformOp:translate") == (3.2, 0.0, 1.5)
    found = opinions_on(disk, ROOT, WATCHED_PRIM, "xformOp:translate", NONE)
    assert [(lid, arc) for lid, _, arc, _ in found] == [
        (LAYOUT, "local"), (ASSET, "reference"),
    ]


def test_references_translate_paths():
    """The asset's /Robot/Gripper is read on the stage as
    /Cell/Robot/Gripper, through a reference authored on its parent."""
    disk = _full_disk()
    assert "/Cell/Robot/Gripper" in stage_prims(disk, ROOT, NONE)
    assert resolve(disk, ROOT, "/Cell/Robot/Gripper", "factory:gripForce") == 140.0
    assert (ASSET, "/Robot/Gripper", "reference") in prim_sites(
        disk, ROOT, "/Cell/Robot/Gripper", NONE
    )
    assert "/Robot" not in stage_prims(disk, ROOT, NONE)


def test_a_reference_resolves_the_targets_own_layer_stack():
    """Recursion: the referenced layer may have sublayers of its own, and
    they are ordered by the same rule beneath every local opinion."""
    disk = _full_disk()
    disk["asset-fix"] = Layer(
        "asset-fix", "robot_fix.usda", CAD_TOOL,
        prims=(PrimSpec("/Robot", attrs=(("physics:mass", 300.0),)),),
    )
    disk[ASSET] = replace(disk[ASSET], sublayers=("asset-fix",))
    # The asset's own opinion is stronger than its sublayer's ...
    assert resolve(disk, ROOT, WATCHED_PRIM, "physics:mass") == 250.0
    sites = [lid for lid, _, _ in prim_sites(disk, ROOT, WATCHED_PRIM, NONE)]
    assert sites == [ROOT, REVIEW, SIM, LAYOUT, ASSET, "asset-fix"]


def test_a_direct_reference_is_stronger_than_an_ancestral_one():
    """OpenUSD's documented rule (glossary, "Direct Opinion"; AOUSD Core
    Specification, strength ordering: an arc authored deeper in namespace
    is stronger). The gripper's own reference outranks the one on its
    parent, and both sit beneath every local opinion."""
    disk = _full_disk()
    disk["grip"] = Layer(
        "grip", "gripper.usd", CAD_TOOL,
        prims=(PrimSpec("/Grip", specifier="def",
                        attrs=(("factory:gripForce", 90.0),)),),
    )
    disk[LAYOUT] = replace(
        disk[LAYOUT],
        prims=disk[LAYOUT].prims + (
            PrimSpec("/Cell/Robot/Gripper", references=(("grip", "/Grip"),)),
        ),
    )
    found = opinions_on(disk, ROOT, "/Cell/Robot/Gripper", "factory:gripForce", NONE)
    assert [(lid, value) for lid, _, _, value in found] == [
        ("grip", 90.0), (ASSET, 140.0),
    ]
    assert resolve(disk, ROOT, "/Cell/Robot/Gripper", "factory:gripForce") == 90.0


def test_a_stronger_layers_explicit_reference_list_replaces_a_weaker_one():
    """The engine's reference lists are explicit lists, as serialize()
    writes them. OpenUSD's list-editing rule for an explicit list is that
    it resets the result, ignoring weaker layers' lists; the two are not
    concatenated."""
    disk = _full_disk()
    disk["other"] = Layer(
        "other", "other_robot.usd", CAD_TOOL,
        prims=(PrimSpec("/Robot", specifier="def",
                        attrs=(("physics:mass", 999.0),)),),
    )
    disk[SIM] = replace(
        disk[SIM],
        prims=tuple(
            replace(spec, references=(("other", "/Robot"),))
            if spec.path == WATCHED_PRIM else spec
            for spec in disk[SIM].prims
        ),
    )
    sites = [lid for lid, _, _ in prim_sites(disk, ROOT, WATCHED_PRIM, NONE)]
    assert "other" in sites and ASSET not in sites
    assert resolve(disk, ROOT, WATCHED_PRIM, "physics:mass") == 999.0


def test_resolve_returns_none_where_nobody_has_an_opinion():
    disk = _full_disk()
    assert resolve(disk, ROOT, WATCHED_PRIM, "factory:nothing") is None
    assert resolve({}, ROOT, WATCHED_PRIM, WATCHED_ATTR) is None


def test_stage_layers_match_the_resolver():
    """What the trace calls 'on stage' is the layer stack plus whatever a
    reference reaches, minus anything muted."""
    s = _at("resolve")
    assert s.layers_on_stage == [ROOT, *SUBLAYER_ORDER, ASSET]
    assert _at("root").layers_on_stage == [ROOT]
    assert _at("asset").layers_on_stage == []
    for state in simulate():
        assert set(state.layers_on_stage) <= set(state.layers_on_disk)
        assert not set(state.layers_muted) & set(state.layers_on_stage)
        lit_layers = {r for r in state.active_regions if r.startswith("layer-")}
        assert lit_layers <= set(state.layers_on_disk), state.phase


def test_serialized_layers_read_like_usda():
    text = serialize(_full_disk()[ROOT], _full_disk())
    assert text.startswith("#usda 1.0")
    assert "@./review.usda@" in text and "@./sim.usda@" in text
    assert text.index("review.usda") < text.index("sim.usda") < text.index("layout.usda")
    assert "references = [@./robot.usd@</Robot>]" in serialize(LAYOUT_LAYER, _full_disk())


def test_the_root_layer_sublayer_edits_are_its_owners():
    """The one piece of shared structure is the root layer's list, and the
    engine has its owner make every change to it."""
    assert OWNER[ROOT] == LAYOUT_TOOL
    for s in simulate():
        for f in s.files:
            if f.layer == ROOT and f.changed:
                assert LAYOUT_TOOL in s.active_regions
