# DCI-174 Variant sets and payloads in NvidiaOmniverse's resolver: the V and P of LIVERPS, where a "collaborative" variant cannot beat a speed the asset also authors outside it, the selection is itself an opinion, and an unloaded payload changes the stage's prims but not the speed limit

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-10

## Summary

The Omniverse twin's resolver implements two of OpenUSD's seven composition
arcs, local layer stacks and references, and its docstring lists what it
omits: inherits, variant sets, relocates, payloads and specializes. The two
arcs a factory-cell user meets next are **variant sets** (one robot asset
with "standard" and "collaborative" modes) and **payloads** (the robot's
heavy geometry, loaded only when wanted). This item adds both to the real
resolver, in LIVERPS order (Local, Inherits, Variant sets, rElocates,
References, Payloads, Specializes; strongest first, applied recursively),
and extends the trace with three teaching steps.

1. **A variant loses to a direct opinion in its own layer stack.** If
   `robot.usd` authors `factory:maxSpeed = 2.0` on `/Robot` *and* a
   `mode` variant set whose `collaborative` variant authors 0.25, selecting
   `collaborative` changes nothing: within the asset's own LIVERPS the local
   opinion (L) beats the variant's (V). The fix the asset author must make
   is to author the speed only inside the variants. The trace shows both
   versions of the asset, with the same selection, giving 2.0 and 0.25.
2. **The selection is an opinion, resolved by strength.** The asset's
   default selection (`standard`) and a selection authored on `/Cell/Robot`
   in `layout.usda` compete; the local one wins, because it is in the
   referencing layer stack. Muting `layout.usda` restores `standard`, with
   no file changed, the twin's existing lesson applied to a selection.
3. **A variant arrives through the reference, so every local opinion still
   wins.** `sim.usda` (1.5) and `review.usda` (0.5) are local to the cell;
   the variant's 0.25 sits beneath them and is counted as shadowed until the
   reviewer's and the simulation's opinions are muted.
4. **A payload is weaker than a reference and can be unloaded.** The
   robot's mesh (a new `robot_geom.usdc`, payloaded from `/Robot`) adds
   prims and a `physics:mass` opinion. Unloading it removes those prims
   from the stage and their opinions from the count, while
   `factory:maxSpeed` reads the same, because no speed is authored in the
   payload.

## Motivation

The twin's lesson, "nobody overwrites anybody's file", is about strength
ordering. The two arcs a reader most often gets wrong are exactly the ones
missing: people expect a variant selection to override, and it often does
not; people expect unloading geometry to change behaviour, and it does not.
Both are confusions about strength, and both can be shown with the
existing resolver, ledger and digests, so the twin teaches the hard part of
LIVERPS without inventing a new mechanism.

## Current state

- `NvidiaOmniverse/backend/app/engine.py` (1,267 lines): `Layer`,
  `PrimSpec` (with `references`, `attrs`, `specifier`), `layer_stack()`,
  `prim_sites()`, `opinions_on()`, `resolve()`, `compose()` returning
  `opinions_shadowed` and the authored / resolved / ignored counts;
  `apply_edit()` digests every file before and after each write;
  constants `CAD_SPEED = 2.0`, `SIM_SPEED = 1.5`, `REVIEW_SPEED = 0.5`,
  `SUBLAYER_ORDER = (REVIEW, SIM, LAYOUT)`, `WATCHED_ATTR =
  "factory:maxSpeed"`, `MASS_ATTR = "physics:mass"`.
- Docstring: "This engine implements two of those arcs, correctly … It
  omits inherits, variant sets, relocates, payloads and specializes".
- `anatomy.py` lists the omitted arcs as a stat ("Inherits, Variant sets,
  Relocates, Payloads, Specializes").
- Trace (this run): 9 steps, `empty` to `update`; at `resolve` 11 opinions
  authored, 4 shadowed.
- No catalog item, `TWIN_IMPROVEMENTS.md` entry or `future_enhancements/`
  spec touches variants or payloads (grep, 2026-12-10).

## Proposed design

Model additions in `engine.py`:

```python
class VariantSet(BaseModel):
    name: str                                     # "mode"
    variants: dict[str, tuple[PrimSpec, ...]]     # opinions inside each variant

class PrimSpec(...):
    variant_sets: tuple[VariantSet, ...] = ()
    variant_selection: tuple[tuple[str, str], ...] = ()   # (set, variant)
    payloads: tuple[tuple[str, str], ...] = ()            # (layer id, prim path)
```

Resolver changes, in order:

1. `prim_sites()` gathers, for a prim, sites in LIVERPS order: local layer
   stack (as today), then variant sites of variant sets authored at this
   site, then references (as today), then payloads, recursively inside each
   arc's own layer stack (so the asset's own local opinions beat the asset's
   own variants).
2. A variant selection is resolved first, as its own strongest-wins value
   over the same site order that already reached the prim; the selected
   variant's opinions are spliced at V; unselected variants' opinions are
   counted as `opinions_unselected` (authored, never reached).
3. `load_state: frozenset[str]` (payload paths loaded) is stage state like
   `muted`: an unloaded payload contributes no prims and no opinions;
   its opinions are counted as `opinions_unloaded`.
4. The ledger keeps closing: `authored = resolved + shadowed + ignored +
   unselected + unloaded`, checked on every step.

Trace: three new steps after `update`, `variant`, `select` and `unload`
(or a second scenario, `variants-and-payloads`, if the happy-path digest
must stay byte-identical, which is the default choice). Counters unchanged;
`sourceLayersModifiedByOthers` stays 0 because selections and loads are
written only to the selecting tool's own layer or held as stage state.

Frontend: `StageView` draws a variant-set chip on the robot prim (selected
variant solid, others hollow) and a payload box that empties when unloaded;
`ComposeCounters` gains the two new ledger terms.

## Implementation steps

1. Re-read the OpenUSD glossary entries for VariantSet, Variant Selection,
   Payload and LIVERPS, and the AOUSD Core Specification's composition
   section, for the selection-resolution rule and for how payload opinions
   rank against references; record the quoted rule beside each test.
2. Extend the model and `prim_sites()`/`compose()` with unit tests: the four
   behaviours in the Summary, each as a test with its expected value
   (2.0 with the speed outside the variant, 0.25 with it inside and nothing
   stronger, `standard` after muting `layout.usda`, unchanged speed and
   fewer prims after unloading).
3. Property test: for random small stacks, adding an unselected variant or
   unloading a payload that authors no watched attribute never changes the
   watched value; the ledger always closes.
4. Scenario `variants-and-payloads`, `serialize()` output for the new layers
   (`variantSet "mode" = { … }`, `payload = @robot_geom.usdc@</Geom>`), the
   UI chips, docstring and anatomy stat updated (variant sets and payloads
   no longer omitted), golden digest for the new scenario only.

## Acceptance criteria

- The four behaviours reproduce from the resolver, not from typed values.
- The happy path's digest is unchanged; the new scenario's ledger closes on
  every step.
- `serialize()` writes valid `.usda` text for the variant set and payload,
  checked against `usdcat` if the OpenUSD Python package installs in CI, or
  against the spec's grammar otherwise.

## Effort estimate with reasoning

L (1 to 2 days). Two arcs in a recursive resolver touch site gathering,
selection resolution and the ledger at once; getting the recursion's order
right (asset-local beats asset-variant, cell-local beats both) needs careful
tests, and the serializer and UI add half a day.

## Risks

- OpenUSD's selection resolution has subtleties (selections authored inside
  a variant, fallback selections registered by the application); the item
  models only explicit selections and an asset default, and says so.
- Relocates, inherits and specializes stay omitted; the docstring must keep
  listing them.

## Status history

- 2026-12-10: Proposed (00:00 ET slot). Engine constants, docstring and
  trace counts read from `add-ai-factory-twins`; NVIDIA Omniverse had no
  catalog item before.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
