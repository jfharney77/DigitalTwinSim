# DCI-399 Inherits and specializes in NvidiaOmniverse's resolver: one safety opinion on the robots' class reaches every robot in the cell and beats the CAD asset (1.0 m/s over 2.0), but not a cell's own override (the first robot still reads 1.5 from sim.usda), while a specialized default loses to everything and shows only where nobody else authored

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-17

## Summary

`NvidiaOmniverse` teaches that "nobody overwrites anybody's file": a stage
is composed from layers, opinions are ordered by strength, and the
strongest wins at read time. Its resolver implements the local layer stack
(sublayers) and references, and its docstring lists the arcs it omits.
DCI-174 adds two of them, variant sets and payloads. This item adds the
remaining two with a story of their own, **inherits** and **specializes**,
the arcs that make one edit reach many prims:

- **Inherits (the I in LIVERPS) broadcast.** NVIDIA's Learn OpenUSD page on
  inherits says the source prim "becomes a global namespace that can be
  edited at any stronger layer in the composition", and that inherit arcs
  "allow modifications to the source prim to be broadcast to all inheriting
  prims", unlike references, which "create isolated instances" (page read
  2026-12-17).
- **Specializes (the S) are the weakest arc.** A specialized prim's own
  opinions, and everything referenced into it, beat the specialized
  source; it supplies a default that shows only where nothing else spoke.

The worked case adds a second robot to the cell and a fifth tool, a
safety officer, and follows the same attribute the twin already watches
(`factory:maxSpeed`):

| Step | What happens | `/Cell/Robot` | `/Cell/Robot2` |
|---|---|---|---|
| start (today's `mute` phase, robot.usd at 2.0 m/s) | sim.usda sets 1.5 on Robot; review.usda muted | 1.5 from sim.usda | (no Robot2) |
| `second-robot` | layout.usda adds Robot2 referencing the same asset | 1.5 from sim.usda | 2.0 from robot.usd |
| `class` | robot.usd's `/Robot` inherits `/_class_Robot` (empty class) | 1.5 | 2.0 |
| `safety` | new `safety.usda`, listed in the root stack, authors `over _class_Robot { maxSpeed = 1.0 }` | **1.5 from sim.usda** (local beats inherits) | **1.0 from safety.usda** (inherits beat references) |
| `mute-safety` | safety.usda muted | 1.5 | 2.0 again |
| `default` | robot.usd's `/Robot/Gripper` specializes `/_spec_Gripper` with `gripForce = 100` while the asset authors 140 | gripForce 140 (asset beats the specialized default) | 140 |
| `strip` | the asset stops authoring gripForce | 100 from the specialized default | 100 |

Two lessons the twin's counters can carry: **one write, two prims changed**
(`primsChangedByOneOpinion`, which is 1 for every write in today's trace
and 2 at `safety`), and **the class is not the strongest word**: the cell's
own override on the first robot still wins, which is exactly the property a
safety officer has to know before relying on a class-wide rule.

## Motivation

- The twin's one idea is strength ordering. Inherits are where that
  ordering surprises people most: a value authored on a prim that is not
  the robot changes the robot, and it outranks the CAD file the robot came
  from, yet loses to a cell-level override.
- A fleet-wide rule ("all robots 1.0 m/s near people") is the natural
  digital-twin use case, and the honest answer ("unless a cell overrode it
  locally") is what the twin should show.
- DCI-174 leaves these two arcs omitted by design; this completes the
  resolver's arc set except relocates.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `NvidiaOmniverse/backend/app/engine.py`: `Layer`, `PrimSpec` (path,
  specifier, attrs, references), `ROBOT_V1`/`ROBOT_V2` (`/Robot` with
  `factory:maxSpeed` 2.0 / 2.5, `physics:mass`, `/Robot/Gripper` with
  `factory:gripForce` 140.0), `LAYOUT_LAYER` (`/Cell/Robot` referencing the
  asset, `/Cell/Conveyor`), `SUBLAYER_ORDER = (REVIEW, SIM, LAYOUT)`,
  `WATCHED_PRIM = "/Cell/Robot"`, `WATCHED_ATTR = "factory:maxSpeed"`,
  layer muting. The docstring says the resolver "omits inherits, variant
  sets, relocates, payloads and specializes".
- `frontend/src/components/StageView.tsx` draws the layer stack rows and
  the composed value; `ComposeCounters.tsx` shows the counters.
- DCI-174 (Approved) adds variant sets and payloads and keeps "Relocates,
  inherits and specializes" omitted.

## Proposed design

- `PrimSpec` gains `inherits: tuple[str, ...] = ()` and
  `specializes: tuple[str, ...] = ()` (default empty, so every existing
  layer and golden is unchanged), and a `specifier="class"` value.
- Resolver, per prim, in LIVERPS order: local opinions from the root layer
  stack; then the inherited class's opinions, gathered from the root layer
  stack at the class path **and** from the referenced layer stack (the
  implied-inherit rule: a class path outside the referenced subtree is
  read in the referencing context, which is what lets safety.usda in the
  cell's stack reach a class defined in robot.usd); then references; then
  specializes, last and globally weakest. If DCI-174 has landed, variant
  sets and payloads slot in between as it defines.
- The resolver returns, for each composed value, the arc that supplied it
  (`L`, `I`, `R`, `S`, or DCI-174's `V`/`P`), so the UI can say "1.0 from
  safety.usda, through the class".
- New trace branch `run(inherits=True)` with the seven steps above, behind
  a switch so the default trace is byte-identical. `WATCHED_PRIMS` becomes
  a tuple when the branch is on.
- Counter `primsChangedByOneOpinion`; state field `arcBySource` per watched
  prim.
- `StageView`: a class row drawn apart from the layer rows (it is a prim,
  not a file), with a fan of thin lines to every inheriting robot, lit at
  the `safety` step; the composed value carries an arc letter.

## Implementation steps

1. Re-read the AOUSD Core Specification sections on inherit and specialize
   arcs and on implied inherits across references, and NVIDIA's Learn
   OpenUSD "What is specializes?" page; write the rules, with quotes, into
   `NvidiaOmniverse/VERIFICATION.md` (or the twin's sources file).
2. Extend `PrimSpec` and the resolver; property tests that every existing
   phase composes exactly as before.
3. Tests pinning the table: Robot 1.5 (L) and Robot2 1.0 (I) at `safety`;
   Robot2 2.0 (R) after `mute-safety`; gripForce 140 (R) then 100 (S);
   `primsChangedByOneOpinion` 2 at `safety` and 1 everywhere else.
4. If OpenUSD's `pxr` package installs on the build machine, cross-check
   the seven stages with `Usd.Stage.Open` in a test marked optional, as the
   twin's DCI-174 plan does for its arcs.
5. Frontend class row and arc letters; README section "One rule for every
   robot".

## Acceptance criteria

- With the branch off, every existing trace, counter and golden is
  unchanged.
- With the branch on, the seven steps compose to the table above, each
  value labelled with the arc that supplied it.
- The `safety` step shows the class opinion reaching Robot2 and losing to
  sim.usda on Robot, and says why in one sentence.
- Every rule implemented carries its source in the verification file.

## Effort estimate

M (about 5 to 6 hours). The resolver change is small once the rules are
pinned; the time goes into reading the specification precisely (implied
inherits across references are subtle), writing the seven-step branch
without disturbing the default trace, and the class row on the map.

## Risks

- Implied inherits are the subtle part; getting the namespace mapping
  wrong would teach the opposite of OpenUSD. The optional `pxr`
  cross-check is the guard.
- Coordination with DCI-174, which changes the same resolver: whichever
  lands second rebases onto the other's arc list.
- Two robots change the map's layout; the `StageView` row heights must be
  checked at the twin's small sizes.

## Status history

- 2026-12-17: Proposed (catalog run, 12:00 ET slot, started from the
  channel). Engine read on `5f368ec`; NVIDIA's Learn OpenUSD inherits page
  read 2026-12-17; composition table worked by hand from LIVERPS order.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
